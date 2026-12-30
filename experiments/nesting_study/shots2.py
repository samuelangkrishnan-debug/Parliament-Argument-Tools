import sys,threading,tempfile
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright as P
from stepwise import app
from tests.test_stepwise import fake,SPEECH
w=app.Work(Path(tempfile.mkdtemp()),tempfile.mkdtemp(),'x',fake)
s=ThreadingHTTPServer(('127.0.0.1',8772),None);s.RequestHandlerClass=app.handler(w,8772);threading.Thread(target=s.serve_forever,daemon=True).start()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1280,'height':900},permissions=['clipboard-read','clipboard-write']);g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)))
    g.goto('http://127.0.0.1:8772/');g.click('text=Lay out the argument');print(g.inner_text('#msg'))
    g.fill('input','Minister');g.fill('textarea',SPEECH);g.click('text=Lay out the argument');g.wait_for_url('**/speech/**',timeout=20000)
    def tree():return g.evaluate("""()=>{const o=[];const f=(li,d)=>{o.push('  '.repeat(d)+li.querySelector('.pt').innerText.replace(/\\n/g,' | '));li.querySelectorAll(':scope>ul>li').forEach(x=>f(x,d+1))};f(document.querySelector('#tree>li'),0);return o.join('\\n')}""")
    def openp(t):g.locator('.pt',has_text=t).first.click()
    def hit(q,v):g.locator(f'.panel input[name={q}][value={v}]').check(force=True)
    print(tree());openp('Forty');hit('holds','no');openp('Some children');print(g.inner_text('.panel'))
    g.locator('.panel .link').click();print('MOVED\n'+tree())
    openp('My son');g.locator('.panel select').first.select_option('');print('OUT',g.inner_text('#pile'))
    g.screenshot(path='/tmp/d.png',full_page=True)
    openp('My son');g.locator('.panel select').first.select_option('main');print('NEW MAIN\n'+tree())
    openp('Children have');g.locator('.panel textarea').fill('note here');hit('helps','unsure')
    g.click('text=Copy as text');print('COPY\n'+g.evaluate('navigator.clipboard.readText()'))
    g.click('text=Start over');g.click('text=Press again');print('RESET\n'+tree())
    g.keyboard.press('Tab');g.goto('http://127.0.0.1:8772/');g.screenshot(path='/tmp/e.png',full_page=True);print(errs);b.close()
