import numpy as np, torch, networkx as nx, sys, itertools
from feats import build
from collections import Counter
torch.manual_seed(0); torch.set_num_threads(2)
D=build(); micro=D['m1']+D['m2']; 
GR={}
def uf(u): 
    return dict(cue=[u['reason'],u['conc'],u['contr'],u['add'],u['ex'],u['pron']],
        general=[np.log1p(u['nc']),u['zipf'],u['rare'],min(u['ents'],3),min(u['num'],2),min(u['propn'],3)],
        kind=[u['norm'],u['ev'],u['past'],u['first'],u['q']])
def pf(d,i,j):
    """features for 'i goes under j'; j==-1 means i is the main claim"""
    n=len(d['u']);U=d['u'];a=U[i]
    A=uf(a)
    if j==-1:
        g=dict(place=[1,i==0,i==n-1,i/n]+[0]*9, cue=[0]*24, general=[0]*18, kind=[0]*15, topic=[0]*5)
        g['cue'][:6]=A['cue'];g['general'][:6]=A['general'];g['kind'][:5]=A['kind']
        cen=np.mean([a['vec']@U[k]['vec'] for k in range(n) if k!=i]); co=np.mean([len(a['lem']&U[k]['lem'])/max(1,len(a['lem'])) for k in range(n) if k!=i])
        g['topic']=[0,0,0,cen,co]; return g
    b=U[j];B=uf(b);dist=j-i
    place=[0,0,0,0,j==0,j==n-1,dist==-1,dist==1,dist<-1,dist>1,abs(dist)/n,i==0,i==n-1]
    adj=float(dist==-1);nxt=float(dist==1)
    cue=[0]*6+[x*adj for x in A['cue']]+[x*nxt for x in A['cue']]+B['cue']
    gen=[0]*6+[y-x for x,y in zip(A['general'],B['general'])]+B['general']
    kind=[0]*5+[y-x for x,y in zip(A['kind'],B['kind'])]+B['kind']
    ov=a['lem']&b['lem']; topic=[a['vec']@b['vec'],len(ov)/max(1,min(len(a['lem']),len(b['lem']))),float(bool(a['lem']&b['subj'])),0,0]
    return dict(place=place,cue=cue,general=gen,kind=kind,topic=topic)
ALL=['place','cue','general','kind','topic']
def mats(ds):
    out=[]
    for d in ds:
        n=len(d['u'])
        X={g:np.zeros((n,n+1,s),np.float32) for g,s in zip(ALL,(13,24,18,15,5))}
        for i in range(n):
            for j in range(-1,n):
                if i==j: continue
                f=pf(d,i,j)
                for g in ALL: X[g][i,j+1]=f[g]
        mask=np.zeros((n,n+1),bool); mask[range(n),[i+1 for i in range(n)]]=True
        out.append((X,mask,np.array(d['parent'])+1))
    return out
def decode(S):
    """S[i,j+1]: score that i goes under j (col 0 = is main claim). exactly one root, best tree (Chu-Liu-Edmonds)."""
    n=len(S);best=None
    for r in range(n):
        G=nx.DiGraph();G.add_nodes_from(range(n))
        for i in range(n):
            if i==r: continue
            for j in range(n):
                if i!=j:G.add_edge(j,i,weight=float(S[i,j+1]))
        try:T=nx.maximum_spanning_arborescence(G,preserve_attrs=False)
        except nx.NetworkXException: continue
        s=S[r,0]+sum(S[c,p+1] for p,c in T.edges)
        if best is None or s>best[0]:
            P=[-1]*n
            for p,c in T.edges:P[c]=p
            best=(s,P)
    return best[1]
def fit(tr,groups,loss='rank',l2=1.0,ep=250):
    Xs=[np.concatenate([x[g] for g in groups],-1) for x,_,_ in tr]
    F=np.concatenate([x.reshape(-1,x.shape[-1]) for x in Xs]);mu,sd=F.mean(0),F.std(0)+1e-6
    N=max(len(x) for x in Xs);rows=[];ms=[];ys=[]
    for x,(_,m,y) in zip(Xs,tr):
        n=len(x);z=np.zeros((n,N+1,x.shape[-1]),np.float32);z[:,:n+1]=(x-mu)/sd;k=np.ones((n,N+1),bool);k[:,:n+1]=m;rows.append(z);ms.append(k);ys.append(y)
    X=torch.tensor(np.concatenate(rows));M=torch.tensor(np.concatenate(ms));Y=torch.tensor(np.concatenate(ys))
    w=torch.zeros(X.shape[-1],requires_grad=True);b=torch.zeros(1,requires_grad=True)
    opt=torch.optim.LBFGS([w,b],max_iter=ep,line_search_fn='strong_wolfe')
    def cl():
        opt.zero_grad();s=X@w+b
        if loss=='rank':L=torch.nn.functional.cross_entropy(s.masked_fill(M,-1e9),Y,reduction='sum')
        else:
            t=torch.zeros_like(s);t[range(len(Y)),Y]=1;L=torch.nn.functional.binary_cross_entropy_with_logits(s[~M],t[~M],reduction='sum')
        L=L+l2*(w*w).sum();L.backward();return L
    opt.step(cl);w=w.detach().numpy();b=b.item()
    def score(te):
        o=[]
        for x,m,_ in te:
            s=((np.concatenate([x[g] for g in groups],-1)-mu)/sd)@w+b
            if loss=='rank':
                s=np.where(m,-1e9,s);s=s-s.max(1,keepdims=True);s=s-np.log(np.exp(s).sum(1,keepdims=True))
            else:s=-np.log1p(np.exp(-s))
            o.append(np.where(m,-1e4,s))
        return o
    return score,w
def path(P,i):
    o=[]
    while P[i]!=-1 and len(o)<50:i=P[i];o.append(i)
    return o
def evalu(ds,preds):
    att=n=root=0;err=Counter();deep=[0,0];hit=[];exact=0
    for d,Q in zip(ds,preds):
        P=d['parent'];r=P.index(-1);root+=Q[r]==-1;exact+=list(P)==list(Q)
        for i in range(len(P)):
            if P[i]==-1:continue
            n+=1;g=P[i]==Q[i];att+=g;hit.append(g)
            if P[P[i]]!=-1:deep[0]+=g;deep[1]+=1
            if not g:
                q=Q[i]
                k='made it the main claim' if q==-1 else 'too high (above true parent)' if q in path(P,i) else 'upside down (put under own reason)' if i in path(P,q) else 'under a sibling' if P[q]==P[i] else 'wrong branch'
                err[k]+=1
    return dict(att=att/n,main=root/len(ds),deep=deep[0]/deep[1],exact=exact/len(ds),n=n,err=err,hit=hit)
def folds(ds,k=10,seed=0):
    g=sorted({d['group'] for d in ds});np.random.default_rng(seed).shuffle(g);m={x:i%k for i,x in enumerate(g)}
    return np.array([m[d['group']] for d in ds])
def cv(ds,M,groups,loss='rank',seed=0,l2=1.0):
    f=folds(ds,10,seed);P=[None]*len(ds)
    for k in range(10):
        s,_=fit([M[i] for i in np.where(f!=k)[0]],groups,loss,l2);te=np.where(f==k)[0]
        for i,S in zip(te,s([M[i] for i in te])):P[i]=decode(S)
    return P
def star(ds,which):
    o=[]
    for d in ds:
        n=len(d['u']);r=0 if which!='gold' else d['parent'].index(-1);o.append([-1 if i==r else r for i in range(n)] if which!='chain' else [i-1 for i in range(n)])
    return o
def show(nm,e):print('%-34s goes-under %.3f | main claim %.3f | deeper points %.3f | whole tree right %.3f'%(nm,e['att'],e['main'],e['deep'],e['exact']),flush=True)
if __name__=='__main__':
    ESTR,ESTE=D['pe_train'],D['pe_test'];Mm=mats(micro);Mtr=mats(ESTR);Mte=mats(ESTE)
    for nm,ds in(('MICRO',micro),('ESSAY test',ESTE)):
        print('\n##',nm)
        for b in('first','chain','gold'):show('baseline '+{'first':'all under first sentence','chain':'each under previous','gold':'all under TRUE main claim'}[b],evalu(ds,star(ds,b)))
        def run(gr,loss='rank'):
            if ds is micro:return cv(micro,Mm,gr,loss)
            s,_=fit(Mtr,gr,loss);return [decode(S) for S in s(Mte)]
        for g in ALL:show('only '+g,evalu(ds,run([g])))
        e=evalu(ds,run(ALL));show('ALL (choose best parent)',e);print('   errors',{k:round(v/sum(e['err'].values()),2) for k,v in e['err'].items()})
        show('ALL (yes/no per pair)',evalu(ds,run(ALL,'bin')))
        for g in ALL:show('all minus '+g,evalu(ds,run([x for x in ALL if x!=g])))
        show('meaning only (no place, no cue)',evalu(ds,run(['general','kind','topic'])))
    print('\n## carry-over');s,_=fit(Mtr,ALL);show('trained on essays -> micro',evalu(micro,[decode(S) for S in s(Mm)]));s,_=fit(Mm,ALL);show('trained on micro -> essays',evalu(ESTE,[decode(S) for S in s(Mte)]))
