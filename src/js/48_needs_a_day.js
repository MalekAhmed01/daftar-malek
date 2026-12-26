/* ===== «تحتاج إلى موعد» (#77): tasks that wait for the user to give them a day =====
   Nothing is moved or written for this: where a task belongs is worked out when the page is drawn, from what is stored. So two devices
   can never disagree, and a task comes back as soon as it gets a day. var and function: the first draw can come before this file runs.
   In the box: an open task with no deadline, not repeating, not marked «لاحقاً», with no day ahead of it, and one of
     - put off 3 days or more (the count restarts from ppFrom);
     - a main task that holds others (a project, a course, a book) whose day passed: «اليوم» shows those on their day only;
     - a main task created from ND_FROM on that never had a day. */
var ND_DAYS=3, ND_FROM="2026-12-26", ndOpenBox=false, ndNoDay=false;
/* the days a task was planned and not done. Unlike evCountFrom it does not start at the event log's first day: the rule is the same
   with the log on or off, and tasks from before it count too */
function ndCount(t){
  if(!t||t.status==="done"||t.repeat)return 0;
  const s=new Set(t.pp||[]),s0=t.planDate||t.due;
  if(s0&&s0<today()&&!isLong(t))evDays(s0,evAdd(today(),-1)).forEach(d=>s.add(d));
  const floor=evFloor(t),hard=evCfg.hardDays||{};let n=0;
  s.forEach(d=>{if(d>(t.ppFrom||"")&&d>=floor&&!hard[d]&&!evOff(d))n++});
  return n}
function needsDay(t){
  if(!t||t.status==="done"||t.repeat||t.due||t.park||(t.planDate&&t.planDate>today()))return false;
  if(ndCount(t)>=ND_DAYS)return true;
  if(t.parentId)return false;
  if(t.planDate)return t.planDate<today()&&isLong(t)&&!subsOf(t.id).some(s=>s.status!=="done"&&s.planDate>=today());
  return !t.ppFrom&&!(t.pp||[]).length&&!t.lessonOf&&!t.assignee&&!!t.createdAt&&ymd(new Date(t.createdAt))>=ND_FROM&&!isLong(t)}
/* a deadline today, tomorrow or past puts a task in «اليوم» by itself, unless it was given a day of its own up to the deadline */
function dueSoon(t){return !!t.due&&t.due<=plusDays(1)&&!(t.planDate&&t.planDate>today()&&t.planDate<=t.due)}
/* a deadline today or past keeps a task in «اليوم» whatever day it is given: the message after putting it off says so */
function dueStays(t){return !t.repeat&&!!t.due&&t.due<=today()}
/* the days missed by moving a task from one day to another (or to none): kept in task.pp */
function ndMissed(from,to){
  const T=today();
  if(from&&to&&to>from)return [from,...evDays(evAdd(from,1),evAdd(to,-1)).filter(x=>x<=T)];
  if(from&&!to&&from<=T)return evDays(from,T);
  return []}
/* where the count starts again for a task given the day «to» on purpose */
function ndFresh(to){const before=evAdd(to,-1);return before<today()?before:today()}
/* on its day, today or earlier, and not waiting for a new one */
function onDay(t){return !!t.planDate&&t.planDate<=today()&&!needsDay(t)}
/* every change of a task's day passes here (write(), 20_eventlog.js) */
function ndPrep(id,data,isNew){
  if(isNew||!("planDate" in data)||window.evSrc==="undo"||window.evSrc==="decision")return data;
  const old=tasks.find(x=>x.id===id);if(!old||old.repeat)return data;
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
    <button class="check" data-toggle="${esc(t.id)}" type="button" aria-label="خلص، ${esc(t.title)}"></button>
    <button type="button" class="nd-t" data-edit="${esc(t.id)}"><span class="title" dir="auto">${esc(t.title)}</span><small dir="auto">${esc(where)}</small></button>
    <div class="nd-acts" role="group" aria-label="موعد «${esc(clip(t.title,30))}»">${b("today","اليوم")}${b("tomorrow","غداً")}${b("later","لاحقاً")}</div></div>`}
function ndBox(){
  const l=sortTasks(tasks.filter(needsDay));if(!l.length)return "";
  return `<section class="section nd ${ndOpenBox?"":"folded"}"><h2><button type="button" class="fold" data-ndfold="1" aria-expanded="${ndOpenBox}">${ARR}<span class="h-t">تحتاج إلى موعد: ${l.length}</span></button></h2>${ndOpenBox?l.map(ndRow).join(""):""}</section>`}
async function ndGive(id,kind){
  const t=tasks.find(x=>x.id===id);if(!t)return;
  const undo=undoMove(t);
  if(kind==="later"){
    toast("انتقلت إلى «لاحقاً»، وتجدها في «الكل»",undo,id);
    let ok=false;window.evSrc="decision";
    try{const p=write(id,{planDate:"",park:{at:Date.now(),why:""},ppFrom:today()});window.evSrc=null;ok=await p}finally{window.evSrc=null}
    if(ok)evSave(evBase("parked",t,{src:"ui"}))}
  else{
    toast(kind==="today"?"انتقلت إلى «اليوم»":"انتقلت إلى الغد",undo,id);
    await write(id,{planDate:kind==="today"?today():plusDays(1)})}
  render()}
document.addEventListener("click",e=>{
  const f=e.target.closest("[data-ndfold]");
  if(f){ndOpenBox=!ndOpenBox;render();const n=document.querySelector("[data-ndfold]");if(n)n.focus({preventScroll:true});return}
  const b=e.target.closest("[data-nd]");if(b){ndGive(b.dataset.ndid,b.dataset.nd);return}
  if(e.target.closest("[data-noday]")){ndNoDay=!ndNoDay;renderChips();render();const n=document.querySelector("#chips [data-noday]");if(n)n.focus({preventScroll:true})}});
