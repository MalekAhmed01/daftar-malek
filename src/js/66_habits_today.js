/* ===== the daily habits on «اليوم» =====
   The routine items of the settings (config/routine), above the tasks: every one is on the page and ticked with one press. Small ticks side by side, not rows: with
   ten rows no task was left on a phone's screen, and under the tasks no habit was. When all are done one line is left. «+ عادة» opens a box to write new ones.
   They are not tasks: they come every day, and take no place of the five (63_five_a_day.js).
   var and function: the first draw can come before this file runs. */
var rtNew="",rtAdding=false,rtDoneOpen="",rtHold=0;   // rtNew: what is typed in the box. rtDoneOpen: the day a finished list was opened again. rtHold: it is about to close
function rtDone(){return (routineDays[today()]||{}).done||{}}
function rtAllDone(){const rd=rtDone();return !!routineItems.length&&routineItems.every(i=>rd[i.id])}
function rtShut(){return folded.has("t:habits")||rtAllDone()&&rtDoneOpen!==today()&&!rtAdding&&!rtHold}
function rtList(){
  const rd=rtDone(),n=routineItems.filter(i=>rd[i.id]).length,shut=rtShut();
  /* an account knows its habits only when its settings have come: until then «none» is not true */
  const wait=!routineItems.length&&arrived.config!==true,none=!routineItems.length;
  const ticks=routineItems.map(i=>`<button type="button" class="rt ${rd[i.id]?"on":""}" data-rt="${esc(i.id)}" aria-pressed="${!!rd[i.id]}">
      <span class="box" aria-hidden="true">${rd[i.id]?"✓":""}</span><span class="rt-n" dir="auto">${esc(i.t)}</span></button>`).join("");
  const say=arrived.config==="bad"?`<p class="rt-wait">تعذّر تحميل العادات. <button type="button" class="mini" data-weekretry="config">إعادة المحاولة</button></p>`:`<p class="rt-wait">جارٍ التحميل…</p>`;
  const box=`<form class="rt-add" id="rt-add" autocomplete="off"><input id="rt-new" maxlength="40" dir="auto" enterkeyhint="done" placeholder="مثل: قراءة 10 صفحات" aria-label="عادة جديدة" value="${esc(rtNew)}">
      <button type="submit" class="btn" data-rtadd="1">إضافة</button><button type="button" class="mini rt-x" data-rtclose="1" aria-label="إغلاق">✕</button></form>`;
  return `<section class="section rt-sec ${shut?"folded":""}" aria-label="العادات"><h2>
    ${none?`<span class="h-t">العادات</span>`:`<button type="button" class="fold" data-rtfold="1" aria-expanded="${!shut}">${ARR}<span class="h-t">العادات</span></button>`}
    ${routineItems.length?`<small><span aria-hidden="true">${n}/${routineItems.length}</span><span class="sr-only">${n} من ${routineItems.length}</span>${n===routineItems.length?` <span class="rt-ok">✓ اكتملت</span>`:""}</small>`:wait||rtAdding?"":`<small>أضف ما تريد تكراره كل يوم</small>`}
    <span class="rt-acts">${none||shut?"":`<button type="button" class="mini" data-rtedit="1" aria-label="تعديل العادات وترتيبها">تعديل</button>`}${wait||rtAdding&&!shut?"":`<button type="button" class="mini rt-plus" data-rtplus="1">+ عادة</button>`}</span></h2>
    ${shut?"":wait?say:(ticks?`<div class="rt-list" role="group" aria-label="عادات اليوم">${ticks}</div>`:"")+(rtAdding?box:"")}</section>`}
function rtOpenBox(on){
  rtAdding=on;if(on){folded.delete("t:habits");rtSaveFold()}else rtNew="";
  render();const n=on?$("#rt-new"):$("#view [data-rtplus]");if(n)n.focus({preventScroll:!on})}
function rtSaveFold(){try{localStorage.setItem("folded",JSON.stringify([...folded]))}catch(_){}}
/* a tick on «اليوم». The last one closes the list, a moment later: a second quick press must not land on the task that comes up in its place */
async function toggleRoutine(id){
  if(!routCol){toast("الحفظ غير متاح هنا");return}
  const rd=rtDone(),last=!rd[id]&&routineItems.every(i=>i.id===id||rd[i.id]);
  clearTimeout(rtHold);rtHold=last&&rtDoneOpen!==today()?setTimeout(rtClose,700):0;
  if(!last)rtDoneOpen="";   // finished again later: it closes again
  const saved=rtToggle(today(),id);render();
  if(last)toast("اكتملت عادات اليوم ✓"+capHeld(),async()=>{if(rtDone()[id])await toggleRoutine(id)});
  try{await saved}
  catch(_){if(!!rtDone()[id]!==!!rd[id])routineDays[today()]={d:today(),done:{...rtDone(),[id]:!!rd[id]}};render();toast("تعذّر الحفظ. أعد المحاولة.")}}
function rtClose(){
  rtHold=0;if(view!=="today"||!rtShut())return;
  render();const f=$("#view [data-rtfold]");if(f&&(!document.activeElement||document.activeElement===document.body))f.focus({preventScroll:true})}
/* one row of the stored list is changed, so a habit added on another device stays (38_doc_merge.js) */
function rtRow(row,was){return db.collection("config").doc("routine").patch({items:[row]},{items:"rows"},{items:was})}
async function rtAdd(){
  const box=$("#rt-new"),t=rtNew.trim();if(!t)return;
  if(routineItems.some(i=>i.t.trim()===t)){toast("هذه العادة موجودة");return}
  if(movedOn()){movedSay();return}
  /* a prayer keeps the id that the daily sheet and the settings know it by */
  const pray=DS_PRAY.find(p=>p.t===t&&!routineItems.some(i=>i.id===p.id)),it={id:pray?pray.id:"r"+sid().slice(-6),t},was=routineItems,draft=setDraft;
  /* the settings page keeps a copy of the list while its names are edited, and saves what differs from «was» */
  if(draft){draft.routine.push({...it});draft.was.push({...it})}
  rtNew="";if(box)box.value="";
  routineItems=[...was,it];render();
  const out=()=>{routineItems=routineItems.filter(i=>i.id!==it.id);if(setDraft)for(const k of ["routine","was"])setDraft[k]=setDraft[k].filter(i=>i.id!==it.id);render()};
  try{await rtRow({...it,_add:was.length},was)}
  catch(_){out();rtNew=t;const b=$("#rt-new");if(b)b.value=t;toast("تعذّر الحفظ. أعد المحاولة.");return}
  toast("تمت إضافة العادة"+capHeld(),async()=>{await rtRow({id:it.id,_del:true},was);out()})}
/* removed in the settings: it comes back to its place, with the days it was ticked */
async function rtBack(it,at){
  await rtRow({...it,_add:at},routineItems);
  const put=l=>{if(!l.some(i=>i.id===it.id))l.splice(at,0,{...it});return l};
  routineItems=put([...routineItems]);if(setDraft){put(setDraft.routine);put(setDraft.was)}
  render()}
document.addEventListener("input",e=>{if(e.target.id==="rt-new")rtNew=e.target.value});
document.addEventListener("submit",e=>{if(e.target.id!=="rt-add")return;e.preventDefault();rtAdd()});
document.addEventListener("keydown",e=>{if(e.target.id==="rt-new"&&e.key==="Escape"&&!e.isComposing){e.preventDefault();e.stopPropagation();rtOpenBox(false)}},true);
document.addEventListener("click",e=>{
  const b=e.target.closest("[data-rtedit],[data-rtplus],[data-rtclose],[data-rtfold]");if(!b)return;
  if(b.dataset.rtedit){rtAdding=false;goView("settings");setGo("routine");return}
  if(b.dataset.rtplus){rtOpenBox(true);return}
  if(b.dataset.rtclose){rtOpenBox(false);return}
  if(rtShut()){folded.delete("t:habits");rtDoneOpen=rtAllDone()?today():""}
  else if(rtAllDone()){rtDoneOpen="";rtAdding=false}
  else folded.add("t:habits");
  rtSaveFold();render();const n=$("#view [data-rtfold]");if(n)n.focus({preventScroll:true})});
