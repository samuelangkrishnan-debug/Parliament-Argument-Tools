from run2 import *
five=[T.combine(g,h)[0] for g,h in zip(W,H)]
p1=[k for k,d in enumerate(texts) if not d['id'].startswith('micro_c')]
f=lambda q,idx:T.links([texts[k] for k in idx],[q[k] for k in idx])
print('F1 all/part1: five %.1f/%.1f old %.1f/%.1f'%(f(five,range(45)),f(five,p1),f(old,range(45)),f(old,p1)))
print('single part1',[round(f([one(g[r],h) for g,h in zip(W,H)],p1),1) for r in range(5)])
c=Counter();u=Counter();tot=0
for k,(d,g_,q) in enumerate(zip(texts,W,five)):
    v,m,_=R.count(g_,len(d['units']));P=d['parent']
    for i,p in enumerate(P):
        if p==-1:continue
        un=max(v[i].values(),default=0)==5
        u[(un,q[i]==p)]+=1
        if q[i]!=p:
            t='chained to line before, should be beside it' if q[i]==i-1 and P[i-1]==p else 'should be under line before, put elsewhere' if p==i-1 else 'other'
            c[t]+=1
            if un:c['unanimous: '+t]+=1
print(u,c)
# noise: spread of a single full pass, and paired gain of five over one, of words over none
g=np.random.default_rng(0)
def diff(a,b):
    A=np.array([[sum(x[k][i]==p for i,p in enumerate(d['parent']) if p!=-1) for x in a+b]+[len(d['parent'])-1] for k,d in enumerate(texts)],float)
    na=len(a);z=[]
    for _ in range(4000):
        s=A[g.integers(0,45,45)].sum(0);z.append((s[:na].mean()-s[na:-1].mean())/s[-1])
    return np.percentile(z,[2.5,97.5]).round(3)
S=[[one(x[r],h) for x,h in zip(W,H)] for r in range(5)];M=[[one(x[r],h) for x,h in zip(N,H)] for r in range(3)]
print('five-one',diff([five],S),'words-none',diff(S,M),'old - new single',diff([old],S))
