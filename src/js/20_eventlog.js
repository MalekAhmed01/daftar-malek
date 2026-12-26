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
  if(turned){if(!evWas){evReady=false;if(document.getElementById("dsheet"))dsClose()}setTimeout(render,0)}
  if(!evOn())return;
  if(d.exists){const x=d.data()||{};evCfg={since:x.since||"",reasons:Array.isArray(x.reasons)&&x.reasons.length?x.reasons:EV_DEF,hardDays:x.hardDays&&typeof x.hardDays==="object"?x.hardDays:{},
      sheetTime:x.sheetTime||"21:00",hd:x.hd||{min:3,pct:25},offs:Array.isArray(x.offs)?x.offs:[]};evReady=true;
    if(view==="today")render();setTimeout(()=>evAutoSoon(0),2500)}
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
function evPrep(id,data,isNew,old){
  const evs=[];let d=data;const src=window.evSrc||"ui";
  if(src==="decision")return {data:d,evs};
  const mk=(type,x)=>evBase(type,{...(old||{}),...data,id},x);
  if(src==="undo"){if(old)evs.push(mk("undone",{from:old.planDate||"",to:("planDate" in data?data:old).planDate||""}));return {data:d,evs}}
  if(isNew){
    if(data.repeatOf){evs.push(mk("done",{task:data.repeatOf}));return {data:d,evs}}
    evs.push(mk("created",{}));if(data.planDate)evs.push(mk("planned",{from:"",to:data.planDate}));if(data.status==="done")evs.push(mk("done",{}));
    return {data:d,evs}}
  if(!old)return {data:d,evs};
  if(old.repeat){if("skip" in data&&data.skip&&data.skip!==(old.skip||""))evs.push(mk("skipped",{}));return {data:d,evs}}
  const from=old.planDate||"";
  if("planDate" in data&&(data.planDate||"")!==from){
    const to=data.planDate||"",missed=ndMissed(from,to);
    if(missed.length){const pp=[...new Set([...(old.pp||[]),...missed])].sort().slice(-60);d={...d,pp};
      evs.push(mk("rescheduled",{from,to,n:evCountFrom({...old,planDate:to,pp,status:"open"}),reasonText:""}))}
    else evs.push(mk("planned",{from,to}));
    if(to&&old.park)d={...d,park:null}}
  if("status" in data&&data.status!==old.status){if(data.status==="done")evs.push(mk(data.closeNote?"dropped":"done",{}));else evs.push(mk("reopened",{}))}
  return {data:d,evs}}
async function write(id,data,isNew){
  // a task that is opened again was not delivered (#167): every way of opening it comes through here
  if(!isNew&&data.status==="open"&&!("deliveredOn" in data)){const o=tasks.find(x=>x.id===id);if(o&&o.deliveredOn)data={...data,deliveredOn:null}}
  // when it was marked finished, for a client with an agreement: doneAt can be an earlier day. An undo gives it its old state back, so it keeps its old time
  if(data.status==="done"&&window.evSrc!=="undo"){const o=isNew?null:tasks.find(x=>x.id===id),n=data.client!==undefined?data.client:o&&o.client;if((!o||o.status!=="done")&&n&&dealsOf(n).length)data={...data,closedAt:Date.now()}}
  /* a parked task that gets a day is not parked any more (with the log on, evPrep does it) */
  if(!isNew&&data.planDate&&!("park" in data)&&!evActive()){const o=tasks.find(x=>x.id===id);if(o&&o.park)data={...data,park:null}}
  let d=data,evs=[];
  const old=isNew?null:tasks.find(x=>x.id===id),src=window.evSrc||"ui";
  d=data=ndPrep(id,data,isNew);
  if(evActive()){try{const r=evPrep(id,data,isNew,old);d=r.data;evs=r.evs}catch(_){d=data;evs=[]}}
  /* with the log off the days missed are still counted: the box (48_needs_a_day.js) works without it */
  else if(old&&!old.repeat&&"planDate" in data&&src!=="undo"&&src!=="decision"){
    const missed=ndMissed(old.planDate||"",data.planDate||"");
    if(missed.length)d={...data,pp:[...new Set([...(old.pp||[]),...missed])].sort().slice(-60)}}
  const before=d.planDate;d=ndAfter(id,d,old);
  if(before&&!d.planDate){
    /* the log says what is stored: no day, and why */
    evs.forEach(e=>{if(e.type==="rescheduled"){e.to="";e.boxed=true}});
    const u=window.toastUndo&&window.toastUndo.tid===id?window.toastUndo:null;
    toast("تأجلت 3 مرات، فانتقلت إلى «تحتاج إلى موعد»",u&&u.fn,id)}
  const okk=await writeRaw(id,d,isNew);
  if(okk)evs.forEach(evSave);
  return okk}
function evStarted(t){if(evActive())evSave(evBase("started",t,{}))}
/* the reason for a postponement is NOT asked here: it is a line in the end-of-day sheet (M3), saved as a `reason_set` event */
/* «يوم صعب» has NO button anywhere. evCfg.hardDays is filled later from the data (analytics, M4); until then it stays empty. */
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
      const hard=!!evCfg.hardDays[d];if(!t.due&&c>=ND_DAYS&&!hard)return;if(!hard)c++;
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
const THEME_KEY="daftar-theme";
function themeGet(){try{const v=localStorage.getItem(THEME_KEY);return v==="light"||v==="dark"?v:"auto"}catch(_){return"auto"}}
const DARK_KEY="daftar-dark";
function darkGet(){try{return localStorage.getItem(DARK_KEY)==="graphite"?"graphite":"black"}catch(_){return"black"}}
const LOOK_KEY="daftar-look";
function lookGet(){try{return localStorage.getItem(LOOK_KEY)==="sand"?"sand":"sage"}catch(_){return"sage"}}
