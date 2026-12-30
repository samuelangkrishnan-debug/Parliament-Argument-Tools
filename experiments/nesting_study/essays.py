import json,re,sys
from collections import Counter
C='/home/claude/corp/acl2017-neural_end2end_am/data/conll/Essay_Level/'
def load(split):
    out=[]
    for b in open(C+split+'.dat',encoding='utf8').read().split('\n\n'):
        toks=[l.split('\t') for l in b.split('\n') if l.strip()]
        if not toks:continue
        comps,gap,gaps=[],[],[]
        for t in toks:
            w,l=t[1],t[4]
            if l.startswith('B-'):comps.append([[w],l[2:]]);gaps.append(' '.join(gap));gap=[]
            elif l.startswith('I-'):comps[-1][0].append(w)
            else:gap.append(w)
        out.append((comps,gaps))
    return out
if __name__=='__main__':
    for s in('train','dev','test'):
        d=load(s);print(s,len(d),Counter(c[1].split(':')[0] for x,_ in d for c in x),[c[1] for c in d[0][0]])

def trees(split):
    """Whole essays. The first statement of the main claim is the root; later repeats of it are dropped."""
    out=[]
    for k,(cs,_) in enumerate(load(split)):
        lab=[c[1] for c in cs];root=next((i for i,l in enumerate(lab) if l=='MajorClaim'),None)
        if root is None:continue
        par,ag,ok=[],[],True
        for i,l in enumerate(lab):
            p=l.split(':')
            if p[0]=='MajorClaim':par.append(-1 if i==root else None);ag.append(False)
            elif p[0]=='Claim':par.append(root);ag.append(p[1]=='Against')
            else:
                j=i+int(p[1]);ok&=0<=j<len(lab) and lab[j].split(':')[0]!='MajorClaim';par.append(j);ag.append(p[2]=='Attack')
        if not ok:continue
        keep=[i for i,p in enumerate(par) if p is not None];ix={o:n for n,o in enumerate(keep)}
        out.append({'id':f'essay_{split}_{k+1}','units':[' '.join(cs[i][0]) for i in keep],'parent':[-1 if par[i]==-1 else ix[par[i]] for i in keep],'against':[ag[i] for i in keep]})
    return out
