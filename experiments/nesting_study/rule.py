from model import *
import json
B=json.load(open('blind_answers.json'));ids=json.load(open('blind_ids.json'))
def rule(d,r):
    n=len(d['u']);Q=[-1]*n
    for i,u in enumerate(d['u']):
        if i==r:continue
        near=(u['reason'] or u['contr'] or u['ex']) and i>0
        Q[i]=i-1 if near else r
    for i in range(n):   # break loops
        seen=set();j=i
        while Q[j]!=-1 and j not in seen:seen.add(j);j=Q[j]
        if Q[j]!=-1:Q[i]=r
    return Q
for nm,ds in(('micro',micro),('essay test',D['pe_test']),('blind30',[{d['id']:d for d in micro}[i] for i in ids])):
    show(nm+' word rule, true main',evalu(ds,[rule(d,d['parent'].index(-1)) for d in ds]))
    show(nm+' word rule, first=main',evalu(ds,[rule(d,0) for d in ds]))
# feature model on blind30, topic-held-out
Mm=mats(micro);P=cv(micro,Mm,ALL);ix={d['id']:k for k,d in enumerate(micro)}
show('blind30 trained simple model',evalu([micro[ix[i]] for i in ids],[P[ix[i]] for i in ids]))
