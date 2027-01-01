import json
from pathlib import Path
D=Path('/tmp/f1');S=json.loads((D/'submission.json').read_text());out=[]
for k,who,side in (('Doctor-Mom_205','A doctor','For the ban'),('Frequent-Flyer_157','A frequent flyer','Against the ban')):
    t=json.loads((D/k/'s1_trees.json').read_text())['trees'];tree=next(x for x in t if x.get('main'))
    q=json.loads((D/k/'4_questions.json').read_text())['questions']
    text=S[k]['intervention'].split(':',1)[1].strip().strip('"')
    def node(r):return {'id':r['id'],'text':r['text'],'said':r.get('quote'),'kids':[node(x) for x in r.get('requirements',[])]}
    c=tree['claim'];root={'id':c['id'],'text':c['text'],'said':c['quote'],'kids':[node(x) for x in tree['requirements']]}
    out.append({'who':who,'side':side,'speech':text,'tree':root,'questions':[{'at':x['at'],'q':x['question'],'why':x['framing']} for x in q if x['type']=='dangling end'][:3]})
    print(k,len(out[-1]['questions']),[x['at'] for x in out[-1]['questions']])
page='''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Question finder</title><style>
:root{--paper:#fff;--desk:#eef2f0;--ink:#1b2430;--soft:#5a6470;--rule:#b9c4bf;--gap:#8a5a00;--gapbg:#fdf6e6;--own:"Iowan Old Style",Charter,Georgia,serif;--ui:"Avenir Next",Avenir,"Segoe UI",system-ui,sans-serif}
@media screen and (prefers-color-scheme:dark){:root{--paper:#1a2026;--desk:#242c33;--ink:#e8ecea;--soft:#a5b0b5;--rule:#52606a;--gap:#e5b45c;--gapbg:#2e2a1e}}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:17px/1.5 var(--ui)}button{font:inherit;color:inherit;cursor:pointer}:focus-visible{outline:2px solid var(--ink);outline-offset:3px}
main{max-width:1120px;margin:0 auto;padding:36px 24px 80px}h1{font-size:27px;line-height:1.3;margin:0 0 6px}h2{font-size:19px;margin:0 0 12px}p{margin:0}.soft{color:var(--soft)}
.sides{display:flex;margin:24px 0 32px;flex-wrap:wrap}.sides button{background:none;border:1px solid var(--rule);padding:10px 20px;min-height:46px}.sides button:first-child{border-radius:6px 0 0 6px}.sides button+button{border-left:0;border-radius:0 6px 6px 0}.sides [aria-pressed=true]{background:var(--ink);color:var(--paper)}
.two{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:56px;align-items:start}.speech{font-family:var(--own);white-space:pre-line;line-height:1.6}.speech mark{background:var(--gapbg);color:inherit;box-shadow:0 0 0 3px var(--gapbg)}
.q{display:block;width:100%;text-align:left;background:none;border:0;border-top:1px solid var(--rule);padding:16px 12px}.q:hover{background:var(--desk)}.q b{display:block;font-weight:600}.q[aria-expanded=true]{background:var(--desk)}
.path{background:var(--desk);padding:0 12px 18px}.path ol{list-style:none;margin:0;padding:0 0 0 14px;border-left:3px solid var(--rule)}.path li{padding:8px 0}.tag{display:block;font-size:14.5px;color:var(--soft)}.gap{color:var(--gap)}
.tree{margin-top:44px}.tree ul{list-style:none;margin:0;padding:0}.tree ul ul{margin-left:12px;padding-left:18px;border-left:2px solid var(--rule)}.tree li>div{padding:7px 10px}.tree .hole{border:1.5px dashed var(--gap);border-radius:6px;background:var(--gapbg);margin:6px 0;width:fit-content}
summary{cursor:pointer;font-weight:600;margin-bottom:12px;width:fit-content}@media(max-width:820px){.two{grid-template-columns:1fr;gap:32px}main{padding:24px 18px 60px}}
</style></head><body><main><h1>Should peanuts be banned on flights?</h1><p class="soft">Two public comments, for and against. The question finder asks “why is this true?” until it reaches something the writer never argues for.</p><div class="sides" role="group" aria-label="Choose a comment"></div><div id="v"></div></main><script>
const D='''+json.dumps(out,ensure_ascii=False).replace('<','\\u003c')+''';
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};let n=0,open=0;
const path=(t,id)=>t.id===id?[t]:t.kids.map(k=>path(k,id)).filter(Boolean).map(p=>[t,...p])[0];
function draw(){const d=D[n],v=document.getElementById('v'),s=document.querySelector('.sides');s.replaceChildren(...D.map((x,i)=>{const b=el('button','',x.who+', '+x.side.toLowerCase());b.setAttribute('aria-pressed',i===n);b.onclick=()=>{n=i;open=0;draw()};return b}));
const two=el('div','two'),l=el('section'),r=el('section');l.append(el('h2','','What was said'));const sp=el('p','speech');const p=path(d.tree,d.questions[open]?.at)||[],said=p.map(x=>x.said).filter(Boolean).at(-1);const i=said?d.speech.indexOf(said):-1;
if(i>=0){sp.append(d.speech.slice(0,i),el('mark','',said),d.speech.slice(i+said.length))}else sp.textContent=d.speech;l.append(sp);
r.append(el('h2','','Three questions to ask'));d.questions.forEach((q,k)=>{const b=el('button','q');b.append(el('b','',q.q));b.setAttribute('aria-expanded',k===open);b.onclick=()=>{open=open===k?-1:k;draw();document.querySelectorAll('.q')[k].focus()};r.append(b);
if(k===open){const x=el('div','path'),o=el('ol');path(d.tree,q.at).forEach((t,j,a)=>{const li=el('li','',t.text),end=j===a.length-1;li.append(el('span','tag'+(end?' gap':''),end?'Never argued for. The AI wrote this.':j?'Needed for the point above':'What they want you to accept'));o.append(li)});x.append(o);r.append(x)}});two.append(l,r);
const tr=el('details','tree');tr.append(el('summary','','Everything the argument depends on'),el('p','soft','Dashed boxes are steps the writer never argues for. The AI wrote those.'));const item=t=>{const li=el('li'),x=el('div',t.said||t.kids.length?'':'hole',t.text);if(t.said)x.append(el('span','tag','They said: “'+t.said+'”'));li.append(x);if(t.kids.length){const u=el('ul');t.kids.forEach(k=>u.append(item(k)));li.append(u)}return li};const u=el('ul');u.style.marginTop='14px';u.append(item(d.tree));tr.append(u);v.replaceChildren(two,tr)}
draw();</script></body></html>'''
Path('/mnt/user-data/outputs/demo/Question finder.html').write_text(page)
