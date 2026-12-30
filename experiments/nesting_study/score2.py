import json
from model import *
B=[[1,-1,4,1,1],[4,-1,4,0,1],[1,-1,1,0,1],[2,2,-1,0,5,2],[4,4,4,4,-1],[-1,0,5,0,0,3],[4,4,4,4,-1],[1,-1,1,0,1],[-1,0,0,1,2,2],[3,4,4,2,-1],[4,5,4,6,-1,4,6,6],[3,3,1,-1,3,3],[4,2,-1,2,2,2],[2,4,-1,2,0,0],[-1,0,0,0,0]]
J=json.load(open('blind2_ids.json'));by={d['id']:d for d in micro};ds=[];Q=[]
for (i,o),b in zip(J,B):
    d=by[i];n=len(o);b=b[:n];assert len(b)==n,(i,n,len(b));q=[None]*n
    for a in range(n):q[o[a]]=-1 if b[a]==-1 else o[b[a]]
    ds.append(d);Q.append(q)
e=evalu(ds,Q);show('CLAUDE blind, shuffled, no link words',e);print(e['n'],dict(e['err']))
rng=np.random.default_rng(0);H=[[P==q for P,q in zip(d['parent'],b) if P!=-1] for d,b in zip(ds,Q)]
print('95%% %.2f-%.2f'%tuple(np.percentile([np.mean(np.concatenate([H[i] for i in rng.integers(0,len(H),len(H))])) for _ in range(4000)],[2.5,97.5])))
show('first',evalu(ds,star(ds,'first')));show('true main',evalu(ds,star(ds,'gold')))
import sys;sys.path.insert(0,'.');from rule import rule
show('word rule true main',evalu(ds,[rule(d,d['parent'].index(-1)) for d in ds]))
