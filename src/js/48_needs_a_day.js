/* ===== «تحتاج إلى موعد» (#77): tasks that wait for the user to give them a day =====
   Nothing is moved or written for this: where a task belongs is worked out when the page is drawn, from what is stored. So two devices
   can never disagree, and a task comes back as soon as it gets a day. var and function: the first draw can come before this file runs.
   In the box: an open task with no deadline (a main task that holds others may have one, until it is near), not repeating, not marked «لاحقاً», with no day ahead of it, and one of
     - put off 3 days or more (the count restarts from ppFrom);
     - a main task that holds others (a project, a course, a book) whose day passed: «اليوم» shows those on their day only;
     - a main task created from ND_FROM on that never had a day. */
var ND_DAYS=3, ND_FROM="2026-12-26", ndOpenBox=false, ndNoDay=false;
/* the days a task was planned and not done. Unlike evCountFrom it starts neither at the event log's first day nor skips the days the log
   was off: the rule is the same with the log on or off, before its settings arrive, and for tasks from before it. «enough» stops the
   count there: this runs for every task at every draw, and a task can wait for months */
function ndCount(t,enough=Infinity){
  if(!t||t.status==="done"||t.repeat||inReview(t))return 0;
  const after=t.ppFrom||"",floor=evFloor(t),seen=new Set();let n=0;
  const add=d=>{if(d>after&&d>=floor&&!seen.has(d)){seen.add(d);n++}};
  (t.pp||[]).forEach(add);
  const s0=t.planDate||t.due;
  if(n<enough&&s0&&s0<today()&&!isLong(t)){
    let d=after>=s0?evAdd(after,1):s0;if(floor>d)d=floor;
    for(let i=0;i<60&&n<enough&&d<today();i++,d=evAdd(d,1))add(d)}
  return n}
function needsDay(t){
  /* a day of today or later is one that was chosen: the third «أجّل» takes the day off, and a day given by hand always shows */
  if(!t||t.status==="done"||t.repeat||inReview(t)||(t.due&&(!isLong(t)||dueSoon(t)))||t.park||(t.planDate&&t.planDate>=today()))return false;
  if(ndCount(t,ND_DAYS)>=ND_DAYS)return true;
  if(t.parentId)return false;
  if(t.planDate)return isLong(t)&&!subsOf(t.id).some(s=>s.status!=="done"&&s.planDate>=today());
  return !t.ppFrom&&!(t.pp||[]).length&&!t.lessonOf&&!t.assignee&&!!t.createdAt&&ymd(new Date(t.createdAt))>=ND_FROM&&!isLong(t)}
/* a deadline that puts nothing in «اليوم» by itself: put off to «لاحقاً» when it had come already, or somebody else's task, until a day it was given here */
function dueQuiet(t){return !!t.park&&t.due<=ymd(new Date(t.park.at||0))||!!t.assignee&&(!t.planDate||t.planDate>today())}
/* a deadline today, tomorrow or past puts a task in «اليوم» by itself, unless it was given a day of its own up to the deadline */
function dueSoon(t){return !!t.due&&t.due<=plusDays(1)&&!dueQuiet(t)&&!(t.planDate&&t.planDate>today()&&t.planDate<=t.due)}
/* a deadline today or past keeps a task in «اليوم» whatever day it is given: the message after putting it off says so */
function dueStays(t){return !t.repeat&&!!t.due&&t.due<=today()}
/* its deadline alone keeps it in «اليوم»: taking its day off would change nothing on that page */
function dueHolds(t){return !t.repeat&&!!t.due&&t.due<=plusDays(1)&&!dueQuiet({...t,planDate:""})}
/* «it is on a day»: what the «today» buttons and the row menu show and undo, so that each does what its words say */
function planOn(t){
  if(needsDay(t))return false;
  if(t.planDate&&(isLong(t)?t.planDate===today():t.planDate<=today()))return true;
  return t.planDate>today()||(view==="today"&&dueSoon(t))}
/* the days missed by moving a task from one day to another (or to none): kept in task.pp */
function ndMissed(from,to){
  const T=today();
  if(from&&to&&to>from)return [from,...evDays(evAdd(from,1),evAdd(to,-1)).filter(x=>x<=T)];
  if(from&&!to&&from<=T)return evDays(from,T);
  return []}
/* the same for a task that is moved: the days it waited in the box are not missed days, it was not in «اليوم» then. A sheet of one of them must stay as it was */
function ndMissedBy(old,to){
  const l=ndMissed(old.planDate||"",to);if(!l.length||!needsDay(old))return l;
  if(isLong(old))return l.slice(0,1);
  const after=old.ppFrom||"",floor=evFloor(old),had=new Set((old.pp||[]).filter(d=>d>after&&d>=floor)),out=[];
  for(const d of l){if(had.size>=ND_DAYS)break;out.push(d);if(d>after&&d>=floor)had.add(d)}
  return out}
/* where the count starts again for a task given the day «to» on purpose */
function ndFresh(to){const before=evAdd(to,-1);return before<today()?before:today()}
/* on its day, today or earlier, and not waiting for a new one */
function onDay(t){return !!t.planDate&&t.planDate<=today()&&!needsDay(t)}
/* every change of a task's day passes here (write(), 20_eventlog.js) */
function ndPrep(id,data,isNew){
  if(isNew||window.evSrc==="undo"||window.evSrc==="decision")return data;
  const old=tasks.find(x=>x.id===id);if(!old)return data;
  /* a deadline is an appointment too: it takes «لاحقاً» off */
  if(data.due&&data.due!==(old.due||"")&&old.park&&!("park" in data))data={...data,park:null};
  if(old.repeat||!("planDate" in data))return data;
  const to=data.planDate||"",from=old.planDate||"";
  if(to&&!("ppFrom" in data)&&needsDay(old))return {...data,ppFrom:ndFresh(to)};
  /* a day removed by hand is a decision: the task does not come back to the box for it */
  if(!to&&from&&!("ppFrom" in data)&&needsDay({...old,planDate:"",pp:[...(old.pp||[]),...ndMissed(from,"")]}))return {...data,ppFrom:today()};
  return data}
/* after the days missed are on the row: the third postponement of today's work takes the day off, and the task is in the box */
function ndAfter(id,data,old){
  if(!old||old.repeat||!data.planDate||window.evSrc==="undo")return data;
  const from=old.planDate||"";
  if(!from||from>today()||data.planDate<=from||data.planDate<=today())return data;
  const t={...old,...data};
  if(t.due||t.status==="done"||ndCount(t)<ND_DAYS)return data;
  return {...data,planDate:""}}

function ndRow(t){
  const p=parentOf(t),where=p?"↳ "+clip(p.title):t.client||AREA[t.area]||"";
  const b=(k,l)=>`<button type="button" class="mini" data-nd="${esc(k)}" data-ndid="${esc(t.id)}">${l}</button>`;
  return `<div class="nd-row p-${esc(t.pri||"black")}" data-ndrow="${esc(t.id)}">
    <button class="check" data-toggle="${esc(t.id)}" type="button" aria-label="خلص، ${PRI_N[PRI_KEY(t)]}، ${esc(t.title)}"></button>
    <button type="button" class="nd-t" data-edit="${esc(t.id)}"><span class="title" dir="auto">${esc(t.title)}</span><small dir="auto">${esc(where)}</small></button>
    <div class="nd-acts" role="group" aria-label="موعد «${esc(clip(t.title,30))}»">${b("today","اليوم")}${b("tomorrow","غداً")}${b("later","لاحقاً")}</div></div>`}
function ndBox(){
  const l=sortTasks(tasks.filter(needsDay));if(!l.length)return "";
  return `<section class="section nd ${ndOpenBox?"":"folded"}"><h2><button type="button" class="fold" data-ndfold="1" aria-expanded="${ndOpenBox}">${ARR}<span class="h-t">تحتاج إلى موعد: ${l.length}</span></button></h2>${ndOpenBox?l.map(ndRow).join(""):""}</section>`}
var ndLast={id:"",at:-1e9,x:0,y:0};
async function ndGive(id,kind){
  const t=tasks.find(x=>x.id===id);if(!t)return;
  const undo=undoMove(t),at=[...document.querySelectorAll("#view [data-ndrow]")].findIndex(e=>e.dataset.ndrow===id);
  const name=`«${clip(t.title,30)}»`;let ok=false,said="";
  if(kind==="later"){
    said=`انتقلت ${name} إلى «لاحقاً»، وتجدها في «الكل» تحت «بدون يوم»`;
    window.evSrc="decision";
    try{const p=write(id,{planDate:"",park:{at:Date.now(),why:""},ppFrom:today()});window.evSrc=null;ok=await p}finally{window.evSrc=null}
    if(ok)evSave(evBase("parked",t,{src:"ui"}))}
  else{
    said=kind==="today"?`انتقلت ${name} إلى «اليوم»`:`انتقلت ${name} إلى الغد`;
    ok=await write(id,{planDate:kind==="today"?today():plusDays(1)})}
  render();
  if(!ok)return;
  toast(said+capHeld(),undo,id);
  /* the keyboard stays where it was: on the task that took this one's place */
  if(at<0||document.activeElement!==document.body)return;
  const rows=[...document.querySelectorAll("#view [data-ndrow]")],next=rows[Math.min(at,rows.length-1)];
  const to=next?next.querySelector('[data-nd="'+kind+'"]'):document.querySelector("#view [data-ndfold]");
  if(to)to.focus({preventScroll:true})}
document.addEventListener("click",e=>{
  const f=e.target.closest("[data-ndfold]");
  if(f){ndOpenBox=!ndOpenBox;render();const n=document.querySelector("[data-ndfold]");if(n)n.focus({preventScroll:true});return}
  const b=e.target.closest("[data-nd]");if(b){
    /* the second tap of a double tap lands on the task that took this one's place (a press of the keyboard has no place: detail 0) */
    const id=b.dataset.ndid;
    if(e.detail&&id!==ndLast.id&&e.timeStamp-ndLast.at<400&&Math.hypot(e.clientX-ndLast.x,e.clientY-ndLast.y)<24)return;
    ndLast={id,at:e.timeStamp,x:e.clientX,y:e.clientY};ndGive(id,b.dataset.nd);return}
  if(e.target.closest("[data-noday]")){ndNoDay=!ndNoDay;renderChips();render();const n=document.querySelector("#chips [data-noday]");if(n)n.focus({preventScroll:true})}});
