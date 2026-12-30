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
    c=b.new_context(viewport={'width':1200,'height':800});g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)))
    B=lambda t:g.get_by_role('button',name=t,exact=True).click()
    # crossing out reasons
    g.goto('file:///tmp/hwout/homework/tree.html#/steps');n=g.locator('.strike').count()
    for i in range(n):g.locator('.strike',has_text="Doesn't help").first.click();(i==1 and (g.screenshot(path='/tmp/a1.png',full_page=True),print('two out:',g.inner_text('.claim .ask'))))
    print('all out:',g.inner_text('.claim .ask'),'| answers shown:',g.locator('.answers').count(),'| state',g.evaluate('state(S.main)'));g.screenshot(path='/tmp/a2.png',full_page=True)
    g.goto('file:///tmp/hwout/homework/tree.html#/end');print(g.inner_text('.verdict'),g.locator('.qs li').count());g.goto('file:///tmp/hwout/homework/tree.html#/steps');print(g.inner_text('.where'))
    # keyboard only
    k=c.new_page();k.goto('file:///tmp/hard.html');seen=[]
    for _ in range(6):k.keyboard.press('Tab')
    print('tab lands on',k.evaluate('document.activeElement.innerText'));
    k.get_by_role('button',name='Start').focus();k.keyboard.press('Enter');k.wait_for_timeout(80);print('focus',k.evaluate('document.activeElement.innerText'))
    for _ in range(5):k.keyboard.press('Tab')
    print(k.evaluate('document.activeElement.innerText'));k.keyboard.press('Enter');k.wait_for_timeout(80);print('stays on',k.evaluate('document.activeElement.innerText+" "+document.activeElement.tagName'))
    # scroll stays put when answering low on a long page
    L=b.new_context(viewport={'width':1200,'height':520}).new_page();L.goto('file:///tmp/hwout/homework/tree.html#/steps');L.get_by_role('button',name='It follows',exact=True).click();L.locator('.then [data-v=yes]').scroll_into_view_if_needed();y=L.evaluate('scrollY');L.locator('.then [data-v=yes]').click();print('scroll',y,L.evaluate('scrollY'));L.get_by_role('button',name='Only if…',exact=True).click();print('box in view',L.evaluate("(r=>r.top>=0&&r.bottom<=innerHeight)(document.querySelector('#gap').getBoundingClientRect())"))
    # the app
    g.goto('http://127.0.0.1:8773/');g.screenshot(path='/tmp/a3.png',full_page=True);g.fill('input','Minister');g.fill('textarea',SPEECH);B('Lay out the argument');g.wait_for_url('**/speech/**',timeout=20000);g.wait_for_selector('.big-claim');print('name hidden:','Minister' not in g.inner_text('body'));g.screenshot(path='/tmp/a4.png',full_page=True)
    g.get_by_role('button',name='Start').click()
    for _ in range(12):
        g.wait_for_timeout(60);print('  ',g.inner_text('.where'),'|',g.inner_text('h1'),'|',g.inner_text('.claim .t'))
        g.locator('.answers:not(.mini) button').nth(_%3).click()
        for q in range(g.locator('.then li').count()):g.locator('.then li').nth(q).locator('button').nth((q+_)%3).click()
        l=g.locator('.turn button').last;t=l.inner_text();l.click()
        if 'standing' in t:break
    g.wait_for_timeout(60);print(g.inner_text('.page')[:1300]);g.screenshot(path='/tmp/a5.png',full_page=True);g.pdf(path='/tmp/a.pdf')
    g.click('text=All speeches');g.wait_for_selector('#past li');print(g.inner_text('#past'));print(errs);b.close()
