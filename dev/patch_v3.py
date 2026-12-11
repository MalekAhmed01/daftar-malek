# round 3 (21 Oct): feel + long-term projects + quick priority + courses + weekly hour goals + sections UI + name + icon
import sys, os
src = open(sys.argv[1], encoding="utf8").read()
D = os.path.dirname(os.path.abspath(__file__))
def rep(old, new, count=1):
    global src
    n = src.count(old); assert n == count, (n, old[:90]); src = src.replace(old, new)
def before_section(code):
    rep('''function section(title,list,opts,emptyMsg){''', code + '''
function section(title,list,opts,emptyMsg){''')
def css(code):
    rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
''' + code)

# ---------- 1. long-term work: a task with subtasks (or a course) never shows «متأجل»; it is in today only on the day it was put there
rep('''const inToday=t=>isOpen(t)&&(t.repeat?''', '''const isLong=t=>!!t&&!t.parentId&&(!!t.course||tasks.some(x=>x.parentId===t.id));
const inToday=t=>isOpen(t)&&(t.repeat?''')
rep('''(t.planDate&&t.planDate<=today()));''', '''(t.planDate&&(isLong(t)?t.planDate===today():t.planDate<=today())));''')
rep('''  const late=!done&&t.planDate&&t.planDate<today();''', '''  const late=!done&&t.planDate&&t.planDate<today()&&!isLong(t);''')

# ---------- 2. quick box priority: a dot you tap (blue → red → black), «!» at the start or the end makes it red, live
rep('''<input id="qa-title" maxlength="160"''', '''<button type="button" class="qa-pri p-${qaPick}" id="qa-pri" aria-label="اللون: ${({red:"مهم جداً",blue:"أقل أهمية",black:"ممكن يتأجل"})[qaPick]}" title="اللون"><i class="dot"></i></button><input id="qa-title" maxlength="160"''')
before_section(r'''let qaPick="blue";
const qaBang=s=>/^\s*[!！]+|[!！]+\s*$/.test(s);
function paintQaPri(){const b=$("#qa-pri");if(!b)return;const v=qaBang(($("#qa-title")||{}).value||"")?"red":qaPick;b.className="qa-pri p-"+v;b.setAttribute("aria-label","اللون: "+({red:"مهم جداً",blue:"أقل أهمية",black:"ممكن يتأجل"})[v])}
document.addEventListener("click",e=>{if(!e.target.closest("#qa-pri"))return;qaPick={blue:"red",red:"black",black:"blue"}[qaPick];paintQaPri();$("#qa-title").focus()});
document.addEventListener("input",e=>{if(e.target.id==="qa-title")paintQaPri()});''')
rep('''  let qaPri="blue";if(/^!+\\s*/.test(title)&&!parseMeet(title)){qaPri="red";title=title.replace(/^!+\\s*/,"");if(!title)return}''',
    '''  let qaPri=qaPick;if(qaBang(title)&&!parseMeet(title.replace(/[!！]/g,""))){qaPri="red";title=title.replace(/^\\s*[!！]+\\s*|\\s*[!！]+\\s*$/g,"").trim();if(!title)return}
  qaPick="blue";justAdded=Date.now();''')
css('''.quick{align-items:center}
.qa-pri{all:unset;cursor:pointer;width:40px;height:40px;flex:0 0 40px;display:grid;place-items:center;border-radius:10px;border:1px solid var(--line);background:var(--paper)}
.qa-pri .dot{width:14px;height:14px;border-radius:50%;background:var(--pc)}
.qa-pri:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.qa-pri.p-red{border-color:var(--red)}
@media (max-width:480px){.section .quick{display:grid!important;grid-template-columns:40px 1fr auto auto;gap:8px}.section .quick #qa-title{grid-column:2/-1}.section .quick select{grid-column:1/3}}''')

rep('''placeholder="تاسك جديد (ابدأ بـ ! لو مهم)، أو «ميتنج مع … بكره 5»"''', '''placeholder="تاسك جديد، أو «ميتنج مع … بكره 5»"''')

# ---------- 3. the feel: finishing a task draws an ink line through it and ticks the box, with a soft tick sound;
#      a new task comes in with a short highlight; the header has a ring for today's progress; a finished day says so
before_section(r'''let justAdded=0;
const calm=()=>matchMedia("(prefers-reduced-motion: reduce)").matches;
let tickOn=true;try{tickOn=LS0("tickSound")!=="0"}catch(_){}
function LS0(k){return localStorage.getItem(k)}
function tick(){if(!tickOn)return;try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();const t0=audioCtx.currentTime;
  [[1320,.0],[1980,.045]].forEach(([f,d])=>{const o=audioCtx.createOscillator(),g=audioCtx.createGain();o.type="triangle";o.frequency.value=f;
    g.gain.setValueAtTime(0,t0+d);g.gain.linearRampToValueAtTime(.09*(pset.vol??80)/100,t0+d+.008);g.gain.exponentialRampToValueAtTime(.0001,t0+d+.16);
    o.connect(g);g.connect(audioCtx.destination);o.start(t0+d);o.stop(t0+d+.18)})}catch(_){}}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function ringSvg(done,total){const r=15,c=2*Math.PI*r,p=total?done/total:0;
  return `<svg class="ring" viewBox="0 0 36 36" width="36" height="36" aria-hidden="true"><circle cx="18" cy="18" r="${r}" class="ring-bg"/><circle cx="18" cy="18" r="${r}" class="ring-fg" stroke-dasharray="${c}" stroke-dashoffset="${c*(1-p)}"/></svg>`}''')
rep('''  $("#counts").innerHTML=`<span><b>${todayList.length}</b>فاضل النهارده</span><span><b>${doneToday.length}</b>خلص النهارده</span>`;''',
    '''  {const dn=doneToday.filter(t=>!subsOf(t.id).length).length,tot=dn+todayList.length;
   $("#counts").innerHTML=`<span class="today-ring" title="خلص ${dn} من ${tot}">${ringSvg(dn,tot)}<b>${dn}<small> من ${tot}</small></b>${tot&&!todayList.length?"خلصت يومك ✓":"خلص النهارده"}</span>`;}''')
# tick + ink animation before the real toggle
rep('''  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;const wasOpen=t.status!=="done",rep=!!t.repeat,id=t.id;
    (async()=>{await toggleTask(t);''', '''  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;const wasOpen=t.status!=="done",rep=!!t.repeat,id=t.id;
    (async()=>{const rowEl=tg.closest(".task,.sub");const blocked=wasOpen&&!t.parentId&&subsOf(t.id).some(s=>s.status!=="done");
      if(wasOpen&&!blocked){tick();if(rowEl&&!calm()){rowEl.classList.add("inking");await sleep(430)}}
      await toggleTask(t);''')
# a new task flashes once
rep('''  return `<div class="task p-${t.pri||"black"} ${done?"is-done":""}">''', '''  return `<div class="task p-${t.pri||"black"} ${done?"is-done":""} ${!done&&justAdded&&Date.now()-justAdded<1500&&t.createdAt>=justAdded-50?"fresh":""}">''')
css('''.today-ring{display:inline-flex!important;align-items:center;gap:8px!important;padding:3px 12px 3px 4px!important}
.today-ring small{font-size:12px;color:var(--muted);font-weight:500}
.ring{transform:rotate(-90deg)}.ring circle{fill:none;stroke-width:4}.ring-bg{stroke:var(--line)}.ring-fg{stroke:var(--done);stroke-linecap:round;transition:stroke-dashoffset .5s cubic-bezier(.2,.8,.2,1)}
.task.inking .check,.sub.inking .check{background:var(--done);border-color:var(--done);animation:pop .32s cubic-bezier(.3,1.6,.5,1)}
.task.inking .check::after,.sub.inking .check::after{content:"";width:6px;height:11px;border:solid var(--sheet);border-width:0 2.5px 2.5px 0;transform:rotate(45deg) translate(-1px,-1px);animation:tickin .2s .08s both}
.task.inking .title,.sub.inking .title{display:inline;background-image:linear-gradient(var(--pc,var(--ink)),var(--pc,var(--ink)));background-repeat:no-repeat;background-position:right 60%;background-size:0 2px;-webkit-box-decoration-break:clone;box-decoration-break:clone;animation:ink .36s .05s ease-out forwards}
.task.inking,.sub.inking{transition:opacity .2s .25s;opacity:.55}
@keyframes ink{to{background-size:100% 2px}}
@keyframes pop{0%{transform:scale(.7)}100%{transform:scale(1)}}
@keyframes tickin{from{opacity:0;transform:rotate(45deg) scale(.4)}to{opacity:1}}
.task.fresh{animation:fresh 1.2s ease-out}
@keyframes fresh{0%{background:var(--accent-soft)}100%{background:var(--sheet)}}
.btn:active,.mini:active,.chip:active,.check:active{transform:scale(.96)}
.btn,.mini,.chip,.check{transition:transform .08s,background .15s,border-color .15s}
.task:hover{background:color-mix(in srgb,var(--paper) 55%,var(--sheet))}
#view>*{animation:viewin .18s ease-out}
@keyframes viewin{from{opacity:.4;transform:translateY(3px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){#view>*,.task.fresh{animation:none}.ring-fg{transition:none}}''')

import glob
for _f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),"v3parts","*.py"))):
    exec(open(_f,encoding="utf8").read())
open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
