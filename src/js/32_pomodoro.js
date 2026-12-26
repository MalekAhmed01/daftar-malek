/* ===== pomodoro =====
   sessions: one db document per logged block of focus (task, minutes, day) — the source for every total.
   the running timer lives in this browser (localStorage), settings live in the db. */
let sessions=[], sesCol=null, setCol=null, trendMode="tasks";
try{trendMode=localStorage.getItem("trendMode")||"tasks"}catch(_){}
let pset={focus:25,brk:5,long:15,every:4,auto:false,autoFocus:false,vol:80};
let fmode="focus";
const fmtMin=m=>m<60?`${m} د`:`${Math.floor(m/60)} س${m%60?` ${m%60} د`:""}`;
const shortMin=m=>m<60?String(m):`${Math.floor(m/60)}:${String(m%60).padStart(2,"0")}`;
const daysAgo=n=>plusDays(-n);
function focusOf(t){const ids=new Set([t.id]);if(!t.parentId)subsOf(t.id).forEach(s=>ids.add(s.id));return sessions.reduce((a,s)=>a+(ids.has(s.taskId)?(s.min||0):0),0)}
const sumMin=list=>list.reduce((a,s)=>a+(s.min||0),0);
let pomo=null, pomoTick=null, audioCtx=null, cycle=0, fsTask=null, fsPicked=false, maTask="";   // fsTask: null = not chosen yet, "" = chosen «without a task» (#97)
const NOTASK="من غير تاسك", onWhat=title=>title?`على «${title}»`:NOTASK;
try{pomo=JSON.parse(localStorage.getItem("pomo")||"null");cycle=+(localStorage.getItem("pomoCycle")||0)}catch(_){}
const savePomo=()=>{try{pomo?localStorage.setItem("pomo",JSON.stringify(pomo)):localStorage.removeItem("pomo");localStorage.setItem("pomoCycle",String(cycle))}catch(_){}};
const leftMs=()=>pomo.start+pomo.len+(pomo.pausedMs||0)-(pomo.pausedAt||Date.now());
const doneMin=()=>Math.max(0,Math.floor(((pomo.pausedAt||Date.now())-pomo.start-(pomo.pausedMs||0))/60000));
const clock=ms=>{const s=Math.max(0,Math.ceil(ms/1000));const h=Math.floor(s/3600),m=Math.floor(s%3600/60),x=String(s%60).padStart(2,"0");return h?`${h}:${String(m).padStart(2,"0")}:${x}`:`${m}:${x}`};
const overClock=()=>"+"+clock(Math.floor(-leftMs()/1000)*1000);
const IC={play:`<svg class="ic" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.5 1.5v9l8-4.5z" fill="currentColor"/></svg>`,
  pause:`<svg class="ic" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="1.5" width="3" height="9" rx="1" fill="currentColor"/><rect x="7" y="1.5" width="3" height="9" rx="1" fill="currentColor"/></svg>`};
function beep(){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();
  [0,.35,.7].forEach(s=>{const o=audioCtx.createOscillator(),g=audioCtx.createGain();o.frequency.value=880;g.gain.value=.2*(pset.vol??80)/100;o.connect(g);g.connect(audioCtx.destination);o.start(audioCtx.currentTime+s);o.stop(audioCtx.currentTime+s+.18)})}catch(_){}}
async function addSession(taskId,min,date){
  if(!sesCol){toast("الحفظ مش متاح هنا");return false}
  if(!(min>=1))return false;
  const t=tasks.find(x=>x.id===taskId);
  const d={taskId,title:t?t.title:"",area:t?t.area:"",client:t?(t.client||""):"",min:Math.round(min),date:date||today(),at:Date.now()};
  try{const sx="f"+sid();await sesCol.doc(sx).set(d);window.lastSesId=sx;return true}catch(e){toast("ماتسجلش، جرّب تاني");return false}
}
function unlockAudio(){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();audioCtx.resume&&audioCtx.resume()}catch(_){}}
async function startPomo(id){
  const t=id?tasks.find(x=>x.id===id):null;if(id&&!t)return;unlockAudio();flAuto();
  if(pomo&&pomo.kind==="focus"&&!pomo.doneAt){if(pomo.id===id){pomo.pausedAt?resumePomo():pausePomo();return}
    const m=doneMin(),old=pomo.title;await stopPomo(true);if(m>=1)toast(`اتسجل ${fmtMin(m)} ${onWhat(clip(old,30))}`)}
  pomo={id:t?id:"",title:t?t.title:"",kind:"focus",start:Date.now(),len:pset.focus*60000};savePomo();paintPomo();render();if(t)evStarted(t);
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
// a session is being logged: a second press (the window and the bar are both in reach) must not log it again
let pomoBusy=false;
function keepPomo(){if(pomo){pomo.keep=true;savePomo();paintPomo();render()}}
function againPomo(){const id=pomo&&tasks.some(t=>t.id===pomo.id)?pomo.id:"";pomo=null;startPomo(id)}
async function stopAtEnd(){
  if(!pomo||!pomo.over||pomo.doneAt||pomoBusy)return;
  const p=pomo,m=p.endMin;window.lastSesId=null;pomoBusy=true;await addSession(p.id,m);pomoBusy=false;
  if(pomo!==p)return;
  pomo.sesId=window.lastSesId;pomo.doneAt=Date.now();pomo.len=m*60000;cycle++;savePomo();toast(`اتسجل ${fmtMin(m)}`);
  if(pset.auto){startBreak();return}paintPomo();render()
}
async function switchTask(id){
  const t=tasks.find(x=>x.id===id);if(!pomo||!t||pomo.id===id)return;
  if(pomo.kind==="focus"&&!pomo.doneAt){const m=doneMin(),left=leftMs(),from=pomo.id?"على التاسك القديم":NOTASK;if(m>=1)await addSession(pomo.id,m);
    pomo={id,title:t.title,kind:"focus",start:Date.now(),len:left,pausedAt:pomo.pausedAt?Date.now():null,pausedMs:0};
    savePomo();toast(m>=1?`اتسجل ${fmtMin(m)} ${from}`:"اتغير التاسك");paintPomo();render()}
}
async function skipPomo(){
  if(!pomo||pomoBusy){return}
  if(pomo.kind==="focus"&&!pomo.doneAt&&doneMin()<1){pomo=null;savePomo();paintPomo();render();toast("أقل من دقيقة، متسجلش");return}
  if(pomo.kind==="focus"&&!pomo.doneAt){const p=pomo,m=doneMin();window.lastSesId=null;if(m>=1){pomoBusy=true;await addSession(p.id,m);pomoBusy=false;if(pomo!==p)return}pomo.sesId=window.lastSesId;pomo.doneAt=Date.now();pomo.len=Math.max(1,m)*60000;cycle++;savePomo();
    toast(m>=1?`اتسجل ${fmtMin(m)}`:"اتخطت من غير تسجيل");if(pset.auto){startBreak();return}paintPomo();render();return}
  if(pomo.doneAt){startBreak();return}
  if(pomo.kind==="break"){const next=afterBreak();pomo=null;savePomo();if(next!==null){startPomo(next);return}paintPomo();render()}
}
// what «التركيز يبدأ لوحده» starts after this break: a task id, "" for the taskless session it followed, null for nothing
function afterBreak(){const {id,free}=pomo;if(!pset.autoFocus)return null;
  if(free)return "";return id&&tasks.some(t=>t.id===id&&t.status!=="done")?id:null}
function startIdleBreak(){unlockAudio();flAuto();const long=fmode==="long";pomo={id:"",title:"",kind:"break",long,start:Date.now(),len:(long?pset.long:pset.brk)*60000};savePomo();paintPomo();render()}
function startBreak(){flAuto();const long=cycle>0&&cycle%pset.every===0;
  pomo={id:pomo?pomo.id:"",title:pomo?pomo.title:"",free:!!pomo&&pomo.kind==="focus"&&!pomo.id,kind:"break",long,start:Date.now(),len:(long?pset.long:pset.brk)*60000};savePomo();paintPomo();render()}
async function finishPomo(){
  if(!pomo||pomo.doneAt)return;
  if(pomo.kind==="focus"){pomo.doneAt=Date.now();cycle++;savePomo();beep();window.lastSesId=null;await addSession(pomo.id,Math.round(pomo.len/60000));if(pomo&&pomo.doneAt&&window.lastSesId){pomo.sesId=window.lastSesId;savePomo()}
    if(pset.auto){startBreak();return}}
  else{beep();const next=afterBreak();pomo=null;savePomo();if(next!==null){startPomo(next);return}}
  paintPomo();render();
}
function paintPomo(){
  const bar=$("#pomo");clearInterval(pomoTick);
  const showBar=!!pomo&&view!=="focus";
  bar.hidden=!showBar;document.body.classList.toggle("has-pomo",showBar);
  paintFloat();
  if(!pomo)return;
  const inn=$("#pomo-in");
  if(showBar){
    const [tag,to]=mnHidden("focus")?["div",""]:["button",' type="button" data-nav="focus"'];
    if(pomo.doneAt)inn.innerHTML=`<${tag} class="pomo-what"${to}>${pomo.title?`خلصت جلسة على<span class="pomo-nm" dir="auto">${esc(pomo.title)}</span>`:`خلصت جلسة ${NOTASK}`}<small>${movedOn()&&!pomo.sesId?"لم تُسجل":pomo.id?"اتسجلت على التاسك":"اتسجلت"}</small></${tag}>
      <button class="btn primary" type="button" data-pomo-break="1">استراحة</button><button class="btn" type="button" data-pomo-again="1">جلسة كمان</button><button class="btn" type="button" data-pomo-retask="1">غيّر التاسك</button><button class="btn" type="button" data-pomo-close="1">قفل</button>${floatBtn(true)}`;
    else{const brk=pomo.kind==="break";
      inn.innerHTML=`<div class="pomo-t" id="pomo-t"></div><${tag} class="pomo-what"${to}>${brk?(pomo.long?"استراحة طويلة":"استراحة"):`<span class="pomo-nm" dir="auto">${esc(pomo.title||NOTASK)}</span>`}<small>${pomo.pausedAt?"واقف مؤقتاً":(brk?"قوم اتحرك شوية":pomo.over?`التايمر خلص عند ${fmtMin(pomo.endMin)}`:"تركيز")}</small></${tag}>
        ${brk?`<button class="btn" type="button" data-pomo-skip="1">خلّص الاستراحة</button>`:pomo.over&&!pomo.keep?`<button class="btn primary" type="button" data-pomo-stopat="1">✓ اقف عند ${fmtMin(pomo.endMin)}</button><button class="btn" type="button" data-pomo-keep="1">${IC.play}كمّل</button>`:`<button class="btn" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?IC.play+"كمّل":IC.pause+"وقفة"}</button><button class="btn" type="button" data-pomo-skip="1">✓ خلّصت</button>`}${floatBtn(true)}`}
  }
  if(pomo.doneAt)return;
  pomoTickNow();if(!pomo.pausedAt)pomoTick=setInterval(pomoTickNow,1000);
}
// the running time, written where it shows: the bar, the focus card and the floating window (54_float_timer.js)
function pomoTickNow(){
  if(!pomo||pomo.doneAt)return;
  const left=leftMs();let txt;
  if(pomo.kind==="focus"){if(left<=0&&!pomo.over&&!pomo.pausedAt){pomo.over=true;pomo.endMin=Math.round(pomo.len/60000);savePomo();beep();paintPomo();render();return}
    txt=pomo.over?overClock():clock(left)}
  else{if(left<=0&&!pomo.pausedAt){finishPomo();return}txt=clock(left)}
  for(const el of [$("#pomo-t"),$("#f-big"),flWin&&flWin.document.getElementById("fl-t")])if(el)el.textContent=txt;
}
// #142: the page keeps this much room under its last line while the bar shows (app.css)
new ResizeObserver(()=>{const h=$("#pomo").offsetHeight;if(h)document.documentElement.style.setProperty("--pomo-h",h+"px")}).observe($("#pomo"));
function taskOptions(sel,rootsOnly){
  const cur=tasks.find(x=>x.id===sel),up=cur&&parentOf(cur), selRoot=rootsOnly&&cur?(up&&up.status!=="done"?up:cur).id:sel;
  const open=tasks.filter(t=>t.status!=="done");
  const planned=sortTasks(open.filter(inToday));
  const label=t=>{const p=parentOf(t);return esc(p?`${t.title} ← ${p.title}`:t.title)};
  if(!rootsOnly&&cur&&cur.status!=="done"&&!planned.includes(cur))planned.push(cur);
  const opt=t=>`<option value="${esc(t.id)}" ${t.id===selRoot?"selected":""}>${label(t)}</option>`;
  const out=[];planned.forEach(t=>{const p=parentOf(t);if(p&&p.status!=="done"&&!out.includes(p))out.push(p);if(!out.includes(t))out.push(t)});
  const list=(rootsOnly?out.filter(t=>!parentOf(t)):out);
  // the focus picker also offers every other open task, and no task at all (#97)
  if(!rootsOnly)return list.map(opt).join("");
  const rest=sortTasks(open.filter(t=>(!parentOf(t)||parentOf(t).status==="done")&&!list.includes(t)));
  return list.map(opt).join("")+(rest.length?`<optgroup label="تسكات تانية">${rest.map(opt).join("")}</optgroup>`:"")+`<option value="" ${selRoot?"":"selected"}>${NOTASK}</option>`;
}
const openLink=()=>pomo.id?`<button type="button" data-fsedit="${esc(pomo.id)}">افتح التاسك</button>`:"";
function focusView(){
  let card;
  if(!pomo){
    const first=sortTasks(tasks.filter(t=>t.status!=="done"&&inToday(t)))[0];
    const live=tasks.find(t=>t.id===fsTask&&t.status!=="done");
    if(!fsPicked||(fsTask&&!live))fsPicked=false,fsTask=live&&(inPick(live)||(parentOf(live)&&inPick(parentOf(live))))?fsTask:first?first.id:"";
    const len=fmode==="focus"?pset.focus:fmode==="long"?pset.long:pset.brk;
    card=`<div class="chips" role="group" aria-label="الوضع">${[["focus","تركيز"],["short","استراحة قصيرة"],["long","استراحة طويلة"]].map(([k,n])=>`<button type="button" class="chip" data-fmode="${esc(k)}" aria-pressed="${fmode===k}">${n}</button>`).join("")}</div>
      <div class="fbig">${clock(len*60000)}</div><div class="fstatus">${fmode==="focus"?"دوس ابدأ، مع تاسك أو من غيره":"وقت الاستراحة"}</div>
      ${fmode!=="focus"?`<div class="frow-btns"><button class="btn primary" type="button" data-fbreak="1">${IC.play}ابدأ الاستراحة</button></div>`
      :`<div class="fpick"><select id="fs-task" aria-label="التاسك">${taskOptions(fsTask,true)}</select>${subPick(fsTask)}${fsTask?`<button type="button" class="mini" data-fsedit="1">افتح التاسك</button>`:""}</div>
      <div class="frow-btns"><button class="btn primary" type="button" data-fstart="1">${IC.play}ابدأ ${pset.focus} دقيقة</button></div>`}`;
  }else if(pomo.doneAt){
    const long=cycle%pset.every===0;
    card=`<div class="fbig" style="font-size:40px">خلصت ✓</div><div class="fsub">جلسة ${fmtMin(Math.round(pomo.len/60000))} ${esc(onWhat(pomo.title))} ${movedOn()&&!pomo.sesId?"لم تُسجل":"اتسجلت"}</div>
      <div class="frow-btns"><button class="btn primary" type="button" data-pomo-break="1">${long?"استراحة طويلة":"استراحة"} ${long?pset.long:pset.brk} د</button><button class="btn" type="button" data-pomo-again="1">جلسة كمان</button></div>
      <div class="flinks">${openLink()}<button type="button" data-pomo-retask="1">غيّر التاسك</button><button type="button" data-pomo-close="1">قفل</button></div>`;
  }else if(pomo.kind==="break"){
    card=`<div class="fbig" id="f-big">${clock(leftMs())}</div><div class="fsub">${pomo.long?"استراحة طويلة":"استراحة"}، قوم اتحرك شوية</div>
      <div class="frow-btns"><button class="btn primary" type="button" data-pomo-skip="1">خلّص الاستراحة</button></div>
      <div class="flinks"><button type="button" data-pomo-plus="1">+5 دقايق</button></div>`;
  }else{
    card=pomo.over&&!pomo.keep?`<div class="fbig over ${pomo.pausedAt?"paused":""}" id="f-big">${overClock()}</div>
      <div class="fstatus">${esc(pomo.title||NOTASK)}</div>
      <div class="fsub">التايمر خلص عند ${fmtMin(pomo.endMin)}، وبيعد الزيادة. تقف عند وقت التايمر ولا تكمّل؟</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-stopat="1">✓ اقف عند ${fmtMin(pomo.endMin)}</button>
        <button class="btn" type="button" data-pomo-keep="1">${IC.play}كمّل</button></div>
      <div class="flinks">${openLink()}<button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`
     :`<div class="fbig ${pomo.over?"over":""} ${pomo.pausedAt?"paused":""}" id="f-big">${pomo.over?overClock():clock(leftMs())}</div>
      <div class="fstatus">${esc(pomo.title||NOTASK)}</div>
      <div class="fsub">${pomo.pausedAt?"واقف مؤقتاً · ":""}${pomo.over?`التايمر خلص عند ${fmtMin(pomo.endMin)} · `:""}اشتغلت ${fmtMin(doneMin())} لحد دلوقتي</div>
      <div class="frow-btns">
        <button class="btn primary" type="button" data-pomo-${pomo.pausedAt?"resume":"pause"}="1">${pomo.pausedAt?IC.play+"كمّل":IC.pause+"وقفة"}</button>
        <button class="btn" type="button" data-pomo-skip="1">✓ خلّصت${pomo.over?` (${fmtMin(Math.max(1,doneMin()))})`:""}</button></div>
      <div class="flinks">${openLink()}<button type="button" data-pomo-retask="1">غيّر التاسك</button>${pomo.over?"":`<button type="button" data-pomo-plus="1">+5 دقايق</button>`}<button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`;
  }
  const inCycle=cycle%pset.every;
  const dots=`<div class="fcycle" title="بعد ${pset.every} جلسات بتيجي استراحة طويلة">${[...Array(pset.every)].map((_,i)=>`<i class="${i<(pomo&&pomo.doneAt&&inCycle===0&&cycle?pset.every:inCycle)?"on":""}"></i>`).join("")}<span>جلسات قبل الاستراحة الطويلة</span></div>`;
  const td=sessions.filter(s=>s.date===today()).sort((a,b)=>(b.at||0)-(a.at||0));
  if(!maTask||!tasks.some(t=>t.id===maTask&&t.status!=="done"&&inPick(t)))maTask=fsTask||(sortTasks(tasks.filter(t=>t.status!=="done"&&inToday(t)))[0]||{}).id||"";
  const todayBox=`<section class="section"><h2>النهارده<small>${fmtMin(sumMin(td))}</small></h2>
    ${td.length?td.map(s=>`<div class="ses"><time>${new Date(s.at||Date.now()).toLocaleTimeString("ar-u-nu-latn",{hour:"numeric",minute:"2-digit"})}</time><span class="st" title="${esc(s.title)}">${esc(s.title||(s.taskId?"تاسك اتمسح":NOTASK))}</span>
      <input id="ses-${esc(s.id)}" type="number" min="1" max="600" value="${esc(s.min)}" aria-label="الدقايق" data-sesmin="${esc(s.id)}"><button class="x" type="button" data-sesdel="${esc(s.id)}" aria-label="امسح الجلسة">×</button></div>`).join("")
      :`<div class="empty">لسه مفيش جلسات النهارده.</div>`}
    ${maTask?`<form class="fman" id="f-manual"><span class="note">سجّل وقت بإيدك:</span><select id="ma-task" aria-label="التاسك">${taskOptions(maTask)}</select>
      <input id="ma-min" type="number" min="1" max="600" placeholder="دقايق" aria-label="الدقايق"><button class="btn" type="submit">سجّل</button></form>`:""}</section>`;
  const mode=pomo?(pomo.kind==="break"?"break":"focus"):(fmode==="focus"?"focus":"break");
  return `<section class="section"><h2>البومودورو</h2><div class="fcard m-${mode}">${card}${dots}${flCan()?`<div class="frow-btns">${floatBtn()}</div>`:""}<div class="fkeys"><kbd>Space</kbd> ابدأ أو وقفة · <kbd>S</kbd> خلّصت</div></div><div class="flinks" style="padding:0 16px 12px"><button type="button" data-goto-set="1">إعدادات التايمر</button></div></section>`+goalsBox("focus")+todayBox+focusChart(false)+focusBySection();
}
function pomoSetHtml(){
  return setNum("التركيز","",`id="ps-focus" min="1" max="600" value="${esc(pset.focus)}"`,"دقيقة")
  +setNum("الاستراحة","",`id="ps-brk" min="1" max="60" value="${esc(pset.brk)}"`,"دقيقة")
  +setNum("الاستراحة الطويلة","",`id="ps-long" min="1" max="90" value="${esc(pset.long)}"`,"دقيقة")
  +setNum("الاستراحة الطويلة كل","",`id="ps-every" min="2" max="12" value="${esc(pset.every)}"`,"جلسات")
  +setSwitch("الاستراحة تبدأ لوحدها","",'id="ps-auto"',pset.auto)
  +setSwitch("التركيز يبدأ لوحده بعد الاستراحة","",'id="ps-autoFocus"',pset.autoFocus)
  +setRow("صوت المنبّه","",`<input id="ps-vol" type="range" min="0" max="100" step="10" value="${esc(pset.vol??80)}" aria-label="صوت المنبّه"><span class="set-u">${esc(pset.vol??80)}%</span><button class="mini" type="button" data-ptest="1">جرّب الصوت</button>`,"set-vol")}
function focusChart(toggle){
  const days=[...Array(14)].map((_,i)=>daysAgo(13-i));
  const per=days.map(d=>sumMin(sessions.filter(s=>s.date===d)));
  const max=Math.max(1,...per), top=per.lastIndexOf(Math.max(...per));
  const thisW=per.slice(7).reduce((a,b)=>a+b,0), lastW=per.slice(0,7).reduce((a,b)=>a+b,0), diff=thisW-lastW;
  const verdict=!thisW&&!lastW?"لسه مفيش وقت تركيز متسجل.":diff>0?`أكتر من الأسبوع اللي قبله بـ <b>${fmtMin(diff)}</b>.`:diff<0?`أقل من الأسبوع اللي قبله بـ <b>${fmtMin(-diff)}</b>.`:"نفس الأسبوع اللي قبله.";
  const wd=d=>new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"});
  if(toggle&&arrived.focus!==true)return weekMiss("التطور","focus",trendChips());
  if(toggle&&!sessions.some(s=>s.min))return `<section class="section"><h2>التطور${trendChips()}</h2>${weekStart("لا يوجد وقت تركيز مسجل بعد.",mnHidden("focus")?"":"focus","فتح صفحة التركيز")}</section>`;
  return `<section class="section"><h2>${toggle?"التطور":"وقت التركيز"}${toggle?trendChips():"<small>آخر 14 يوم</small>"}</h2><div class="trend">
    <div class="trend-sum">آخر 7 أيام <b>${fmtMin(thisW)}</b> تركيز، ${verdict}</div>
    <div class="tb-bars" role="group" aria-label="دقايق التركيز كل يوم آخر 14 يوم">${per.map((c,i)=>{const h=c?Math.max(4,Math.round(c/max*90)):2;return `<div class="tb ${i===13?"now":""} ${(i===13&&c)||(i===top&&c)?"show":""}" role="img" tabindex="0" title="${esc(wd(days[i]))}: ${fmtMin(c)}" aria-label="${esc(wd(days[i]))}: ${fmtMin(c)}"><b style="bottom:${h+4}px">${shortMin(c)}</b><i style="height:${h}px;background:var(--done);${c?"":"opacity:.3"}"></i></div>`}).join("")}</div>
    <div class="tb-days" aria-hidden="true">${days.map((d,i)=>`<span class="${i===13?"now":""}">${+d.slice(8)}</span>`).join("")}</div></div></section>`;
}
function focusBySection(){
  const ss=sessions.filter(s=>s.date>=daysAgo(6));
  const rows=AREAS.map(([k,n])=>{const list=ss.filter(s=>(LEGACY[s.area]?LEGACY[s.area][0]:s.area)===k);const by={};
    if(k==="work")list.forEach(s=>{const c=s.client||"من غير عميل";by[c]=(by[c]||0)+(s.min||0)});return [n,sumMin(list),by]}).concat([[NOTASK,sumMin(ss.filter(s=>!s.taskId)),{}]]).filter(r=>r[1]>0);
  const max=Math.max(1,...rows.map(r=>r[1]));
  return `<section class="section"><h2>الأسبوع ده حسب القسم<small>${fmtMin(sumMin(ss))}</small></h2><div class="week">${rows.length?"":`<div class="note">لسه مفيش وقت تركيز الأسبوع ده.</div>`}${rows.map(([n,m,by])=>`<div class="frow"><span>${esc(n)}</span><div class="track"><div class="fill" style="width:${m/max*100}%;background:var(--done)"></div></div><b>${fmtMin(m)}</b></div>${Object.keys(by).length?`<div class="wby" style="padding-inline-start:120px">${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([c,m])=>`<span>${esc(c)} ${fmtMin(m)}</span>`).join("")}</div>`:""}`).join("")}</div></section>`;
}
document.addEventListener("click",async e=>{
  const go=e.target.closest("[data-pomo]");if(go){startPomo(go.dataset.pomo);return}
  if(e.target.closest("[data-fstart]")){startPomo(fsTask||"");return}
  if(e.target.closest("[data-pomo-stop]")){stopPomo();return}
  if(e.target.closest("[data-pomo-skip]")){skipPomo();return}
  const fm=e.target.closest("[data-fmode]");if(fm){fmode=fm.dataset.fmode;render();return}
  if(e.target.closest("[data-fbreak]")){startIdleBreak();return}
  if(e.target.closest("[data-ptest]")){unlockAudio();beep();return}
  if(e.target.closest("[data-pomo-cancel]")){cancelPomo();return}
  if(e.target.closest("[data-pomo-keep]")){keepPomo();return}
  if(e.target.closest("[data-pomo-stopat]")){stopAtEnd();return}
  if(e.target.closest("[data-pomo-pause]")){pausePomo();return}
  if(e.target.closest("[data-pomo-resume]")){resumePomo();return}
  if(e.target.closest("[data-pomo-plus]")){plusFive();return}
  if(e.target.closest("[data-pomo-break]")){startBreak();return}
  if(e.target.closest("[data-pomo-endbreak]")){pomo=null;savePomo();paintPomo();render();return}
  if(e.target.closest("[data-pomo-again]")){againPomo();return}
  if(e.target.closest("[data-pomo-close]")){pomo=null;savePomo();paintPomo();render();return}
  const tr=e.target.closest("[data-trend]");if(tr){trendMode=tr.dataset.trend;try{localStorage.setItem("trendMode",trendMode)}catch(_){}render();return}
  const sd=e.target.closest("[data-sesdel]");if(sd){if(sd.dataset.sure!=="1"){sd.dataset.sure="1";sd.textContent="؟";setTimeout(()=>{sd.dataset.sure="";sd.textContent="×"},2500);return}
    try{await sesCol.doc(sd.dataset.sesdel).delete();toast("الجلسة اتمسحت")}catch(_){toast("ماتمسحتش")}return}
});
document.addEventListener("change",async e=>{
  const id=e.target.id;
  if(id==="fs-task"){const r=e.target.value;fsPicked=true;if(!r){fsTask="";render();return}const s=subsOf(r).filter(x=>x.status!=="done");fsTask=(s.find(x=>inToday(x))||{id:r}).id;render();return}
  if(id==="fs-sub"){fsTask=e.target.value;fsPicked=true;return}
  if(id==="fs-switch"){switchTask(e.target.value);return}
  if(id==="ma-task"){maTask=e.target.value;return}
  if(e.target.dataset&&e.target.dataset.sesmin){const m=parseInt(e.target.value,10);if(!(m>=1))return;
    try{await sesCol.doc(e.target.dataset.sesmin).update({min:m});toast("اتعدلت")}catch(_){toast("ماتعدلتش")}return}
  if(id&&id.startsWith("ps-")){
    const n=(k,d,lo,hi)=>{const v=parseInt($("#ps-"+k).value,10);return v>=lo&&v<=hi?v:d};
    const bad=["focus","brk","long","every"].find(k=>{const v=parseInt($("#ps-"+k).value,10);return !(v>=+$("#ps-"+k).min&&v<=+$("#ps-"+k).max)});
    if(bad&&e.type==="change"){toast("الرقم ده مش مقبول، بين "+$("#ps-"+bad).min+" و"+$("#ps-"+bad).max)}
    const next={focus:n("focus",pset.focus,1,600),brk:n("brk",pset.brk,1,60),long:n("long",pset.long,1,90),every:n("every",pset.every,2,12),auto:$("#ps-auto").checked,autoFocus:$("#ps-autoFocus").checked,vol:n("vol",pset.vol??80,0,100)};
    pset=next;paintFloat();
    if(setCol){try{await setCol.doc("pomo").set(next)}catch(_){toast("الإعدادات ماتحفظتش")}}
    render();return}
});
document.addEventListener("keydown",e=>{
  if(view!=="focus"||e.ctrlKey||e.metaKey||e.altKey)return;const tg=e.target.tagName;if(tg==="INPUT"||tg==="TEXTAREA"||tg==="SELECT"||tg==="BUTTON"&&e.code==="Space")return;
  if(!$("#overlay").hidden||!$("#resolve-ov").hidden)return;
  if(e.code==="Space"){e.preventDefault();
    if(!pomo){if(fmode==="focus")startPomo(fsTask||"");else startIdleBreak()}
    else if(pomo.doneAt)startBreak();
    else if(pomo.kind==="focus")pomo.pausedAt?resumePomo():pausePomo();return}
  if(e.code==="KeyS"){e.preventDefault();skipPomo()}
});
document.addEventListener("click",e=>{if(e.target.closest("[data-goto-set]")){view="settings";setDraft=null;setTabs();render();setTimeout(()=>setGo("timer"),0)}});
document.addEventListener("submit",async e=>{
  if(e.target.id!=="f-manual")return;e.preventDefault();
  const m=parseInt($("#ma-min").value,10);if(!maTask||!(m>=1)){toast("اختار التاسك واكتب الدقايق");return}
  if(await addSession(maTask,m)){$("#ma-min").value="";toast(`اتسجل ${fmtMin(m)}`)}
});
