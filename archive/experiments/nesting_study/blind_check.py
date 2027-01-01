import sys,tempfile;sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from stepwise import run as R
from tests.test_stepwise import fake,SPEECH
def prompts(who):
    seen=[]
    R.make("x",f"{who}: {SPEECH}",Path(tempfile.mkdtemp()),R.load(tempfile.mkdtemp(),lambda s,p,n:(seen.append(s+p),fake(s,p,n))[1]),say=lambda s:None)
    return sorted(seen)
a,b=prompts("Zebulon Quark"),prompts("Labour MP");print(len(a),'requests; identical whoever speaks:',a==b,'; name anywhere:',any('Zebulon' in x for x in a))
