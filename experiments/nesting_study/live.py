import re,json
from pathlib import Path
css=re.search(r'<style>(.*?)</style>',Path('/home/claude/am/stepwise/page.html').read_text(),re.S)[1]
css+='''
body{grid-template-rows:minmax(0,1fr) auto}
#stage{height:auto;padding-bottom:28px}#panel{height:auto}
#bar{grid-column:1/-1;border-top:1px solid var(--rule);padding:14px 28px;display:flex;gap:22px;align-items:center;background:var(--paper)}
#cap{flex:1;min-width:0;font-family:var(--own);font-size:20px;line-height:1.4;min-height:56px;display:flex;align-items:center}
#cap .past{color:var(--soft)}
.seg{display:flex}.seg button{background:var(--paper);border:1px solid var(--rule);min-height:44px;padding:6px 14px}.seg button:first-child{border-radius:6px 0 0 6px}.seg button+button{border-left:0}.seg button:last-child{border-radius:0 6px 6px 0}.seg [aria-pressed=true]{background:var(--ink);color:var(--paper)}
.ask{position:absolute;z-index:2;right:-15px;top:50%;margin-top:-15px;width:30px;height:30px;border-radius:50%;border:2px solid var(--unsure);background:var(--gap);color:var(--unsure);font-weight:700;font-size:17px;line-height:1;padding:0}
.ask:hover,.ask.open{background:var(--unsure);color:var(--paper)}.ask.seen{opacity:.75}.stem:has(.ask)>.box{padding-right:26px}
.fresh>.stem>.box{border-color:var(--ink);box-shadow:0 0 0 3px var(--rule)}
.empty{color:var(--soft);font-size:18px;padding-top:30vh;text-align:center}
.sec h2+.small{margin-bottom:14px}.quote{border-top:1px solid var(--rule);padding:14px 0 4px}.quote .said{font-size:17px;color:var(--ink);margin:0 0 4px}.sec .btn{margin-top:4px}
.list button{display:block;width:100%;text-align:left;background:none;border:0;border-top:1px solid var(--rule);padding:13px 0;font-weight:600}.list button:hover{text-decoration:underline}
@media(prefers-reduced-motion:no-preference){.fresh>.stem{animation:in .35s ease-out}.ask.new{animation:pop .4s ease-out 1}@keyframes in{from{opacity:0;transform:translateX(-10px)}}@keyframes pop{from{transform:scale(0)}}}
@media(max-width:860px){#bar{position:sticky;bottom:0;z-index:3;flex-wrap:wrap;gap:8px;padding:8px 14px 12px}#cap{order:-1;flex:0 0 100%;font-size:16px;min-height:46px}#fast{display:none}#play{flex:0 0 auto}.seg{flex:1}.seg button{flex:1;padding:6px 8px;font-size:15px}}
'''
js=r'''
const SAY=["Thank you, Speaker.","The ferry to the outer islands should be free for the people who live there.","A return ticket now costs a day's wage.","So families put off going to the clinic.","Last winter a child in my own village was brought in four days late.","The boat sails anyway, and half its seats are empty.","So making it free would cost the country very little.","Now, some will say that people will just travel for no good reason.","But visiting your mother is a good reason."];
// at: the sentence that adds the point. under: where it sits, and from which sentence on
const N=[{id:'M',at:1,t:'The ferry should be free for people on the outer islands'},
{id:'T',at:2,t:"A return ticket costs a day's wage",under:[[2,'M'],[3,'C']]},{id:'C',at:3,t:'The fare makes families put off going to the clinic',under:[[3,'M']]},{id:'K',at:4,t:'A child in my village was brought in four days late',under:[[4,'C']]},
{id:'E',at:5,t:'The boat sails anyway, with half its seats empty',under:[[5,'M'],[6,'F']]},{id:'F',at:6,t:'Making it free would cost the country very little',under:[[6,'M']]},
{id:'O',at:7,t:'People will travel for no good reason',role:'Objection',under:[[7,'M']]},{id:'R',at:8,t:'Visiting your mother is a good reason',role:'Reply',under:[[8,'O']]}];
const G=[{on:'C',at:4,q:'Is the fare what keeps families away from the clinic, or is it something else?',said:[['The clinic opens two days a week. That is why people wait.','A member, health debate'],['In my constituency the boat was cancelled eleven times in January.','A member, transport debate']],ai:'The argument seems to need this: if the fare went, families would go sooner.'},
{on:'F',at:6,q:'What happens to the cost if the empty seats fill up?',said:[['We made the buses free and had to buy six more within a year.','A member, budget debate'],['Fares bring in less than we spend collecting them.','A member, transport debate']],ai:'The argument seems to need this: free travel would not fill the boat so full that another is needed.'},
{on:'R',at:8,q:'Does this answer the worry, or a different one?',said:[['Nobody doubts the visits matter. The question is who gets left on the quay.','A member, transport debate']],ai:'The worry may be about crowding and cost. The reply is about whether the trips are worthwhile.'}];
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e},btn=(c,x,f)=>{const b=el('button',c,x);b.type='button';b.onclick=f;return b};
const $=i=>document.getElementById(i),stage=$('stage'),panel=$('panel');
let k=-1,word=0,play=false,speed=1,smart=true,open=null,depth={},seen={},timer,fresh=null;
const up=n=>{let u=null;for(const[a,b]of n.under||[])if(k>=a)u=b;return u};
const here=()=>N.filter(n=>n.at<=k),gaps=()=>smart?G.filter(g=>g.at<=k):[];
function tree(){
  const now=here();stage.replaceChildren();
  if(!now.length){stage.append(el('p','empty',play||k>=0?'Listening…':'The argument will appear here as the speaker makes it.'));return}
  const g=open&&G.find(x=>x.on===open);
  const item=n=>{const kids=now.filter(x=>up(x)===n.id),gap=gaps().find(x=>x.on===n.id),li=el('li',[n.id==='M'?'main root':'',n.id===fresh?'fresh':'',kids.length?'parent':'',g&&n.id===open?'now':'',g&&kids.length?'':''].join(' ')),s=el('div','stem'),b=el('div','box');
    if(n.role)b.append(el('span','role',n.role));b.append(el('span','',n.t));s.append(b);
    if(gap){const a=btn('ask'+(open===n.id?' open':seen[n.id]?' seen':gap.at===k?' new':''),'?',()=>{open=open===n.id?null:n.id;seen[n.id]=1;draw();if(open){const h=panel.querySelector('h1');h.tabIndex=-1;h.focus({preventScroll:true})}});a.setAttribute('aria-label','Something may be missing here: '+n.t);s.append(a)}
    li.append(s);if(kids.length){const u=el('ul');kids.forEach(c=>u.append(item(c)));li.append(u)}return li};
  const w=el('div','tree'+(g?' focus':'')),u=el('ul');u.style.margin=0;const r=item(now[0]);r.style.paddingLeft=0;u.append(r);w.append(u);stage.append(w);
  w.style.zoom=1;if(innerWidth>860)w.style.zoom=Math.max(.84,Math.min(1.12,(stage.clientWidth-56)/w.scrollWidth));
}
function side(){
  panel.replaceChildren();const g=smart&&open&&G.find(x=>x.on===open),end=k>=SAY.length-1&&!play;
  if(g){
    const d=depth[open]||0,p=N.find(n=>n.id===open);panel.append(el('p','where','Worth asking'),el('h1','',g.q),el('p','soft small','About: '+p.t));
    if(d>0){const s=el('section','sec');s.append(el('h2','','What members have said before'),el('p','small soft','Made up for this mock-up. The real tool would quote real debates and link to them.'));g.said.forEach(([q,w])=>{const x=el('div','quote');x.append(el('p','said','“'+q+'”'),el('p','small soft',w));s.append(x)});panel.append(s)}
    if(d>1){const s=el('section','sec');s.append(el('h2','','What the AI suggests'),el('p','',g.ai),el('p','small soft','The AI wrote this. The speaker did not say it.'));panel.append(s)}
    const r=el('div','row turn');if(d<2)r.append(btn('btn',d?'Show the AI’s suggestion':'What have others said?',()=>{depth[open]=d+1;side();panel.querySelectorAll('.sec h2')[d].scrollIntoView({block:'nearest'})}));r.append(btn('btn go','Done',()=>{open=null;draw()}));panel.append(r);return;
  }
  if(k<0&&!play){panel.append(el('h1','','See an argument take shape as it is spoken'),el('p','','Press play. Each point joins the tree a moment after it is said, and moves if a later point shows it belongs somewhere else.'));
    const p=el('p','',smart?'A question mark appears where the argument may be leaning on something unsaid. Open one when you want to.':'Only what the speaker says appears. Nothing is added.');p.style.marginTop='12px';panel.append(p);
    const n=el('p','small soft','This is a mock-up. The speech, the quotes and the timing were written for it, and no AI is running.');n.style.marginTop='22px';panel.append(n);return}
  const list=gaps();
  if(smart){panel.append(el('h1','',end?'Worth asking the speaker':'Worth asking'));if(!list.length)panel.append(el('p','soft','Nothing yet.'));const s=el('div','list');list.forEach(x=>s.append(btn('',x.q,()=>{open=x.on;seen[open]=1;draw()})));panel.append(s)}
  else{panel.append(el('h1','',end?'What the speaker argued':'Following the speech'));const o=here().filter(n=>up(n)==='M'&&!n.role).length,c=here().filter(n=>n.role==='Objection').length;panel.append(el('p','',`${o} ${o===1?'reason':'reasons'} so far${c?', and one objection with '+(k>=8?'a reply':'no reply yet'):''}.`.replace(' so far',end?'':' so far')))}
}
function cap(){const c=$('cap');c.replaceChildren();if(k<0&&!word){c.append(el('span','past','Ready'));return}const i=Math.min(k+1,SAY.length-1),w=SAY[i].split(' ');if(word&&k+1<SAY.length)c.append(el('span','',w.slice(0,word).join(' ')));else c.append(el('span','past',SAY[Math.max(0,k)]))}
function draw(){tree();side();cap();$('play').textContent=play?'Pause':k>=SAY.length-1?'Play again':word||k>=0?'Resume':'Play';document.querySelectorAll('#mode button').forEach((b,i)=>b.setAttribute('aria-pressed',smart===!!i))}
function tick(){
  if(!play)return;const w=SAY[k+1].split(' ');
  if(word<w.length){word++;cap();timer=setTimeout(tick,290/speed);return}
  k++;word=0;const n=N.find(x=>x.at===k);fresh=n?n.id:null;if(k>=SAY.length-1)play=false;const o=open,keep=panel.scrollTop;draw();if(o)panel.scrollTop=keep;timer=setTimeout(tick,1100/speed);
}
$('play').onclick=()=>{clearTimeout(timer);if(k>=SAY.length-1){k=-1;word=0;open=null;depth={};seen={};fresh=null}play=!play;draw();if(play)tick()};
$('fast').onclick=()=>{speed=speed===1?3:1;$('fast').textContent=speed===1?'Speed up':'Normal speed'};
$('mode').append(btn('','Map only',()=>{smart=false;open=null;draw()}),btn('','Map and questions',()=>{smart=true;draw()}));
addEventListener('resize',tree);draw();
'''
Path('/mnt/user-data/outputs/live/Live argument tree.html').write_text('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Live argument tree</title><style>'+css+'</style></head><body><main id="stage" aria-label="The argument so far"></main><aside id="panel" aria-label="Questions"></aside><footer id="bar"><button class="btn go" id="play" type="button">Play</button><div id="cap" aria-label="What is being said"></div><button class="btn" id="fast" type="button">Speed up</button><div class="seg" id="mode" role="group" aria-label="What to show"></div></footer><script>'+js+'</script></body></html>')
from playwright.sync_api import sync_playwright as P
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']);g=b.new_page(viewport={'width':1440,'height':820});e=[];g.on('pageerror',lambda x:e.append(str(x)));S=lambda n:g.screenshot(path=f'/tmp/v{n}.png')
    g.goto('file:///mnt/user-data/outputs/live/Live argument tree.html');S(0);g.click('#fast');g.click('#play')
    g.wait_for_function('k>=4');g.wait_for_timeout(300);S(1);g.wait_for_function('k>=8&&!play');g.wait_for_timeout(500);S(2)
    g.locator('.ask').nth(1).click();S(3);g.click('text=What have others said?');g.click('text=Show the AI');g.wait_for_timeout(100);S(4);g.click('text=Done');g.click('text=Map only');S(5);print(g.locator('.ask').count(),g.inner_text('#panel'))
    m=b.new_page(viewport={'width':390,'height':844},color_scheme='dark');m.goto('file:///mnt/user-data/outputs/live/Live argument tree.html');m.evaluate('k=8;draw()');m.screenshot(path='/tmp/v6.png');m.evaluate("open='F';depth.F=2;draw()");m.locator('#panel').scroll_into_view_if_needed();m.screenshot(path='/tmp/v7.png');print(m.evaluate('document.documentElement.scrollWidth'),e);b.close()
