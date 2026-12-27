/* ===== the status of a client's work (#263): in progress → review → (edits → review)* → delivered =====
   Kept in task.stage: "" in progress, "review", "edits". Delivered is «done» with deliveredOn (34_clients.js). Anything else stored there by an
   older copy shows as in progress. In review the task is with the client: not in «اليوم», not waiting for a day, and no day counts as put off.
   var and function: the first draw can come before this file runs. */
var ST_N={"":"قيد العمل",review:"مراجعة",edits:"تعديلات",done:"تم التسليم"};
function stJob(t){return !!t&&t.area==="work"&&!!cname(t.client)&&canDeliver(t)}
function inReview(t){return !!t&&t.stage==="review"&&t.status!=="done"&&stJob(t)}
function stKey(t){return t.stage==="review"||t.stage==="edits"?t.stage:""}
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
  if(data.status==="done"&&(!old||old.status!=="done")&&!("deliveredOn" in data)&&!data.closeNote&&!data.dropped&&stJob(t))return {...data,deliveredOn:data.doneDate||today()};
  /* given a day by hand while with the client: it is being worked on again */
  if(old&&data.planDate&&!("stage" in data)&&inReview(old))return {...data,stage:""};
  return data}
function stMenu(anchor,id){
  const t=tasks.find(x=>x.id===id);if(!t)return;const k=stKey(t);
  openMenu(anchor,["","review","edits","done"].map(s=>mi(`data-stset="${s||"doing"}" data-stid="${esc(id)}"`,ST_N[s],{checked:s===k})).join("")+
    (k==="review"?"":`<button type="button" role="menuitem" data-stset="tomorrow" data-stid="${esc(id)}"><span>أكمل غداً</span></button>`),"حالة العمل")}
/* «رجوع» puts the status and the day back as they were */
function stUndo(t){
  const back={stage:t.stage||"",sentOn:t.sentOn||"",planDate:t.planDate||"",ppFrom:t.ppFrom||"",pp:[...(t.pp||[])],skip:t.skip||"",park:t.park||null};
  return async()=>{if(!tasks.some(x=>x.id===t.id))return;window.evSrc="undo";const p=write(t.id,back);window.evSrc=null;undone(await p);render()}}
async function stSet(id,to){
  const t=tasks.find(x=>x.id===id);if(!t||t.status==="done")return;
  if(to==="done"){await dealDeliver(t);return}
  const T=today(),name=`«${clip(t.title,30)}»`,was=inReview(t);let data,said;
  if(to==="tomorrow"){
    /* the days missed before today stay counted; today is not one of them */
    const pp=[...new Set([...(t.pp||[]),...ndMissed(t.planDate||"",plusDays(1)).filter(d=>d<T)])].sort().slice(-60);
    data={planDate:plusDays(1),pp};said=`تكمل ${name} غداً`}
  else{
    const s=to==="doing"?"":to;if(s===stKey(t))return;
    said=`${name}: ${ST_N[s]}`;
    if(s==="review")data={stage:s,sentOn:T,planDate:"",ppFrom:T,skip:""};
    /* back from the client, or edits asked for: today's work, counted from today */
    else data=was||(s==="edits"&&!onDay(t))?{stage:s,planDate:T,ppFrom:T,park:null}:{stage:s}}
  const undo=stUndo(t);
  /* «decision»: a status chosen is not a postponement, and nothing about it goes in the log */
  window.evSrc="decision";let p;try{p=write(id,data)}finally{window.evSrc=null}
  if(!await p)return;
  render();toast(said+capHeld(),undo,id);
  const b=document.querySelector(`#view [data-st="${CSS.escape(id)}"]`);if(b)b.focus({preventScroll:true})}
/* capture: the word sits inside the row, and a press on the row opens the task */
document.addEventListener("click",e=>{
  const w=e.target.closest&&e.target.closest("[data-st]");
  if(w){e.preventDefault();e.stopPropagation();stMenu(w,w.dataset.st);return}
  const b=e.target.closest&&e.target.closest("[data-stset]");
  if(b){e.preventDefault();e.stopPropagation();const {stid,stset}=b.dataset;closeMenu();stSet(stid,stset)}},true);
