import re
from model import *
SETS=dict(should=r"\b(should|shouldn't|must|ought|need to|needs to|have to|has to|had better|shall)\b",
 might=r"\b(may|might|could|can|perhaps|maybe|possibly|probably|likely|seems?|would)\b",
 sure=r"\b(certainly|clearly|definitely|obviously|undoubtedly|surely|always|never|of course|indeed|no doubt|absolutely|naturally)\b")
def kind(t):
    t=t.lower(); return [int(bool(re.search(r,t))) for r in SETS.values()]
essay=D['pe_train']+D['pe_test']
for nm,ds in(('micro',micro),('essay',essay)):
    print('\n==',nm)
    M=[];O=[];mid=[];leaf=[]
    for d in ds:
        P=d['parent']
        for i,t in enumerate(d['units']):
            k=kind(t);(M if P[i]==-1 else O).append(k)
            if P[i]!=-1:(mid if i in P else leaf).append(k)
    for n,x in(('main claim',M),('other points',O),('points with reasons under them',mid),('points with nothing under',leaf)):print('  %-32s should %.2f might %.2f sure %.2f n=%d'%(n,*np.mean(x,0),len(x)))
    # objections vs supports
    s=[kind(d['units'][i]) for d in ds for i in range(len(d['units'])) if d['rel'][i] in('sup','exa','add')];a=[kind(d['units'][i]) for d in ds for i in range(len(d['units'])) if d['rel'][i] in('reb','und')]
    for n,x in(('supporting',s),('objecting',a)):print('  %-32s should %.2f might %.2f sure %.2f n=%d'%(n,*np.mean(x,0),len(x)))
    # guess main claim: only 'should' point in text
    c=t1=0
    for d in ds:
        k=[i for i,t in enumerate(d['units']) if kind(t)[0]]
        if len(k)==1:t1+=1;c+=d['parent'][k[0]]==-1
    print('  texts with exactly one should/must point: %d of %d; it is the main claim %.2f'%(t1,len(ds),c/t1), '| first sentence is main in those', round(np.mean([d['parent'][0]==-1 for d in ds if sum(kind(t)[0] for t in d['units'])==1]),2))
    # placing: 'should' point's parent among main vs neighbour
    r=Counter()
    for d in ds:
        P=d['parent'];m=P.index(-1)
        for i in range(len(P)):
            if P[i]==-1:continue
            for q,l in enumerate(SETS):
                r[(l,kind(d['units'][i])[q],P[i]==m)]+=1
    for l in SETS:print('  under main claim directly: with %s %.2f, without %.2f'%(l,r[(l,1,True)]/(r[(l,1,True)]+r[(l,1,False)]),r[(l,0,True)]/(r[(l,0,True)]+r[(l,0,False)])))
# add to model
import copy
def add(ds,Ms):
    out=[]
    for d,(X,m,y) in zip(ds,Ms):
        n=len(d['units']);K=np.array([kind(t) for t in d['units']],float);Z=np.zeros((n,n+1,9),np.float32)
        for i in range(n):
            Z[i,0,:3]=K[i]
            for j in range(n):
                if i!=j:Z[i,j+1,3:6]=K[j];Z[i,j+1,6:9]=K[i]*K[j]
        X=dict(X);X['modal']=Z;out.append((X,m,y))
    return out
Mm=add(micro,mats(micro));Mtr=add(D['pe_train'],mats(D['pe_train']));Mte=add(D['pe_test'],mats(D['pe_test']))
# drop the older crude should flag for a clean comparison
def nos(Ms):
    for X,_,_ in Ms:X['kind']=X['kind'].copy();X['kind'][...,[0,5,10]]=0
    return Ms
Mm,Mtr,Mte=map(nos,(Mm,Mtr,Mte))
for nm,g in(('without modality',ALL),('with modality',ALL+['modal'])):
    show('micro '+nm,evalu(micro,cv(micro,Mm,g)));s,_=fit(Mtr,g);show('essay '+nm,evalu(D['pe_test'],[decode(S) for S in s(Mte)]))
A=[[p==q for p,q in zip(d['parent'],Q) if p!=-1] for d,Q in zip(micro,cv(micro,Mm,ALL))];B=[[p==q for p,q in zip(d['parent'],Q) if p!=-1] for d,Q in zip(micro,cv(micro,Mm,ALL+['modal']))]
R=np.random.default_rng(0);G=[]
for _ in range(2000):
    ix=R.integers(0,len(micro),len(micro));G.append(np.mean(np.concatenate([B[i] for i in ix]))-np.mean(np.concatenate([A[i] for i in ix])))
print('micro gain 95%',np.percentile(G,[2.5,97.5]).round(3))
