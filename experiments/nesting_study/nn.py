"""Small model (RoBERTa-base, 125M) reads the speech once; for each point it picks what it goes under. Then a tree algorithm."""
import torch, numpy as np, sys, json, time, re, random
from transformers import RobertaConfig, RobertaModel
from tokenizers import Tokenizer, models, pre_tokenizers
from model import decode, evalu, show, folds, D, micro
import srsly
torch.set_num_threads(2)
m=srsly.msgpack_loads(open('/home/claude/models/trf/transformer_model','rb').read());p=m['attrs'][3]['byte_bpe_processor'];p=srsly.msgpack_loads(p) if isinstance(p,bytes) else p
tok=Tokenizer(models.BPE(vocab=p['vocab'],merges=[tuple(x) for x in p['merges']]));tok.pre_tokenizer=pre_tokenizers.ByteLevel(add_prefix_space=True)
del m
def base():
    sd=torch.load('/home/claude/models/trf/sd.pt',weights_only=True)
    M=RobertaModel(RobertaConfig(vocab_size=50265,max_position_embeddings=514,type_vocab_size=1,layer_norm_eps=1e-5,pad_token_id=1),add_pooling_layer=False)
    o={}
    for k,v in sd.items():
        k=k.replace('curated_encoder.','')
        if k.startswith('embeddings.inner.'):o[k.replace('embeddings.inner.','embeddings.').replace('layer_norm','LayerNorm')]=v;continue
        _,l,r=k.split('.',2);b=f'encoder.layer.{l}.'
        if r.startswith('mha.input'):
            w=r.split('.')[-1]
            for q,c in zip(('query','key','value'),v.chunk(3,0)):o[b+f'attention.self.{q}.{w}']=c.clone()
        else:
            for a,c in(('mha.output','attention.output.dense'),('attn_output_layernorm','attention.output.LayerNorm'),('ffn.intermediate','intermediate.dense'),('ffn.output','output.dense'),('ffn_output_layernorm','output.LayerNorm')):
                if r.startswith(a+'.'):o[b+c+r[len(a):]]=v
    miss,un=M.load_state_dict(o,strict=False);assert not un and all('position_ids' in x or 'token_type_ids' in x for x in miss),(miss,un)
    return M
class Net(torch.nn.Module):
    def __init__(s,h=256):
        super().__init__();s.enc=base();s.c=torch.nn.Linear(768,h);s.p=torch.nn.Linear(768,h);s.U=torch.nn.Parameter(torch.eye(h)/16);s.pb=torch.nn.Linear(h,1);s.root=torch.nn.Linear(h,1);s.dist=torch.nn.Embedding(15,1);torch.nn.init.zeros_(s.dist.weight);s.usedist=True
    def forward(s,ids,spans):
        with torch.autocast("cpu",dtype=torch.bfloat16): h=s.run(ids).float()
        return s.top(h,spans)
    def run(s,ids):
        E=s.enc
        with torch.no_grad():
            x=E.embeddings(input_ids=ids[None])
            for l in E.encoder.layer[:6]:
                x=l(x);x=x[0] if isinstance(x,tuple) else x
        for l in E.encoder.layer[6:]:
            x=l(x);x=x[0] if isinstance(x,tuple) else x
        return x[0]
    def top(s,h,spans):
        u=torch.stack([h[a:b].mean(0) for a,b in spans]);u=torch.nn.functional.dropout(u,.1,s.training)
        c=torch.tanh(s.c(u));q=torch.tanh(s.p(u));S=c@s.U@q.T+s.pb(q).T
        n=len(u)
        if s.usedist:
            d=torch.arange(n)[None]-torch.arange(n)[:,None];S=S+s.dist((d.clamp(-7,7)+7))[...,0]
        S=S.masked_fill(torch.eye(n,dtype=bool),-1e4);return torch.cat([s.root(c),S],1)
CUE=re.compile(r"^(?:and |but |so |or )?(?:because|since|as|for|therefore|thus|so|hence|consequently|accordingly|but|however|yet|although|though|even though|even if|nevertheless|nonetheless|still|admittedly|whereas|while|despite|also|moreover|furthermore|besides|additionally|in addition|and|secondly|firstly|first of all|finally|then|for example|for instance)\b[ ,]*",re.I)
def enc(d,mode,shuf=None):
    n=len(d['units']);o=list(range(n))
    if mode=='meaning' :(shuf or random.Random(d['id'])).shuffle(o)
    ids=[0];sp=[]
    for i in o:
        t=d['units'][i]
        if mode=='meaning':t=CUE.sub('',t)
        pre=tok.encode(d['pre'][i]).ids[-25:] if d['pre'][i] and mode!='meaning' else []
        x=tok.encode(t).ids[:80];a=len(ids);ids+=pre+x;sp.append((a,len(ids)));ids+=[2]
    ids=ids[:512];inv={v:k for k,v in enumerate(o)};P=[d['parent'][i] for i in o];y=[0 if q==-1 else inv[q]+1 for q in P]
    return torch.tensor(ids),sp,torch.tensor(y),o
def train(ds,mode,ep,net=None,seed=0,lr=2e-5):
    torch.manual_seed(seed);R=random.Random(seed);net=net or Net();net.usedist=mode!='meaning'
    en=[q for n,q in net.named_parameters() if n.startswith('enc')];hd=[q for n,q in net.named_parameters() if not n.startswith('enc')]
    opt=torch.optim.AdamW([dict(params=en,lr=lr),dict(params=hd,lr=lr*25)],weight_decay=.01);bs=8;T=ep*(len(ds)//bs+1);sc=torch.optim.lr_scheduler.LambdaLR(opt,lambda t:min(1,(t+1)/(T*.1))*max(0,1-t/T))
    net.train()
    for e in range(ep):
        L=ds[:];R.shuffle(L);tot=0
        for b in range(0,len(L),bs):
            B=L[b:b+bs];N=sum(len(d['units']) for d in B)
            for d in B:
                i,s,y,_=enc(d,mode,R);l=torch.nn.functional.cross_entropy(net(i,s),y,reduction='sum')/N;l.backward();tot+=l.item()*N
            torch.nn.utils.clip_grad_norm_(net.parameters(),1.);opt.step();sc.step();opt.zero_grad()
    return net
@torch.no_grad()
def score(net,ds,mode):
    net.eval();o=[]
    for d in ds:
        i,s,_,od=enc(d,mode);S=torch.log_softmax(net(i,s),1).numpy();n=len(od);R=np.full((n,n+1),-1e4)
        for a in range(n):
            R[od[a],0]=S[a,0]
            for b in range(n):
                if a!=b:R[od[a],od[b]+1]=S[a,b+1]
        o.append(R)
    return o
if __name__=='__main__':
    what=sys.argv[1];t0=time.time()
    if what=='time':
        n=train(D['pe_train'][:40],'full',1);print('sec per 40 docs',time.time()-t0);sys.exit()
    corpus,mode=what.split('_')
    if corpus=='micro':
        f=folds(micro,5);S=[None]*len(micro)
        for k in range(5):
            net=train([micro[i] for i in np.where(f!=k)[0]],mode,int(sys.argv[2]));te=np.where(f==k)[0]
            for i,s in zip(te,score(net,[micro[i] for i in te],mode)):S[i]=s
            print('fold',k,round(time.time()-t0),flush=True)
        ds=micro
    elif corpus=='essay':
        net=train(D['pe_train'],mode,int(sys.argv[2]));ds=D['pe_test'];S=score(net,ds,mode);torch.save(net.state_dict(),f'essay_{mode}.pt')
        show('  carried over to micro',evalu(micro,[decode(s) for s in score(net,micro,mode)]))
    elif corpus=='both':  # essays first, then microtexts
        f=folds(micro,5);S=[None]*len(micro);sd=torch.load(f'essay_{mode}.pt',weights_only=True)
        for k in range(5):
            net=Net();net.load_state_dict(sd);net=train([micro[i] for i in np.where(f!=k)[0]],mode,int(sys.argv[2]),net);te=np.where(f==k)[0]
            for i,s in zip(te,score(net,[micro[i] for i in te],mode)):S[i]=s
            print('fold',k,round(time.time()-t0),flush=True)
        ds=micro
    e=evalu(ds,[decode(s) for s in S]);show('NN '+what,e);t=sum(e['err'].values());print('   errors',{k:round(v/t,2) for k,v in e['err'].items()},'secs',round(time.time()-t0))
    json.dump([s.tolist() for s in S],open(f'S_{what}.json','w'))
