import sys,threading,tempfile
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright as P
from stepwise import app
from tests.test_stepwise import fake,SPEECH
w=app.Work(Path(tempfile.mkdtemp()),tempfile.mkdtemp(),'x',fake)
s=ThreadingHTTPServer(('127.0.0.1',8773),None);s.RequestHandlerClass=app.handler(w,8773);threading.Thread(target=s.serve_forever,daemon=True).start()
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1280,'height':900},permissions=['clipboard-read','clipboard-write']);g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)))
    hit=lambda q,v:g.locator(f'.panel input[name={q}][value={v}]').check(force=True)
    head=lambda:g.inner_text('.panel h2')
    g.goto('file:///tmp/hwout/homework/tree.html');g.screenshot(path='/tmp/f0.png')
    seq=[]
    for h,l in(('yes','yes'),('if','yes'),('no','no'),('yes','if')):
        seq.append(head());hit('holds',h);hit('helps',l)
        if h=='if':
            g.locator('.panel .only-holds').click();g.keyboard.type('if glueing papers is most of the grade.')
        if l=='if':
            g.keyboard.type('low mastery students do more homework')
            assert g.evaluate('document.activeElement.className')=='only-helps';g.screenshot(path='/tmp/f1.png',full_page=True)
        g.click('text=Next point')
    print(seq,'->',head());hit('holds','unsure') if g.locator('.panel input[value=unsure]').count() else hit('holds','yes');hit('helps','yes');g.click('text=Next point');print('then',head())
    g.click('text=Copy as text');print(g.evaluate('navigator.clipboard.readText()'))
    g.reload();print('kept',g.locator('.view .ask').count())
    g.goto('http://127.0.0.1:8773/');g.fill('input','Minister');g.fill('textarea',SPEECH);g.click('text=Lay out the argument');g.wait_for_url('**/speech/**',timeout=20000)
    g.locator('.pt',has_text='Some children').first.click();print('MOVE',g.inner_text('.move summary'));g.click('.move summary');g.locator('.move .link').click();print(g.evaluate("S.at[Object.keys(P).find(k=>P[k].text.startsWith('Some'))].under===S.main"));g.locator('.pt',has_text='Forty').first.click();hit('holds','no');g.locator('.panel textarea').fill('It adds up.')
    g.locator('.pt',has_text='Sunday is when').first.click();hit('holds','unsure')
    g.click('text=Copy as text');print('\n',g.evaluate('navigator.clipboard.readText()'));g.locator('#pile summary').click();g.locator('.pt',has_text='Thank you').click();print('PILE',g.inner_text('.panel')[:90]);g.locator('.move select').first.select_option(index=2);print(g.locator('#tree .pt',has_text='Thank you').count(),errs)
    m=b.new_context(viewport={'width':390,'height':844}).new_page();m.goto('file:///tmp/hwout/homework/tree.html');m.locator('.pt',has_text='A grade cannot').click();m.locator('.panel input[name=holds][value=if]').check(force=True);m.screenshot(path='/tmp/f2.png',full_page=True);print(m.evaluate('document.documentElement.scrollWidth'))
    b.close()
