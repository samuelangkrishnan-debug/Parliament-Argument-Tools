exec(open('/home/claude/study/ui1.py').read().split("with P() as p:")[0])
import json
d=json.loads(Path('/mnt/user-data/uploads/cqpipe/runs/stepwise/homework/tree.json').read_text())
Path('/mnt/user-data/outputs/demo/Argument tree.html').write_text(page({k:d[k] for k in('name','speaker','points')}))
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g=b.new_page(viewport={'width':1440,'height':820});e=[];g.on('pageerror',lambda x:e.append(str(x)))
    B=lambda t:(g.get_by_role('button',name=t,exact=True).click(),g.wait_for_timeout(60));S=lambda n:g.screenshot(path=f'/tmp/w{n}.png')
    g.goto('file:///mnt/user-data/outputs/demo/Argument tree.html');S(1);g.get_by_role('button',name='Walk through').click();g.wait_for_timeout(60);B('Only if…');g.keyboard.type('grades should show nothing but mastery');S(2)
    g.locator('.then [data-v=yes]').first.click();B('Next step');B('It follows');S(3);B('Next step');B("It doesn't follow");B("See what's left");S(4)
    g.goto('file:///tmp/hard.html');
    Path('/tmp/hard.html').write_text(page(hard));g.goto('file:///tmp/hard.html');g.reload();g.get_by_role('button',name='Walk through').click();g.wait_for_timeout(60)
    for _ in range(12):
        print(g.inner_text('.where'),'|',g.inner_text('#panel h1')[:60],'|',g.inner_text('.claim'))
        g.locator('.answers:not(.mini) button').nth(_%3).click();l=g.locator('.turn button').last;t=l.inner_text();l.click();g.wait_for_timeout(60)
        if 'left' in t:break
    S(5);g.goto('file:///tmp/hard.html#/point/C');g.locator('#panel select').first.select_option('M');g.wait_for_timeout(60);print(g.evaluate("up('C')"));S(6);print(g.evaluate('text()')[:200]);print('errors',e);b.close()
