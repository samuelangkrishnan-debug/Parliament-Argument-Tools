import json,random,numpy as np
from collections import Counter
from model import *
S=json.load(open('S_both_full.json'));assert len(S)==len(micro) and all(len(s)==len(d['units']) for s,d in zip(S,micro)),(len(S),len(micro))
G=json.load(open('gem_v4.json'))['trees'];T=json.load(open('/home/claude/am/data/human_trees.json'))['texts']
at={d['id']:k for k,d in enumerate(micro)}
rows=[]
for t,g in zip(T,G):
    k=at[t['id']];s=np.array(S[k],float);p=t['parent'];assert micro[k]['parent']==p
    r=g.index(-1);s=s.copy();s[:,0]=-1e3;s[r,:]=-1e3;s[r,0]=0
    b=decode(s)
    for i,x in enumerate(p):
        if x!=-1:rows.append((t['id'],x==g[i],x==b[i],g[i]==b[i],x))
n=len(rows);f=lambda c:f'{sum(c)}/{len(c)} {100*np.mean(c):.0f}%'
print('Gemini',f([a[1] for a in rows]),'trained',f([a[2] for a in rows]))
print('they agree',f([a[3] for a in rows]),'| right when agree',f([a[1] for a in rows if a[3]]),'| when differ: gemini',f([a[1] for a in rows if not a[3]]),'trained',f([a[2] for a in rows if not a[3]]),'one of the two',f([a[1] or a[2] for a in rows if not a[3]]))
