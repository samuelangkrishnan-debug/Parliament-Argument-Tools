import json,random
from collections import Counter
t=json.load(open('/home/claude/am/data/human_trees.json'))['texts'];W=json.load(open('reliab.json'))['W']
A=json.load(open('blind_answers.json'));ids=json.load(open('blind_ids.json'));mine={i:a for i,a in zip(ids,A)}
rows=[]
for k,(d,R) in enumerate(zip(t,W)):
    R=[r for r in R if r];p=d['parent']
    for i,x in enumerate(p):
        if x==-1:continue
        v=Counter(r[i] for r in R);rows.append((k,i,x,v,len(p)-1,mine.get(d['id'])))
S=[r for r in rows if len(r[3])>1];U=[r for r in rows if len(r[3])==1]
print('split',len(S),'options',Counter(len(r[3]) for r in S),'gold in',sum(r[2] in r[3] for r in S),'chance',round(sum(len(r[3])/r[4] for r in S)/len(S),2),'possible homes avg',sum(r[4] for r in S)/len(S))
per=Counter(r[0] for r in S);print('open per text',sorted(per.get(k,0) for k in range(45)),'points avg',len(rows)/45)
B=[];R=random.Random(1)
for _ in range(4000):
    c=Counter(R.randrange(45) for _ in t);a=sum(c[r[0]]*(r[2] in r[3]) for r in S);b=sum(c[r[0]] for r in S);u=sum(c[r[0]]*(r[2] in r[3]) for r in U);n=sum(c[r[0]] for r in U);B.append((a/b,u/n,u/n-sum(c[r[0]]*(r[3].most_common(1)[0][0]==r[2]) for r in S)/b))
for j,n in enumerate(('split contains','agree right','agree minus split-first')):
    z=sorted(x[j] for x in B);print(n,round(z[100],2),round(z[3899],2))
w=[r for r in U if r[2] not in r[3] and r[5]];print('agreed but wrong, texts I also read',len(w),'I agree with AI',sum(r[5][r[1]] in r[3] for r in w),'with human',sum(r[5][r[1]]==r[2] for r in w))
