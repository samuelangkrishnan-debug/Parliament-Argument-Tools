from playwright.sync_api import sync_playwright as P
import sys
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1280,'height':900});g=c.new_page();errs=[]
    g.on('pageerror',lambda e:errs.append(str(e)));g.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    g.goto('file:///tmp/hwout/homework/tree.html');g.screenshot(path='/tmp/a.png',full_page=True)
    def pick(t,q,v,note=None):
        g.locator('.pt',has_text=t).first.click();g.locator(f'.panel input[name={q}][value={v}]').check(force=True)
        if note:g.locator('.panel textarea').fill(note)
    pick('A student who gets C','holds','no','One student is not a pattern.')
    pick('deflates the grades','holds','unsure');pick('I get A','holds','yes');pick('I get A','helps','yes')
    pick('A grade in a class','holds','yes');pick('A grade in a class','helps','yes')
    g.locator('.pt',has_text='Doors should not').first.click()
    g.screenshot(path='/tmp/b.png',full_page=True)
    g.reload();print('kept',g.locator('.no,.fallen').count(),errs)
    m=b.new_context(viewport={'width':390,'height':844},color_scheme='dark').new_page();m.goto('file:///tmp/hwout/homework/tree.html')
    m.locator('.pt',has_text='A student who gets C').click();m.screenshot(path='/tmp/c.png');print('overflow',m.evaluate('document.documentElement.scrollWidth'))
    b.close()
