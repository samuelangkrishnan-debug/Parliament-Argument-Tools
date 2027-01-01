import sys,json
sys.path.insert(0,'/home/claude/am')
from pathlib import Path
from playwright.sync_api import sync_playwright as P
from stepwise.page import page
# a harder case: three levels, an objection with a reply that has its own reason, an objection with no reply, a claim nobody said outright
def pt(i,t,under,said=True,**k):
    return {"id":i,"text":t,"said":[t+", he said."] if said else [],"before":"","own_words":False,"under":under,"against":False,"kind":"","also":[],"maybe_main":False,**k}
hard={"name":"hard","speaker":"The Minister","points":[
 pt("M","The harbour bridge should be tolled",None,False,kind="main"),
 pt("A","A toll would pay for repairs","M"),pt("B","The bridge carries forty thousand cars a day","A"),pt("C","The council counted them in May","B",also=["A"]),
 pt("D","A toll would cut traffic","M"),pt("E","Drivers go another way when a road costs money","D"),pt("F","London did it","E"),
 pt("G","It is fair that those who use the bridge pay for it","M"),
 pt("H","A toll hurts poor families","M",against=True),pt("I","Poor families would get a free pass","H",against=True),pt("J","The pass already exists for the ferry","I"),
 pt("K","The toll booths would slow everyone down","M",against=True),
 pt("L","I only mean cars, not lorries",None,kind="scope"),pt("N","Good evening to you all",None,kind="aside"),pt("O","Bridges are beautiful",None,kind="unplaced")]}
Path('/tmp/hard.html').write_text(page(hard))
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    c=b.new_context(viewport={'width':1200,'height':860});g=c.new_page();errs=[];g.on('pageerror',lambda e:errs.append(str(e)))
    shot=lambda n:g.screenshot(path=f'/tmp/u{n}.png',full_page=True)
    g.goto('file:///tmp/hwout/homework/tree.html');shot(1)
    g.click('text=/^Start: /');print(g.inner_text('.where'));shot(2)
    g.click('.answers:not(.mini) >> text=Only if');g.keyboard.type('grades are meant to show nothing but mastery');shot(3)
    g.click('text=Next step');print(g.inner_text('.where'),'|',g.evaluate('document.activeElement.tagName'))
    g.click("text=It doesn't follow");shot(4)
    print(errs);b.close()
