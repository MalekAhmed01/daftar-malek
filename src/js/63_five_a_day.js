/* ===== five tasks a day =====
   «اليوم» opens with five tasks at most, and the others wait under «إن بقي وقت». Which is which is worked out when the page is drawn, like the box in
   48_needs_a_day.js: the page moves and writes nothing by itself, so two devices never disagree. Two days are kept on a task, each with something the user did:
     pick: the day it was put in «اليوم» by hand. It always shows on that day;
     out:  the day it left the five (finished, put off, skipped, sent to the client). Its place stays empty until midnight, so nothing comes up
           instead of it, and the day only gets shorter. One that waited under the line had no place, and gets no such mark.
   var and function: the first draw can come before this file runs. */
var FD_MAX=5, fdOpen=false;
/* shown however many there are: a deadline up to tomorrow, or put here by hand today */
function fdMust(t){return dueSoon(t)||t.pick===today()}
/* the days before today it was planned for and not done. It does not start again at ppFrom: putting a task off today must not change its place */
function fdMissed(t){
  const T=today(),s=new Set((t.pp||[]).filter(d=>d<T));
  if(t.planDate&&t.planDate<T&&!isLong(t))evDays(t.planDate,evAdd(T,-1)).forEach(d=>s.add(d));
  return s.size}
/* must show, then important, then what repeats (it is for today only), then the other two priorities. Among equals, the one put off fewer times */
function fdRank(t){return fdMust(t)?0:t.pri==="red"?1:t.repeat?2:t.pri==="black"||!t.pri?4:3}
/* finished after midnight and counted on the evening before (01_core.js nightFix): not a task of today */
function fdNight(t){const at=t.status==="done"&&t.doneAt?new Date(t.doneAt):null;return !!at&&at.getHours()<6&&ymd(at)===today()&&t.doneDate!==today()}
/* a task that left the five today: its place stays empty.
   A finished repeating task leaves a copy of itself: the task keeps the place, not the copy too */
function fdLeft(t){return t.out===today()&&!t.repeatOf&&!fdNight(t)&&!inToday(t)}
function fdSplit(){
  const places=FD_MAX-tasks.filter(fdLeft).length;
  const all=sortTasks(tasks.filter(inToday)).map(t=>{const rank=fdRank(t);return {t,rank,missed:rank?fdMissed(t):0}});
  all.sort((a,b)=>a.rank-b.rank||a.missed-b.missed);
  const front=[],rest=[];
  all.forEach(({t,rank},i)=>(i<places||!rank?front:rest).push(t));
  return {front:sortTasks(front),rest:sortTasks(rest)}}
/* {front, rest}: every task of «اليوم», once. A draw asks for it several times */
function dayPlan(){return drawIx?drawMap("day",tasks,fdSplit):fdSplit()}
/* the first task to work on: one of the five, and one of the others when they are over */
function dayFirst(){const {front,rest}=dayPlan();return front[0]||rest[0]}
/* every change of a task passes here (write(), 20_eventlog.js), with what is about to be saved */
function fdPrep(data,old){
  if(window.evSrc==="undo")return data;
  const T=today(),t={...old,...data};
  if(data.planDate===T&&t.status!=="done"&&!("pick" in data))data={...data,pick:T};
  /* whether it had a place is known only now: what is being saved can change its order */
  if(old&&inToday(old)&&!inToday(t)){const out=dayPlan().front.includes(old)?T:"";if(out!==(old.out||""))data={...data,out}}
  return data}
/* a task added to the five sends the last of them under the line: the message names it. was: the ids that showed before */
function fdShown(){return new Set(dayPlan().front.map(t=>t.id))}
function fdPushed(was){const t=dayPlan().rest.find(x=>was.has(x.id));return t?`، وانتقلت «${clip(t.title,24)}» إلى «إن بقي وقت»`:""}

function fdBox(rest){
  return rest.length?`<section class="section fd ${fdOpen?"":"folded"}"><h2><button type="button" class="fold" data-fdfold="1" aria-expanded="${fdOpen}">${ARR}<span class="h-t">إن بقي وقت: ${rest.length}</span></button></h2>${fdOpen?rest.map(t=>row(t,{timer:true,rest:true})).join(""):""}</section>`:""}
/* nothing of the five is left, and there are others */
function fdOver(some){
  return `<div class="empty big-empty ${some?"all-done":""}" role="status">${some?`اكتملت مهام اليوم <span aria-hidden="true">✓</span> يمكنك التوقف هنا، والباقي لا يحتاج منك شيئاً الآن.`
    :"لا مهام باقية في اليوم. خذ واحدة من «إن بقي وقت» إن أردت."}</div>`}
async function fdUp(id){
  const t=tasks.find(x=>x.id===id);if(!t)return;
  const undo=undoMove(t),was=fdShown(),all=()=>[...document.querySelectorAll("#view [data-fdup]")];
  const at=all().findIndex(e=>e.dataset.fdup===id&&e===document.activeElement);
  /* only the mark: its day stays, or the days it was put off would look like none */
  if(!await write(id,{pick:today()}))return;
  render();toast(`انتقلت «${clip(t.title,24)}» إلى مهام اليوم`+fdPushed(was)+capHeld(),undo,id);
  /* the keyboard goes on from where it was (a redraw follows the task that moved): to the button that took this one's place, or to the line */
  if(at<0)return;
  const l=all(),to=l[Math.min(at,l.length-1)]||document.querySelector("#view [data-fdfold]");
  if(to)to.focus({preventScroll:true})}
document.addEventListener("click",e=>{
  if(e.target.closest("[data-fdfold]")){fdOpen=!fdOpen;render();const n=document.querySelector("[data-fdfold]");if(n)n.focus({preventScroll:true});return}
  const b=e.target.closest("[data-fdup]");if(!b)return;
  /* the second tap of a double tap lands on the button that took this one's place, as in 48_needs_a_day.js */
  const id=b.dataset.fdup;
  if(e.detail&&id!==ndLast.id&&e.timeStamp-ndLast.at<400&&Math.hypot(e.clientX-ndLast.x,e.clientY-ndLast.y)<24)return;
  ndLast={id,at:e.timeStamp,x:e.clientX,y:e.clientY};fdUp(id)});
