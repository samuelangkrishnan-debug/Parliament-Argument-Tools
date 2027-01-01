import json
from model import *
from rule import rule
import blind, io
Mm=mats(micro);f=folds(micro,5)
N=[np.array(s) for s in json.load(open('S_both_full.json'))]
def lin(gr):
    L=[None]*len(micro)
    for k in range(5):
        s,_=fit([Mm[i] for i in np.where(f!=k)[0]],gr,l2=3.);te=np.where(f==k)[0]
        for i,S in zip(te,s([Mm[i] for i in te])):L[i]=S
    return L
L=lin(ALL);C=lin(['place','cue'])
show('RoBERTa alone',evalu(micro,[decode(s) for s in N]));show('clue model (all) alone',evalu(micro,[decode(s) for s in L]))
for w in(.5,1.):
    show(f'RoBERTa + {w} all clues',evalu(micro,[decode(a+w*b) for a,b in zip(N,L)]));show(f'RoBERTa + {w} place+link words',evalu(micro,[decode(a+w*b) for a,b in zip(N,C)]))
# paired bootstrap, equal weights
A=[[p==q for p,q in zip(d['parent'],decode(s)) if p!=-1] for d,s in zip(micro,N)];B=[[p==q for p,q in zip(d['parent'],decode(a+b)) if p!=-1] for d,a,b in zip(micro,N,L)]
R=np.random.default_rng(0);D_=[]
for _ in range(3000):
    ix=R.integers(0,len(micro),len(micro));D_.append(np.mean(np.concatenate([B[i] for i in ix]))-np.mean(np.concatenate([A[i] for i in ix])))
print('gain 95%',np.percentile(D_,[2.5,97.5]).round(3))
# blind sets: me vs clue rule (main claim = mine)
j2=json.load(open('blind2_ids.json'));by={d['id']:k for k,d in enumerate(micro)}
import score2
for nm,ds,Q in(('blind30',blind.ds,blind.B),('blind15',score2.ds,score2.Q)):
    t=Counter()
    for d,q in zip(ds,Q):
        r=q.index(-1);c=rule(d,r);s=decode(L[by[d['id']]])
        for i,p in enumerate(d['parent']):
            if p==-1 or i==r:continue
            t[('agree' if c[i]==q[i] else 'differ','me right' if q[i]==p else 'me wrong','clue right' if c[i]==p else 'clue wrong')]+=1
    print(nm,dict(t))
