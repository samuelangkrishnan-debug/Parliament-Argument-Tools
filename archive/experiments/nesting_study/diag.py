from replay import *
import io,contextlib,numpy as np
from collections import Counter
print(ST.report('homes',ST.mark(texts,trees,flags)));print(ST.report('whole',ST.mark(texts,whole)))
c=Counter();ex=[];gap=Counter()
for (k,i),(b,x) in P.items():
    t=texts[k]['parent'][i]
    if t==-1:continue
    h=x['homes'];top=max(h,key=h.get);r=b['root'];n=len(clean[k])
    where=lambda j:'main' if j==r else 'before1' if j==i-1 else 'after1' if j==i+1 else 'other'
    c[('truth',where(t))]+=1;c[('AI pick',where(top))]+=1;c['right']+=top==t;c[('right when truth is',where(t))]+=top==t
    c['true home in top two']+=t in sorted(h,key=lambda j:-h[j])[:2]
    gap['tie']+=list(h.values()).count(h[top])>1
    c['whole right']+=whole[k][i]==t;c['both right']+=(whole[k][i]==t and trees[k][i]==t);c['either']+=(whole[k][i]==t or trees[k][i]==t)
    if top!=t and whole[k][i]==t and len(ex)<9:ex.append((k,i))
for a,b in c.items():print(a,b)
print(gap)
for k,i in ex:
    b,x=P[(k,i)];print('\n---',texts[k]['id']);[print('  ',j,'*' if j==i else ' ',u) for j,u in enumerate(texts[k]['units'])];print('  truth',texts[k]['parent'][i],'| scores',x['homes'],x['doing'])
# combine with learned clues, trained only on other topics
with contextlib.redirect_stdout(io.StringIO()):
    from model import *
    Mm=mats(micro);f=folds(micro,10);ids=[d['id'] for d in texts];ix={d['id']:a for a,d in enumerate(micro)}
    test=set(ids);tt={micro[ix[a]]['group'] for a in ids}
    def lin(gr):
        L={}
        for q in range(10):
            s,_=fit([Mm[a] for a in range(len(micro)) if f[a]!=q and micro[a]['id'] not in test],gr,l2=3.)
            te=[a for a in range(len(micro)) if f[a]==q and micro[a]['id'] in test]
            for a,S in zip(te,s([Mm[a] for a in te])):L[micro[a]['id']]=S
        return [L[a] for a in ids]
    La=lin(ALL);Lc=lin(['place','cue']);Lp=lin(['place'])
ds=[micro[ix[a]] for a in ids]
def comb(wa,L,wl,wv):
    o=[]
    for k in range(45):
        n=len(clean[k]);r=trees[k].index(-1);S=np.full((n,n+1),-1e3);S[r,0]=1e3
        for i in range(n):
            if i==r:continue
            sh=R.assemble.__globals__['share'](P[(k,i)][1]['homes'])
            for j in range(n):
                if j!=i:S[i,j+1]=wa*np.log(sh.get(j,0)+.02)+wl*(L[k][i,j+1] if L else 0)+wv*(whole[k][i]==j)
        o.append(decode(S))
    return o
show('AI homes alone',evalu(ds,comb(1,None,0,0)))
for nm,L in(('position only',Lp),('position+link words',Lc),('all clues',La)):
    show(nm+' alone',evalu(ds,comb(0,L,1,0)))
    for w in(.5,1,2):show(f'homes + {w} {nm}',evalu(ds,comb(1,L,w,0)))
for w in(1,2,3):show(f'whole vote {w} + homes',evalu(ds,comb(1,None,0,w)))
for w in(1,2,3):show(f'whole vote {w} + pos+link',evalu(ds,comb(0,Lc,1,w)))
show('whole vote 2 + homes + pos+link',evalu(ds,comb(1,Lc,1,2)))
# paired difference whole-homes
D_=[(sum(whole[k][i]==p for i,p in enumerate(d['parent']) if p!=-1),sum(trees[k][i]==p for i,p in enumerate(d['parent']) if p!=-1),len(d['parent'])-1) for k,d in enumerate(texts)]
A=np.array(D_);G=np.random.default_rng(0);b=[(lambda s:(s[:,0].sum()-s[:,1].sum())/s[:,2].sum())(A[G.integers(0,45,45)]) for _ in range(4000)];print('whole minus homes 95%',np.percentile(b,[2.5,97.5]).round(3))
