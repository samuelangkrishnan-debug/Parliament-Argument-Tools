import sys
exec(open('/home/claude/study/ui1.py').read().split("with P() as p:")[0])
g=lambda i,t,u:pt(i,t,u,False,kind="group")
data={"name":"nest","speaker":"X","points":[
 pt("M","The city should ban cars from the centre",None,kind="main"),
 g("G1","Cars harm people's health","M"),pt("A","Fumes make people ill","G1"),pt("A1","Hospital visits for asthma are highest near the ring road","A"),pt("B","Traffic noise keeps people awake","G1"),
 g("G2","Businesses would gain from a car-free centre","M"),pt("C","Shops would get more visitors","G2",also=["M"]),pt("C1","Shops on the first closed street saw more visitors","C"),pt("D","Cafes could put tables outside","G2"),
 pt("E","It is unfair to people who drive to work","M",against=True),pt("F","Drivers could use the new park and ride","E",against=True)]}
Path('/tmp/nest.html').write_text(page(data))
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);c=b.new_context(viewport={'width':1200,'height':800});w=c.new_page();errs=[];w.on('pageerror',lambda e:errs.append(str(e)))
    B=lambda t:(w.get_by_role('button',name=t,exact=True).click(),w.wait_for_timeout(60));S=lambda n:w.screenshot(path=f'/tmp/n{n}.png',full_page=True)
    w.goto('file:///tmp/nest.html');S(1);w.get_by_role('button',name='Start').click();w.wait_for_timeout(60);S(2)
    while True:
        print(w.inner_text('.where'),'|',w.inner_text('.claim .t'),'|',w.inner_text('.claim .ask'))
        x=w.locator('.answers:not(.mini) button');t=w.inner_text('.claim .t');x.nth(2 if 'health' in t else 1 if 'Businesses' in t else 0).click()
        if 'Businesses' in t:w.keyboard.type('people without cars spend as much')
        if 'health' in t:S(3)
        l=w.locator('.turn button').last;d='standing' in l.inner_text();l.click();w.wait_for_timeout(60)
        if d:break
    print(w.inner_text('.qs'));print(w.evaluate('text()'));S(4)
    w.goto('file:///tmp/nest.html#/all/G1');S(5);w.get_by_role('button',name='Remove this summary').click();w.wait_for_timeout(60);print(w.evaluate("[up('A'),up('B'),up('G1'),A('M').follows]"),w.inner_text('.map.big')[:120].replace('\n',' / '))
    w.goto('file:///tmp/nest.html#/all/C');w.locator('.panel select').first.select_option('M');w.goto('file:///tmp/nest.html#/all/D');w.locator('.panel select').first.select_option('M');print(w.evaluate("[up('G2'),inTree('G2')]"))
    print(errs);b.close()
