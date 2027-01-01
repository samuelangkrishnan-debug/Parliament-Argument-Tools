from model import *
Mm=mats(micro)
for fr in(.1,.25,.5,1):
    r=[]
    for sd in range(3):
        f=folds(micro,10,sd);P=[None]*len(micro);R=np.random.default_rng(sd)
        for k in range(10):
            tr=np.where(f!=k)[0];tr=R.permutation(tr)[:int(len(tr)*fr)];s,_=fit([Mm[i] for i in tr],ALL,l2=3.);te=np.where(f==k)[0]
            for i,S in zip(te,s([Mm[i] for i in te])):P[i]=decode(S)
        r.append(evalu(micro,P)['att'])
    print('train on %d texts: %.3f (sd %.3f)'%(int(253*fr),np.mean(r),np.std(r)),flush=True)
