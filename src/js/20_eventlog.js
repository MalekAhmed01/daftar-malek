/* ===== event log: what happened to each task, and how many times it was postponed ===== */
const EV_DEF=[{k:"tired",t:"تعبان"},{k:"eyes",t:"عيني"},{k:"sleep",t:"نوم"},{k:"money",t:"ضغط فلوس"},{k:"urgent",t:"شغل أهم طلع"},{k:"start",t:"ماكنتش عارف أبدأ"},{k:"forgot",t:"نسيت"},{k:"bored",t:"زهق"},{k:"other",t:"تاني"}];
let evCfg={since:"",reasons:EV_DEF,hardDays:{}}, evReady=false, evInit=false;
/* on in the owner's notebook (GitHub). In an account (Supabase) it is a switch in Settings, «on» in config/eventlog: off until it is turned on;
   a notebook moved from GitHub has the row without «on», and stays on. The daily sheet goes with it. */
const evGh=()=>!!(db&&db.cfg&&(db.cfg.branch==="test"||((db.cfg.branch||"main")==="main"&&!/\/(beta|demo|test)(\/|$)/.test(location.pathname))));
const evAcc=()=>!!(db&&db.current&&!db.cfg);
let evRow=null,evWas=false,evSeen=false;
const evOn=()=>evGh()||(evAcc()&&!!evRow&&!!evRow.since&&evRow.on!==false);
const evActive=()=>evOn()&&evReady&&!!evCfg.since&&today()>=evCfg.since;
let evId="";const evDev=()=>{let d=evId||localStorage.getItem("ev-dev");if(!d){d=evId=Math.random().toString(36).slice(2,5);try{localStorage.setItem("ev-dev",d)}catch(_){}}return d};
const evWd=ts=>ymd(new Date((ts||Date.now())-6*36e5));
const evAdd=(d,n)=>ymd(new Date(new Date(d+"T12:00").getTime()+n*864e5));
/* days the switch was off: [from, the day it was turned on again]. Nothing is counted, written or asked for them */
const evOff=d=>(evCfg.offs||[]).some(p=>Array.isArray(p)&&d>=p[0]&&d<p[1]);
function evDays(a,b){const o=[];if(!a||!b||a>b)return o;let d=a;while(d<=b&&o.length<60){o.push(d);d=evAdd(d,1)}return o}
function evBoot(d){
  evRow=d.exists?d.data()||{}:null;
  const turned=evAcc()&&(evWas!==evOn()||!evSeen);evWas=evOn();evSeen=true;
  if(turned){if(!evWas){evReady=false;const e=document.getElementById("ev-sheet");if(e)e.remove();if(document.getElementById("dsheet"))dsClose()}setTimeout(render,0)}
  if(!evOn())return;
  if(d.exists){const x=d.data()||{};evCfg={since:x.since||"",reasons:Array.isArray(x.reasons)&&x.reasons.length?x.reasons:EV_DEF,hardDays:x.hardDays&&typeof x.hardDays==="object"?x.hardDays:{},
      sheetTime:x.sheetTime||"21:00",hd:x.hd||{min:3,pct:25},offs:Array.isArray(x.offs)?x.offs:[]};evReady=true;
    if(view==="today")render();setTimeout(()=>{evAutoSoon(0);if(view==="today")evCheckSheet()},2500)}
  /* 12 Dec 2026 (review 3.2): the defaults are written only when GitHub itself says the doc is missing, never from the saved copy
     (an old copy on this device would reset `since` for every device); and with create, which a replay drops when the doc exists by then. */
  else if(!evInit&&!d.fromCache){evInit=true;evCfg={since:today(),reasons:EV_DEF,hardDays:{}};evReady=true;try{const r=db.collection("config").doc("eventlog");(r.create||r.set)(evCfg)}catch(_){}}
}
/* the switch. First time: from today on. The row is made only if there is none (another device may have turned it on long ago).
   The server is asked first, 3 seconds at most: another device may have used the switch since this page read it, and its days off must stay */
document.addEventListener("change",async e=>{if(!e.target||e.target.id!=="ds-on")return;
  const on=e.target.checked;e.target.disabled=true;setSync("busy","بيحفظ…");
  await Promise.race([db.current(["config"]).catch(()=>{}),new Promise(r=>setTimeout(r,3000))]);
  const free=document.activeElement===document.body;   // the keyboard goes back to the switch, unless something else is being typed in by now
  if(on!==evOn())evTurn(on);else db.saved();
  render();const n=document.getElementById("ds-on");if(n&&free)n.focus({preventScroll:true})});
function evTurn(on){const had=evRow,r=db.collection("config").doc("eventlog");
  if(on&&!had)r.create({on,since:today(),reasons:EV_DEF,hardDays:{}});
  /* the days it was off are remembered when it is turned on again; off and on on the same day is nothing */
  r.update(!on?{on,offAt:today()}:!had?{on}:{on,offAt:"",...(had.since?{}:{since:today()}),
    ...(had.offAt&&had.offAt<today()?{offs:[...(Array.isArray(had.offs)?had.offs:[]),[had.offAt,today()]].slice(-50)}:{})})}
const evShard=ts=>{const d=new Date(ts||Date.now());return "events-"+d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+evDev()};
function evSave(e){if(!evActive())return;if(e.type==="rescheduled"&&e.reason===undefined)e.reason=null;try{db.collection(evShard(e.ts)).doc(e.id).set(e)}catch(_){}}
function evBase(type,t,extra){const ts=Date.now();
  return {id:"e_"+evDev()+"_"+ts+"_"+Math.random().toString(36).slice(2,5),schema:1,source:"daftar",dev:evDev(),ts,tz:-new Date().getTimezoneOffset(),wd:evWd(ts),type,
    task:t?t.id:null,series:null,parent:(t&&t.parentId)||null,area:(t&&t.area)||"",pri:(t&&t.pri)||"",src:window.evSrc||"ui",hardDay:!!evCfg.hardDays[today()],private:true,...(extra||{})}}
/* the counter: days the task was planned and not done = explicit pushes (task.pp) + the days it silently rolled over since planDate */
/* 13 Dec: days before the task was created can never be postponements (a task added today with an old due date started at 0) */
const evFloor=t=>t&&t.createdAt?evWd(t.createdAt):"";
function evCountFrom(t){
  if(!t||t.status==="done"||t.repeat)return 0;const s=new Set(t.pp||[]);
  const s0=t.planDate||t.due;/* 10 Dec: a task with only a due date counts from that day (its due day passed without it being done) */
  if(s0&&s0<today()&&!isLong(t))evDays(s0,evAdd(today(),-1)).forEach(d=>s.add(d));
  const fl=evFloor(t);let n=0;s.forEach(d=>{if(d>=evCfg.since&&d>(t.ppFrom||"")&&d>=fl&&!evCfg.hardDays[d]&&!evOff(d))n++});return n}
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
  if(src==="undo"){if(old)evs.push(mk("undone",{from:old.planDate||"",to:data.planDate||""}));return {data:d,evs,push:false}}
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
  // a task that is opened again was not delivered (#167): every way of opening it comes through here
  if(!isNew&&data.status==="open"&&!("deliveredOn" in data)){const o=tasks.find(x=>x.id===id);if(o&&o.deliveredOn)data={...data,deliveredOn:null}}
  // when it was marked finished, for a client with an agreement: doneAt can be an earlier day
  if(data.status==="done"){const o=isNew?null:tasks.find(x=>x.id===id),n=data.client!==undefined?data.client:o&&o.client;if((!o||o.status!=="done")&&n&&dealsOf(n).length)data={...data,closedAt:Date.now()}}
  /* a parked task that gets a day is not parked any more (with the log on, evPrep does it) */
  if(!isNew&&data.planDate&&!("park" in data)&&!evActive()){const o=tasks.find(x=>x.id===id);if(o&&o.park)data={...data,park:null}}
  let d=data,evs=[],push=false;
  if(evActive()){try{const old=isNew?null:tasks.find(x=>x.id===id);const r=evPrep(id,data,isNew,old);d=r.data;evs=r.evs;push=r.push}catch(_){d=data;evs=[]}}
  const okk=await writeRaw(id,d,isNew);
  if(okk&&evs.length){evs.forEach(evSave);if(push){const u=window.toastUndo&&window.toastUndo.tid===id?window.toastUndo:null;setTimeout(evCheckSheet,300);
    if((window.evSrc||"ui")==="ui")try{const t=tasks.find(x=>x.id===id),n=evCount(t);
      if(n&&u){if(n>=2)toast(u.m+" · "+(n===2?"المرة الجاية هتحتاج قرار":"دي المرة رقم "+n+"، لازم قرار"),u.fn,id)}
      else if(n)toast(n===1?"اتأجل مرة — اتسجلت":n===2?"اتأجل مرتين — المرة الجاية هتحتاج قرار":"اتأجل "+n+" مرات — لازم قرار")}catch(_){}}}
  return okk}
function evStarted(t){if(evActive())evSave(evBase("started",t,{}))}
/* the reason for a postponement is NOT asked here: it is a line in the end-of-day sheet (M3), saved as a `reason_set` event */
/* «يوم صعب» has NO button anywhere. evCfg.hardDays is filled later from the data (analytics, M4); until then it stays empty. */
/* forced decision at 3 postponements (max 2 sheets a day, the rest wait for tomorrow) */
function evSheetCap(){try{const x=JSON.parse(localStorage.getItem("ev-sheets")||"null");return x&&x.d===today()?x.n:0}catch(_){return 0}}
/* 10 Dec: a day that passed with the task planned/due and not done IS a postponement, even if nobody pressed «أجّل».
   Counted at read time (evCountFrom) and ALSO written once as a `rescheduled` event {auto:true,src:"auto"}, id ea_<task>_<day>, so the log and the analytics see it.
   Analytics: one rescheduled per (task, from-day); prefer the explicit one when both exist. */
/* 24 Dec: only from tasks GitHub has just confirmed: a task finished or moved on another device is not «rescheduled» from an old copy.
   false = not now (no answer yet): tried again in a minute. */
let evAutoT=0;
function evAutoSoon(ms){clearTimeout(evAutoT);evAutoT=setTimeout(()=>evAutoLog().then(done=>{if(done===false)evAutoSoon(60000)},()=>{}),ms)}
/* what would be written, from the tasks in memory: closed «dropped» tasks still counted as done, and missed days not logged here yet */
function evAutoPlan(){
  const drop=tasks.filter(t=>t.status==="done"&&!t.dropped&&t.doneDate&&/^اتشال بعد \d+ تأجيلات/.test(t.closeNote||""));
  let seen={};try{seen=JSON.parse(localStorage.getItem("ev-auto")||"{}")}catch(_){}
  const y=evAdd(today(),-1),miss=[];
  tasks.forEach(t=>{
    if(!t||t.status==="done"||t.repeat||t.park||isLong(t))return;const s0=t.planDate||t.due;if(!s0||s0>y)return;
    const fl=evFloor(t);let c=(t.pp||[]).filter(d=>d>=evCfg.since&&d>(t.ppFrom||"")&&d>=fl&&!evCfg.hardDays[d]&&!evOff(d)).length;
    evDays(s0,y).forEach(d=>{
      if(d<evCfg.since||d<fl||evOff(d)||d<=(t.ppFrom||"")||(t.pp||[]).includes(d))return;
      const hard=!!evCfg.hardDays[d];if(!hard)c++;
      const id="ea_"+t.id+"_"+d;if(seen[id]||miss.length>=40)return;seen[id]=1;miss.push({t,d,c,hard,id})})});
  return {drop,miss,seen}}
async function evAutoLog(){
  if(!evActive())return;
  if(!["tasks","config"].every(n=>(db.files[n]||{}).fresh))return false;
  let p=evAutoPlan();if(!p.drop.length&&!p.miss.length)return;
  if(!await db.current(["tasks","config"]))return false;
  if(!evActive())return;   // that answer may be the one that says it was turned off
  p=evAutoPlan();
  p.drop.forEach(t=>{const dd=t.doneDate;window.evSrc="decision";write(t.id,{dropped:true,droppedDate:dd,doneDate:null,doneAt:null}).finally(()=>{window.evSrc=null})});
  p.miss.forEach(({t,d,c,hard,id})=>{
    const e=evBase("rescheduled",t,{from:d,to:evAdd(d,1),n:c,auto:true,reasonText:""});
    e.id=id;e.ts=new Date(d+"T23:59:00").getTime();e.wd=d;e.src="auto";e.hardDay=hard;evSave(e)});
  const k=Object.keys(p.seen);if(k.length>3000)k.slice(0,k.length-3000).forEach(x=>delete p.seen[x]);
  try{localStorage.setItem("ev-auto",JSON.stringify(p.seen))}catch(_){}}
function evCheckSheet(){const tu=window.toastUndo,te=document.getElementById("toast");
  if(tu&&te&&!te.hidden){setTimeout(evCheckSheet,800);return}
  if(!evActive()||movedOn()||document.getElementById("ev-sheet")||document.getElementById("dsheet"))return;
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
  const t=tasks.find(x=>x.id===sh.dataset.tid);if(!t){sh.remove();render();return}   // deleted on another device while the window was open
  const b=e.target.closest("[data-evd]");
  if(b){const k=b.dataset.evd;
    evSheet(t,k);return}
  const g=e.target.closest("[data-evgo]");if(g)await evDecide(t,g.dataset.evgo)});
/* forced: no Escape, no backdrop click */
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.getElementById("ev-sheet")){e.preventDefault();e.stopPropagation()}},true);
const THEME_KEY="daftar-theme";
function themeGet(){try{const v=localStorage.getItem(THEME_KEY);return v==="light"||v==="dark"?v:"auto"}catch(_){return"auto"}}
const DARK_KEY="daftar-dark";
function darkGet(){try{return localStorage.getItem(DARK_KEY)==="graphite"?"graphite":"black"}catch(_){return"black"}}
const LOOK_KEY="daftar-look";
function lookGet(){try{return localStorage.getItem(LOOK_KEY)==="sand"?"sand":"sage"}catch(_){return"sage"}}
