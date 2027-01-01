import re,json
from pathlib import Path
src=open('/home/claude/study/finder.py').read().split("page='''")[0];exec(src)
css=re.search(r'<style>.*?</style>',Path('/home/claude/am/stepwise/page.html').read_text(),re.S)[0].replace('</style>','''.sides{display:flex;margin:0 0 20px}.sides button{flex:1;background:none;border:1px solid var(--rule);padding:8px 10px;min-height:42px;font-size:14.5px}.sides button:first-child{border-radius:6px 0 0 6px}.sides button+button{border-left:0;border-radius:0 6px 6px 0}.sides [aria-pressed=true]{background:var(--ink);color:var(--paper)}
.q1{display:block;width:100%;text-align:left;background:none;border:0;border-top:1px solid var(--rule);padding:13px 0;font-weight:600}.q1:hover{text-decoration:underline}.speech{font-family:var(--own);white-space:pre-line;line-height:1.55;margin-top:10px}.key{display:inline-block;width:26px;height:15px;border:2px dashed var(--unsure);border-radius:4px;background:var(--gap);vertical-align:-2px;margin-right:6px}
.focus .hole:not(.now)>.stem>.box{color:var(--soft);background:none;border-width:1.5px;border-color:var(--rule)}.focus .hole.now>.stem>.box{color:var(--paper);background:var(--ink);border-style:solid;border-color:var(--ink)}</style>''')
js=r'''
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e},btn=(c,x,f)=>{const b=el('button',c,x);b.type='button';b.onclick=f;return b};
const stage=document.getElementById('stage'),panel=document.getElementById('panel');let n=0,q=-1,pick=null;
const path=(t,id)=>t.id===id?[t]:t.kids.map(k=>path(k,id)).filter(Boolean).map(p=>[t,...p])[0];
const ai=t=>!t.said&&!t.kids.length;
function fit(u){u.style.zoom=1;if(innerWidth<=860)return;u.style.zoom=Math.max(.84,Math.min(1,(stage.clientWidth-56)/u.scrollWidth))}
function tree(){
  const d=D[n],now=q>=0?d.questions[q].at:null,near=now?path(d.tree,now).slice(0,-1).map(x=>x.id):[];
  const item=t=>{const li=el('li',[t===d.tree?'main root':'',ai(t)?'hole':'',t.id===now?'now':'',near.includes(t.id)?'near':'',t.id===pick?'picked':'',t.kids.length?'parent':''].join(' ')),s=el('div','stem'),b=btn('box',null,()=>{pick=t.id;q=-1;draw(true)});
    b.append(el('span','',t.text));if(t.said&&(near.includes(t.id)||t.id===pick))b.append(el('span','said','“'+t.said+'”'));s.append(b);li.append(s);
    if(t.kids.length){const u=el('ul');t.kids.forEach(k=>u.append(item(k)));li.append(u)}return li};
  const w=el('div','tree'+(now?' focus':'')),u=el('ul');u.style.margin=0;const r=item(d.tree);r.style.paddingLeft=0;u.append(r);w.append(u);const keep=[stage.scrollLeft,stage.scrollTop];stage.replaceChildren(w);fit(w);stage.scrollTo(...keep);
}
function reveal(){const x=stage.querySelector('.now>.stem,.picked>.stem')||(q<0&&stage.querySelector('.root>.stem'));if(!x)return;const r=x.getBoundingClientRect(),b=stage.getBoundingClientRect();stage.scrollTop+=(r.top+r.bottom)/2-(b.top+b.bottom)/2;if(r.right>b.right)stage.scrollLeft+=r.right-b.right+28;else if(r.left<b.left)stage.scrollLeft+=r.left-b.left-28}
function draw(move){
  const d=D[n];tree();panel.replaceChildren();
  const s=el('div','sides');s.setAttribute('role','group');s.setAttribute('aria-label','Choose a comment');D.forEach((x,i)=>{const b=btn('',x.side,()=>{n=i;q=-1;pick=null;stage.scrollTo(0,0);draw(true)});b.setAttribute('aria-pressed',i===n);s.append(b)});panel.append(s);
  if(pick){
    const t=path(d.tree,pick).at(-1);panel.append(el('h1','',t.text));
    panel.append(t.said?el('span','said','“'+t.said+'”'):el('p','small soft',"The writer never said this. The AI added it because the point it leads to needs it."));
    const r=el('div','row turn');r.append(btn('btn','Close',()=>{pick=null;draw()}));panel.append(r);
  }else if(q>=0){
    const x=d.questions[q],p=path(d.tree,x.at);panel.append(el('p','where',`Question ${q+1} of ${d.questions.length}`),el('h1','',x.q));
    const a=el('p','');a.append('It comes from the dark box: ',el('b','',p.at(-1).text),'.');panel.append(a);
    const w=el('p','');w.style.marginTop='12px';w.textContent=`The point before it, “${p.at(-2).text.replace(/\.$/,'')}”, needs this to be true, but the writer never argues for it.`;panel.append(w);
    const r=el('div','row turn');r.append(btn('btn','Back',()=>{q--;draw(true)}),btn('btn go',q<d.questions.length-1?'Next question':'Back to the whole tree',()=>{q=q<d.questions.length-1?q+1:-1;draw(true)}));panel.append(r);
  }else{
    panel.append(el('h1','','What the argument needs to be true'),el('p','','The main claim is on the left. Each point on its right is needed for the one before it.'));
    const k=el('p','small soft');k.style.margin='12px 0 20px';k.append(el('span','key'),'Added by the AI, never argued for');panel.append(k,btn('btn go',`Walk through the ${d.questions.length} questions`,()=>{q=0;draw(true)}));
    const sec=el('section','sec');sec.append(el('h2','','Questions it chose'));d.questions.forEach((x,i)=>sec.append(btn('q1',x.q,()=>{q=i;draw(true)})));panel.append(sec);
    const t=el('details','help');t.append(el('summary','small soft','Read the original comment'),el('p','speech',d.speech));panel.append(t);
  }
  if(move){panel.scrollTop=0;reveal();const h=panel.querySelector('h1');h.tabIndex=-1;h.focus({preventScroll:true})}
}
addEventListener('resize',()=>fit(stage.querySelector('.tree')));draw();reveal();'''
for d in out:d['speech']=re.sub(r'\nhttp\S+','',d['speech'])
Path('/mnt/user-data/outputs/demo/Question finder.html').write_text('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Critical question generator</title>'+css+'</head><body><main id="stage" aria-label="The argument as a tree"></main><aside id="panel" aria-label="Walkthrough"></aside><script>const D='+json.dumps(out,ensure_ascii=False).replace('<','\\u003c')+';'+js+'</script></body></html>')
import sys;sys.path.insert(0,'/home/claude/am');from stepwise.page import page as pg
d=json.loads(Path('/mnt/user-data/uploads/cqpipe/runs/stepwise/homework/tree.json').read_text())
Path('/mnt/user-data/outputs/demo/Argument tree.html').write_text(pg({'name':d['name'],'speaker':'The speaker','points':d['points']}))
from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g=b.new_page(viewport={'width':1440,'height':820});e=[];g.on('pageerror',lambda x:e.append(str(x)))
    g.goto('file:///mnt/user-data/outputs/demo/Question finder.html');g.screenshot(path='/tmp/x1.png');g.get_by_role('button',name='Walk through').click();g.screenshot(path='/tmp/x2.png');g.get_by_role('button',name='Next question').click();g.screenshot(path='/tmp/x3.png');g.get_by_role('button',name='Next question').click();g.get_by_role('button',name='Back to the whole').click();g.locator('.sides button').nth(1).click();g.screenshot(path='/tmp/x4.png');g.locator('.hole .box').first.click();print(g.inner_text('#panel')[:200]);print('errors',e);b.close()
