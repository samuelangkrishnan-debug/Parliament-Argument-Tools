import sys,glob,json,tempfile,numpy as np
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from collections import Counter
from stepwise import test as T, run as R
LOG={}
for f in glob.glob('/home/claude/res2/stepwise_test/gemini-3.5-flash-lite/logs/*.prompt.txt'):
    LOG[open(f).read().split('\n',1)[1]]=open(f.replace('prompt','reply')).read()
def fake(s,p,n):return LOG[f"{s}\n\n{p}"]
texts=json.loads(Path('/home/claude/am/data/human_trees.json').read_text())['texts']
ag=R.load(tempfile.mkdtemp(),fake)
W,H,_=T.by_votes(texts,ag,Path(tempfile.mkdtemp()))
N,_,_=T.by_votes(texts,ag,Path(tempfile.mkdtemp()),3,words=False)
old=json.load(open('/home/claude/res/gemini-3.5-flash-lite/results.json'))['whole']['trees']
pc=lambda m:(round(100*m['right']/m['points'],1),round(100*m['deep_right']/m['deep'],1),round(100*m['whole']/m['texts'],1),round(100*m['main']/m['texts'],1))
one=lambda g,h:T.combine([g],h)[0]
if __name__=='__main__':
    for nm,G,k in(('words',W,5),('no words',N,3)):
        for r in range(k):print(nm,'reading',r+1,'placed/deep/whole/main',pc(T.mark(texts,[one(g[r],h) for g,h in zip(G,H)])))
    five=[T.combine(g,h)[0] for g,h in zip(W,H)];print('five',pc(T.mark(texts,five)),'old single',pc(T.mark(texts,old)))
    al=[T.combine(g+n,h)[0] for g,n,h in zip(W,N,H)];print('all eight',pc(T.mark(texts,al)))
    A=np.array([[sum(a==p for a,p in zip(q[k],d['parent']) if p!=-1) for q in(five,old)]+[len(d['parent'])-1] for k,d in enumerate(texts)]);g=np.random.default_rng(0)
    b=[(lambda s:(s[:,1].sum()-s[:,0].sum())/s[:,2].sum())(A[g.integers(0,45,45)]) for _ in range(4000)];print('old - five 95%',np.percentile(b,[2.5,97.5]).round(3))
    c=Counter();ex=[];byrel=Counter()
    for k,(d,g_) in enumerate(zip(texts,W)):
        v,m,_=R.count(g_,len(d['units']))
        for i,p in enumerate(d['parent']):
            if p==-1:continue
            top,n=(v[i].most_common(1) or [(None,0)])[0];tot=sum(v[i].values())
            c[(n,'right' if top==p else 'wrong')]+=1;byrel[(d['kind'][i],top==p)]+=1
            if n==5 and top!=p:ex.append((k,i,top))
    print('votes for top choice',sorted(c.items()));print('by human relation',sorted(byrel.items()))
    for k in sorted({k for k,_,_ in ex}):
        d=texts[k];print('\n--',d['id'])
        for i,u in enumerate(d['units']):
            z=[t for a,b_,t in ex if a==k and b_==i];print(f"  {i} {u} | human {d['parent'][i]} {d['kind'][i]}"+(f"  ### AI 5/5: {z[0]}" if z else ''))
