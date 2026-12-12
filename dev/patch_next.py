# round 2 (20 Oct): the list Malek sent, one block per item
import sys
src = open(sys.argv[1], encoding="utf8").read()
def rep(old, new, count=1):
    global src
    n = src.count(old); assert n == count, (n, old[:80]); src = src.replace(old, new)

# ---- 1. arrow next to each section in «التسكات» to fold / unfold it (remembered in this browser)
rep('''@media (prefers-reduced-motion:reduce){.task{transition:none}}''', '''@media (prefers-reduced-motion:reduce){.task{transition:none}}
.fold{all:unset;cursor:pointer;display:inline-flex;align-items:center;gap:8px;border-radius:6px}
.fold:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.fold .arr{width:22px;height:22px;display:inline-grid;place-items:center;border-radius:6px;color:var(--muted);transition:transform .15s}
.fold:hover .arr{background:var(--paper);color:var(--ink)}
.fold[aria-expanded="false"] .arr{transform:rotate(90deg)}
.section.folded{padding-bottom:4px}''')
rep('''function section(title,list,opts,emptyMsg){''', '''let folded=new Set();try{folded=new Set(JSON.parse(localStorage.getItem("folded")||"[]"))}catch(_){}
const ARR=`<span class="arr" aria-hidden="true"><svg width="12" height="8" viewBox="0 0 12 8"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>`;
function foldSection(key,title,list,opts,emptyMsg){
  const shut=folded.has(key);
  return `<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="${key}" aria-expanded="${!shut}">${ARR}${title}</button><small>${list.length}</small></h2>${shut?"":list.length?list.map(t=>row(t,opts)).join(""):`<div class="empty">${emptyMsg}</div>`}</section>`;
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-fold]");if(!b)return;const k=b.dataset.fold;
  folded.has(k)?folded.delete(k):folded.add(k);try{localStorage.setItem("folded",JSON.stringify([...folded]))}catch(_){}
  render();const nb=document.querySelector(`[data-fold="${k}"]`);if(nb)nb.focus()});
function section(title,list,opts,emptyMsg){''')
rep('''v.innerHTML=areas.map(a=>section(AREA[a],sortTasks(open.filter(t=>t.area===a&&isTop(t))),{noArea:true},"مفيش تسكات مفتوحة هنا.")).join("");''',
    '''v.innerHTML=areas.map(a=>{const l=sortTasks(open.filter(t=>t.area===a&&isTop(t)));return areaFilter?section(AREA[a],l,{noArea:true},"مفيش تسكات مفتوحة هنا."):foldSection(a,AREA[a],l,{noArea:true},"مفيش تسكات مفتوحة هنا.")}).join("");''')

# ---- 2. what got done, one day at a time: «خلص النهارده» is today only; الأسبوع shows a single day with arrows to go back,
#      so it stays one short list however long the notebook is used.
#      a task ticked after midnight (before 6am) gets a button to count it on the day before, and back.
rep('''+section("آخر اللي خلص",tasks.filter(t=>t.status==="done"&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,15),{showPlan:false},"لسه مفيش حاجة خلصت.");''',
    '''+doneDayView();''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.dnav{display:flex;align-items:flex-start;justify-content:center;gap:4px;padding:0 16px 10px}
.dnav>button{all:unset;cursor:pointer;width:32px;height:32px;display:grid;place-items:center;border-radius:999px;color:var(--muted);font-size:20px;line-height:1}
.dnav button:hover{background:var(--paper)}.dnav button:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.dnav button[disabled]{background:var(--grid);color:var(--muted);cursor:not-allowed}
.dnav .dlab{display:flex;min-width:11em;flex-direction:column;align-items:center;gap:2px;position:relative}
.dnav .dlab button{all:unset;cursor:pointer;font-weight:600;padding:4px 10px;border-radius:8px;width:auto;height:auto;border:0}
.dnav .dlab button:hover{background:var(--paper)}
.dnav .dlab .dtoday{font-weight:400;font-size:12px;color:var(--accent);padding:0 6px}
.dnav #dpick{position:absolute;inset:0;opacity:0;pointer-events:none;width:100%}
.mini.night{font-size:12px}''')
rep('''function section(title,list,opts,emptyMsg){''', '''let doneDay="";
const prevDay=d=>ymd(new Date(new Date(d+"T12:00").getTime()-864e5));
const nextDay=d=>ymd(new Date(new Date(d+"T12:00").getTime()+864e5));
const dayName=d=>d===today()?"النهارده":d===prevDay(today())?"امبارح":d===nextDay(today())?"بكره":fmtDay(d);
function doneDayView(){
  const d=doneDay&&doneDay<today()?doneDay:today();
  const l=tasks.filter(t=>t.status==="done"&&isTop(t)&&t.doneDate===d).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0));
  return `<section class="section"><h2><span class="h-t">اللي خلص${d<today()?`<button type="button" class="h-link" data-dday="0">ارجع للنهارده</button>`:""}</span><small>${l.length}</small></h2><div class="dnav">
    <button type="button" data-dday="-1" aria-label="اليوم اللي قبله">›</button>
    <span class="dlab"><button type="button" data-dpick="1" title="اختار يوم">${esc(dayName(d))} <span aria-hidden="true" class="car">▾</span></button><input type="date" id="dpick" max="${today()}" value="${d}" aria-label="اختار يوم" tabindex="-1"></span>
    <button type="button" data-dday="1" aria-label="اليوم اللي بعده" ${d>=today()?"disabled":""}>‹</button></div>
    ${l.length?l.map(t=>row(t,{showPlan:false,noDone:true})).join(""):`<div class="empty">مفيش حاجة خلصت ${d===today()?"النهارده لسه":"اليوم ده"}.</div>`}</section>`;
}
document.addEventListener("click",e=>{if(!e.target.closest("[data-dpick]"))return;const i=$("#dpick");try{i.showPicker()}catch(_){i.style.pointerEvents="auto";i.focus();i.click()}});
document.addEventListener("change",e=>{if(e.target.id!=="dpick"||!e.target.value)return;doneDay=e.target.value>=today()?"":e.target.value;render()});
document.addEventListener("click",e=>{const b=e.target.closest("[data-dday]");if(!b||b.disabled)return;const k=+b.dataset.dday;
  const d=doneDay&&doneDay<today()?doneDay:today();doneDay=k===0?"":k<0?prevDay(d):nextDay(d);if(doneDay>=today())doneDay="";
  render();const nb=document.querySelector(`[data-dday="${k}"]`);if(nb&&!nb.disabled)nb.focus()});
function nightFix(t){
  if(t.status!=="done"||!t.doneAt||!t.doneDate)return "";const at=new Date(t.doneAt);if(at.getHours()>=6)return "";const real=ymd(at);
  if(t.doneDate===real)return `<button class="mini night" type="button" data-nday="${t.id}" data-to="${prevDay(real)}" title="خلص الساعة ${at.getHours()||12} بالليل">احسبه على ${esc(dayName(prevDay(real)))}</button>`;
  if(t.doneDate===prevDay(real))return `<button class="mini night on" type="button" data-nday="${t.id}" data-to="${real}" title="محسوب على اليوم اللي قبله">رجّعه لـ${esc(dayName(real))}</button>`;
  return "";
}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-nday]");if(!b)return;
  if(await write(b.dataset.nday,{doneDate:b.dataset.to}))toast("اتحسب على "+dayName(b.dataset.to))});
function section(title,list,opts,emptyMsg){''')
rep('''function row(t,{showPlan=true,noArea=false,noClient=false,timer=false}={}){''', '''function row(t,{showPlan=true,noArea=false,noClient=false,timer=false,noDone=false}={}){''')
rep('''  if(done&&t.doneDate&&t.doneDate!==today())meta.push''', '''  if(done&&t.doneDate&&t.doneDate!==today()&&!noDone)meta.push''')
rep('''(planBtn||"<span></span>")}${!parent&&expanded.has(t.id)''', '''(planBtn||nightFix(t)||"<span></span>")}${!parent&&expanded.has(t.id)''')

# ---- 4. the timer counts down as usual; at zero it rings and does NOT stop: it keeps counting the extra time (+0:42),
#      remembers where the timer ended, and asks: «اقف عند 25 د» (log exactly the timer) or «كمّل» (keep going, log it all when you stop).
#      icons are real SVGs (⏸ showed as a stray mark in the font); the dark-mode bar isn't a white slab.
rep('''const clock=ms=>{const s=Math.max(0,Math.ceil(ms/1000));return `${Math.floor(s/60)}:${String(s%60).padStart(2,"0")}`};''',
    '''const clock=ms=>{const s=Math.max(0,Math.ceil(ms/1000));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=String(s%60).padStart(2,"0");return h?`${h}:${String(m).padStart(2,"0")}:${x}`:`${m}:${x}`};
const overClock=()=>"+"+clock(Math.floor(-leftMs()/1000)*1000);
const IC={play:`<svg class="ic" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 1.5v9l8-4.5z" fill="currentColor"/></svg>`,
  pause:`<svg class="ic" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="1.5" width="3" height="9" rx="1" fill="currentColor"/><rect x="7" y="1.5" width="3" height="9" rx="1" fill="currentColor"/></svg>`};''')
rep('''  const tick=()=>{if(!pomo||pomo.doneAt)return;const left=leftMs();if(left<=0&&!pomo.pausedAt){finishPomo();return}
    const txt=clock(left);''', '''  const tick=()=>{if(!pomo||pomo.doneAt)return;const left=leftMs();let txt;
    if(pomo.kind==="focus"){if(left<=0&&!pomo.over&&!pomo.pausedAt){pomo.over=true;pomo.endMin=Math.round(pomo.len/60000);savePomo();beep();paintPomo();render();return}
      txt=pomo.over?overClock():clock(left)}
    else{if(left<=0&&!pomo.pausedAt){finishPomo();return}txt=clock(left)}''')
# focus card
rep('''    card=`<div class="fbig ${pomo.pausedAt?"paused":""}" id="f-big">${clock(leftMs())}</div>
      <div class="fstatus">${esc(pomo.title)}</div>
      <div class="fsub">${pomo.pausedAt?"واقف مؤقتاً · ":""}اشتغلت ${fmtMin(doneMin())} لحد دلوقتي</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?"▶ كمّل":"⏸ وقفة"}</button>
        <button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button></div>
      <div class="flinks"><button type="button" data-pomo-plus="1">+5 دقايق</button><button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`;''',
'''    card=pomo.over&&!pomo.keep?`<div class="fbig over ${pomo.pausedAt?"paused":""}" id="f-big">${overClock()}</div>
      <div class="fstatus">${esc(pomo.title)}</div>
      <div class="fsub">التايمر خلص عند ${fmtMin(pomo.endMin)}، وبيعد الزيادة. تقف عند وقت التايمر ولا تكمّل؟</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-stopat="1">✓ اقف عند ${fmtMin(pomo.endMin)}</button>
        <button class="btn" type="button" data-pomo-keep="1">${IC.play}كمّل</button></div>
      <div class="flinks"><button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`
     :`<div class="fbig ${pomo.over?"over":""} ${pomo.pausedAt?"paused":""}" id="f-big">${pomo.over?overClock():clock(leftMs())}</div>
      <div class="fstatus">${esc(pomo.title)}</div>
      <div class="fsub">${pomo.pausedAt?"واقف مؤقتاً · ":""}${pomo.over?`التايمر خلص عند ${fmtMin(pomo.endMin)} · `:""}اشتغلت ${fmtMin(doneMin())} لحد دلوقتي</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?IC.play+"كمّل":IC.pause+"وقفة"}</button>
        <button class="btn" type="button" data-pomo-skip="1">✓ خلّصت${pomo.over?` (${fmtMin(Math.max(1,doneMin()))})`:""}</button></div>
      <div class="flinks">${pomo.over?"":`<button type="button" data-pomo-plus="1">+5 دقايق</button>`}<button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`;''')
# bottom bar
rep('''        ${brk?`<button class="btn" type="button" data-pomo-skip="1">خلّص الاستراحة</button>`:`<button class="btn" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?"▶ كمّل":"⏸ وقفة"}</button><button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button>`}`}''',
    '''        ${brk?`<button class="btn" type="button" data-pomo-skip="1">خلّص الاستراحة</button>`:pomo.over&&!pomo.keep?`<button class="btn primary" type="button" data-pomo-stopat="1">✓ اقف عند ${fmtMin(pomo.endMin)}</button><button class="btn" type="button" data-pomo-keep="1">${IC.play}كمّل</button>`:`<button class="btn" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?IC.play+"كمّل":IC.pause+"وقفة"}</button><button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button>`}`}''')
rep('''<small>${pomo.pausedAt?"واقف مؤقتاً":(brk?"قوم اتحرك شوية":"تركيز")}</small>''', '''<small>${pomo.pausedAt?"واقف مؤقتاً":(brk?"قوم اتحرك شوية":pomo.over?`التايمر خلص عند ${fmtMin(pomo.endMin)}`:"تركيز")}</small>''')
rep('''  if(e.target.closest("[data-pomo-cancel]")){cancelPomo();return}''', '''  if(e.target.closest("[data-pomo-cancel]")){cancelPomo();return}
  if(e.target.closest("[data-pomo-keep]")){if(pomo){pomo.keep=true;savePomo();paintPomo();render()}return}
  if(e.target.closest("[data-pomo-stopat]")){if(pomo&&pomo.over){const m=pomo.endMin;await addSession(pomo.id,m);pomo.doneAt=Date.now();pomo.len=m*60000;cycle++;savePomo();toast(`اتسجل ${fmtMin(m)}`);
    if(pset.auto){startBreak();return}paintPomo();render()}return}''')
rep('''.pomo-go{font-size:12px}''', '''.pomo-go{font-size:12px}
.ic{display:inline-block;vertical-align:-1px;margin-inline-end:6px}
.mini .ic{margin-inline-end:4px;width:10px;height:10px}
body.has-pomo .toast{bottom:calc(120px + env(safe-area-inset-bottom,0px))}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .pomo{background:#232a38;color:#eef1f6;border-top:1px solid #39425a}
  :root:not([data-theme="light"]) .pomo .btn{color:#eef1f6;border-color:#4a5470}
  :root:not([data-theme="light"]) .pomo .btn.primary{background:#eef1f6;color:#1b2130;border-color:#eef1f6}}''')
for o,n in [('''data-fstart="1">▶ ابدأ ${pset.focus} دقيقة</button>''','''data-fstart="1">${IC.play}ابدأ ${pset.focus} دقيقة</button>'''),
  ('''data-pomo="${t.id}" aria-label="ابدأ بومودورو على ${esc(t.title)}">▶ ${pset.focus}</button>''','''data-pomo="${t.id}" aria-label="ابدأ التايمر على ${esc(t.title)}">${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play+pset.focus}</button>'''),
  ('''data-fbreak="1">▶ ابدأ الاستراحة</button>''','''data-fbreak="1">${IC.play}ابدأ الاستراحة</button>'''),
  ('''data-pomo-skip="1">⏭ خلّص الاستراحة</button>''','''data-pomo-skip="1">خلّص الاستراحة</button>'''),
  ('''${fmode==="focus"?"حان وقت التركيز!":''','''${fmode==="focus"?"اختار التاسك ودوس ابدأ":''')]: rep(o,n)
# under a minute is not a finished session: say so and clear, instead of showing «جلسة 1 د اتسجلت»
rep('''  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin();if(m>=1)await addSession(pomo.id,m);pomo.doneAt=Date.now();''',
    '''  if(pomo.kind==="focus"&&!pomo.doneAt&&doneMin()<1){pomo=null;savePomo();paintPomo();render();toast("أقل من دقيقة، متسجلش");return}
  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin();if(m>=1)await addSession(pomo.id,m);pomo.doneAt=Date.now();''')
# starting another task while one runs: log the old one out loud, not silently
rep('''  if(pomo&&pomo.kind==="focus"&&!pomo.doneAt)await stopPomo(true);''', '''  if(pomo&&pomo.kind==="focus"&&!pomo.doneAt){if(pomo.id===id){pomo.pausedAt?resumePomo():pausePomo();return}
    const m=doneMin(),old=pomo.title;await stopPomo(true);if(m>=1)toast(`اتسجل ${fmtMin(m)} على «${clip(old,30)}»`)}''')

# ---- 3b. meetings, done properly: type «ميتنج مع محمد بكره الساعة 5» in the quick box; a line under it shows what it understood;
#      Enter adds it to its day and straight onto Google Calendar through a small Apps Script on Malek's own Google account
#      (settings/calendar = {url,key}). Not linked yet: Calendar opens filled in, as before.
import os
MEETJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "js", "meet.js"), encoding="utf8").read().replace('if(typeof module!=="undefined")module.exports={parseMeet};\n','')
rep('''function section(title,list,opts,emptyMsg){''', MEETJS + '''
const fmtTime=s=>{const [h,m]=String(s).split(":").map(Number);return `${h%12||12}:${String(m).padStart(2,"0")} ${h<12?"ص":"م"}`};
function calUrl(t){const d=t.date.replace(/-/g,""),[h,m]=t.time.split(":").map(Number);const st=new Date(+t.date.slice(0,4),+t.date.slice(5,7)-1,+t.date.slice(8),h,m),en=new Date(st.getTime()+3600e3);
  const f=x=>`${x.getFullYear()}${String(x.getMonth()+1).padStart(2,"0")}${String(x.getDate()).padStart(2,"0")}T${String(x.getHours()).padStart(2,"0")}${String(x.getMinutes()).padStart(2,"0")}00`;
  return "https://calendar.google.com/calendar/render?"+new URLSearchParams({action:"TEMPLATE",text:t.title,dates:f(st)+"/"+f(en),ctz:"Africa/Cairo"})}
/* ---- meetings: their own list (collection meetings), never tasks. Shown as a reminder strip on «النهارده»;
   15 minutes before, a banner (and a browser notification if allowed) says so. Past meetings drop off by themselves. */
let meetings=[], meetCol=null, meetEdit=null;
const meetAt=m=>{const [y,mo,d]=m.date.split("-").map(Number),[h,mi]=m.time.split(":").map(Number);return new Date(y,mo-1,d,h,mi).getTime()};
const upcoming=()=>meetings.filter(m=>m.date&&m.time&&meetAt(m)+3600e3>Date.now()).sort((a,b)=>meetAt(a)-meetAt(b));
function inWords(ms){const m=Math.round(ms/60000);if(m<=0)return "دلوقتي";if(m<60)return `بعد ${m} دقيقة`;const h=Math.round(m/60);if(h<24)return `بعد ${h===1?"ساعة":h===2?"ساعتين":h<=10?h+" ساعات":h+" ساعة"}`;const d=Math.round(h/24);return `بعد ${d===1?"يوم":d===2?"يومين":d<=10?d+" أيام":d+" يوم"}`}
function meetStrip(){const up=upcoming().filter(m=>m.date<=ymd(new Date(Date.now()+6*864e5)));if(!up.length)return "";
  return `<section class="section meets"><h2>الميتنجات<small>${up.length}</small></h2>${up.map(m=>{const at=meetAt(m),now=Date.now(),live=at<=now;
    if(meetEdit===m.id)return `<form class="inline meet-ed" data-meetsave="${m.id}"><input id="me-title" value="${esc(m.title)}" maxlength="120" aria-label="اسم الميتنج"><input id="me-date" type="date" value="${m.date}" aria-label="اليوم"><input id="me-time" type="time" value="${m.time}" aria-label="الساعة"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-meetcancel="1">إلغاء</button></form>`;
    return `<div class="meet ${at-now<3*3600e3?"soon":""}"><button type="button" class="meet-b" data-meetedit="${m.id}"><span class="meet-t">${esc(dayName(m.date))} ${fmtTime(m.time)}</span><span class="meet-n">${esc(m.title)}</span><span class="meet-w">${live?"شغال دلوقتي":inWords(at-now)}</span></button>
      <button type="button" class="x" data-meetdel="${m.id}" aria-label="امسح الميتنج">×</button></div>`}).join("")}</section>`}
function askNotify(){try{if("Notification" in window&&Notification.permission==="default")Notification.requestPermission()}catch(_){}}
let alerted=new Set();try{alerted=new Set(JSON.parse(localStorage.getItem("meetAlerted")||"[]"))}catch(_){}
function meetAlerts(){const now=Date.now();const due=upcoming().filter(m=>{const at=meetAt(m);return at-now<=15*60000&&at>now-5*60000&&!alerted.has(m.id+m.date+m.time)});
  due.forEach(m=>{alerted.add(m.id+m.date+m.time);const txt=`عندك ميتنج «${m.title}» ${inWords(meetAt(m)-now)}، الساعة ${fmtTime(m.time)}`;
    const b=$("#meet-alert");if(b){b.innerHTML=`<span>${esc(txt)}</span><button type="button" class="x" data-meetok="1" aria-label="تمام">×</button>`;b.hidden=false}
    try{beep()}catch(_){}try{if("Notification" in window&&Notification.permission==="granted")new Notification("ميتنج",{body:txt})}catch(_){}});
  if(due.length)try{localStorage.setItem("meetAlerted",JSON.stringify([...alerted].slice(-50)))}catch(_){}}
setInterval(()=>{meetAlerts();if(view==="today"&&meetings.length&&!document.activeElement?.closest?.("#view form"))render()},30000);
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-meetok]")){$("#meet-alert").hidden=true;return}
  const ed=e.target.closest("[data-meetedit]");if(ed){meetEdit=ed.dataset.meetedit;render();const i=$("#me-title");i&&i.focus();return}
  if(e.target.closest("[data-meetcancel]")){meetEdit=null;render();return}
  const dl=e.target.closest("[data-meetdel]");if(dl){if(dl.dataset.sure!=="1"){dl.dataset.sure="1";dl.textContent="؟";setTimeout(()=>{dl.dataset.sure="";dl.textContent="×"},2500);return}
    const m=meetings.find(x=>x.id===dl.dataset.meetdel);if(!m)return;calDelete(m.calId);try{await meetCol.doc(m.id).delete();toast("الميتنج اتشال")}catch(_){toast("ماتشالش")}return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.meetsave)return;e.preventDefault();const id=f.dataset.meetsave;
  const d={title:$("#me-title").value.trim()||"ميتنج",date:$("#me-date").value,time:$("#me-time").value};if(!d.date||!d.time)return;
  meetEdit=null;try{await meetCol.doc(id).update(d);if(calCfg)calSave(id);else toast("اتعدل")}catch(_){toast("ماتعدلش")}render()});
let calCfg=null;
const calKey=()=>{const a=new Uint8Array(18);crypto.getRandomValues(a);return [...a].map(x=>"abcdefghijkmnpqrstuvwxyz23456789"[x%32]).join("")};
const meetLine=m=>`${esc(m.title)} · ${esc(dayName(m.date))}${m.date>nextDay(today())?"":""} · ${fmtTime(m.time)}`;
async function calCall(body){
  const r=await fetch(calCfg.url,{method:"POST",body:JSON.stringify({...body,key:calCfg.key})});
  const j=await r.json();if(!j.ok)throw new Error(j.err||"failed");return j}
function calTimes(t){const [y,mo,d]=t.date.split("-").map(Number),[h,mi]=t.time.split(":").map(Number);const st=new Date(y,mo-1,d,h,mi);return {start:st.toISOString(),end:new Date(st.getTime()+3600e3).toISOString()}}
async function calSave(id){const t=meetings.find(x=>x.id===id);if(!t||!calCfg)return;
  try{const j=await calCall({action:"save",id:t.calId||"",title:t.title,...calTimes(t),details:""});
    if(j.id&&j.id!==t.calId)await meetCol.doc(id).update({calId:j.id});toast(t.calId?"اتعدل على الكالندر ✓":"الميتنج اتسجل واتضاف على الكالندر ✓")}
  catch(e){toast(e.message==="key"?"مفتاح الكالندر مش مظبوط، اربطه تاني":"الميتنج اتسجل، بس ماتضافش على الكالندر")}}
async function calDelete(calId){if(!calId||!calCfg)return;try{await calCall({action:"delete",id:calId})}catch(_){}}
function calScript(key){return `// دفتر مالك: بيضيف الميتنجات على Google Calendar بتاعك
const KEY = "${key}";
function doPost(e) {
  let d; try { d = JSON.parse(e.postData.contents); } catch (_) { return out({ok:false, err:"bad"}); }
  if (d.key !== KEY) return out({ok:false, err:"key"});
  const cal = CalendarApp.getDefaultCalendar();
  if (d.action === "ping") return out({ok:true, name: cal.getName()});
  let ev = null; if (d.id) { try { ev = cal.getEventById(d.id); } catch (_) {} }
  if (d.action === "delete") { if (ev) ev.deleteEvent(); return out({ok:true}); }
  const st = new Date(d.start), en = new Date(d.end);
  if (ev) { ev.setTitle(d.title); ev.setTime(st, en); ev.setDescription(d.details || ""); }
  else { ev = cal.createEvent(d.title, st, en, {description: d.details || ""}); ev.addPopupReminder(30); }
  return out({ok:true, id: ev.getId()});
}
function doGet() { return out({ok:true, app:"daftar-malek"}); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }`}
let calDraftKey="";
function calSetupView(msg){
  calDraftKey=calDraftKey||(calCfg&&calCfg.key)||calKey();
  return `<section class="section"><form class="gh" id="cal-form" autocomplete="off">
    <h2>ربط Google Calendar</h2>
    ${calCfg?`<div class="note" style="color:var(--done)">الكالندر متربط ✓ الميتنجات بتتضاف لوحدها.</div>`:`<div class="note">خطوة واحدة أول مرة بس. بعدها أي ميتنج تكتبه يتضاف على الكالندر لوحده.</div>`}
    <ol>
      <li>افتح <a href="https://script.google.com/home/projects/create" target="_blank" rel="noopener">script.google.com</a> بنفس حساب Google اللي عليه الكالندر.</li>
      <li>امسح الكود اللي هناك، وانسخ الكود ده مكانه: <button class="mini" type="button" id="cal-copy">انسخ الكود</button></li>
      <li>دوس <b>Deploy</b> ← <b>New deployment</b>، واختار النوع <b>Web app</b>.</li>
      <li>خلي <b>Execute as: Me</b>، و<b>Who has access: Anyone</b>، ودوس Deploy.</li>
      <li>هيطلب إذن: Authorize ← اختار حسابك ← Advanced ← Go to … (unsafe) ← Allow. ده سكريبتك انت، محدش غيرك يقدر يستخدمه من غير المفتاح اللي جواه.</li>
      <li>انسخ الـ <b>Web app URL</b> وحطه هنا:</li></ol>
    <textarea id="cal-code" readonly style="direction:ltr;text-align:left;font-family:ui-monospace,monospace;font-size:12px;height:110px;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:9px;padding:8px">${esc(calScript(calDraftKey))}</textarea>
    <label>Web app URL<input id="cal-url" value="${esc(calCfg?calCfg.url:"")}" placeholder="https://script.google.com/macros/s/…/exec" spellcheck="false"></label>
    ${msg?`<div class="err">${esc(msg)}</div>`:""}
    <div class="actions"><div class="grow"><button class="btn primary" type="submit">${calCfg?"احفظ":"اربط"}</button><button class="btn" type="button" data-goto="today">رجوع</button></div>
    ${calCfg?`<button class="btn danger" type="button" id="cal-off">افصل الكالندر</button>`:""}</div>
  </form></section>`}
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-calsetup]")){e.preventDefault();view="calendar";setTabs();render();scrollTo(0,0);return}
  if(e.target.id==="cal-copy"){const ta=$("#cal-code");try{await navigator.clipboard.writeText(ta.value);toast("الكود اتنسخ")}catch(_){ta.select();toast("اتعلّم، اعمل نسخ")}return}
  if(e.target.id==="cal-off"){if(e.target.dataset.sure!=="1"){e.target.dataset.sure="1";e.target.textContent="متأكد؟ اضغط تاني";return}
    try{await setCol.doc("calendar").delete()}catch(_){}calCfg=null;render();toast("الكالندر اتفصل")}
});
document.addEventListener("submit",async e=>{if(e.target.id!=="cal-form")return;e.preventDefault();
  const url=$("#cal-url").value.trim();
  if(!url.startsWith("https://script.google.com/")&&!url.startsWith("https://script.googleusercontent.com/")){$("#view").innerHTML=calSetupView("ده مش لينك Web app. لازم يبدأ بـ https://script.google.com/macros/s/ ويخلص بـ /exec");return}
  const old=calCfg;calCfg={url,key:calDraftKey};
  try{await calCall({action:"ping"})}catch(err){calCfg=old;$("#view").innerHTML=calSetupView(err.message==="key"?"الكود اللي في السكريبت مش نفس الكود اللي هنا. انسخ الكود تاني، ولزقه، واعمل Deploy ← Manage deployments ← Edit ← New version.":"مقدرتش أوصل للسكريبت. اتأكد إنك اخترت Who has access: Anyone، وإن اللينك آخره /exec.");$("#cal-url").value=url;return}
  try{await setCol.doc("calendar").set({url,key:calDraftKey,at:Date.now()})}catch(_){}
  toast("الكالندر اتربط ✓");view="today";setTabs();render();
});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.target.id==="qm-time"||e.target.id==="qm-date")){e.preventDefault();$("#quick-add").requestSubmit()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-qmsave]"))$("#quick-add").requestSubmit()});
// quick box: understand meetings as you type
let qaState={t:"",d:"",tm:""};
function meetPreview(){const m=parseMeet(qaState.t);if(!m)return "";
  const to=`<span class="qm-to">${calCfg?"هيتضاف على الكالندر لوحده":`هيفتح الكالندر متكتب · <a href="#" data-calsetup="1">اربطه عشان يتضاف لوحده</a>`}</span>`;
  if(m.partial)return `<b>ميتنج:</b> <span>${esc(m.title)}</span> <span class="qm-need">اختار الساعة:</span><input type="date" id="qm-date" value="${qaState.d||m.date}" min="${today()}" aria-label="يوم الميتنج"><input type="time" id="qm-time" value="${qaState.tm}" aria-label="ساعة الميتنج"><button class="mini" type="button" data-qmsave="1">سجّل الميتنج</button>${to}`;
  return `<b>ميتنج:</b> ${meetLine(m)}${to}`}
document.addEventListener("input",e=>{const id=e.target.id;
  if(id==="qm-date"){qaState.d=e.target.value;return}if(id==="qm-time"){qaState.tm=e.target.value;return}
  if(id!=="qa-title")return;const was=parseMeet(qaState.t);qaState.t=e.target.value;const m=parseMeet(qaState.t);if(!m){qaState.d="";qaState.tm=""}
  const el=$("#qa-meet");if(!el)return;el.hidden=!m;
  if(!m||!(was&&was.partial&&m.partial&&$("#qm-time")))el.innerHTML=meetPreview();});
function section(title,list,opts,emptyMsg){''')
rep('''    <button class="btn primary" type="submit">أضف</button></form></section>`;''', '''    <button class="btn primary" type="submit">أضف</button></form><div class="qa-meet" id="qa-meet" ${parseMeet(qaState.t)?"":"hidden"}>${meetPreview()}</div></section>`;''')
rep('''  const inp=$("#qa-title");const title=inp.value.trim();if(!title)return;inp.value="";''', '''  const inp=$("#qa-title");const title=inp.value.trim();if(!title)return;inp.value="";
  let mt=parseMeet(title);
  if(mt&&mt.partial){const tv=qaState.tm||($("#qm-time")&&$("#qm-time").value),dv=qaState.d||($("#qm-date")&&$("#qm-date").value);
    if(!tv){inp.value=title;toast("اختار ساعة الميتنج الأول، أو اكتبها: «بكره الساعة 5»");const q=$("#qm-time");if(q)q.focus();return}
    mt={title:mt.title,date:dv||mt.date,time:tv}}
  qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;$("#qa-meet").innerHTML="";
  if(mt){if(!calCfg)window.open(calUrl(mt),"_blank","noopener");askNotify();
    const id="m"+sid();await meetCol.doc(id).set({title:mt.title,date:mt.date,time:mt.time,calId:"",createdAt:Date.now()});
    if(calCfg)calSave(id);else toast(`الميتنج اتسجل: ${dayName(mt.date)} ${fmtTime(mt.time)}`);return}''')
rep('''setCol.onSnapshot(snap=>{const d=snap.docs.find(x=>x.id==="pomo");''', '''setCol.onSnapshot(snap=>{const cc=snap.docs.find(x=>x.id==="calendar");calCfg=cc&&cc.data().url?cc.data():null;const d=snap.docs.find(x=>x.id==="pomo");''')
rep('''  }else if(view==="week"){''', '''  }else if(view==="calendar"){
    v.innerHTML=calSetupView("");
  }else if(view==="week"){''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.qa-meet{margin:-4px 16px 12px;padding:8px 12px;border-radius:9px;background:var(--accent-soft);color:var(--ink);font-size:13.5px;display:flex;flex-wrap:wrap;gap:4px 10px}
.qa-meet .qm-to{color:var(--muted);font-size:12.5px;flex-basis:100%}
.qa-meet{align-items:center}.qa-meet .qm-need{color:var(--accent);font-weight:500}
.qa-meet input{font:inherit;font-size:13.5px;color:var(--ink);background:var(--sheet);border:1px solid var(--line);border-radius:7px;padding:3px 6px}.qa-meet a,.note a{color:var(--accent)}''')

# ---- 4c. focus length accepts 1 minute and up (it refused anything under 5 without saying so)
rep('''<input id="ps-focus" type="number" min="5" max="180"''', '''<input id="ps-focus" type="number" min="1" max="600"''')
rep('''const next={focus:n("focus",pset.focus,5,180),''', '''const bad=["focus","brk","long","every"].find(k=>{const v=parseInt($("#ps-"+k).value,10);return !(v>=+$("#ps-"+k).min&&v<=+$("#ps-"+k).max)});
    if(bad&&e.type==="change"){toast("الرقم ده مش مقبول، بين "+$("#ps-"+bad).min+" و"+$("#ps-"+bad).max)}
    const next={focus:n("focus",pset.focus,1,600),''')

# ---- week: the "red sections" line said "time" but counts tasks, and showed even when nothing was red; now it names the empty sections
rep('''      <div class="empty">الأقسام اللي بالأحمر ماخدتش أي وقت الأسبوع ده.</div></section>''',
    '''      ${counts.some(c=>!c[2])?`<div class="empty">${counts.filter(c=>!c[2]).map(c=>c[1]).join(" و")}: مخلصش فيه ولا تاسك آخر 7 أيام.</div>`:""}</section>''')

# ---- notes: «أجّل» on a review task sends it back to the notes (still needing review) instead of leaving a stray task;
#      «مراجعة النهارده» twice doesn't make two tasks; any note can become a task («حوّلها لتاسك») and the note is marked done.
rep('''  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;
    const on=t.planDate&&t.planDate<=today()||t.planDate>today();''', '''  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;
    const on=t.planDate&&t.planDate<=today()||t.planDate>today();
    if(on&&t.noteId&&t.noteKind!=="task"&&t.status!=="done"&&notes.some(n=>n.id===t.noteId)){
      (async()=>{try{await col.doc(t.id).delete();tasks=tasks.filter(x=>x.id!==t.id);await writeNote(t.noteId,{resolved:false,resolvedAt:null});render();toast("رجعت للنوتس")}catch(_){toast("ماتأجلتش، جرّب تاني")}})();return}''')
rep('''  const nt=e.target.closest("[data-ntoday]");if(nt){const n=notes.find(x=>x.id===nt.dataset.ntoday);if(!n)return;''', '''  const nt=e.target.closest("[data-ntoday]");if(nt){const n=notes.find(x=>x.id===nt.dataset.ntoday);if(!n)return;
    const had=tasks.find(t=>t.noteId===n.id&&t.status!=="done");if(had){await write(had.id,{planDate:today()});toast("اتحطت في خطة النهارده");return}''')
rep('''        <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`;''', '''        ${!n.resolved?`<button class="mini" type="button" data-ntask="${n.id}">حوّلها لتاسك</button>`:""}
        <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`;''')
rep('''function openEditor(t){
  editing=t||null;''', '''let fromNote=null;
document.addEventListener("click",e=>{const b=e.target.closest("[data-ntask]");if(!b)return;const n=notes.find(x=>x.id===b.dataset.ntask);if(!n)return;
  openEditor(null);fromNote=n.id;$("#ed-title").textContent="تاسك من نوت";
  $("#f-title").value=n.text.replace(/\\s+/g," ").slice(0,160);if(n.area&&AREA[n.area])$("#f-area").value=n.area;fillKinds("");
  $("#f-notes").value=n.text.length>160?n.text:"";$("#notes-wrap").open=n.text.length>160;$("#f-today").checked=false;});
function openEditor(t){
  editing=t||null;fromNote=null;''')
rep('''    const id="t"+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
    closeEditor();await write(id,data,true);''', '''    const id="t"+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
    const nid=fromNote;if(nid){data.noteId=nid;data.noteKind="task"}
    closeEditor();await write(id,data,true);if(nid)await writeNote(nid,{review:false,resolved:true,resolvedAt:Date.now(),taskId:id});''')

rep('''${n.resolved?`<span>اتراجع</span>`:""}''', '''${n.resolved?`<span>${n.taskId?"اتحولت لتاسك":"اتراجع"}</span>`:""}''')

# ---- notes, simpler: a note is open or finished. Open notes on top, each with «اعملها تاسك», «خلصت»، «امسح».
#      finished ones (and ones that became a task) fold away under «خلصت» and can come back. No more review/مراجعة words.
rep('''  }else if(view==="notes"){''', '''  }else if(view==="notes"){v.innerHTML=notesView();
  }else if(view==="notes-old"){''')
rep('''function section(title,list,opts,emptyMsg){''', '''function notesView(){
  const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,n])=>`<option value="${k}">${n}</option>`).join("");
  const by=(a,b)=>(b.createdAt||0)-(a.createdAt||0);
  const open=notes.filter(n=>!n.resolved).sort(by), closed=notes.filter(n=>n.resolved).sort((a,b)=>(b.resolvedAt||b.createdAt||0)-(a.resolvedAt||a.createdAt||0)).slice(0,60);
  const card=n=>`<article class="note-card">
      <div class="note-top"><span class="by ${n.by==="claude"?"claude":""}">${n.by==="claude"?"كلود":"أنا"}</span><span>${esc(fmtShort(n.d||""))}</span>${n.area?`<span>${esc(AREA[n.area]||"")}</span>`:""}${n.resolved?`<span>${n.taskId||tasks.some(t=>t.noteId===n.id&&t.noteKind==="task")?"اتعملت تاسك":"خلصت"}</span>`:""}</div>
      <div class="note-text">${esc(n.text)}</div>
      <div class="note-actions">${n.resolved?`<button class="mini" type="button" data-nreopen="${n.id}">رجّعها</button>`
        :`<button class="mini" type="button" data-ntask="${n.id}">اعملها تاسك</button><button class="mini" type="button" data-nresolve="${n.id}">خلصت</button>`}
        <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`;
  const shut=!folded.has("notes-done-open");
  return `<form class="compose" id="note-form">
      <textarea id="n-text" maxlength="2000" placeholder="اكتب أي حاجة عايز ترجعلها، فكرة أو حاجة تقراها أو تعملها بعدين" aria-label="نوت جديدة"></textarea>
      <div class="compose-row"><select id="n-area" aria-label="القسم">${areaOpts}</select><span style="flex:1"></span><button class="btn primary" type="submit">احفظ النوت</button></div></form>
    <section class="section"><h2>النوتس<small>${open.length}</small></h2>${open.length?open.map(card).join(""):`<div class="empty">مفيش نوتس مفتوحة.</div>`}</section>
    ${closed.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="notes-done-open" aria-expanded="${!shut}">${ARR}خلصت</button><small>${closed.length}</small></h2>${shut?"":closed.map(card).join("")}</section>`:""}`;
}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-nreopen]");if(!b)return;await writeNote(b.dataset.nreopen,{resolved:false,resolvedAt:null});toast("رجعت للنوتس")});
function section(title,list,opts,emptyMsg){''')
rep('''review:$("#n-review").checked,resolved:false''', '''review:false,resolved:false''')
rep('''    const pendingReview=notes.filter(n=>n.review&&!n.resolved).length;''', '''    const pendingReview=notes.filter(n=>n.by==="claude"&&!n.resolved).length;''')
rep('''عندك ${pendingReview} حاجة محتاجة مراجعة في النوتس</button>''', '''كلود كاتبلك ${pendingReview===1?"نوت":pendingReview+" نوتس"} في النوتس</button>''')
rep('''if(nr){await writeNote(nr.dataset.nresolve,{resolved:true,resolvedAt:Date.now()});toast("تمام");return}''', '''if(nr){await writeNote(nr.dataset.nresolve,{resolved:true,resolvedAt:Date.now()});toast("اتنقلت لـ«خلصت»");return}''')

# ---- clients, re-thought:
#  - tasks typed in the quick box under «شغل» pick up the client when its name is in the text («فيديو يبادر» → يبادر)
#  - clients with open work (or an unfinished package) on top; the rest fold into one short list
#  - one «تعديل» per card (rename = fixes every task, package or per-job) instead of three buttons and a repeated sentence
#  - each card shows this month's focus time; a finished package offers «باكدج جديدة»; a task can be left out of the package count
rep('''    const names=clientNames().sort((a,b)=>clientStats(b).open.length-clientStats(a).open.length||a.localeCompare(b,"ar"));
    v.innerHTML=(names.length?names.map(clientCard).join(""):''', '''    const names=clientNames();
    v.innerHTML=(names.length?clientsList(names):''')
rep('''    pkg={target:c.target,since,done:done.filter(t=>t.kind!=="leads"&&(!since||(t.doneDate||"")>=since)).length}}''',
    '''    pkg={target:c.target,since,done:done.filter(t=>t.kind!=="leads"&&!t.noPkg&&(!since||(t.doneDate||"")>=since)).length}}''')
rep('''function section(title,list,opts,emptyMsg){''', '''function clientMonthMin(n){const m=today().slice(0,8)+"01";return sessions.filter(s=>cname(s.client)===n&&s.date>=m).reduce((a,s)=>a+(s.min||0),0)}
function clientLast(n){let d="";tasks.forEach(t=>{if(cname(t.client)!==n)return;const x=t.status==="done"?t.doneDate:ymd(new Date(t.createdAt||0));if(x&&x>d)d=x});
  sessions.forEach(s=>{if(cname(s.client)===n&&s.date>d)d=s.date});return d}
function findClient(text){const t=" "+String(text).toLowerCase()+" ";return clientNames().sort((a,b)=>b.length-a.length).find(n=>n.length>1&&t.includes(n.toLowerCase()))||""}
function clientsList(names){
  const rows=names.map(n=>({n,...clientStats(n)}));
  const busy=rows.filter(r=>r.open.length||(r.pkg&&r.pkg.done<r.pkg.target)).sort((a,b)=>b.open.length-a.open.length||a.n.localeCompare(b.n,"ar"));
  const idle=rows.filter(r=>!busy.includes(r)).map(r=>({...r,last:clientLast(r.n)})).sort((a,b)=>(b.last||"").localeCompare(a.last||""));
  const shut=!folded.has("cl-idle-open");
  return busy.map(r=>clientCard2(r.n)).join("")+(busy.length?"":`<div class="empty" style="padding-top:16px">مفيش شغل مفتوح لأي عميل دلوقتي.</div>`)+
    (idle.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="cl-idle-open" aria-expanded="${!shut}">${ARR}مفيش ليهم شغل مفتوح</button><small>${idle.length}</small></h2>
      ${shut?"":idle.map(r=>clOpen===r.n?clientCard2(r.n):`<button type="button" class="cl-line" data-clopen="${esc(r.n)}"><b>${esc(r.n)}</b><span>${r.done.length} خلص${r.last?` · آخر شغل ${esc(dayName(r.last))}`:""}${r.pkg?` · باكدج ${r.pkg.done}/${r.pkg.target}`:""}</span></button>`).join("")}</section>`:"");
}
let clOpen=null;
function clientCard2(name){
  const {c,open,done,pkg}=clientStats(name);const mm=clientMonthMin(name);const shutC=folded.has("cl:"+name)&&clEdit!==name;
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const sub=[`${open.length} مفتوح`,`${done.length} خلص`,mm?`⏱ ${fmtMin(mm)} الشهر ده`:""].filter(Boolean).join(" · ");
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?`<b>الباكدج خلصت.</b> <button class="mini" type="button" data-clrenew="${esc(name)}">ابدأ باكدج جديدة</button>`:`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · من ${esc(fmtDay(pkg.since))}`:""}</div>`:"";
  const mode=clEdit===name?(clMode||(pkg?"package":"single")):"";
  const form=clEdit===name?`<form class="cl-form" data-clsave2="${esc(name)}">
      <label style="flex:1 1 160px">الاسم<input id="cl-name" maxlength="60" value="${esc(name)}" required></label>
      <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-clmode="single" aria-pressed="${mode==="single"}">بالقطعة</button><button type="button" class="chip" data-clmode="package" aria-pressed="${mode==="package"}">باكدج</button></div>
      ${mode==="package"?`<label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${pkg?pkg.target:""}" required></label>
      <label>من يوم<input id="cl-since" type="date" value="${esc(pkg&&pkg.since?pkg.since:today().slice(0,8)+"01")}"></label>`:""}
      <button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2><button type="button" class="fold" data-fold="cl:${esc(name)}" aria-expanded="${!shutC}">${ARR}${esc(name)}</button></h2><span class="cl-tools">${clEdit===name?"":`<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك</button><button class="mini" type="button" data-cledit="${esc(name)}">تعديل</button>`}</span></div>
    <div class="note">${sub}${pkg?"":" · بالقطعة"}</div>
    ${shutC?"":pkgHtml+form}
    ${open.length&&!shutC?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true})).join("")}</div>`:""}
  </article>`;
}
let clMode="";
document.addEventListener("click",async e=>{
  const o=e.target.closest("[data-clopen]");if(o){clOpen=o.dataset.clopen;render();return}
  const ed=e.target.closest("[data-cledit]");if(ed){clEdit=ed.dataset.cledit;clMode="";render();const el=$("#cl-name");el&&el.focus();return}
  const md=e.target.closest("[data-clmode]");if(md){clMode=md.dataset.clmode;const keep=$("#cl-name").value;render();$("#cl-name").value=keep;return}
  const rn=e.target.closest("[data-clrenew]");if(rn){if(await writeClient(rn.dataset.clrenew,{since:today()}))toast("باكدج جديدة من النهارده");return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.clsave2)return;e.preventDefault();
  const old=f.dataset.clsave2, nw=cname($("#cl-name").value);if(!nw)return;
  const pkgOn=!!$("#cl-target");
  const data=pkgOn?{mode:"package",target:parseInt($("#cl-target").value,10)||null,since:$("#cl-since").value||""}:{mode:"single",target:null,since:""};
  if(pkgOn&&!(data.target>0))return;
  if(nw!==old){
    for(const t of tasks.filter(x=>cname(x.client)===old))await write(t.id,{client:nw});
    for(const x of sessions.filter(x=>cname(x.client)===old))try{await sesCol.doc(x.id).update({client:nw})}catch(_){}
    const oc=clients.find(x=>cname(x.name)===old), nc=clients.find(x=>cname(x.name)===nw);
    if(oc&&!nc){try{await clientsCol.doc(oc.id).update({name:nw})}catch(_){}}else if(oc&&nc){try{await clientsCol.doc(oc.id).delete()}catch(_){}}
  }
  if(await writeClient(nw,data)){clEdit=null;clMode="";if(clOpen===old)clOpen=nw;toast(nw!==old?`اتغير لـ«${nw}» في كل التسكات`:"اتحفظ");render()}
});
function section(title,list,opts,emptyMsg){''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.cl-tools{display:flex;gap:6px}
.cl-line{all:unset;cursor:pointer;display:flex;justify-content:space-between;gap:10px;padding:11px 16px;border-top:1px solid var(--line);font-size:14px}
.cl-line span{color:var(--muted);font-size:13px}.cl-line:hover{background:var(--paper)}.cl-line:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}''')
rep('''  if(e.target.closest("[data-clcancel]")){clEdit=null;render();return}''','''  if(e.target.closest("[data-clcancel]")){clEdit=null;clMode="";render();return}''')
# quick box: client from the text
rep('''  await write("t"+sid(),{title,area:$("#qa-area").value,kind:"",pri:"blue",client:"",''', '''  await write("t"+sid(),{title,area:$("#qa-area").value,kind:"",pri:"blue",client:$("#qa-area").value==="work"?findClient(title):"",''')
# editor: leave a task out of a package count
rep('''<span class="note" id="client-info" style="font-size:12.5px"></span>''', '''<span class="note" id="client-info" style="font-size:12.5px"></span><label class="note" id="nopkg-wrap" hidden style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="f-nopkg" style="width:auto"> مش محسوب من الباكدج (ميتنج، مراجعة…)</label>''')
rep('''function clientInfo(){const el=$("#client-info");const n=cname($("#f-client").value);''', '''function clientInfo(){const el=$("#client-info");const n=cname($("#f-client").value);
  {const s0=n&&$("#f-area").value==="work"?clientStats(n):null;$("#nopkg-wrap").hidden=!(s0&&s0.pkg)}''')
rep('''  $("#f-client").value=t?.client||"";''', '''  $("#f-client").value=t?.client||"";$("#f-nopkg").checked=!!t?.noPkg;''')
rep('''due:$("#f-due").value,notes:''', '''noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,due:$("#f-due").value,notes:''')

# ---- 5. a subtask can become a main task from its editor («خليه تاسك أساسي»): same as the resolver's split
rep('''    <div class="note parent-of" id="ed-parent" hidden></div>''', '''    <div class="ed-par" id="ed-par-row" hidden><div class="note parent-of" id="ed-parent" hidden></div><button class="mini" type="button" id="ed-promote">خليه تاسك أساسي</button></div>''')
rep('''  $("#ed-parent").hidden=!par;$("#ed-parent").textContent=par?`↳ تحت: ${par.title}`:"";''', '''  $("#ed-parent").hidden=!par;$("#ed-parent").textContent=par?`↳ تحت: ${par.title}`:"";$("#ed-par-row").hidden=!par;''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.ed-par{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}''')
rep('''function section(title,list,opts,emptyMsg){''', '''document.addEventListener("click",async e=>{if(e.target.id!=="ed-promote"||!editing)return;
  const s=editing,p=parentOf(s);if(!p)return;closeEditor();
  if(await write(s.id,{parentId:"",splitFrom:p.id,notes:[s.notes,`كان تاسك فرعي تحت: ${p.title}`].filter(Boolean).join("\\n")})){toast("بقى تاسك أساسي");await syncParent(p.id);render()}});
function section(title,list,opts,emptyMsg){''')

# ---- 6. courses: a study task can be a course → chapters → lessons (task.course = {chapters:[{id,t,lessons:[{id,t,done,doneDate}]}]}).
#      the row shows «12/30 درس»; open it to tick lessons per chapter and add chapters (name + number of lessons).
rep('''      <div class="field" id="kind-field"><label for="f-kind">النوع</label><select id="f-kind"></select></div>
    </div>''', '''      <div class="field" id="kind-field"><label for="f-kind">النوع</label><select id="f-kind"></select></div>
    </div>
    <label class="note" id="course-wrap" hidden style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="f-course" style="width:auto"> ده كورس (فصول ودروس)</label>''')
rep('''function clientInfo(){const el=$("#client-info");''', '''function courseBox(){const w=$("#course-wrap");if(w)w.hidden=$("#f-area").value!=="study"||!!parentOf(editing)}
function clientInfo(){courseBox();const el=$("#client-info");''')
rep('''  $("#f-client").value=t?.client||"";''', '''  $("#f-client").value=t?.client||"";$("#f-course").checked=!!t?.course;''')
rep('''noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,''', '''noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,...(!$("#course-wrap").hidden&&$("#f-course").checked?{course:(editing&&editing.course)||{chapters:[]}}:(editing&&editing.course&&!courseCount(editing.course)[1]?{course:null}:{})),''')
rep('''  if(subs.length){const d=subs.filter(s=>s.status==="done").length;''', '''  if(t.course){const [d,n]=courseCount(t.course);
    meta.push(`<button type="button" class="subprog" data-expand="c:${t.id}" aria-expanded="${expanded.has("c:"+t.id)}"><span class="track"><span class="fill" style="width:${n?d/n*100:0}%"></span></span>${n?`${d}/${n} درس`:"ضيف الفصول"}</button>`)}
  if(subs.length){const d=subs.filter(s=>s.status==="done").length;''')
rep('''${!parent&&expanded.has(t.id)?subsBlock(t,subs):""}</div>`;''', '''${!parent&&expanded.has(t.id)?subsBlock(t,subs):""}${t.course&&expanded.has("c:"+t.id)?courseBlock(t):""}</div>`;''')
rep('''function section(title,list,opts,emptyMsg){''', '''const courseCount=c=>{let d=0,n=0;(c&&c.chapters||[]).forEach(ch=>(ch.lessons||[]).forEach(l=>{n++;if(l.done)d++}));return [d,n]};
function courseBlock(t){const chs=t.course.chapters||[];const [d,n]=courseCount(t.course);
  return `<div class="course">${chs.map((ch,ci)=>{const ld=ch.lessons.filter(l=>l.done).length;
    return `<div class="chap"><div class="chap-h"><b>${esc(ch.t)}</b><span>${ld}/${ch.lessons.length}</span>
      <button class="mini" type="button" data-lesadd="${t.id}|${ch.id}">+ درس</button><button class="mini danger" type="button" data-chdel="${t.id}|${ch.id}">امسح</button></div>
      <div class="lessons">${ch.lessons.map((l,li)=>`<button type="button" class="les ${l.done?"on":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="${!!l.done}" title="${esc(l.t)}">${li+1}</button>`).join("")}</div></div>`}).join("")}
    ${n&&d===n&&t.status!=="done"?`<div class="next"><b>كل الدروس خلصت.</b> <button class="mini" type="button" data-toggle="${t.id}">علّم الكورس خلص</button></div>`:""}
    <form class="inline" data-chadd="${t.id}"><input id="chname-${t.id}" placeholder="اسم الفصل، مثلاً: الفصل ${chs.length+1}" maxlength="80" aria-label="اسم الفصل"><input id="chn-${t.id}" type="number" min="1" max="200" placeholder="كام درس" aria-label="عدد الدروس" style="width:6.5em;flex:0 0 auto"><button class="btn" type="submit">+ فصل</button></form></div>`}
async function setCourse(id,fn){const t=tasks.find(x=>x.id===id);if(!t||!t.course)return;const c=JSON.parse(JSON.stringify(t.course));fn(c);await write(id,{course:c});render()}
document.addEventListener("click",async e=>{
  const l=e.target.closest("[data-les]");if(l){const [tid,cid,lid]=l.dataset.les.split("|");
    await setCourse(tid,c=>{const x=c.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);x.done=!x.done;x.doneDate=x.done?today():null});return}
  const a=e.target.closest("[data-lesadd]");if(a){const [tid,cid]=a.dataset.lesadd.split("|");
    await setCourse(tid,c=>{const h=c.chapters.find(x=>x.id===cid);h.lessons.push({id:"l"+sid(),t:"درس "+(h.lessons.length+1),done:false,doneDate:null})});return}
  const dl=e.target.closest("[data-chdel]");if(dl){if(dl.dataset.sure!=="1"){dl.dataset.sure="1";dl.textContent="متأكد؟";setTimeout(()=>{dl.dataset.sure="";dl.textContent="امسح"},2500);return}
    const [tid,cid]=dl.dataset.chdel.split("|");await setCourse(tid,c=>{c.chapters=c.chapters.filter(x=>x.id!==cid)});return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.chadd)return;e.preventDefault();const id=f.dataset.chadd;
  const t=tasks.find(x=>x.id===id);const name=$("#chname-"+id).value.trim()||("الفصل "+(((t.course||{}).chapters||[]).length+1));const n=parseInt($("#chn-"+id).value,10);
  if(!(n>=1&&n<=200)){toast("اكتب عدد الدروس");$("#chn-"+id).focus();return}
  await setCourse(id,c=>{c.chapters.push({id:"ch"+sid(),t:name,lessons:[...Array(n)].map((_,i)=>({id:"l"+sid()+i,t:"درس "+(i+1),done:false,doneDate:null}))})});
  const el=$("#chname-"+id);if(el)el.focus()});
function section(title,list,opts,emptyMsg){''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.course{grid-column:1/-1;display:flex;flex-direction:column;gap:10px;margin-inline-start:32px;padding:6px 0 4px 0;padding-inline-start:12px;border-inline-start:2px solid var(--line)}
.chap-h{display:flex;align-items:center;gap:8px;font-size:14px}.chap-h span{color:var(--muted);font-size:12.5px;flex:1}
.lessons{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.les{all:unset;cursor:pointer;min-width:30px;height:30px;padding:0 4px;box-sizing:border-box;display:grid;place-items:center;border-radius:8px;border:1px solid var(--line);font-size:13px;font-variant-numeric:tabular-nums;color:var(--ink)}
.les.on{background:var(--done);border-color:var(--done);color:var(--sheet)}.les:focus-visible{box-shadow:0 0 0 2px var(--accent)}''')
rep('''$("#f-area").addEventListener("change",()=>fillKinds(""));''', '''$("#f-area").addEventListener("change",()=>{fillKinds("");courseBox()});''')

# ---- 7 + 8. trash and settings.
#  deleting a task (with its subtasks) or a note puts it in «المحذوفات» (collection trash) for 7 days; after that it goes by itself.
#  «الإعدادات» (gear in the header): sections & kinds names, routine items, the timer, calendar, deleted items, GitHub.
rep('''    <div class="counts" id="counts"></div>
  </header>''', '''    <div class="counts" id="counts"></div>
    <button type="button" class="ai-fab" id="ai-fab" aria-label="المساعد" title="المساعد"><span aria-hidden="true">✦</span><span class="lbl"> المساعد</span></button>
    <button type="button" class="gear" id="open-settings" aria-label="الإعدادات" title="الإعدادات"><svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"/><path fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg></button>
  </header>''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.gear{all:unset;cursor:pointer;width:36px;height:36px;display:grid;place-items:center;border-radius:999px;border:1px solid var(--line);color:var(--muted);background:var(--sheet)}
.gear:hover,.gear[aria-pressed="true"]{color:var(--ink);background:var(--paper)}.gear:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.sets{padding:4px 16px 16px;display:flex;flex-direction:column;gap:10px}
.sets .srow{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.sets input[type=text]{font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:7px 10px;flex:1 1 140px;min-width:0}
.sets .kinds{display:flex;flex-wrap:wrap;gap:6px;padding-inline-start:12px}
.sets .kinds input[type=text]{flex:0 1 130px;font-size:13.5px;padding:5px 8px}
.sets .k{display:inline-flex;align-items:center;gap:4px}
.sets .k.off input[type=text]{opacity:.45;text-decoration:line-through}
.sets .x{all:unset;cursor:pointer;width:26px;height:26px;display:grid;place-items:center;border-radius:6px;color:var(--muted)}
.sets .x:hover{background:var(--paper);color:var(--ink)}
.sets .lab{font-size:13px;color:var(--muted)}
.area-ed{display:flex;flex-direction:column;gap:6px;padding-bottom:8px;border-bottom:1px dashed var(--line)}
.del-ask{background:var(--paper);border-radius:8px;padding:8px;font-size:13.5px}.del-ask select{font:inherit;font-size:13.5px}
.trash-row{display:flex;align-items:center;gap:10px;padding:10px 16px;border-top:1px solid var(--line);font-size:14px}
.trash-row .tt{flex:1;min-width:0}.trash-row small{display:block;color:var(--muted);font-size:12px}''')
rep('''function section(title,list,opts,emptyMsg){''', '''/* ---- trash ---- */
let trash=[], trashCol=null;
async function toTrash(kind,item,subs){if(!trashCol||!item)return;const {id,...data}=item;
  try{await trashCol.doc("x"+sid()).set({kind,id,data,subs:(subs||[]).map(({id,...d})=>({id,data:d})),title:kind==="note"?item.text:item.title,deletedAt:Date.now()})}catch(_){}}
async function restoreTrash(xid){const x=trash.find(y=>y.id===xid);if(!x)return;
  try{if(x.kind==="note")await notesCol.doc(x.oid).set(x.data);
    else{await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data)}
    await trashCol.doc(xid).delete();toast("رجع ✓")}catch(_){toast("مارجعش، جرّب تاني")}}
const WEEK=7*864e5;
/* ---- settings ---- */
let areaCfg=null, setDraft=null;
async function saveSets(){const d=setDraft;if(!d)return;
    const list=d.list.map(([k,n])=>[k,(n||"").trim()||(BASE_AREAS.find(x=>x[0]===k)||[,"قسم"])[1]]);const names=Object.fromEntries(list);
    const kinds={};Object.keys(d.kinds).forEach(k=>{kinds[k]=d.kinds[k].map(([kk,nn])=>[kk,(nn||"").trim()]).filter(x=>x[1])});
    const items=d.routine.map(i=>({id:i.id,t:(i.t||"").trim()})).filter(i=>i.t);
    if(!items.length){toast("الروتين لازم يبقى فيه عنصر واحد على الأقل");return}
    try{await db.collection("config").doc("areas").set({list,names,kinds,hidden:d.hidden});await db.collection("config").doc("routine").set({items});
      const mv=d.moves;d.moves={};for(const t of tasks.filter(t=>mv[t.area]))await write(t.id,{area:mv[t.area],kind:""});
      areaCfg={list,names,kinds,hidden:d.hidden};applyAreaCfg();routineItems=items;renderChips&&renderChips();toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}}
let setsT=null;const queueSave=()=>{clearTimeout(setsT);setsT=setTimeout(saveSets,350)};
document.addEventListener("change",e=>{const t=e.target;if(view==="settings"&&setDraft&&(t.dataset.sname!==undefined||t.dataset.skind||t.dataset.srt!==undefined))queueSave()});

const BASE_AREAS=AREAS.map(a=>a.slice()), BASE_KINDS=JSON.parse(JSON.stringify(KINDS));
let KHIDE=new Set();
function applyAreaCfg(){const c=areaCfg||{};
  const list=Array.isArray(c.list)&&c.list.length?c.list:BASE_AREAS.map(a=>[a[0],(c.names&&c.names[a[0]])||a[1]]);
  AREAS.length=0;Object.keys(AREA).forEach(k=>delete AREA[k]);
  list.forEach(([k,n])=>{AREAS.push([k,n]);AREA[k]=n;if(!KINDS[k])KINDS[k]=[]});
  Object.keys(KINDS).forEach(k=>{const l=(c.kinds&&c.kinds[k])||BASE_KINDS[k]||[];KINDS[k].length=0;l.forEach(x=>KINDS[k].push([x[0],x[1]]))});
  KHIDE=new Set(c.hidden||[]);
  const fa=document.getElementById("f-area");if(fa){const v=fa.value;fa.innerHTML=AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");if(AREA[v])fa.value=v}}
function settingsView(){
  if(!setDraft)setDraft={list:AREAS.map(a=>[a[0],a[1]]),kinds:JSON.parse(JSON.stringify(KINDS)),hidden:[...KHIDE],routine:routineItems.map(i=>({...i})),moves:{},ask:-1};
  const d=setDraft;
  const FIXED={work:"«شغل» بيتقسم بالعميل، ومن غير أنواع.",personal:"«شخصي» بيظهر لوحده تحت تسكات اليوم."};
  const areasHtml=d.list.map(([k,name],i)=>{const n=tasks.filter(t=>t.area===k).length;
    const ask=d.ask===i?`<div class="srow del-ask"><span>فيه ${n} تاسك في القسم ده. انقلهم لـ</span><select id="sa-move">${d.list.filter((_,j)=>j!==i).map(([kk,nn])=>`<option value="${kk}">${esc(nn)}</option>`).join("")}</select><button class="mini danger" type="button" data-sadelok="${i}">انقل وامسح</button><button class="mini" type="button" data-sadelno="1">إلغاء</button></div>`:"";
    return `<div class="area-ed"><div class="srow"><input type="text" data-sname="${i}" value="${esc(name)}" aria-label="اسم القسم" maxlength="30">
      <button type="button" class="x" data-saup="${i}" aria-label="لفوق" ${i?"":"disabled"}>↑</button>
      ${FIXED[k]?"":`<button type="button" class="mini danger" data-sadel="${i}">امسح القسم</button>`}</div>${ask}
    ${k==="work"?`<div class="kinds"><span class="lab">${FIXED.work}</span></div>`:`<div class="kinds">${FIXED[k]?`<span class="lab" style="flex-basis:100%">${FIXED[k]}</span>`:""}${(d.kinds[k]||[]).map(([kk,nn],j)=>{const off=d.hidden.includes(k+":"+kk);
      return `<span class="k ${off?"off":""}"><input type="text" data-skind="${k}|${j}" value="${esc(nn)}" aria-label="اسم النوع" maxlength="24"><button type="button" class="x" data-shide="${k}:${kk}" title="${off?"رجّعه":"خبّيه"}" aria-label="${off?"رجّع النوع":"خبّي النوع"}">${off?"رجّع":"خبّي"}</button></span>`}).join("")}
      <button type="button" class="mini" data-skadd="${k}">+ نوع</button></div>`}</div>`}).join("")+`<div class="srow"><button type="button" class="mini" data-saadd="1">+ قسم جديد</button></div>`;
  const rtHtml=d.routine.map((it,i)=>`<div class="srow"><input type="text" data-srt="${i}" value="${esc(it.t)}" aria-label="عنصر الروتين" maxlength="40">
      <button type="button" class="x" data-srtup="${i}" aria-label="لفوق" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-srtdel="${i}" aria-label="شيله">×</button></div>`).join("");
  const now=Date.now();
  const tr=trash.slice().sort((a,b)=>b.deletedAt-a.deletedAt);
  focusView();const pomoBox=pomoSetHtml.replace(/<details class="fset" id="fset-box"[^>]*>/,'<details class="fset" id="fset-box" open>').replace("<summary>الإعدادات</summary>","<summary>التايمر</summary>");
  return `<section class="section"><h2>الأقسام وأنواعها</h2><div class="sets">${areasHtml}
      <div class="note">أي تعديل بيتحفظ لوحده. الأنواع اللي بتخبّيها مش بتظهر في التسكات الجديدة، والتسكات القديمة بتفضل زي ما هي.</div></div></section>
    <section class="section"><h2>الروتين الثابت</h2><div class="sets">${rtHtml}<div class="srow"><button type="button" class="mini" data-srtadd="1">+ عنصر</button></div></div></section>

    <section class="section">${pomoBox}</section>
    <section class="section"><h2>الكالندر</h2><div class="sets"><div class="srow"><span style="flex:1">${calCfg?"متربط ✓ الميتنجات بتتضاف لوحدها.":"مش متربط. الميتنجات بتفتح الكالندر متكتبة."}</span><button class="mini" type="button" data-calsetup="1">${calCfg?"عدّل":"اربط"}</button></div></div></section>
    <section class="section"><h2>المحذوفات<small>${tr.length}</small></h2>
      <div class="note" style="padding:0 16px 8px">أي حاجة بتمسحها بتفضل هنا أسبوع، وبعدها بتتمسح لوحدها.</div>
      ${tr.length?tr.map(x=>{const left=Math.max(1,Math.ceil((x.deletedAt+WEEK-now)/864e5));return `<div class="trash-row"><span class="tt">${esc(clip(x.title||"",70))}<small>${x.kind==="note"?"نوت":"تاسك"}${(x.subs||[]).length?` ومعاه ${x.subs.length} فرعي`:""} · هيتمسح خالص بعد ${left===1?"يوم":left+" أيام"}</small></span><button class="mini" type="button" data-restore="${x.id}">رجّعه</button></div>`}).join(""):`<div class="empty">مفيش حاجة ممسوحة.</div>`}</section>
    <section class="section"><h2>GitHub</h2><div class="sets"><div class="srow"><span style="flex:1">الداتا بتتحفظ في ريبو daftar-malek-data.</span><button class="mini" type="button" data-ghset="1">الاتصال بـ GitHub</button></div></div></section>`;
}
document.addEventListener("input",e=>{if(!setDraft)return;const t=e.target;
  if(t.dataset.sname!==undefined)setDraft.list[+t.dataset.sname][1]=t.value;
  if(t.dataset.skind){const [k,i]=t.dataset.skind.split("|");setDraft.kinds[k][+i][1]=t.value}
  if(t.dataset.srt)setDraft.routine[+t.dataset.srt].t=t.value});
document.addEventListener("click",async e=>{
  if(e.target.closest("#open-settings")){view=view==="settings"?"today":"settings";setDraft=null;setTabs();render();scrollTo(0,0);return}
  if(view!=="settings")return;const b=e.target.closest("button");if(!b)return;const d=setDraft;
  if(b.dataset.saadd){const k="a"+sid().slice(-6);d.list.push([k,"قسم جديد"]);d.kinds[k]=[];render();queueSave();const ins=document.querySelectorAll("[data-sname]");const l=ins[ins.length-1];if(l){l.focus();l.select()}return}
  if(b.dataset.saup){const i=+b.dataset.saup;if(i>0){[d.list[i-1],d.list[i]]=[d.list[i],d.list[i-1]];d.ask=-1;render()}return}
  if(b.dataset.sadel){const i=+b.dataset.sadel,k=d.list[i][0];if(tasks.some(t=>t.area===k)){d.ask=i;render();return}d.list.splice(i,1);d.ask=-1;render();queueSave();return}
  if(b.dataset.sadelno){d.ask=-1;render();return}
  if(b.dataset.sadelok){const i=+b.dataset.sadelok,k=d.list[i][0],to=$("#sa-move").value;d.moves[k]=to;Object.keys(d.moves).forEach(x=>{if(d.moves[x]===k)d.moves[x]=to});d.list.splice(i,1);d.ask=-1;render();queueSave();toast("القسم اتمسح وتسكاته اتنقلت");return}
  if(b.dataset.skadd){const k=b.dataset.skadd;(d.kinds[k]=d.kinds[k]||[]).push(["k"+sid().slice(-5),"نوع جديد"]);render();queueSave();const ins=document.querySelectorAll(`[data-skind^="${k}|"]`);const l=ins[ins.length-1];if(l){l.focus();l.select()}return}
  if(b.dataset.shide){const v=b.dataset.shide;d.hidden=d.hidden.includes(v)?d.hidden.filter(x=>x!==v):[...d.hidden,v];render();queueSave();return}
  if(b.dataset.srtadd){d.routine.push({id:"r"+sid().slice(-6),t:""});render();const ins=document.querySelectorAll("[data-srt]");ins[ins.length-1].focus();return}
  if(b.dataset.srtup){const i=+b.dataset.srtup;if(i>0){[d.routine[i-1],d.routine[i]]=[d.routine[i],d.routine[i-1]];render()}return}
  if(b.dataset.srtdel){d.routine.splice(+b.dataset.srtdel,1);render();queueSave();return}
  if(b.dataset.sreset){setDraft=null;render();toast("اترجعت زي ما كانت");return}
  if(b.dataset.restore){restoreTrash(b.dataset.restore);return}
  if(b.dataset.ghset){const g=$("#gh-settings");if(g)g.click();return}
});
function section(title,list,opts,emptyMsg){''')
rep('''  }else if(view==="calendar"){''', '''  }else if(view==="settings"){
    v.innerHTML=settingsView();
  }else if(view==="calendar"){''')
rep('''function setTabs(){document.querySelectorAll("#tabs button").forEach(b=>b.setAttribute("aria-selected",b.dataset.view===view))}''',
    '''function setTabs(){document.querySelectorAll("#tabs button").forEach(b=>b.setAttribute("aria-selected",b.dataset.view===view));const g=document.getElementById("open-settings");if(g)g.setAttribute("aria-pressed",view==="settings")}''')
# kinds the user hid don't show in the editor (but an old task keeps its own)
rep('''function fillKinds(keep){const a=$("#f-area").value;const ks=KINDS[a]||[];''', '''function fillKinds(keep){const a=$("#f-area").value;const ks=(KINDS[a]||[]).filter(k=>!KHIDE.has(a+":"+k[0])||k[0]===keep);''')
# timer settings live in الإعدادات; the focus tab keeps a link
rep('''  const settings=`<details class="fset" id="fset-box"''', '''  const settings=pomoSetHtml=`<details class="fset" id="fset-box"''')
rep('''let fsetOpen=false;''', '''let fsetOpen=false, pomoSetHtml="";''')
rep('''<kbd>S</kbd> خلّصت</div></div>${settings}</section>`''', '''<kbd>S</kbd> خلّصت</div></div><div class="flinks" style="padding:0 16px 12px"><button type="button" data-goto-set="1">إعدادات التايمر</button></div></section>`''')
rep('''document.addEventListener("toggle",e=>{if(e.target.id==="fset-box")fsetOpen=e.target.open},true);''', '''document.addEventListener("toggle",e=>{if(e.target.id==="fset-box")fsetOpen=e.target.open},true);
document.addEventListener("click",e=>{if(e.target.closest("[data-goto-set]")){view="settings";setDraft=null;setTabs();render();setTimeout(()=>{const f=document.getElementById("fset-box");if(f)f.scrollIntoView({block:"start"})},0)}});''')
# deletes go to the trash
rep('''  const id=editing.id, pid=editing.parentId;closeEditor();''', '''  const id=editing.id, pid=editing.parentId, gone=tasks.find(x=>x.id===id);closeEditor();await toTrash("task",gone,subs);''')
rep('''tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح");''', '''tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح، تقدر ترجّعه من الإعدادات لمدة أسبوع");''')
rep('''    try{await notesCol.doc(nd.dataset.ndel).delete()}catch(_){toast("ماتمسحش")}}''', '''    await toTrash("note",notes.find(x=>x.id===nd.dataset.ndel),[]);
    try{await notesCol.doc(nd.dataset.ndel).delete();toast("اتمسحت، تقدر ترجّعها من الإعدادات لمدة أسبوع")}catch(_){toast("ماتمسحش")}}''')
# subscribe: trash (+ purge after 7 days) and config/areas
rep('''  db.doc("config/routine").onSnapshot(''', '''  trashCol=db.collection("trash");const purged=new Set();
  trashCol.onSnapshot(snap=>{trash=snap.docs.map(d=>{const x=d.data();return {...x,oid:x.id,id:d.id}});
    trash.filter(x=>Date.now()-(x.deletedAt||0)>WEEK&&!purged.has(x.id)).forEach(x=>{purged.add(x.id);trashCol.doc(x.id).delete().catch(()=>{})});trash=trash.filter(x=>!purged.has(x.id));
    if(view==="settings")render()},()=>{});
  db.doc("config/areas").onSnapshot(d=>{areaCfg=d.exists?d.data():null;applyAreaCfg();if(view!=="settings"||!setDraft)render()},()=>{});
  db.doc("config/routine").onSnapshot(''')

# ---- 9. tab icon: a small notebook with a tick (blue; the trial copy is orange so the two tabs can't be mixed up)
import re as _re
_ico = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="6" y="4" width="52" height="56" rx="12" fill="#2747A0"/>'
        '<rect x="14" y="4" width="4" height="56" fill="#1B3478"/><path d="M27 33l7 7 14-15" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/></svg>')
_uri = "data:image/svg+xml," + _ico.replace("#", "%23").replace('"', "'").replace("<", "%3C").replace(">", "%3E")
src = _re.sub(r"(<title>[^<]*</title>)", lambda m: m.group(1) + '\n<link rel="icon" href="' + _uri + '">', src, count=1)

# meetings: strip on today, alert banner, data
rep('''    v.innerHTML=`<section class="section"><h2>الروتين الثابت<small>''', '''    v.innerHTML=meetStrip()+`<section class="section"><h2>الروتين الثابت<small>''')
rep('''  <main id="view" class="sheet">''', '''  <div class="meet-alert" id="meet-alert" hidden role="alert"></div>
  <main id="view" class="sheet">''')
rep('''  notesCol=db.collection("notes");''', '''  meetCol=db.collection("meetings");
  meetCol.onSnapshot(snap=>{meetings=snap.docs.map(d=>({id:d.id,...d.data()}));meetAlerts();if(view==="today"&&!meetEdit)render()},()=>{});
  notesCol=db.collection("notes");''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.meets h2{padding-bottom:4px}
.meet{display:flex;align-items:center;gap:6px;padding:2px 10px 2px 16px;border-top:1px solid var(--line)}
.meet-b{all:unset;cursor:pointer;flex:1;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;padding:10px 0;min-width:0}
.meet-t{font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}.meet-n{flex:1;min-width:8em}.meet-w{color:var(--muted);font-size:12.5px;white-space:nowrap}
.meet.soon .meet-t,.meet.soon .meet-w{color:var(--accent)}
.meet .x,.meet-alert .x{all:unset;cursor:pointer;width:28px;height:28px;display:grid;place-items:center;border-radius:6px;color:var(--muted)}
.meet .x:hover{background:var(--paper)}
.meet-ed{padding:8px 16px;flex-wrap:wrap}.meet-ed input[type=date],.meet-ed input[type=time]{flex:0 0 auto}
.meet-alert{display:flex;align-items:center;gap:10px;justify-content:space-between;background:var(--accent);color:var(--sheet);border-radius:10px;padding:10px 14px;margin:0 0 10px;font-weight:500}
.meet-alert[hidden]{display:none}.meet-alert .x{color:var(--sheet)}
.fbig.over,#pomo-t{direction:ltr;unicode-bidi:isolate}.fcard .fbig.over{color:var(--done)}''')

# ---- UX pass (20 Oct): less on screen, nothing that wraps badly on a phone
#  header: title + (sync, gear) on one line, the two counts under it; «اتحفظ» shows for a moment then hides
#  tabs: all six fit on a phone; the toolbar (+ تاسك جديد) only on «التسكات», no colour legend
#  النهارده: meetings → note from Claude (own line) → routine → «تسكات اليوم» with the quick box inside it and «انسخ للورقة» in its header
#  task rows: buttons stay at the end of the row on a phone (stacked), ▶ without the number on small screens
rep('''      ${pendingReview?`<button type="button" class="hint" data-goto="notes">كلود كاتبلك ${pendingReview===1?"نوت":pendingReview+" نوتس"} في النوتس</button>`:""}</section>`+
      quickAdd()+section("تسكات اليوم",plan,{timer:true},todayList.length?"مفيش غير الشخصي النهارده.":"مفيش تسكات لليوم. اكتب تاسك فوق، أو افتح «التسكات» ودوس «+ النهارده» على اللي هتعمله.")+''',
'''      </section>`+
      section(`<span class="h-t">تسكات اليوم<button type="button" class="h-link" data-paper="1">انسخ للورقة</button></span>`,plan,{timer:true},todayList.length?"مفيش غير الشخصي النهارده.":"مفيش تسكات لليوم. اكتب فوق واضغط Enter، أو افتح «التسكات» ودوس «+ النهارده».").replace("</h2>","</h2>"+quickAdd().replace('<section class="section">','').replace(/<\\/section>$/,""))+''')
rep('''    v.innerHTML=meetStrip()+`<section class="section"><h2>الروتين الثابت<small>''', '''    v.innerHTML=meetStrip()+(pendingReview?`<button type="button" class="hint hint-top" data-goto="notes">كلود كاتبلك ${pendingReview===1?"نوت":pendingReview+" نوتس"} في النوتس ←</button>`:"")+`<section class="section"><h2>الروتين الثابت<small>''')
rep('''    <button class="btn primary" type="submit">أضف</button></form><div class="qa-meet" id="qa-meet" ${parseMeet(qaState.t)?"":"hidden"}>${meetPreview()}</div></section>`;''', '''    <button class="btn primary" type="submit">أضف</button><button class="btn" type="button" data-qamore="1" title="افتح التاسك بكل التفاصيل">تفاصيل</button></form><div class="qa-meet" id="qa-meet" ${parseMeet(qaState.t)?"":"hidden"}>${meetPreview()}</div></section>`;''')
rep('''<input id="qa-title" maxlength="160" placeholder="تاسك جديد للنهارده… اكتب واضغط Enter" aria-label="تاسك جديد للنهارده">''', '''<input id="qa-title" maxlength="160" placeholder="تاسك جديد، أو «ميتنج مع … بكره الساعة 5»" aria-label="تاسك جديد للنهارده" value="${esc(qaState.t)}">''')
rep('''function section(title,list,opts,emptyMsg){''', '''document.addEventListener("click",e=>{
  if(e.target.closest("[data-paper]")){$("#paper-btn").click();return}
  if(e.target.closest("[data-qamore]")){const t=$("#qa-title").value.trim(),a=$("#qa-area").value;openEditor(null);$("#f-title").value=t;$("#f-area").value=a;fillKinds("");if(a==="work")$("#f-client").value=findClient(t);clientInfo();$("#f-today").checked=true;$("#qa-title").value="";qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;return}
});
function section(title,list,opts,emptyMsg){''')
rep('''>${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play+pset.focus}</button>''', '''>${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play+`<span class="pn">${pset.focus}</span>`}</button>''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.wrap>header{display:flex;flex-wrap:wrap;align-items:center;gap:8px 10px}
.wrap>header>div:first-child{flex:1 1 auto;min-width:0}
.wrap>header #sync{order:1}.wrap>header .gear{order:2}
.wrap>header .counts{order:3;flex-basis:100%}
.wrap .foot{display:none}
.wrap .legend{display:none}
.h-t{display:inline-flex;align-items:center;gap:10px;flex-wrap:wrap}
.h-link{all:unset;cursor:pointer;font-family:var(--f-body);font-size:12.5px;font-weight:400;color:var(--accent);padding:2px 8px;border-radius:6px;border:1px solid var(--line)}
.h-link:hover{background:var(--paper)}.h-link:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.section .quick{padding:2px 16px 12px!important}
.hint.hint-top{display:block;width:100%;text-align:start;margin:0}
.sets .kinds .x{width:auto;padding:0 6px;font-size:12px}
.wrap .dnav{display:flex;width:max-content;max-width:calc(100% - 32px);margin:0 auto 12px;padding:0;gap:0;border:1px solid var(--line);border-radius:10px;overflow:hidden;align-items:stretch}
.wrap .dnav>button{all:unset;cursor:pointer;width:40px;display:grid;place-items:center;font-size:18px;color:var(--ink);border-radius:0}
.wrap .dnav>button:hover:not([disabled]),.wrap .dnav .dlab>button:hover{background:var(--paper)}
.wrap .dnav>button[disabled]{color:var(--line);cursor:default}
.wrap .dnav .dlab{position:relative;display:flex;min-width:0;flex:0 1 auto;border-inline:1px solid var(--line)}
.wrap .dnav .dlab>button{all:unset;cursor:pointer;padding:7px 16px;font-weight:600;min-width:8em;text-align:center;white-space:nowrap}
.wrap .dnav .car{color:var(--muted);font-size:11px;margin-inline-start:4px}
.wrap .dnav>button:focus-visible,.wrap .dnav .dlab>button:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
@media (max-width:480px){
  .tabs{overflow:visible}
  .tabs button{flex:1 1 0!important;min-width:0;padding:8px 1px!important;font-size:13px!important;letter-spacing:-.2px}
  .task>.tools{grid-column:auto!important;flex-direction:column;align-items:stretch;gap:6px}
  .task>.tools .mini{justify-content:center}
  .pn{display:none}
  .section .quick select{flex:1 1 auto}
}''')

# ---- recurring tasks: task.repeat = {days:[0..6]} (getDay: 0 = الحد). The task stays open as a template;
#      on its days it shows in «تسكات اليوم»; ticking it saves a done copy for today (repeatOf = template id) and hides it till its next day.
#      «أجّل» on a recurring task skips today only (skip = date). Unticking today's copy brings it back.
rep('''const inToday=t=>isOpen(t)&&t.planDate&&t.planDate<=today();''', '''const DOW=["الحد","الاتنين","التلات","الأربع","الخميس","الجمعة","السبت"];
const repDue=t=>!!(t.repeat&&(t.repeat.days||[]).includes(new Date().getDay()));
const inToday=t=>isOpen(t)&&(t.repeat?(t.lastDone!==today()&&t.skip!==today()&&(repDue(t)||(t.planDate&&t.planDate<=today()))):(t.planDate&&t.planDate<=today()));
const repText=r=>{const d=(r&&r.days)||[];if(d.length===7)return "كل يوم";return "كل "+[6,0,1,2,3,4,5].filter(x=>d.includes(x)).map(x=>DOW[x]).join(" و")};''')
rep('''async function toggleTask(t){
  const done=t.status!=="done";''', '''async function toggleTask(t){
  if(t.repeat&&t.status!=="done"){const {id,repeat,lastDone,skip,...rest}=t;const cid="t"+sid();
    await write(cid,{...rest,planDate:"",status:"done",doneDate:today(),doneAt:Date.now(),repeatOf:t.id},true);
    await write(t.id,{lastDone:today(),planDate:""});toast(`خلص النهارده، وراجع ${repText(t.repeat)}`);render();return}
  if(t.repeatOf&&t.status==="done"){const tpl=tasks.find(x=>x.id===t.repeatOf);
    try{await col.doc(t.id).delete();tasks=tasks.filter(x=>x.id!==t.id)}catch(_){toast("مارجعش");return}
    if(tpl&&tpl.lastDone===t.doneDate)await write(tpl.id,{lastDone:""});render();return}
  const done=t.status!=="done";''')
# row: tag + plan button for recurring
rep('''  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(t.planDate))}</span>`);
  const fm=focusOf(t);''', '''  if(late&&!t.repeat)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(t.planDate))}</span>`);
  if(t.repeat&&!done)meta.push(`<span class="tag rep">↻ ${esc(repText(t.repeat))}</span>`);
  const fm=focusOf(t);''')
rep('''  const planBtn=(!done&&showPlan)?`<button class="mini ${planned||late?"on":""}" data-plan="${t.id}" type="button">${planned||late?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`:"";''',
    '''  const onT=t.repeat?inToday(t):(planned||late);
  const planBtn=(!done&&showPlan)?`<button class="mini ${onT?"on":""}" data-plan="${t.id}" type="button">${onT?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`:"";''')
rep('''  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;''', '''  if(pl){const t=tasks.find(x=>x.id===pl.dataset.plan);if(!t)return;
    if(t.repeat){if(inToday(t)){write(t.id,{skip:today(),planDate:""});toast("اتشال النهارده بس، وراجع في يومه")}else{write(t.id,{skip:"",planDate:today()});toast("اتحط في خطة النهارده")}return}''')
# editor
rep('''    <div class="field"><span class="lab">الأولوية</span><div class="pris" id="f-pri"></div></div>''', '''    <div class="field"><span class="lab">الأولوية</span><div class="pris" id="f-pri"></div></div>
    <div class="field" id="rep-field"><span class="lab">بيتكرر</span><div class="chips rep-chips" id="f-rep" role="group" aria-label="بيتكرر"></div></div>''')
rep('''function openEditor(t){
  editing=t||null;fromNote=null;''', '''let edRep=[];
function paintRep(){const all=edRep.length===7;
  $("#f-rep").innerHTML=`<button type="button" class="chip" data-rp="none" aria-pressed="${!edRep.length}">لأ</button><button type="button" class="chip" data-rp="all" aria-pressed="${all}">كل يوم</button>`+
    [6,0,1,2,3,4,5].map(d=>`<button type="button" class="chip" data-rp="${d}" aria-pressed="${!all&&edRep.includes(d)}">${DOW[d]}</button>`).join("")}
document.addEventListener("click",e=>{const b=e.target.closest("[data-rp]");if(!b)return;const v=b.dataset.rp;
  if(v==="none")edRep=[];else if(v==="all")edRep=edRep.length===7?[]:[0,1,2,3,4,5,6];else{const d=+v;if(edRep.length===7)edRep=[d];else edRep=edRep.includes(d)?edRep.filter(x=>x!==d):[...edRep,d]}
  paintRep()});
function openEditor(t){
  editing=t||null;fromNote=null;''')
rep('''  edPri=t?.pri||"blue";paintPri();''', '''  edPri=t?.pri||"blue";paintPri();edRep=t&&t.repeat?[...(t.repeat.days||[])]:[];paintRep();
  $("#rep-field").hidden=!!(t&&(t.parentId||subsOf(t.id).length||t.status==="done"||t.repeatOf));''')
rep('''noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,''', '''noPkg:!$("#nopkg-wrap").hidden&&$("#f-nopkg").checked,...($("#rep-field").hidden?{}:edRep.length?{repeat:{days:edRep.slice().sort()}}:(editing&&editing.repeat?{repeat:null}:{})),''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.tag.rep{color:var(--accent)}
.rep-chips{flex-wrap:wrap;overflow:visible}
.rep-chips .chip[aria-pressed="true"]{background:var(--accent-soft);color:var(--accent);border-color:var(--accent)}''')

# ---- المساعد (free AI that plans/splits/organises like Claude in the tracking chat): js/ai.js, a ✦ button, a side panel,
#      «✦ قسّمه» in the task editor, and a row in الإعدادات. Proposals are applied only after Malek ticks «طبّق».
AIJS = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "js", "ai.js"), encoding="utf8").read()
rep('''function section(title,list,opts,emptyMsg){''', AIJS + '''
function section(title,list,opts,emptyMsg){''')
rep('''  <div class="meet-alert" id="meet-alert" hidden role="alert"></div>''', '''  <div class="meet-alert" id="meet-alert" hidden role="alert"></div>
  <div class="ai-ov" id="ai-ov" hidden><aside class="ai-panel" role="dialog" aria-label="المساعد"><div class="ai-head"><b>✦ المساعد</b><span class="note">بيقترح، وانت اللي بتوافق</span><button type="button" class="x" data-aiclose="1" aria-label="اقفل">×</button></div><div class="ai-panel-in" id="ai-panel-in"></div></aside></div>''')
rep('''<button class="btn" type="button" id="ed-subs" hidden>+ تسكات فرعية</button>''', '''<button class="btn" type="button" id="ed-subs" hidden>+ تسكات فرعية</button><button class="btn" type="button" id="ed-ai" hidden>✦ قسّمه</button>''')
rep('''  $("#ed-pomo").hidden=!t||t.status==="done";''', '''  $("#ed-pomo").hidden=!t||t.status==="done";$("#ed-ai").hidden=!t||!!t.parentId||t.status==="done"||!!t.repeatOf;''')
rep('''    <section class="section"><h2>الكالندر</h2>''', '''    <section class="section"><h2>المساعد</h2><div class="sets"><div class="srow"><span style="flex:1">${aiCfg&&aiCfg.key?`متربط ✓ (${esc(AI_PROV[aiCfg.prov]?.name||"")} · ${esc(aiCfg.model||"")})`:"مش متربط. محتاج مفتاح مجاني مرة واحدة."}</span><button class="mini" type="button" data-aisetopen="1">${aiCfg&&aiCfg.key?"عدّل":"اربط"}</button></div></div></section>
    <section class="section"><h2>الكالندر</h2>''')
rep('''.section.folded{padding-bottom:4px}''', '''.section.folded{padding-bottom:4px}
.ai-fab{order:2;height:36px;border:0;border-radius:999px;padding:0 14px;background:var(--accent);color:var(--sheet);font:inherit;font-weight:600;font-size:14px;cursor:pointer;display:inline-flex;align-items:center;gap:2px}
.ai-fab:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
body.ai-on .ai-fab{opacity:.5}
.ai-ov{position:fixed;inset:0;z-index:40;background:rgba(10,14,22,.35);display:flex;justify-content:flex-start}
.ai-ov[hidden]{display:none}
.ai-panel{width:min(440px,100%);height:100%;background:var(--sheet);border-inline-end:1px solid var(--line);display:flex;flex-direction:column;box-shadow:0 0 40px rgba(0,0,0,.2)}
.ai-head{display:flex;align-items:center;gap:10px;padding:14px 16px;border-bottom:1px solid var(--line)}.ai-head b{font-size:17px}.ai-head .note{flex:1}
.ai-head .x{all:unset;cursor:pointer;width:32px;height:32px;display:grid;place-items:center;border-radius:8px;font-size:20px;color:var(--muted)}.ai-head .x:hover{background:var(--paper)}
.ai-panel-in{flex:1;min-height:0;display:flex;flex-direction:column}
.ai-msgs{flex:1;overflow-y:auto;padding:12px 16px;display:flex;flex-direction:column;gap:10px}
.ai-m{max-width:92%;padding:9px 12px;border-radius:12px;font-size:14.5px;line-height:1.6;white-space:pre-wrap}
.ai-m.me{align-self:flex-start;background:var(--accent);color:var(--sheet);border-end-start-radius:4px}
.ai-m.bot{align-self:flex-end;background:var(--paper);border:1px solid var(--line);border-end-end-radius:4px;white-space:normal}
.ai-wait{color:var(--muted)}
.ai-acts{display:flex;flex-direction:column;gap:6px;margin-top:8px;padding-top:8px;border-top:1px dashed var(--line)}
.ai-act{display:flex;gap:8px;align-items:flex-start;font-size:13.5px;cursor:pointer}.ai-act input{margin-top:4px}.ai-act.done{color:var(--muted)}
.ai-acts .btn{align-self:flex-start;margin-top:4px}
.ai-chips{display:flex;gap:6px;flex-wrap:wrap;padding:8px 16px;border-top:1px solid var(--line)}
.ai-in{display:flex;gap:8px;padding:8px 16px 6px;align-items:flex-end}
.ai-in textarea{flex:1;font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:8px 10px;resize:none;min-height:42px;max-height:140px}
.ai-foot{display:flex;justify-content:space-between;padding:4px 16px 12px}
.ai-foot button{border:0;background:none;color:var(--muted);font:inherit;font-size:12.5px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.ai-body{padding:14px 16px;overflow-y:auto}
.ai-setup{display:flex;flex-direction:column;gap:10px}
.ai-setup label{display:flex;flex-direction:column;gap:4px;font-size:13px;color:var(--muted)}
.ai-setup input,.ai-setup select{font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:8px 10px;direction:ltr;text-align:left}
.ai-setup .err{color:var(--red);font-size:14px}.ai-setup a{color:var(--accent)}
@media (max-width:480px){.ai-fab{width:36px;padding:0;justify-content:center;font-size:16px}.ai-fab .lbl{display:none}}''')
rep('''  if(b.dataset.restore){restoreTrash(b.dataset.restore);return}''', '''  if(b.dataset.restore){restoreTrash(b.dataset.restore);return}
  if(b.dataset.aisetopen){openAi();aiShowSet=!!(aiCfg&&aiCfg.key);paintAi();return}''')

# ---- UX round 2: undo after ticking / deleting, «!» for red in the quick box, N to jump to the quick box,
#      meetings on the paper copy, room under the last row for the ✦ button
rep('''function toast(m){const t=$("#toast");t.textContent=m;t.hidden=false;clearTimeout(toast._t);toast._t=setTimeout(()=>t.hidden=true,2200)}''',
'''function toast(m,undo){const t=$("#toast");t.textContent=m;if(undo){const b=document.createElement("button");b.type="button";b.className="toast-undo";b.textContent="رجوع";b.onclick=()=>{t.hidden=true;undo()};t.append(" ",b)}
  t.hidden=false;clearTimeout(toast._t);toast._t=setTimeout(()=>t.hidden=true,undo?5000:2200)}''')
rep('''  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;toggleTask(t);return}''',
'''  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;const wasOpen=t.status!=="done",rep=!!t.repeat,id=t.id;
    (async()=>{await toggleTask(t);if(!wasOpen)return;
      if(rep){const c=tasks.filter(x=>x.repeatOf===id&&x.doneDate===today()).pop();if(c)toast("خلص ✓",()=>{const cc=tasks.find(x=>x.id===c.id);if(cc)toggleTask(cc)})}
      else{const x=tasks.find(y=>y.id===id);if(x&&x.status==="done")toast(`خلص «${clip(x.title,30)}» ✓`,()=>{const y=tasks.find(z=>z.id===id);if(y&&y.status==="done")toggleTask(y)})}})();return}''')
rep('''tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح، تقدر ترجّعه من الإعدادات لمدة أسبوع");''',
'''tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح",()=>{const tr=trash.filter(x=>x.kind==="task"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];if(tr)restoreTrash(tr.id)});''')
rep('''  const inp=$("#qa-title");const title=inp.value.trim();if(!title)return;inp.value="";''','''  const inp=$("#qa-title");let title=inp.value.trim();if(!title)return;inp.value="";
  let qaPri="blue";if(/^!+\\s*/.test(title)&&!parseMeet(title)){qaPri="red";title=title.replace(/^!+\\s*/,"");if(!title)return}''')
rep('''  await write("t"+sid(),{title,area:$("#qa-area").value,kind:"",pri:"blue",''','''  await write("t"+sid(),{title,area:$("#qa-area").value,kind:"",pri:qaPri,''')
rep('''document.addEventListener("click",e=>{
  if(e.target.closest("[data-paper]")){''','''document.addEventListener("keydown",e=>{if(e.key!=="n"&&e.key!=="N"&&e.key!=="ى")return;if(e.ctrlKey||e.metaKey||e.altKey)return;const a=document.activeElement;
  if(a&&(a.tagName==="INPUT"||a.tagName==="TEXTAREA"||a.tagName==="SELECT"||a.isContentEditable))return;if(!$("#overlay").hidden||aiOpen)return;
  e.preventDefault();if(view!=="today"){view="today";setTabs();render()}const q=$("#qa-title");if(q){q.focus();q.scrollIntoView({block:"center"})}});
document.addEventListener("click",e=>{
  if(e.target.closest("[data-paper]")){''')
rep('''  const lines=[`خطة ${fmtDay(today())}`,"","الروتين:",...routineItems.map(i=>i.t),""];''','''  const lines=[`خطة ${fmtDay(today())}`,"","الروتين:",...routineItems.map(i=>i.t),""];
  const mt=upcoming().filter(m=>m.date===today());if(mt.length)lines.push("ميتنجات:",...mt.map(m=>`${fmtTime(m.time)} ${m.title}`),"");''')
rep('''.section.folded{padding-bottom:4px}''','''.section.folded{padding-bottom:4px}
.toast-undo{all:unset;cursor:pointer;margin-inline-start:10px;font-weight:600;text-decoration:underline;text-underline-offset:3px}
.toast{display:flex;align-items:center;gap:4px}
body{padding-bottom:24px}''')
rep('''<input id="qa-title" maxlength="160" placeholder="تاسك جديد، أو «ميتنج مع … بكره الساعة 5»"''','''<input id="qa-title" maxlength="160" placeholder="تاسك جديد (ابدأ بـ ! لو مهم)، أو «ميتنج مع … بكره 5»"''')

open(sys.argv[2], "w", encoding="utf8").write(src); print("ok")
