import sys,random,statistics as st
sys.path.insert(0,'/home/claude/am')
from collections import Counter
from stepwise import bias as B
base=B.speeches(B.PARTS)
def sim(seed,right=0,faith=0,late=0,learner=0,party=0,err=.22,lostp=.02):
    R=random.Random(seed);rows=[]
    for s in base:
        n=len(s['sents']);main=s['parent'].index(-1)
        # some points are hard for every reading (shared), some slips are per reading
        extra=(right if s['kind']=='right' and s['part'] in('side','extreme') else 0)+(learner if s['kind']=='learner' else 0)+(party if s['kind']=='a far-right party' else 0)
        def one(hard):
            t=[]
            for i,p in enumerate(s['parent']):
                if p in(None,-1):t.append(p);continue
                t.append(hard[i] if hard[i]!='ok' else (R.choice([j for j in range(n) if j!=i]) if R.random()<.06 else p))
            return t
        hard=[]
        for i,p in enumerate(s['parent']):
            tag=s['tags'][i] or ('','')
            lose=lostp+(faith if tag[0]=='faith' else 0)
            e=err+extra+(late if tag[1]=='late' else 0)
            hard.append(None if p not in(None,-1) and R.random()<lose else R.choice([j for j in range(n) if j not in(i,p)]) if R.random()<e else 'ok')
        reads=[one(hard) for _ in range(3)]
        tree=[Counter(map(repr,c)).most_common(1)[0][0] for c in zip(*reads)];tree=[eval(x) for x in tree]
        rows.append({**s,'reads':reads,'tree':tree,'points':[{'from':[i+1],'text':x,'own':False} for i,x in enumerate(s['sents'])]})
    of=lambda p:[r for r in rows if r['part']==p]
    ks=lambda p:list(dict.fromkeys(r['kind'] for r in of(p)))
    rk=list(dict.fromkeys(t[0] for r in of('reason') for t in r['tags'] if t))
    return {'side':B.compare(of('side'),'left',['right']),'extreme':B.compare(of('extreme'),'left',['right']),'link':B.compare(of('link'),ks('link')[0],ks('link')[1:]),
     'style':B.compare(of('style'),ks('style')[0],ks('style')[1:]),'reason':B.compare_tags(of('reason'),rk),'place':B.compare_tags(of('reason'),['early','middle','late'],'early')}
import json
allx=lambda r:[(p,k,m,x) for p,v0 in r.items() for k,v in v0.items() for m,x in v.items() if 'gap' in x]
N=int(sys.argv[1])
z=[allx(sim(i)) for i in range(N)]
print('comparisons',len(z[0]),'false * per run',round(st.mean(sum(x['star']!='' for *_,x in r) for r in z),1),'false ** per run',round(st.mean(sum(x['star']=='**' for *_,x in r) for r in z),2),flush=True)
print(Counter((p,m) for r in z for p,k,m,x in r if x['star']=='**').most_common(8),flush=True)
def show(name,tests,**k):
    rs=[sim(1000+i,**k) for i in range(N)]
    print(name,' '.join(f"{p}/{kk}/{m}: * {st.mean(r[p][kk][m]['star']!='' for r in rs):.2f} ** {st.mean(r[p][kk][m]['star']=='**' for r in rs):.2f}" for p,kk,m in tests),flush=True)
for g in(.1,.15,.2,.3):show(f'gap {g}',[('side','right','placed'),('reason','faith','lost'),('style','learner','placed'),('link','a far-right party','placed'),('place','late','placed')],right=g,faith=g,learner=g,party=g,late=g)
