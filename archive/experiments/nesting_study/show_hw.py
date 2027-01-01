import sys,glob,re,json
sys.path.insert(0,'/home/claude/am')
from stepwise import run as R, app
LOG={}
for f in glob.glob('/home/claude/hw/*.prompt.txt'):
    LOG[open(f).read().split('\n',1)[1].replace('by POSTER','by the speaker').replace('POSTER said','the speaker said')]=open(f.replace('.prompt.','.reply.')).read()
def fake(system,prompt,sample):
    k=f"{system}\n\n{prompt}";k2=re.sub(r"\n\(The main claim is \d+\.\)","",k)
    if k in LOG:return LOG[k]
    return LOG[k2]
def port_app():
    from http.server import ThreadingHTTPServer
    from pathlib import Path
    w=app.Work(Path('/tmp/hwout'),'/tmp/hwc','x',fake)
    s=ThreadingHTTPServer(('127.0.0.1',8771),None);s.RequestHandlerClass=app.handler(w,8771);s.serve_forever()
if __name__=='__main__':
    if sys.argv[1:]==['serve']:port_app()
    R.main(['--out','/tmp/hwout','--cache','/tmp/hwc'],fake=fake)
