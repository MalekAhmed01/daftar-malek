import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---------- styles ----------
rep('''@media (prefers-reduced-motion:reduce){.task{transition:none}}''', '''@media (prefers-reduced-motion:reduce){.task{transition:none}}
.pomo{position:fixed;left:0;right:0;bottom:0;z-index:15;background:var(--ink);color:var(--sheet);
  padding:10px max(16px,env(safe-area-inset-right,0px)) calc(10px + env(safe-area-inset-bottom,0px)) max(16px,env(safe-area-inset-left,0px))}
.pomo-in{max-width:760px;margin:0 auto;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.pomo-t{font-weight:600;font-size:26px;font-variant-numeric:tabular-nums;line-height:1;min-width:76px}
.pomo-what{flex:1 1 140px;min-width:0;font-size:14px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pomo-what small{display:block;opacity:.7;font-size:12px}
.pomo .btn{background:transparent;color:var(--sheet);border-color:color-mix(in srgb,var(--sheet) 40%,transparent);font-size:14px;padding:5px 12px}
.pomo .btn.primary{background:var(--sheet);color:var(--ink);border-color:var(--sheet)}
body.has-pomo{padding-bottom:110px}
.pomo-go{font-size:12px}
.fcard{padding:4px 16px 18px;display:flex;flex-direction:column;align-items:center;gap:12px;text-align:center}
.fbig{font-size:64px;font-weight:600;line-height:1;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.fbig.paused{opacity:.45}
.fsub{color:var(--muted);font-size:14px}
.frow-btns{display:flex;gap:8px;flex-wrap:wrap;justify-content:center}
.fpick{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;width:100%}
.fpick select,.fset input,.fman select,.fman input,.ses input{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:7px 9px}
.fpick select{flex:1 1 220px;max-width:420px;min-width:0}
.fcycle{display:flex;gap:6px;align-items:center;color:var(--muted);font-size:12.5px}
.fcycle i{width:9px;height:9px;border-radius:50%;background:var(--line);display:inline-block}
.fcycle i.on{background:var(--done)}
.fset{padding:0 16px 14px}
.fset summary{cursor:pointer;color:var(--accent);font-size:13.5px}
.fset .grid{display:flex;flex-wrap:wrap;gap:10px 14px;margin-top:10px;align-items:flex-end}
.fset label{display:flex;flex-direction:column;gap:3px;font-size:12.5px;color:var(--muted)}
.fset input[type=number]{width:76px}
.ses{display:grid;grid-template-columns:auto 1fr auto auto;gap:10px;align-items:center;padding:8px 16px;border-top:1px solid var(--line);font-size:14px}
.ses time{color:var(--muted);font-variant-numeric:tabular-nums;font-size:12.5px}
.ses .st{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ses input{width:64px;padding:4px 6px}
.fman{display:flex;gap:6px;flex-wrap:wrap;padding:10px 16px 16px;border-top:1px solid var(--line);align-items:center}
.fman select{flex:1 1 180px;min-width:0}
.fman input{width:76px}
.frow{display:grid;grid-template-columns:110px 1fr auto;gap:10px;align-items:center;font-size:14px}
.fcard.m-focus .fbig{color:var(--red)}
.fcard.m-break .fbig{color:var(--done)}
.fstatus{font-weight:600;font-size:16px}
.flinks{display:flex;gap:18px;justify-content:center}
.flinks button{border:0;background:none;color:var(--muted);font:inherit;font-size:13px;cursor:pointer;padding:2px;text-decoration:underline;text-underline-offset:3px}
.flinks button:hover{color:var(--ink)}
.fkeys{display:none;color:var(--muted);font-size:12px}
@media (hover:hover){.fkeys{display:block}}
.fkeys kbd{font:inherit;border:1px solid var(--line);border-radius:5px;padding:0 5px;background:var(--paper)}
.fset input[type=range]{width:140px;padding:0}
@media (max-width:480px){.task>.tools{grid-column:2/-1;justify-content:flex-start}.quick input{flex:1 1 100%}.tabs button{padding:8px 11px;font-size:14px}}
.frow b{font-weight:500;font-variant-numeric:tabular-nums;font-size:13px;color:var(--muted)}''')

# ---------- markup ----------
rep('''<div class="toast" id="toast" hidden></div>''', '''<div class="pomo" id="pomo" hidden role="status" aria-live="polite"><div class="pomo-in" id="pomo-in"></div></div>
<div class="toast" id="toast" hidden></div>''')
rep('''    <button role="tab" data-view="today" aria-selected="true">النهارده</button>''',
    '''    <button role="tab" data-view="today" aria-selected="true">النهارده</button>
    <button role="tab" data-view="focus" aria-selected="false">تركيز</button>''')
rep('''["today","all","clients","notes","week"]''', '''["today","focus","all","clients","notes","week"]''')
rep('''if(tb){view=tb.dataset.view;setTabs();render();''', '''if(tb){view=tb.dataset.view;setTabs();render();paintPomo();''')

# ---------- rows: start button on today's rows, focus time on any row ----------
rep('''function row(t,{showPlan=true,noArea=false,noClient=false}={}){''', '''function row(t,{showPlan=true,noArea=false,noClient=false,timer=false}={}){''')
rep('''    ${planBtn||"<span></span>"}''', '''    ${timer&&!done?`<div class="tools"><button class="mini pomo-go" type="button" data-pomo="${t.id}" aria-label="ابدأ بومودورو على ${esc(t.title)}">▶ ${pset.focus}</button>${planBtn}</div>`:(planBtn||"<span></span>")}''')
rep('''  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(t.planDate))}</span>`);
  const planned=t.planDate&&t.planDate>=today();''', '''  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(t.planDate))}</span>`);
  const fm=focusOf(t);if(fm)meta.push(`<span class="tag" title="وقت التركيز">⏱ ${fmtMin(fm)}</span>`);
  const planned=t.planDate&&t.planDate>=today();''')
rep('''section("خطة النهارده",plan,{},''', '''section("خطة النهارده",plan,{timer:true},''')
rep('''(mine.length?section("شخصي",mine,{},""):"")''', '''(mine.length?section("شخصي",mine,{timer:true},""):"")''')
rep('''<button class="btn" type="button" id="ed-subs" hidden>+ تسكات فرعية</button>''',
    '''<button class="btn" type="button" id="ed-subs" hidden>+ تسكات فرعية</button><button class="btn" type="button" id="ed-pomo" hidden>▶ بومودورو</button>''')
rep('''  $("#ed-delete").hidden=!t;''', '''  $("#ed-pomo").hidden=!t||t.status==="done";
  $("#ed-delete").hidden=!t;''')
rep('''$("#ed-cancel").addEventListener("click",closeEditor);''', '''$("#ed-cancel").addEventListener("click",closeEditor);
$("#ed-pomo").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(id)startPomo(id)});''')

# ---------- week chart: switch between tasks done and focus time ----------
rep('''function trendChart(){''', '''function trendChips(){return `<span class="chips" style="padding:0">${[["tasks","التسكات"],["focus","وقت التركيز"]].map(([k,n])=>`<button type="button" class="chip" data-trend="${k}" aria-pressed="${trendMode===k}">${n}</button>`).join("")}</span>`}
function trendChart(toggle){''')
rep('''<h2>التطور<small>آخر 14 يوم</small></h2>''', '''<h2>التطور${toggle?trendChips():"<small>آخر 14 يوم</small>"}</h2>''')
rep('''    v.innerHTML=trendChart()+''', '''    v.innerHTML=(trendMode==="focus"?focusChart(true):trendChart(true))+''')

# ---------- focus view ----------
rep('''  }else if(view==="week"){''', '''  }else if(view==="focus"){
    v.innerHTML=focusView();
  }else if(view==="week"){''')

rep('''const fmtShort=s=>''', r'''/* ===== pomodoro =====
   sessions: one db document per logged block of focus (task, minutes, day) — the source for every total.
   the running timer lives in this browser (localStorage), settings live in the db. */
let sessions=[], sesCol=null, setCol=null, trendMode="tasks";
try{trendMode=localStorage.getItem("trendMode")||"tasks"}catch(_){}
let pset={focus:25,brk:5,long:15,every:4,auto:false,autoFocus:false,vol:80};
let fmode="focus";
const fmtMin=m=>m<60?`${m} د`:`${Math.floor(m/60)} س${m%60?` ${m%60} د`:""}`;
const shortMin=m=>m<60?String(m):`${Math.floor(m/60)}:${String(m%60).padStart(2,"0")}`;
const daysAgo=n=>ymd(new Date(Date.now()-n*864e5));
function focusOf(t){const ids=new Set([t.id]);if(!t.parentId)subsOf(t.id).forEach(s=>ids.add(s.id));return sessions.reduce((a,s)=>a+(ids.has(s.taskId)?(s.min||0):0),0)}
const sumMin=list=>list.reduce((a,s)=>a+(s.min||0),0);
let pomo=null, pomoTick=null, audioCtx=null, cycle=0, fsTask="", maTask="";
try{pomo=JSON.parse(localStorage.getItem("pomo")||"null");cycle=+(localStorage.getItem("pomoCycle")||0)}catch(_){}
const savePomo=()=>{try{pomo?localStorage.setItem("pomo",JSON.stringify(pomo)):localStorage.removeItem("pomo");localStorage.setItem("pomoCycle",String(cycle))}catch(_){}};
const leftMs=()=>pomo.start+pomo.len+(pomo.pausedMs||0)-(pomo.pausedAt||Date.now());
const doneMin=()=>Math.max(0,Math.floor(((pomo.pausedAt||Date.now())-pomo.start-(pomo.pausedMs||0))/60000));
const clock=ms=>{const s=Math.max(0,Math.ceil(ms/1000));return `${Math.floor(s/60)}:${String(s%60).padStart(2,"0")}`};
function beep(){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();
  [0,.35,.7].forEach(s=>{const o=audioCtx.createOscillator(),g=audioCtx.createGain();o.frequency.value=880;g.gain.value=.2*(pset.vol??80)/100;o.connect(g);g.connect(audioCtx.destination);o.start(audioCtx.currentTime+s);o.stop(audioCtx.currentTime+s+.18)})}catch(_){}}
async function addSession(taskId,min,date){
  if(!sesCol){toast("الحفظ مش متاح هنا");return false}
  if(!(min>=1))return false;
  const t=tasks.find(x=>x.id===taskId);
  const d={taskId,title:t?t.title:"",area:t?t.area:"",client:t?(t.client||""):"",min:Math.round(min),date:date||today(),at:Date.now()};
  try{await sesCol.doc("f"+sid()).set(d);return true}catch(e){toast("ماتسجلش، جرّب تاني");return false}
}
function unlockAudio(){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();audioCtx.resume&&audioCtx.resume()}catch(_){}}
async function startPomo(id){
  const t=tasks.find(x=>x.id===id);if(!t)return;unlockAudio();
  if(pomo&&pomo.kind==="focus"&&!pomo.doneAt)await stopPomo(true);
  pomo={id,title:t.title,kind:"focus",start:Date.now(),len:pset.focus*60000};savePomo();paintPomo();render();
}
async function stopPomo(silent){
  if(!pomo)return;
  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin();await addSession(pomo.id,m);if(!silent)toast(m>=1?`اتسجل ${fmtMin(m)}`:"أقل من دقيقة، متسجلش")}
  pomo=null;savePomo();paintPomo();render();
}
function cancelPomo(){pomo=null;savePomo();paintPomo();render();toast("اتلغت من غير تسجيل")}
function pausePomo(){if(!pomo||pomo.pausedAt)return;pomo.pausedAt=Date.now();savePomo();paintPomo();render()}
function resumePomo(){if(!pomo||!pomo.pausedAt)return;pomo.pausedMs=(pomo.pausedMs||0)+Date.now()-pomo.pausedAt;pomo.pausedAt=null;savePomo();paintPomo();render()}
function plusFive(){if(!pomo)return;pomo.len+=5*60000;savePomo();paintPomo();render()}
async function switchTask(id){
  const t=tasks.find(x=>x.id===id);if(!pomo||!t||pomo.id===id)return;
  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin(),left=leftMs();if(m>=1)await addSession(pomo.id,m);
    pomo={id,title:t.title,kind:"focus",start:Date.now(),len:left,pausedAt:pomo.pausedAt?Date.now():null,pausedMs:0};
    savePomo();toast(m>=1?`اتسجل ${fmtMin(m)} على التاسك القديم`:"اتغير التاسك");paintPomo();render()}
}
async function skipPomo(){
  if(!pomo){return}
  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin();if(m>=1)await addSession(pomo.id,m);pomo.doneAt=Date.now();pomo.len=Math.max(1,m)*60000;cycle++;savePomo();
    toast(m>=1?`اتسجل ${fmtMin(m)}`:"اتخطت من غير تسجيل");if(pset.auto){startBreak();return}paintPomo();render();return}
  if(pomo.doneAt){startBreak();return}
  if(pomo.kind==="break"){const id=pomo.id;pomo=null;savePomo();if(pset.autoFocus&&id&&tasks.some(t=>t.id===id&&t.status!=="done")){startPomo(id);return}paintPomo();render()}
}
function startIdleBreak(){unlockAudio();const long=fmode==="long";pomo={id:"",title:"",kind:"break",long,start:Date.now(),len:(long?pset.long:pset.brk)*60000};savePomo();paintPomo();render()}
function startBreak(){const long=cycle>0&&cycle%pset.every===0;
  pomo={id:pomo?pomo.id:"",title:pomo?pomo.title:"",kind:"break",long,start:Date.now(),len:(long?pset.long:pset.brk)*60000};savePomo();paintPomo();render()}
async function finishPomo(){
  if(!pomo||pomo.doneAt)return;
  if(pomo.kind==="focus"){pomo.doneAt=Date.now();cycle++;savePomo();beep();await addSession(pomo.id,Math.round(pomo.len/60000));
    if(pset.auto){startBreak();return}}
  else{beep();const id=pomo.id;pomo=null;savePomo();if(pset.autoFocus&&id&&tasks.some(t=>t.id===id&&t.status!=="done")){startPomo(id);return}}
  paintPomo();render();
}
function paintPomo(){
  const bar=$("#pomo");clearInterval(pomoTick);
  const showBar=!!pomo&&view!=="focus";
  bar.hidden=!showBar;document.body.classList.toggle("has-pomo",showBar);
  if(!pomo)return;
  const inn=$("#pomo-in");
  if(showBar){
    if(pomo.doneAt)inn.innerHTML=`<div class="pomo-what">خلصت جلسة على «${esc(pomo.title)}»<small>اتسجلت على التاسك</small></div>
      <button class="btn primary" type="button" data-pomo-break="1">استراحة</button><button class="btn" type="button" data-pomo-again="1">جلسة كمان</button><button class="btn" type="button" data-pomo-close="1">قفل</button>`;
    else{const brk=pomo.kind==="break";
      inn.innerHTML=`<div class="pomo-t" id="pomo-t"></div><div class="pomo-what">${brk?(pomo.long?"استراحة طويلة":"استراحة"):esc(pomo.title)}<small>${pomo.pausedAt?"واقف مؤقتاً":(brk?"قوم اتحرك شوية":"تركيز")}</small></div>
        ${brk?`<button class="btn" type="button" data-pomo-skip="1">خلّص الاستراحة</button>`:`<button class="btn" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?"▶ كمّل":"⏸ وقفة"}</button><button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button>`}`}
  }
  if(pomo.doneAt)return;
  const tick=()=>{if(!pomo||pomo.doneAt)return;const left=leftMs();if(left<=0&&!pomo.pausedAt){finishPomo();return}
    const txt=clock(left);const a=$("#pomo-t");if(a)a.textContent=txt;const b=$("#f-big");if(b)b.textContent=txt;};
  tick();if(!pomo.pausedAt)pomoTick=setInterval(tick,1000);
}
function taskOptions(sel){
  const open=tasks.filter(t=>t.status!=="done");
  const planned=sortTasks(open.filter(inToday));
  const label=t=>{const p=parentOf(t);return esc(p?`${t.title} ← ${p.title}`:t.title)};
  const opt=t=>`<option value="${t.id}" ${t.id===sel?"selected":""}>${label(t)}</option>`;
  return (planned.length?`<optgroup label="خطة النهارده">${planned.map(opt).join("")}</optgroup>`:"")+
    AREAS.map(([k,n])=>{const g=sortTasks(open.filter(t=>t.area===k&&!inToday(t)));return g.length?`<optgroup label="${n}">${g.map(opt).join("")}</optgroup>`:""}).join("");
}
function focusView(){
  let card;
  if(!pomo){
    const first=tasks.find(t=>t.status!=="done"&&inToday(t))||tasks.find(t=>t.status!=="done");
    if(!fsTask||!tasks.some(t=>t.id===fsTask&&t.status!=="done"))fsTask=first?first.id:"";
    const len=fmode==="focus"?pset.focus:fmode==="long"?pset.long:pset.brk;
    card=`<div class="chips" role="group" aria-label="الوضع">${[["focus","تركيز"],["short","استراحة قصيرة"],["long","استراحة طويلة"]].map(([k,n])=>`<button type="button" class="chip" data-fmode="${k}" aria-pressed="${fmode===k}">${n}</button>`).join("")}</div>
      <div class="fbig">${clock(len*60000)}</div><div class="fstatus">${fmode==="focus"?"حان وقت التركيز!":"وقت الاستراحة"}</div>
      ${fmode!=="focus"?`<div class="frow-btns"><button class="btn primary" type="button" data-fbreak="1">▶ ابدأ الاستراحة</button></div>`
      :fsTask?`<div class="fpick"><select id="fs-task" aria-label="التاسك">${taskOptions(fsTask)}</select></div>
      <div class="frow-btns"><button class="btn primary" type="button" data-fstart="1">▶ ابدأ ${pset.focus} دقيقة</button></div>`
      :`<div class="fsub">مفيش تسكات مفتوحة. ضيف تاسك الأول.</div>`}`;
  }else if(pomo.doneAt){
    const long=cycle%pset.every===0;
    card=`<div class="fbig" style="font-size:40px">خلصت ✓</div><div class="fsub">جلسة ${fmtMin(Math.round(pomo.len/60000))} على «${esc(pomo.title)}» اتسجلت</div>
      <div class="frow-btns"><button class="btn primary" type="button" data-pomo-break="1">${long?"استراحة طويلة":"استراحة"} ${long?pset.long:pset.brk} د</button><button class="btn" type="button" data-pomo-again="1">جلسة كمان</button></div>
      <div class="flinks"><button type="button" data-pomo-close="1">قفل</button></div>`;
  }else if(pomo.kind==="break"){
    card=`<div class="fbig" id="f-big">${clock(leftMs())}</div><div class="fsub">${pomo.long?"استراحة طويلة":"استراحة"}، قوم اتحرك شوية</div>
      <div class="frow-btns"><button class="btn primary" type="button" data-pomo-skip="1">⏭ خلّص الاستراحة</button></div>
      <div class="flinks"><button type="button" data-pomo-plus="1">+5 دقايق</button></div>`;
  }else{
    card=`<div class="fbig ${pomo.pausedAt?"paused":""}" id="f-big">${clock(leftMs())}</div>
      <div class="fstatus">${esc(pomo.title)}</div>
      <div class="fsub">${pomo.pausedAt?"واقف مؤقتاً · ":""}اشتغلت ${fmtMin(doneMin())} لحد دلوقتي</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?"▶ كمّل":"⏸ وقفة"}</button>
        <button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button></div>
      <div class="flinks"><button type="button" data-pomo-plus="1">+5 دقايق</button><button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`;
  }
  const inCycle=cycle%pset.every;
  const dots=`<div class="fcycle" title="بعد ${pset.every} جلسات بتيجي استراحة طويلة">${[...Array(pset.every)].map((_,i)=>`<i class="${i<(pomo&&pomo.doneAt&&inCycle===0&&cycle?pset.every:inCycle)?"on":""}"></i>`).join("")}<span>جلسات قبل الاستراحة الطويلة</span></div>`;
  const settings=`<details class="fset" id="fset-box"${fsetOpen?" open":""}><summary>الإعدادات</summary><div class="grid">
    <label>التركيز (دقيقة)<input id="ps-focus" type="number" min="5" max="180" value="${pset.focus}"></label>
    <label>الاستراحة<input id="ps-brk" type="number" min="1" max="60" value="${pset.brk}"></label>
    <label>الاستراحة الطويلة<input id="ps-long" type="number" min="1" max="90" value="${pset.long}"></label>
    <label>كل كام جلسة<input id="ps-every" type="number" min="2" max="12" value="${pset.every}"></label>
    <label style="flex-direction:row;align-items:center;gap:6px"><input id="ps-auto" type="checkbox" ${pset.auto?"checked":""} style="width:auto"> الاستراحة تبدأ لوحدها</label>
    <label style="flex-direction:row;align-items:center;gap:6px"><input id="ps-autoFocus" type="checkbox" ${pset.autoFocus?"checked":""} style="width:auto"> التركيز يبدأ لوحده بعد الاستراحة</label>
    <label>صوت المنبّه ${pset.vol??80}%<input id="ps-vol" type="range" min="0" max="100" step="10" value="${pset.vol??80}"></label>
    <button class="mini" type="button" data-ptest="1">جرّب الصوت</button></div></details>`;
  const td=sessions.filter(s=>s.date===today()).sort((a,b)=>(b.at||0)-(a.at||0));
  if(!maTask||!tasks.some(t=>t.id===maTask))maTask=fsTask||(pomo&&pomo.id)||"";
  const todayBox=`<section class="section"><h2>النهارده<small>${fmtMin(sumMin(td))}</small></h2>
    ${td.length?td.map(s=>`<div class="ses"><time>${new Date(s.at||Date.now()).toLocaleTimeString("ar-u-nu-latn",{hour:"numeric",minute:"2-digit"})}</time><span class="st" title="${esc(s.title)}">${esc(s.title||"تاسك اتمسح")}</span>
      <input id="ses-${s.id}" type="number" min="1" max="600" value="${s.min}" aria-label="الدقايق" data-sesmin="${s.id}"><button class="x" type="button" data-sesdel="${s.id}" aria-label="امسح الجلسة">×</button></div>`).join("")
      :`<div class="empty">لسه مفيش جلسات النهارده.</div>`}
    <form class="fman" id="f-manual"><span class="note">سجّل وقت بإيدك:</span><select id="ma-task" aria-label="التاسك">${taskOptions(maTask)}</select>
      <input id="ma-min" type="number" min="1" max="600" placeholder="دقايق" aria-label="الدقايق"><button class="btn" type="submit">سجّل</button></form></section>`;
  const mode=pomo?(pomo.kind==="break"?"break":"focus"):(fmode==="focus"?"focus":"break");
  return `<section class="section"><h2>البومودورو</h2><div class="fcard m-${mode}">${card}${dots}<div class="fkeys"><kbd>Space</kbd> ابدأ أو وقفة · <kbd>S</kbd> خلّصت</div></div>${settings}</section>`+todayBox+focusChart(false)+focusBySection();
}
let fsetOpen=false;
function focusChart(toggle){
  const days=[...Array(14)].map((_,i)=>daysAgo(13-i));
  const per=days.map(d=>sumMin(sessions.filter(s=>s.date===d)));
  const max=Math.max(1,...per), top=per.lastIndexOf(Math.max(...per));
  const thisW=per.slice(7).reduce((a,b)=>a+b,0), lastW=per.slice(0,7).reduce((a,b)=>a+b,0), diff=thisW-lastW;
  const verdict=!thisW&&!lastW?"لسه مفيش وقت تركيز متسجل.":diff>0?`أكتر من الأسبوع اللي قبله بـ <b>${fmtMin(diff)}</b>.`:diff<0?`أقل من الأسبوع اللي قبله بـ <b>${fmtMin(-diff)}</b>.`:"نفس الأسبوع اللي قبله.";
  const wd=d=>new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"});
  return `<section class="section"><h2>${toggle?"التطور":"وقت التركيز"}${toggle?trendChips():"<small>آخر 14 يوم</small>"}</h2><div class="trend">
    <div class="trend-sum">آخر 7 أيام <b>${fmtMin(thisW)}</b> تركيز، ${verdict}</div>
    <div class="tb-bars" role="group" aria-label="دقايق التركيز كل يوم آخر 14 يوم">${per.map((c,i)=>{const h=c?Math.max(4,Math.round(c/max*90)):2;return `<div class="tb ${i===13?"now":""} ${(i===13&&c)||(i===top&&c)?"show":""}" role="img" tabindex="0" title="${esc(wd(days[i]))}: ${fmtMin(c)}" aria-label="${esc(wd(days[i]))}: ${fmtMin(c)}"><b style="bottom:${h+4}px">${shortMin(c)}</b><i style="height:${h}px;background:var(--done);${c?"":"opacity:.3"}"></i></div>`}).join("")}</div>
    <div class="tb-days" aria-hidden="true">${days.map((d,i)=>`<span class="${i===13?"now":""}">${+d.slice(8)}</span>`).join("")}</div></div></section>`;
}
function focusBySection(){
  const ss=sessions.filter(s=>s.date>=daysAgo(6));
  const rows=AREAS.map(([k,n])=>{const list=ss.filter(s=>(LEGACY[s.area]?LEGACY[s.area][0]:s.area)===k);const by={};
    if(k==="work")list.forEach(s=>{const c=s.client||"من غير عميل";by[c]=(by[c]||0)+(s.min||0)});return [n,sumMin(list),by]}).filter(r=>r[1]>0);
  const max=Math.max(1,...rows.map(r=>r[1]));
  return `<section class="section"><h2>الأسبوع ده حسب القسم<small>${fmtMin(sumMin(ss))}</small></h2><div class="week">${rows.length?"":`<div class="note">لسه مفيش وقت تركيز الأسبوع ده.</div>`}${rows.map(([n,m,by])=>`<div class="frow"><span>${n}</span><div class="track"><div class="fill" style="width:${m/max*100}%;background:var(--done)"></div></div><b>${fmtMin(m)}</b></div>${Object.keys(by).length?`<div class="wby" style="padding-inline-start:120px">${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([c,m])=>`<span>${esc(c)} ${fmtMin(m)}</span>`).join("")}</div>`:""}`).join("")}</div></section>`;
}
document.addEventListener("click",async e=>{
  const go=e.target.closest("[data-pomo]");if(go){startPomo(go.dataset.pomo);return}
  if(e.target.closest("[data-fstart]")){if(fsTask)startPomo(fsTask);return}
  if(e.target.closest("[data-pomo-stop]")){stopPomo();return}
  if(e.target.closest("[data-pomo-skip]")){skipPomo();return}
  const fm=e.target.closest("[data-fmode]");if(fm){fmode=fm.dataset.fmode;render();return}
  if(e.target.closest("[data-fbreak]")){startIdleBreak();return}
  if(e.target.closest("[data-ptest]")){unlockAudio();beep();return}
  if(e.target.closest("[data-pomo-cancel]")){cancelPomo();return}
  if(e.target.closest("[data-pomo-pause]")){pausePomo();return}
  if(e.target.closest("[data-pomo-resume]")){resumePomo();return}
  if(e.target.closest("[data-pomo-plus]")){plusFive();return}
  if(e.target.closest("[data-pomo-break]")){startBreak();return}
  if(e.target.closest("[data-pomo-endbreak]")){pomo=null;savePomo();paintPomo();render();return}
  if(e.target.closest("[data-pomo-again]")){const id=pomo.id;pomo=null;startPomo(id);return}
  if(e.target.closest("[data-pomo-close]")){pomo=null;savePomo();paintPomo();render();return}
  const tr=e.target.closest("[data-trend]");if(tr){trendMode=tr.dataset.trend;try{localStorage.setItem("trendMode",trendMode)}catch(_){}render();return}
  const sd=e.target.closest("[data-sesdel]");if(sd){if(sd.dataset.sure!=="1"){sd.dataset.sure="1";sd.textContent="؟";setTimeout(()=>{sd.dataset.sure="";sd.textContent="×"},2500);return}
    try{await sesCol.doc(sd.dataset.sesdel).delete();toast("الجلسة اتمسحت")}catch(_){toast("ماتمسحتش")}return}
});
document.addEventListener("change",async e=>{
  const id=e.target.id;
  if(id==="fs-task"){fsTask=e.target.value;return}
  if(id==="fs-switch"){switchTask(e.target.value);return}
  if(id==="ma-task"){maTask=e.target.value;return}
  if(e.target.dataset&&e.target.dataset.sesmin){const m=parseInt(e.target.value,10);if(!(m>=1))return;
    try{await sesCol.doc(e.target.dataset.sesmin).update({min:m});toast("اتعدلت")}catch(_){toast("ماتعدلتش")}return}
  if(id&&id.startsWith("ps-")){
    const n=(k,d,lo,hi)=>{const v=parseInt($("#ps-"+k).value,10);return v>=lo&&v<=hi?v:d};
    const next={focus:n("focus",pset.focus,5,180),brk:n("brk",pset.brk,1,60),long:n("long",pset.long,1,90),every:n("every",pset.every,2,12),auto:$("#ps-auto").checked,autoFocus:$("#ps-autoFocus").checked,vol:n("vol",pset.vol??80,0,100)};
    pset=next;fsetOpen=true;
    if(setCol){try{await setCol.doc("pomo").set(next)}catch(_){toast("الإعدادات ماتحفظتش")}}
    render();return}
});
document.addEventListener("keydown",e=>{
  if(view!=="focus"||e.ctrlKey||e.metaKey||e.altKey)return;const tg=e.target.tagName;if(tg==="INPUT"||tg==="TEXTAREA"||tg==="SELECT"||tg==="BUTTON"&&e.code==="Space")return;
  if(!$("#overlay").hidden||!$("#resolve-ov").hidden)return;
  if(e.code==="Space"){e.preventDefault();
    if(!pomo){if(fmode==="focus"){if(fsTask)startPomo(fsTask)}else startIdleBreak()}
    else if(pomo.doneAt)startBreak();
    else if(pomo.kind==="focus")pomo.pausedAt?resumePomo():pausePomo();return}
  if(e.code==="KeyS"){e.preventDefault();skipPomo()}
});
document.addEventListener("toggle",e=>{if(e.target.id==="fset-box")fsetOpen=e.target.open},true);
document.addEventListener("submit",async e=>{
  if(e.target.id!=="f-manual")return;e.preventDefault();
  const m=parseInt($("#ma-min").value,10);if(!maTask||!(m>=1)){toast("اختار التاسك واكتب الدقايق");return}
  if(await addSession(maTask,m)){$("#ma-min").value="";toast(`اتسجل ${fmtMin(m)}`)}
});
const fmtShort=s=>''')

# keep the chosen value of selects across live re-renders too
rep('''(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA")?ae.id:null;''', '''(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.tagName==="SELECT")?ae.id:null;''')

# ---------- subscriptions; resume a running timer once tasks are in ----------
rep('''tasks=snap.docs.map(d=>{const x=normArea({id:d.id,...d.data()});if(x.pri==="yellow")x.pri="blue";return x});loaded=true;render();''',
    '''tasks=snap.docs.map(d=>{const x=normArea({id:d.id,...d.data()});if(x.pri==="yellow")x.pri="blue";return x});const first=!loaded;loaded=true;render();if(first&&pomo)paintPomo();''')
rep('''  clientsCol=db.collection("clients");''', '''  sesCol=db.collection("focus");
  sesCol.onSnapshot(snap=>{sessions=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
  setCol=db.collection("settings");
  setCol.onSnapshot(snap=>{const d=snap.docs.find(x=>x.id==="pomo");if(d){pset={...pset,...d.data()};render();if(pomo)paintPomo()}},()=>{});
  clientsCol=db.collection("clients");''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
