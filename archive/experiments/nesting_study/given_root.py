from model import *
def forced(S,r):
    S=S.copy();S[:,0]=-1e3;S[r,:]=-1e3;S[r,0]=0;return S
ESTR,ESTE=D['pe_train'],D['pe_test'];Mm=mats(micro);Mtr=mats(ESTR);Mte=mats(ESTE)
f=folds(micro);P=[None]*len(micro)
for k in range(10):
    s,_=fit([Mm[i] for i in np.where(f!=k)[0]],ALL);te=np.where(f==k)[0]
    for i,S in zip(te,s([Mm[i] for i in te])):P[i]=decode(forced(S,micro[i]['parent'].index(-1)))
show('MICRO, main claim given',evalu(micro,P))
s,_=fit(Mtr,ALL);show('ESSAY, main claim given',evalu(ESTE,[decode(forced(S,d['parent'].index(-1))) for S,d in zip(s(Mte),ESTE)]))
# cue words: how often does a point opening with X go under neighbour vs main claim
for nm,ds in(('micro',micro),('essay',ESTR+ESTE)):
    print(nm)
    for c in('reason','conc','contr','add','ex','pron'):
        t=Counter()
        for d in ds:
            P=d['parent'];r=P.index(-1)
            for i,u in enumerate(d['u']):
                if u[c]:
                    t['is main' if i==r else 'prev&main' if P[i]==i-1==r else 'prev, not main' if P[i]==i-1 else 'main, further away' if P[i]==r else 'next' if P[i]==i+1 else 'other']+=1
        n=sum(t.values());print('  opens with %-6s n=%d'%(c,n),{k:round(v/n,2) for k,v in t.most_common()})
