import sys,json,tempfile,glob,re
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from collections import Counter
from stepwise.test import *
from stepwise.link import study,count
from stepwise.run import load
LOG={}
for f in glob.glob('/home/claude/logs3/*/logs/*.prompt.txt'):
    LOG[open(f).read()]=open(f.replace('.prompt.','.reply.')).read()
keys=list(LOG);print('logs',len(keys));print(keys[0][:150].replace('\n','|'))
miss=Counter()
def fake(system,prompt,sample):
    k=f"{system}\n\n{prompt}"
    if k in LOG:return LOG[k]
    c=[x for x in keys if x.endswith(prompt)]
    if c:return LOG[c[0]]
    miss['x']+=1;return '{"answers": []}'
texts=json.loads(Path('/home/claude/am/data/human_trees.json').read_text())['texts']
ag=load(tempfile.mkdtemp(),fake)
s=study([[bare(t) for t in d['units']] for d in texts],[[(t,[i]) for i,t in enumerate(d['units'])] for d in texts],ag,Path(tempfile.mkdtemp()))
print('missing',dict(miss),'unusable',sum(r is None for d in s for r in d['whole']+d['down']))
W=[[drawn(d,[r],len(t['parent']))[0] if r else None for r in d['whole']] for d,t in zip(s,texts)]
D=[[drawn(d,[r],len(t['parent']))[0] if r else None for r in d['down']] for d,t in zip(s,texts)]
pc=lambda a,b:f'{a}/{b} {100*a/max(1,b):.0f}%'
def rep(name,R,sets):
    un=Counter();cov=Counter();n=0
    for t,rs in zip(texts,R):
        rs=[r for r in rs if r];p=t['parent']
        for i,x in enumerate(p):
            if x==-1:continue
            n+=1;v=Counter(r[i] for r in rs)
            if not v:continue
            top=v.most_common();a=top[0][1]/len(rs)
            un['all_agree']+=len(top)==1;un['all_agree_ok']+=len(top)==1 and top[0][0]==x
            un['split']+=len(top)>1;un['split_ok']+=len(top)>1 and top[0][0]==x
            un['split_in']+=len(top)>1 and x in v
            cov['top1']+=top[0][0]==x;cov['top2']+=x in [a for a,_ in top[:2]];cov['any']+=x in v
            cov['shown']+=len(v)
    print(name,'| agree',pc(un['all_agree'],n),'right',pc(un['all_agree_ok'],un['all_agree']),'| split first pick right',pc(un['split_ok'],un['split']),'right one is among those named',pc(un['split_in'],un['split']),'| any',pc(cov['any'],n))
rep('whole x3',W,3);rep('down x3',D,3);rep('all six',[a+b for a,b in zip(W,D)],6)
# kinds of narrow question, whole x3 majority
B=[drawn(d,d['whole'],len(t['parent']))[0] for d,t in zip(s,texts)]
q=Counter()
for t,b in zip(texts,B):
    p=t['parent'];m=p.index(-1);n=len(p)
    for i in range(n):
        if i==m:continue
        q['n']+=1
        q['direct?']+=(p[i]==m)==(b[i]==m)
        q['gold direct']+=p[i]==m;q['said direct']+=b[i]==m;q['both direct']+=p[i]==m==b[i]
        top=lambda P,i:([i]+ups(P,i))[-2] if b[i] is not None and len(ups(P,i)) else None
        q['branch']+= b[i] not in (None,-1) and top(p,i)==top(b,i)
        q['in branch or above']+= b[i]==p[i] or (b[i] is not None and (b[i] in ups(p,i)))
        for j in range(i+1,n):
            if j==m:continue
            q['pairs']+=1
            g='i<j' if j in ups(p,i) else 'j<i' if i in ups(p,j) else 0
            h='i<j' if j in ups(b,i) else 'j<i' if i in ups(b,j) else 0
            q['pair ok']+=g==h;q['gold pair']+=g!=0;q['said pair']+=h!=0;q['pair hit']+=g==h!=0;q['pair flipped']+=g!=0 and h!=0 and g!=h
print(dict(q))
json.dump({'W':W,'D':D,'B':B},open('/home/claude/study/reliab.json','w'))
# length
for lo,hi in((0,5),(6,7),(8,20)):
    z=[(b,t['parent']) for b,t in zip(B,texts) if lo<=len(t['parent'])<=hi]
    print(lo,hi,len(z),pc(sum(x==y for b,p in z for x,y in zip(b,p) if y!=-1),sum(len(p)-1 for _,p in z)))
