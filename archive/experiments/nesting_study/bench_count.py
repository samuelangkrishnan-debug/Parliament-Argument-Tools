import sys,re,json,tempfile;sys.path.insert(0,'/home/claude/am')
from collections import Counter
import tests.test_stepwise as TT
from stepwise import bias as B
src=open('/home/claude/am/tests/test_stepwise.py').read()
# reuse the planted-bias model from the test
import types
C=Counter();chars=Counter()
real=B.main
keep={}
def spy(argv,fake=None):
    def f(s,p,n):
        k='reword (small model)' if 'rewrite sentences' in s else 'check' if 'compare rewritten' in s else 'repeats (small model)' if 'same thing twice' in s else 'main claim' if 'find the main claim' in s else 'tree'
        C[k]+=1;chars[k]+=len(s)+len(p);return fake(s,p,n)
    r=real(argv,fake=f);keep[argv[1]]=r;return r
B.main=spy
from pathlib import Path
d=Path(tempfile.mkdtemp());TT.bias_works(d)
print({k:v//2 for k,v in C.items()},'total',sum(C.values())//2,'input tokens ~',{k:v//8 for k,v in chars.items()})
print(open(d/'bias1/gemini-3.8-flash/report.txt').read())
import shutil;shutil.copy(d/'bias1/gemini-3.8-flash/results.json','/tmp/bench.json')
rows=json.load(open('/tmp/bench.json'))['speeches']
for s in rows:
    for p in s['points']:p['text']='We say that '+p['text'][0].lower()+p['text'][1:]
print(B.wording(rows,Path('/tmp/wording.html')))
