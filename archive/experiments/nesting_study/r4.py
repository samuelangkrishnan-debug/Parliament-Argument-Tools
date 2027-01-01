import json,random
from collections import Counter
t=json.load(open('/home/claude/am/data/human_trees.json'))['texts']
g=json.load(open('/home/claude/logs4/gemini-3.8-flash_v4/results.json'))['trees'];l=json.load(open('gem_v4.json'))['trees']
A=dict(zip(json.load(open('blind_ids.json')),json.load(open('blind_answers.json'))))
R=random.Random(0)
S=[(sum(a==b for a,b in zip(x,d['parent']) if b!=-1),sum(a==b for a,b in zip(y,d['parent']) if b!=-1),len(d['parent'])-1) for x,y,d in zip(g,l,t)]
z=[]
for _ in range(5000):
    i=[R.randrange(45) for _ in t];n=sum(S[k][2] for k in i);z.append((100*sum(S[k][0]-S[k][1] for k in i)/n,100*sum(S[k][0] for k in i)/n))
q=lambda j:(round(sorted(x[j] for x in z)[125],1),round(sorted(x[j] for x in z)[4874],1))
print('gain 95%',q(0),'score 95%',q(1))
c=Counter();ex=[]
for x,y,d in zip(g,l,t):
    p=d['parent'];m=A.get(d['id'])
    for i,h in enumerate(p):
        if h==-1:continue
        c['n']+=1
        k='ok' if x[i]==h else 'miss'
        if m:
            c['read by me']+=1;c[k+'_read']+=1;c[k+'_claude_sides_AI']+=m[i]==x[i];c[k+'_claude_sides_human']+=m[i]==h
        c['two models agree']+=x[i]==y[i];c['two models agree ok']+=x[i]==y[i]==h
        if k=='miss' and m and m[i]==x[i]:ex.append((d['id'],i,h,x[i],d['units']))
print(dict(c))
for i,k,h,a,u in ex[:7]:print('\n',i,'\n  ','\n   '.join(f'{j}. {w}' for j,w in enumerate(u)),f'\n   point {k}: person under {h}, both AIs under {a}')
print([ (d['id'],len(d['parent']),s[0],s[2]) for d,s in zip(t,S) if len(d['parent'])>=8])
