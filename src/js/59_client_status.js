/* ===== the status of a client's work (#263): in progress → review → (edits → review)* → delivered =====
   Kept in task.stage: "" in progress, "review", "edits". Delivered is «done» with deliveredOn (34_clients.js). Anything else stored there by an
   older copy shows as in progress. In review the task is with the client: not in «اليوم», not waiting for a day, and no day counts as put off.
   var and function: the first draw can come before this file runs. */
var ST_N={"":"قيد العمل",review:"مراجعة",edits:"تعديلات",done:"تم التسليم"};
function stJob(t){return !!t&&t.area==="work"&&!!cname(t.client)&&canDeliver(t)}
/* with a day it is not in review, whatever is stored: a page still open on the older version gives a day and leaves the status */
function inReview(t){return !!t&&t.stage==="review"&&!t.planDate&&t.status!=="done"&&stJob(t)}
function stKey(t){return t.stage==="edits"||t.stage==="review"&&!t.planDate?t.stage:""}
/* the word in a task's info line */
function stWord(t){
  if(!stJob(t))return "";
  if(t.status==="done")return t.deliveredOn?`<span class="tag">${ST_N.done}</span>`:"";
  const k=stKey(t);
  return `<button type="button" class="tag st-w st-${esc(k||"doing")}" data-st="${esc(t.id)}" aria-haspopup="menu" aria-expanded="false" aria-label="حالة «${esc(clip(t.title,30))}»: ${ST_N[k]}">${ST_N[k]}</button>`}
/* every change of a task passes here (write(), 20_eventlog.js) */
function stPrep(id,data,isNew){
  if(window.evSrc==="undo")return data;
  const old=isNew?null:tasks.find(x=>x.id===id),t={...old,...data};
  /* finishing a client's work is delivering it, unless it was closed with a note */
  if(data.status==="done"&&(!old||old.status!=="done")&&!("deliveredOn" in data)&&!data.closeNote&&!data.dropped&&stJob(t)){
    const day=data.doneDate||today(),list=dealsOf(t.client);
    /* finished before the first agreement started: it would count in none, so it is left to be delivered by hand */
    return list.length&&!dealFor(list,day)&&(dealFor(list,today())||list.every(d=>d.start>day))?data:{...data,deliveredOn:day}}
  /* «count it on yesterday», or another finish day in its window: the delivery that came with the tick moves with it */
  if(old&&old.status==="done"&&t.status==="done"&&data.doneDate&&!("deliveredOn" in data)&&old.deliveredOn&&old.deliveredOn===old.doneDate&&data.doneDate!==old.doneDate){
    const list=dealsOf(t.client);if(!list.length||dealFor(list,data.doneDate))data={...data,deliveredOn:data.doneDate}}   // not to a day that is in no agreement
  if(!old||old.stage!=="review"||"stage" in data)return data;
  /* opened again: a tick taken back the same day goes back to review, a later opening is new work, today's unless a day was given */
  if(old.status==="done")return data.status==="open"&&(data.planDate||old.doneDate<today())?{...data,stage:"",planDate:data.planDate||today()}:data;
  if(!inReview(old))return old.planDate&&"planDate" in data?{...data,stage:""}:data;
  /* given a day by hand while with the client: it is being worked on again */
  if(data.planDate)return {...data,stage:""};
  /* no longer a client's work: it must not stay with no day and no status */
  if(!stJob(t))return {...data,stage:"",planDate:today()};
  return data}
function stMenu(anchor,id){
  const t=tasks.find(x=>x.id===id);if(!t)return;const k=stKey(t),later=k!=="review"&&!(t.planDate>today());
  openMenu(anchor,["","review","edits","done"].map(s=>mi(`data-stset="${s||"doing"}" data-stid="${esc(id)}"`,ST_N[s],{checked:s===k})).join("")+
    (later?`<button type="button" role="menuitem" data-stset="tomorrow" data-stid="${esc(id)}"><span>أكمل غداً</span></button>`:""),"حالة العمل")}
/* the days a task was planned and not done before today: kept on the row, so the sheets of those days do not change */
function stMissed(t,to){return [...new Set([...(t.pp||[]),...ndMissedBy(t,to).filter(d=>d<today())])].sort().slice(-60)}
async function stSet(id,to){
  const t=tasks.find(x=>x.id===id);if(!t||t.status==="done")return;
  if(to==="done"){await dealDeliver(t);return}
  const T=today(),name=`«${clip(t.title,30)}»`,was=inReview(t),shown=inToday(t);let data,said;
  if(to==="tomorrow"){
    const from={...t,planDate:t.planDate||t.due||""},next=plusDays(1);
    data={planDate:next,pp:stMissed(from,next),park:null};
    /* three days or more counted already: the count starts again, or the day just chosen would be taken off */
    if(needsDay(t)||ndCount({...t,...data})>=ND_DAYS)data.ppFrom=ndFresh(next);
    said=dueStays(t)?`${name}: تكملها غداً، وتبقى ظاهرة لأن موعدها النهائي حلّ`:`تكمل ${name} غداً`}
  else{
    const s=to==="doing"?"":to;if(s===stKey(t))return;
    said=`${name}: ${ST_N[s]}`;
    if(s==="review"){data={stage:s,sentOn:T,askOn:null,planDate:"",pp:stMissed(t,""),ppFrom:T,skip:"",park:null};if(shown)said+="، وخرجت من «اليوم»"}
    /* back from the client, or edits asked for: today's work, counted from today */
    else data=was||(s==="edits"&&!onDay(t))?{stage:s,planDate:T,pp:stMissed(t,T),ppFrom:T,park:null}:{stage:s}}
  const undo=undoOf(id),at=[...document.querySelectorAll("#view [data-st]")].findIndex(e=>e.dataset.st===id);
  /* «decision»: a status chosen is not a postponement, and nothing about it goes in the log */
  window.evSrc="decision";let p;try{p=write(id,data)}finally{window.evSrc=null}
  if(!await p)return;
  render();toast(said+capHeld(),undo(),id);
  /* the keyboard stays where it was: on this task's word, or on the one that took its place */
  const words=[...document.querySelectorAll("#view [data-st]")],b=words.find(e=>e.dataset.st===id)||words[Math.min(at,words.length-1)];
  if(at>=0&&b)b.focus({preventScroll:true})}
/* capture: the word sits inside the row, and a press on the row opens the task */
document.addEventListener("click",e=>{
  const w=e.target.closest&&e.target.closest("[data-st]");
  if(w){e.preventDefault();e.stopPropagation();if(menuAnchor===w)closeMenu();else stMenu(w,w.dataset.st);return}
  const b=e.target.closest&&e.target.closest("[data-stset]");
  if(b){e.preventDefault();e.stopPropagation();const {stid,stset}=b.dataset;closeMenu();stSet(stid,stset)}},true);
