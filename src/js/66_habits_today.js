/* ===== the daily habits on «اليوم» =====
   The routine items of the settings (config/routine), as a list under the tasks: every one is on the page and ticked with one press, and a new one is written
   in the box at its end. They are not tasks: they come every day, and take no place of the five (63_five_a_day.js).
   var and function: the first draw can come before this file runs. */
var rtNew="";   // what is typed in the box: a redraw draws it again
function rtList(){
  const rd=(routineDays[today()]||{}).done||{},n=routineItems.filter(i=>rd[i.id]).length,shut=folded.has("t:habits");
  /* an account knows its habits only when its settings have come: until then «none» is not true */
  const wait=!routineItems.length&&!arrived.config;
  const rows=routineItems.map(i=>`<button type="button" class="rt ${rd[i.id]?"on":""}" data-rt="${esc(i.id)}" aria-pressed="${!!rd[i.id]}">
      <span class="box" aria-hidden="true">${rd[i.id]?"✓":""}</span><span class="rt-n" dir="auto">${esc(i.t)}</span></button>`).join("");
  return `<section class="section rt-sec ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="t:habits" aria-expanded="${!shut}">${ARR}<span class="h-t">العادات</span></button>
    ${routineItems.length?`<small>${n}/${routineItems.length}</small>`:""}</h2>
    ${shut?"":wait?`<div class="empty">جارٍ التحميل…</div>`:`<div class="rt-list" role="group" aria-label="عادات اليوم">${rows}</div>
    <form class="rt-add" id="rt-add" autocomplete="off"><input id="rt-new" maxlength="40" dir="auto" enterkeyhint="done" placeholder="عادة جديدة، مثل: قراءة 10 صفحات" aria-label="عادة جديدة" value="${esc(rtNew)}">
      <button type="submit" class="btn" data-rtadd="1">إضافة</button></form>
    ${routineItems.length?`<button type="button" class="h-link" data-rtedit="1">تعديل العادات وترتيبها</button>`:""}`}</section>`}
/* one row of the stored list is changed, so a habit added on another device stays (38_doc_merge.js) */
function rtRow(row,was){return db.collection("config").doc("routine").patch({items:[row]},{items:"rows"},{items:was})}
async function rtAdd(){
  const box=$("#rt-new"),t=rtNew.trim();if(!t)return;
  if(routineItems.some(i=>i.t.trim()===t)){toast("هذه العادة موجودة");return}
  if(movedOn()){movedSay();return}
  const it={id:"r"+sid().slice(-6),t},was=routineItems,draft=setDraft;
  /* the settings page keeps a copy of the list while its names are edited, and saves what differs from «was» */
  if(draft){draft.routine.push({...it});draft.was.push({...it})}
  rtNew="";if(box)box.value="";
  routineItems=[...was,it];render();
  const out=()=>{routineItems=routineItems.filter(i=>i.id!==it.id);if(setDraft)for(const k of ["routine","was"])setDraft[k]=setDraft[k].filter(i=>i.id!==it.id);render()};
  try{await rtRow({...it,_add:was.length},was)}
  catch(_){out();rtNew=t;const b=$("#rt-new");if(b)b.value=t;toast("تعذّر الحفظ. أعد المحاولة.");return}
  toast("تمت إضافة العادة"+capHeld(),async()=>{await rtRow({id:it.id,_del:true},was);out()})}
document.addEventListener("input",e=>{if(e.target.id==="rt-new")rtNew=e.target.value});
document.addEventListener("submit",e=>{if(e.target.id!=="rt-add")return;e.preventDefault();rtAdd()});
document.addEventListener("click",e=>{if(!e.target.closest("[data-rtedit]"))return;goView("settings");setGo("routine")});
