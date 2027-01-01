import json
from model import *
B=[[2,2,-1,2,2],[2,2,-1,2,2,2],[1,5,5,5,5,-1],[-1,0,1,0,3],[4,0,1,1,-1],[-1,0,1,1,1],[1,-1,1,2,1],[-1,0,0,1,0],[1,-1,1,2,1,4,1],[-1,0,1,1,0,4],[-1,0,0,2,0],[-1,0,1,0,3],[-1,0,0,0,3],[-1,0,0,2,3],[2,2,4,4,-1],[-1,0,0,0,3],[-1,0,0,2,0],[-1,0,1,0,3],[-1,0,0,0,3],[1,-1,1,1,3,3,1],[5,5,1,5,3,-1],[-1,2,0,0,0,4,4,5,3,3],[-1,0,0,0,0,4,4],[-1,0,1,0,0,0],[-1,0,0,2,2,0],[2,2,-1,2,2,4,5],[-1,0,0,0,0,4],[-1,0,1,1,3,3],[-1,0,1,1,0,4],[-1,0,3,0,5,0]]
ids=json.load(open('blind_ids.json'));by={d['id']:d for d in micro};ds=[by[i] for i in ids]
assert all(len(b)==len(d['units']) for b,d in zip(B,ds))
if __name__=='__main__':
    e=evalu(ds,B);show('CLAUDE blind, why-questions',e);print(e['n'],dict(e['err']))
    show('baseline first',evalu(ds,star(ds,'first')));show('baseline true main',evalu(ds,star(ds,'gold')))
    rng=np.random.default_rng(0);H=[[P==Q for P,Q in zip(d['parent'],b) if P!=-1] for d,b in zip(ds,B)]
    bs=[np.mean(np.concatenate([H[i] for i in rng.integers(0,30,30)])) for _ in range(4000)];print('95%% interval %.2f-%.2f'%tuple(np.percentile(bs,[2.5,97.5])))
    for sub,l in((range(18),'part1'),(range(18,30),'part2')):show(l,evalu([ds[i] for i in sub],[B[i] for i in sub]))
    json.dump(B,open('blind_answers.json','w'))
    for k,(d,b) in enumerate(zip(ds,B)):
        w=[(i,'gold',P,'mine',Q,d['rel'][i]) for i,(P,Q) in enumerate(zip(d['parent'],b)) if P!=Q]
        if w:print(k,w)
