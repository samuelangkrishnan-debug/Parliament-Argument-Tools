import re,random,json
C='/home/claude/corp/acl2017-neural_end2end_am/data/conll/Paragraph_Level/'
fix=lambda s: re.sub(r"\s+([.,;:!?')])", r'\1', s).replace(" n't","n't")
def paras(split):
    out=[]
    for bi,b in enumerate(open(C+split+'.dat',encoding='utf8').read().split('\n\n')):
        toks=[l.split('\t') for l in b.split('\n') if l.strip()]
        if not toks:continue
        # sentences
        sents=[[]]
        for t in toks:
            sents[-1].append(t)
            if t[1] in '.!?':sents.append([])
        sents=[s for s in sents if s];units=[];cid=-1
        for s in sents:
            comps=[t for t in s if t[4].startswith('B-')]
            if not comps and all(t[4]=='O' for t in s):
                units.append((fix(' '.join(t[1] for t in s)),None))
            else:
                for t in comps:units.append((None,t[4]))
        out.append((f'{split}_{bi}',sents,units))
    return out
if __name__=='__main__':
    P=paras('train')+paras('dev')+paras('test')
    ns=sum(len(s) for _,s,_ in P);no=sum(1 for _,s,_ in P for x in s if all(t[4]=='O' for t in x))
    print('paragraphs',len(P),'sentences',ns,'with no part of the argument',no,round(no/ns,3))
    body=[p for p in P if sum(u[1] is not None for u in p[2])>=3]
    nb=sum(len(s) for _,s,_ in body);nn=sum(1 for _,s,_ in body for x in s if all(t[4]=='O' for t in x));print('in body paragraphs',len(body),nb,nn,round(nn/nb,3))
    R=random.Random(5);e=[u[0] for p in body for u in p[2] if u[1] is None];[print('-',x) for x in R.sample(e,28)]
