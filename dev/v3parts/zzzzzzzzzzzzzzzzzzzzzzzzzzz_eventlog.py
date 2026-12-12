# 8 Dec 2026, M1-a: task event log + postponement counter + forced decision at 3. No reason prompt, no «يوم صعب» button (hard days will be computed from the data in M4).
# TEST BRANCH ONLY (db.cfg.branch==="test"); on main/beta every function here is a no-op. Spec: PLAN-task-event-log.md (repo root).
# Events are appended to collection events-YYYY-MM-<dev> (one file per device per month, so two devices never collide).
# The counter lives on the task as `pp` (list of missed days) so the UI needs no event files; `ppFrom` = last decision day.
rep('''const doneFields=d=>d?{status:"done",doneAt:Date.now(),doneDate:today()}:{status:"open",doneAt:null,doneDate:null};''', '''const doneFields=d=>d?{status:"done",doneAt:Date.now(),doneDate:today()}:{status:"open",doneAt:null,doneDate:null,dropped:false,droppedDate:null};''')
rep('''    (doneShown.length?foldSection("t:done",`<span class="h-t">خلص النهارده</span>`,doneShown,{showPlan:false},""):"")}''',
'''    (doneShown.length?foldSection("t:done",`<span class="h-t">خلص النهارده</span>`,doneShown,{showPlan:false},""):"")+
    (()=>{const T=today(),dl=tasks.filter(t=>t.status==="done"&&t.dropped&&!t.doneDate&&t.droppedDate===T&&!tasks.some(p=>p.id===t.parentId&&p.dropped&&p.droppedDate===T));
      return dl.length?foldSection("t:drop",`<span class="h-t">اتشالت النهارده</span>`,dl,{showPlan:false},""):""})()}''')
rep('''async function write(id,data,isNew){''','''async function writeRaw(id,data,isNew){''')
rep('''for(const t of late)await write(t.id,{planDate:today()});''','''window.evSrc="bulk";try{for(const t of late)await write(t.id,{planDate:today()})}finally{window.evSrc=null}''')
rep('''  pomo={id,title:t.title,kind:"focus",start:Date.now(),len:pset.focus*60000};savePomo();paintPomo();render();
}''','''  pomo={id,title:t.title,kind:"focus",start:Date.now(),len:pset.focus*60000};savePomo();paintPomo();render();evStarted(t);
}''')
rep('''  db.doc("config/app").onSnapshot(d=>{appName=''','''  db.doc("config/eventlog").onSnapshot(d=>{evBoot(d)},()=>{});
  db.doc("config/app").onSnapshot(d=>{appName=''')
rep('''  if(t.repeat&&!done)meta.push(`<span class="tag rep">↻ ${esc(repText(t.repeat))}</span>`);''','''  if(t.repeat&&!done)meta.push(`<span class="tag rep">↻ ${esc(repText(t.repeat))}</span>`);
  {const ec=evChip(t);if(ec)meta.push(ec)}''')
rep('''  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(s.planDate))}</span>`);
  return `<div class="sub''','''  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(s.planDate))}</span>`);
  {const ec=evChip(s);if(ec)meta.push(ec)}
  return `<div class="sub''')
before_section(r'''/* ===== event log (M1-a), test branch only ===== */
const EV_DEF=[{k:"tired",t:"تعبان"},{k:"eyes",t:"عيني"},{k:"sleep",t:"نوم"},{k:"money",t:"ضغط فلوس"},{k:"urgent",t:"شغل أهم طلع"},{k:"start",t:"ماكنتش عارف أبدأ"},{k:"forgot",t:"نسيت"},{k:"bored",t:"زهق"},{k:"other",t:"تاني"}];
let evCfg={since:"",reasons:EV_DEF,hardDays:{}}, evReady=false, evInit=false;
const evOn=()=>typeof sbRest==="undefined"&&!!(db&&db.cfg&&(db.cfg.branch==="test"||((db.cfg.branch||"main")==="main"&&!/\/(beta|demo|test)(\/|$)/.test(location.pathname))));
const evActive=()=>evOn()&&evReady&&!!evCfg.since&&today()>=evCfg.since;
const evDev=()=>{let d=localStorage.getItem("ev-dev");if(!d){d=Math.random().toString(36).slice(2,5);localStorage.setItem("ev-dev",d)}return d};
const evWd=ts=>ymd(new Date((ts||Date.now())-6*36e5));
const evAdd=(d,n)=>ymd(new Date(new Date(d+"T12:00").getTime()+n*864e5));
function evDays(a,b){const o=[];if(!a||!b||a>b)return o;let d=a;while(d<=b&&o.length<60){o.push(d);d=evAdd(d,1)}return o}
function evBoot(d){
  if(!evOn())return;
  if(d.exists){const x=d.data()||{};evCfg={since:x.since||"",reasons:Array.isArray(x.reasons)&&x.reasons.length?x.reasons:EV_DEF,hardDays:x.hardDays&&typeof x.hardDays==="object"?x.hardDays:{}};evReady=true;
    if(view==="today")render();setTimeout(()=>{try{evAutoLog()}catch(_){}if(view==="today")evCheckSheet()},2500)}
  /* 12 Dec 2026 (review 3.2): the defaults are written only when GitHub itself says the doc is missing, never from the saved copy
     (an old copy on this device would reset `since` for every device); and with create, which a replay drops when the doc exists by then. */
  else if(!evInit&&!d.fromCache){evInit=true;evCfg={since:today(),reasons:EV_DEF,hardDays:{}};evReady=true;try{const r=db.collection("config").doc("eventlog");(r.create||r.set)(evCfg)}catch(_){}}
}
const evShard=ts=>{const d=new Date(ts||Date.now());return "events-"+d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+evDev()};
function evSave(e){if(!evActive())return;if(e.type==="rescheduled"&&e.reason===undefined)e.reason=null;try{db.collection(evShard(e.ts)).doc(e.id).set(e)}catch(_){}}
function evBase(type,t,extra){const ts=Date.now();
  return {id:"e_"+evDev()+"_"+ts+"_"+Math.random().toString(36).slice(2,5),schema:1,source:"daftar",dev:evDev(),ts,tz:-new Date().getTimezoneOffset(),wd:evWd(ts),type,
    task:t?t.id:null,series:null,parent:(t&&t.parentId)||null,area:(t&&t.area)||"",pri:(t&&t.pri)||"",src:window.evSrc||"ui",hardDay:!!evCfg.hardDays[today()],private:true,...(extra||{})}}
/* the counter: days the task was planned and not done = explicit pushes (task.pp) + the days it silently rolled over since planDate */
function evCountFrom(t){
  if(!t||t.status==="done"||t.repeat)return 0;const s=new Set(t.pp||[]);
  const s0=t.planDate||t.due;/* 10 Dec: a task with only a due date counts from that day (its due day passed without it being done) */
  if(s0&&s0<today()&&!isLong(t))evDays(s0,evAdd(today(),-1)).forEach(d=>s.add(d));
  let n=0;s.forEach(d=>{if(d>=evCfg.since&&d>(t.ppFrom||"")&&!evCfg.hardDays[d])n++});return n}
const evCount=t=>evOn()&&evCfg.since?evCountFrom(t):0;
function evChip(t){
  if(!evOn()||!evReady||!evCfg.since||!t||t.status==="done")return "";
  if(t.park)return `<span class="tag ev-n" title="اتركن بقرار">مركون</span>`;
  const n=evCount(t);if(!n)return "";
  return `<span class="tag ev-n ${n>=3?"hot":""}">${n===1?"اتأجل مرة":n===2?"اتأجل مرتين":"اتأجل "+n+" مرات"}</span>`}
function evPrep(id,data,isNew,old){
  const evs=[];let d=data;const src=window.evSrc||"ui";
  if(src==="decision")return {data:d,evs,push:false};
  const mk=(type,x)=>evBase(type,{...(old||{}),...data,id},x);
  if(isNew){
    if(data.repeatOf){evs.push(mk("done",{task:data.repeatOf}));return {data:d,evs,push:false}}
    evs.push(mk("created",{}));if(data.planDate)evs.push(mk("planned",{from:"",to:data.planDate}));if(data.status==="done")evs.push(mk("done",{}));
    return {data:d,evs,push:false}}
  if(!old)return {data:d,evs,push:false};
  let push=false;
  if(old.repeat){if("skip" in data&&data.skip&&data.skip!==(old.skip||""))evs.push(mk("skipped",{}));return {data:d,evs,push}}
  const from=old.planDate||"";
  if("planDate" in data&&(data.planDate||"")!==from){
    const to=data.planDate||"",T=today();let missed=[];
    if(from&&to&&to>from){push=true;missed=[from,...evDays(evAdd(from,1),evAdd(to,-1)).filter(x=>x<=T)]}
    else if(from&&!to&&from<=T){push=true;missed=evDays(from,T)}
    if(push){const pp=[...new Set([...(old.pp||[]),...missed])].sort().slice(-60);d={...d,pp};
      evs.push(mk("rescheduled",{from,to,n:evCountFrom({...old,planDate:to,pp,status:"open"}),reasonText:""}))}
    else evs.push(mk("planned",{from,to}));
    if(to&&old.park)d={...d,park:null}}
  if("status" in data&&data.status!==old.status){if(data.status==="done")evs.push(mk(data.closeNote?"dropped":"done",{}));else evs.push(mk("reopened",{}))}
  return {data:d,evs,push}}
async function write(id,data,isNew){
  let d=data,evs=[],push=false;
  if(evActive()){try{const old=isNew?null:tasks.find(x=>x.id===id);const r=evPrep(id,data,isNew,old);d=r.data;evs=r.evs;push=r.push}catch(_){d=data;evs=[]}}
  const okk=await writeRaw(id,d,isNew);
  if(okk&&evs.length){evs.forEach(evSave);if(push){setTimeout(evCheckSheet,300);if((window.evSrc||"ui")==="ui")try{const t=tasks.find(x=>x.id===id),n=evCount(t);if(n)toast(n===1?"اتأجل مرة — اتسجلت":n===2?"اتأجل مرتين — المرة الجاية هتحتاج قرار":"اتأجل "+n+" مرات — لازم قرار")}catch(_){}}}
  return okk}
function evStarted(t){if(evActive())evSave(evBase("started",t,{}))}
/* the reason for a postponement is NOT asked here: it is a line in the end-of-day sheet (M3), saved as a `reason_set` event */
/* «يوم صعب» has NO button anywhere. evCfg.hardDays is filled later from the data (analytics, M4); until then it stays empty. */
/* forced decision at 3 postponements (max 2 sheets a day, the rest wait for tomorrow) */
function evSheetCap(){try{const x=JSON.parse(localStorage.getItem("ev-sheets")||"null");return x&&x.d===today()?x.n:0}catch(_){return 0}}
/* 10 Dec: a day that passed with the task planned/due and not done IS a postponement, even if nobody pressed «أجّل».
   Counted at read time (evCountFrom) and ALSO written once as a `rescheduled` event {auto:true,src:"auto"}, id ea_<task>_<day>, so the log and the analytics see it.
   Analytics: one rescheduled per (task, from-day); prefer the explicit one when both exist. */
function evAutoLog(){
  if(!evActive())return;
  tasks.forEach(t=>{if(t.status==="done"&&!t.dropped&&t.doneDate&&/^اتشال بعد \d+ تأجيلات/.test(t.closeNote||"")){const dd=t.doneDate;window.evSrc="decision";write(t.id,{dropped:true,droppedDate:dd,doneDate:null,doneAt:null}).finally(()=>{window.evSrc=null})}});let seen={};try{seen=JSON.parse(localStorage.getItem("ev-auto")||"{}")}catch(_){}
  const y=evAdd(today(),-1);let w=0;
  tasks.forEach(t=>{
    if(!t||t.status==="done"||t.repeat||t.park||isLong(t))return;const s0=t.planDate||t.due;if(!s0||s0>y)return;
    let c=(t.pp||[]).filter(d=>d>=evCfg.since&&d>(t.ppFrom||"")&&!evCfg.hardDays[d]).length;
    evDays(s0,y).forEach(d=>{
      if(d<evCfg.since||d<=(t.ppFrom||"")||(t.pp||[]).includes(d))return;
      const hard=!!evCfg.hardDays[d];if(!hard)c++;
      const id="ea_"+t.id+"_"+d;if(seen[id]||w>=40)return;w++;seen[id]=1;
      const e=evBase("rescheduled",t,{from:d,to:evAdd(d,1),n:c,auto:true,reasonText:""});
      e.id=id;e.ts=new Date(d+"T23:59:00").getTime();e.wd=d;e.src="auto";e.hardDay=hard;evSave(e)})});
  const k=Object.keys(seen);if(k.length>3000)k.slice(0,k.length-3000).forEach(x=>delete seen[x]);
  try{localStorage.setItem("ev-auto",JSON.stringify(seen))}catch(_){}}
function evCheckSheet(){
  if(!evActive()||document.getElementById("ev-sheet"))return;
  if(evSheetCap()>=2)return;
  const c=tasks.filter(t=>t.status!=="done"&&!t.park&&!t.repeat&&evCount(t)>=3).sort((a,b)=>evCount(b)-evCount(a))[0];
  if(!c)return;
  try{localStorage.setItem("ev-sheets",JSON.stringify({d:today(),n:evSheetCap()+1}))}catch(_){}
  evSheet(c,"menu")}
function evSheet(t,mode,keep){
  let el=document.getElementById("ev-sheet");
  if(!el){el=document.createElement("div");el.id="ev-sheet";el.className="ev-back";document.body.appendChild(el)}
  const n=evCount(t),openSubs=subsOf(t.id).some(s=>s.status!=="done");
  const head=`<h2 id="ev-h">«${esc(clip(t.title,60))}» اتأجل ${n} مرات</h2>`;
  let body="";
  if(mode==="menu")body=`<p>اختار حاجة تحركه:</p>
    <button type="button" class="btn" data-evd="split">يتقسم لخطوة أصغر</button>
    <button type="button" class="btn" data-evd="hour">يتحدد له ساعة</button>
    <button type="button" class="btn" data-evd="drop" ${openSubs?"disabled":""}>يتشال${openSubs?" (عنده خطوات مفتوحة)":""}</button>
    <button type="button" class="btn" data-evd="park">يتركن بقرار</button>
    <button type="button" class="btn" data-evd="nodate">أجّله وشيل الديدلاين</button>
`;
  else if(mode==="split")body=`<label>أصغر خطوة تبدأ بيها؟<input id="ev-in" maxlength="160" autocomplete="off"></label><div class="ev-row"><button type="button" class="btn" data-evgo="split">ضيف الخطوة النهارده</button><button type="button" class="btn" data-evd="menu">رجوع</button></div>`;
  else if(mode==="hour")body=`<label>اليوم<select id="ev-day"><option value="0">النهارده</option><option value="1">بكره</option></select></label><label>الساعة<input id="ev-time" type="time" value="${keep&&keep.time||"20:00"}"></label><div class="ev-row"><button type="button" class="btn" data-evgo="hour">ثبّت</button><button type="button" class="btn" data-evd="menu">رجوع</button></div>`;
  else if(mode==="drop")body=`<label>ليه بتشيله؟ (لازم سبب قصير)<input id="ev-in" maxlength="200" autocomplete="off" placeholder="اكتب السبب بكلامك"></label><p>التاسك بيتقفل بالسبب ده ومش بيتمسح. ومش بيتحسب إنه خلص النهارده.</p><div class="ev-row"><button type="button" class="btn" data-evgo="drop">شيله</button><button type="button" class="btn" data-evd="menu">رجوع</button></div>`;
  else if(mode==="nodate")body=`<p>التاسك بيفضل مفتوح بس من غير يوم ولا ديدلاين، والعدّاد بيبدأ من صفر.</p><div class="ev-row"><button type="button" class="btn" data-evgo="nodate">أجّله</button><button type="button" class="btn" data-evd="menu">رجوع</button></div>`;
  else if(mode==="park")body=`<label>ليه بتركنه؟ (اختياري)<input id="ev-in" maxlength="120" autocomplete="off"></label><div class="ev-row"><button type="button" class="btn" data-evgo="park">اركنه</button><button type="button" class="btn" data-evd="menu">رجوع</button></div>`;
  el.innerHTML=`<div class="ev-sheet" role="dialog" aria-modal="true" aria-labelledby="ev-h">${head}${body}</div>`;
  el.dataset.tid=t.id;const f=el.querySelector("input,select,button");if(f)f.focus()}
async function evDecide(t,kind){
  const n=evCount(t),T=today();window.evSrc="decision";let ok=false;const dropWhy=kind==="drop"?(($("#ev-in")||{}).value||"").trim():"";
  try{
    if(kind==="split"){const title=($("#ev-in")||{}).value.trim();if(!title)return false;
      ok=await write("t"+sid(),{title:title.slice(0,160),area:t.area,kind:t.kind||"",pri:t.pri||"blue",client:t.client||"",stage:"",due:"",notes:"",status:"open",planDate:T,createdAt:Date.now(),doneAt:null,doneDate:null,parentId:t.parentId||t.id},true)
        &&await write(t.id,{planDate:"",ppFrom:T})}
    else if(kind==="hour"){const date=$("#ev-day").value==="1"?plusDays(1):T,tm=$("#ev-time").value||"20:00";
      const [h,m]=tm.split(":").map(Number),e=String(Math.min(23,h+1)).padStart(2,"0")+":"+String(m).padStart(2,"0");
      ok=await write(t.id,{planDate:date,slot:{date,start:tm,end:e},ppFrom:T})}
    else if(kind==="drop"){const why=($("#ev-in")||{}).value.trim();if(!why){toast("اكتب سبب قصير الأول");return false}
      /* 11 Dec: a dropped task is closed but is NOT «done today»: doneDate stays empty so no done list / counter / chart counts it; droppedDate keeps the day */
      ok=await applyDone(t,true,{closeNote:"اتشال بعد "+n+" تأجيلات: "+why,dropped:true,droppedDate:T,dropReason:why,doneDate:null,doneAt:null,ppFrom:T})}
    else if(kind==="nodate"){ok=await write(t.id,{planDate:"",due:"",ppFrom:T})}
    else if(kind==="park"){const why=($("#ev-in")||{}).value.trim();ok=await write(t.id,{planDate:"",park:{at:Date.now(),why},ppFrom:T})}
  }finally{window.evSrc=null}
  if(ok){evSave(evBase({split:"split",hour:"slot",drop:"dropped",park:"parked",nodate:"deadline_cleared"}[kind],t,{decision:kind,n,src:"sheet",...(kind==="drop"?{reasonText:dropWhy}:{})}));
    const s=document.getElementById("ev-sheet");if(s)s.remove();render();toast({split:"اتضافت الخطوة",hour:"اتثبتت الساعة",drop:"اتقفل بنوت",park:"اتركن",nodate:"اتأجّل من غير ديدلاين"}[kind]);setTimeout(evCheckSheet,400)}
  return ok}
document.addEventListener("click",async e=>{
  const sh=e.target.closest("#ev-sheet");if(!sh)return;
  const t=tasks.find(x=>x.id===sh.dataset.tid);if(!t)return;
  const b=e.target.closest("[data-evd]");
  if(b){const k=b.dataset.evd;
    evSheet(t,k);return}
  const g=e.target.closest("[data-evgo]");if(g)await evDecide(t,g.dataset.evgo)});
/* forced: no Escape, no backdrop click */
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.getElementById("ev-sheet")){e.preventDefault();e.stopPropagation()}},true);''')
css(r'''.task .meta .tag.ev-n,.sub .meta .tag.ev-n{color:var(--muted)}
.task .meta .tag.ev-n.hot,.sub .meta .tag.ev-n.hot{color:var(--red)}
.ev-back{position:fixed;inset:0;z-index:90;background:rgba(0,0,0,.45);display:grid;place-items:center;padding:16px}
.ev-sheet{background:var(--sheet);color:var(--ink);border:1px solid var(--line);border-radius:14px;padding:18px;max-width:420px;width:100%;display:flex;flex-direction:column;gap:10px;max-height:90vh;overflow:auto}
.ev-sheet h2{font-size:16px;margin:0}.ev-sheet p{margin:0;color:var(--muted);font-size:13px}
.ev-sheet .btn{width:100%;min-height:44px}.ev-sheet .btn[disabled]{opacity:.5}
.ev-sheet label{display:flex;flex-direction:column;gap:4px;font-size:13px}.ev-sheet input,.ev-sheet select{font:inherit;min-height:44px;padding:6px 10px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:var(--ink)}
.ev-sheet .ev-chips{display:flex;flex-wrap:wrap;gap:6px}.ev-sheet .ev-chips .ds-c{font:inherit;font-size:13px;min-height:44px;padding:6px 12px;border:1px solid var(--line);border-radius:999px;background:var(--paper);color:var(--ink);cursor:pointer}
.ev-sheet .ev-row{display:flex;gap:8px}.ev-sheet .ev-row .btn{flex:1}''')
