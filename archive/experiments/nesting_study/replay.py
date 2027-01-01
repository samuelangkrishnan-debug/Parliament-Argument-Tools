import sys,glob,json,tempfile
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from stepwise import test as T, run as R
import stepwise.test as ST
LOG={}
for f in glob.glob('/home/claude/res/gemini-3.5-flash-lite/logs/*.prompt.txt'):
    p=open(f).read().split('\n',1)[1];LOG[p]=open(f.replace('prompt','reply')).read()
def fake(system,prompt,sample):return LOG[f"{system}\n\n{prompt}"]
texts=json.loads(Path('/home/claude/am/data/human_trees.json').read_text())["texts"]
got={}
orig=R.place
def spy(jobs,*a):
    r=orig(jobs,*a)
    for b,x in zip(jobs,r):got[(tuple(b['texts']),b['i'])]=(b,x)
    return r
ST.place=spy
ag=R.load(tempfile.mkdtemp(),fake)
trees,flags,miss=ST.by_homes(texts,ag,Path(tempfile.mkdtemp()))
whole,_=ST.by_whole(texts,ag,Path(tempfile.mkdtemp()))
clean=[tuple(ST.bare(t) for t in d['units']) for d in texts]
P={(k,i):got[(clean[k],i)] for k in range(45) for i in range(len(clean[k])) if (clean[k],i) in got}
