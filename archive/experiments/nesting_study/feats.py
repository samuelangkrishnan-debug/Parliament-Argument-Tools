import re, numpy as np, spacy, pickle, os
from wordfreq import zipf_frequency
from data import load, ok
nlp = spacy.load('en_core_web_md')
REASON = {'because','since','as','for'}; CONC = {'therefore','thus','so','hence','consequently','accordingly'}
CONTR = {'but','however','yet','although','though','nevertheless','still','admittedly','whereas','while','despite','nonetheless','even'}
ADD = {'also','moreover','furthermore','besides','additionally','and','secondly','finally','another','then','likewise','in','not','too'}
EX = {'example','instance','e.g.'}
NORM = {'should','must','ought','need','needs','have'}
EVAL = {'good','bad','better','best','worse','important','necessary','right','wrong','fair','unfair','beneficial','harmful','dangerous','essential','useful','unjust','just','great','positive','negative','reasonable','sensible','problem','advantage','disadvantage','benefit','benefits'}
def unit(text, pre):
    d = nlp(text); w = [t for t in d if t.is_alpha]; c = [t for t in w if not t.is_stop]
    low = [t.lower_ for t in w]
    cue = ([t for t in re.findall(r"[a-z.]+", pre.lower())][-6:]) + low[:3]
    cue1 = [t for t in re.findall(r"[a-z.]+", pre.lower())][-6:] + low[:1]
    z = [zipf_frequency(t.lower_, 'en') for t in c] or [5]
    v = np.mean([t.vector for t in c if t.has_vector] or [np.zeros(300)], axis=0)
    u = dict(n=len(w), nc=len(c), zipf=float(np.mean(z)), rare=float(min(z)), ents=len(d.ents), num=sum(t.like_num for t in d),
        propn=sum(t.pos_=='PROPN' for t in d), first=sum(l in('i','we','my','our','us') for l in low),
        norm=int(any(l in ('should','must','ought') for l in low)), ev=int(any(l in EVAL for l in low)), past=int(any(t.tag_=='VBD' for t in d)),
        reason=int(bool(set(cue1)&REASON)), conc=int(bool(set(cue)&CONC)), contr=int(bool(set(cue)&CONTR)), add=int(bool(set(cue)&ADD)), ex=int(bool(set(low)&EX)),
        q=int('?' in text), lem=set(t.lemma_.lower() for t in c), subj=set(t.lemma_.lower() for t in d if t.dep_ in('nsubj','nsubjpass') and not t.is_stop), pron=int(any(l in('this','that','it','they','these','those','such') for l in low[:4])), vec=v/(np.linalg.norm(v)+1e-9))
    return u
def build():
    p='/home/claude/study/units.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    D={k:[d for d in v if ok(d)] for k,v in load().items()}
    for v in D.values():
        for d in v: d['u']=[unit(t,q) for t,q in zip(d['units'],d['pre'])]
    pickle.dump(D,open(p,'wb')); return D
if __name__=='__main__':
    D=build(); D['micro']=D['m1']+D['m2']; D['essay']=D['pe_train']+D['pe_test']
    def path(P,i):
        o=[]
        while P[i]!=-1: i=P[i]; o.append(i)
        return o
    for name in('micro','essay'):
        ds=D[name]; T=[];rng=np.random.default_rng(0)
        print('\n==',name,'docs',len(ds),'mean units %.1f'%np.mean([len(d['units']) for d in ds]))
        kids=[(d,i) for d in ds for i in range(len(d['units'])) if d['parent'][i]!=-1]
        print('children',len(kids),'| goes straight under main claim %.3f'%np.mean([d['parent'][d['parent'][i]]==-1 for d,i in kids]),
          '| parent is neighbour %.3f'%np.mean([abs(d['parent'][i]-i)==1 for d,i in kids]),'| parent is main or neighbour %.3f'%np.mean([abs(d['parent'][i]-i)==1 or d['parent'][d['parent'][i]]==-1 for d,i in kids]),
          '| parent comes before %.3f'%np.mean([d['parent'][i]<i for d,i in kids]))
        root=[d['parent'].index(-1) for d in ds]; print('main claim first %.3f last %.3f'%(np.mean([r==0 for r in root]),np.mean([r==len(d['units'])-1 for r,d in zip(root,ds)])))
        dep=[len(path(d['parent'],i)) for d,i in kids]; print('depth share',{k:round(dep.count(k)/len(dep),3) for k in range(1,7)})
        # direction: within true pairs, does parent have more/less of X than child
        print('direction (share of true pairs where the PARENT has it; ties split) , all pairs / excluding main-claim parents')
        for nm,f in dict(shorter=lambda u:-u['nc'],commoner_words=lambda u:u['zipf'],no_rare=lambda u:u['rare'],fewer_names_numbers=lambda u:-(u['ents']+u['num']),should=lambda u:u['norm'],evaluative=lambda u:u['ev'],less_past=lambda u:-u['past']).items():
            r=[]
            for sub in(kids,[(d,i) for d,i in kids if d['parent'][d['parent'][i]]!=-1]):
                x=[np.sign(f(d['u'][d['parent'][i]])-f(d['u'][i])) for d,i in sub]; r.append((np.mean([(a+1)/2 for a in x]),np.mean([a!=0 for a in x]),len(x)))
            print('  %-20s %.3f (decides %.2f) | deep %.3f (decides %.2f) n=%d'%(nm,*r[0][:2],*r[1]))
        # similarity to parent vs sibling, grandparent, other
        S={}
        for d,i in kids:
            P=d['parent'];p=P[i];anc=path(P,i)
            for j in range(len(P)):
                if j==i: continue
                rel='parent' if j==p else 'grandparent+' if j in anc else 'child' if P[j]==i else 'descendant' if i in path(P,j) else 'sibling' if P[j]==p else 'other branch'
                ov=len(d['u'][i]['lem']&d['u'][j]['lem'])/max(1,min(len(d['u'][i]['lem']),len(d['u'][j]['lem'])))
                S.setdefault(rel,[]).append((d['u'][i]['vec']@d['u'][j]['vec'],ov,abs(i-j)))
        for k,v in S.items(): print('  sim to %-13s cos %.3f overlap %.3f distance %.2f n=%d'%(k,*np.mean(v,axis=0),len(v)))
