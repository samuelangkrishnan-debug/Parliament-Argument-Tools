import sys,glob,re,json,tempfile
sys.path.insert(0,'/home/claude/am')
from collections import Counter
from pathlib import Path
from stepwise import test as T, link as L
from stepwise.run import load
LOG={}
for f in glob.glob('/home/claude/logs3/*/logs/*.prompt.txt'):
    LOG[open(f).read().split('\n',1)[1]]=open(f.replace('.prompt.','.reply.')).read()
miss=Counter();hit=Counter()
def fake(system,prompt,sample):
    k=f"{system}\n\n{prompt}"
    for x in (k,re.sub(r"\n\(The main claim is \d+\.\)","",k)):
        if x in LOG:
            hit['tree' if 'as a tree' in system else 'main']+=1;return LOG[x]
    miss['tree' if 'as a tree' in system else 'main']+=1;return '{"answers": []}'
T.main(['--out',tempfile.mkdtemp(),'--cache',tempfile.mkdtemp()],fake=fake)
print('found',dict(hit),'not found',dict(miss))
