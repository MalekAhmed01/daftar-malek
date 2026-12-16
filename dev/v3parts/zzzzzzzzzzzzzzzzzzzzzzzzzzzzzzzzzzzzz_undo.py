# 15 Dec (#91, #94): «أجّل» on a Today row took the task off every day (planDate ""), in one click, with no undo, and the
# toast talked about the event log. Moving a task (tomorrow, another day, off today) and adding one or a meeting from quick
# add had no «رجوع» either. Now:
# - «أجّل» on a Today row moves a task planned for today (or late) to tomorrow. A repeating task keeps «skip today», a task
#   made from a note keeps «back to the notes», and a step planned for a later day keeps the old button.
# - every one of these toasts says where the task went and offers «رجوع». An undo is tied to its task (toast(m,undo,tid)).
# - رجوع puts back the day AND the postponement count (pp), and is logged as one «undone» event, not as a new move.
# - the toast comes before the save, so the event-log count toast, which comes after the save, adds its warning to it
#   («… · المرة الجاية هتحتاج قرار») and keeps the «رجوع»; and the forced decision sheet waits while a «رجوع» is on screen.

# toast(m, undo, tid): remember the undo and its task; clicking it forgets it
rep('''function toast(m,undo){const t=$("#toast");t.textContent=m;''',
    '''function toast(m,undo,tid){window.toastUndo=undo?{fn:undo,m,tid:tid||""}:null;const t=$("#toast");t.textContent=m;''')
rep('''b.onclick=()=>{t.hidden=true;undo()};''','''b.onclick=()=>{window.toastUndo=null;t.hidden=true;undo()};''')

# event log: an undo is not a move; the count toast joins the toast of the same task; the sheet waits for the undo window
rep('''  if(src==="decision")return {data:d,evs,push:false};
  const mk=(type,x)=>evBase(type,{...(old||{}),...data,id},x);''','''  if(src==="decision")return {data:d,evs,push:false};
  const mk=(type,x)=>evBase(type,{...(old||{}),...data,id},x);
  if(src==="undo"){if(old)evs.push(mk("undone",{from:old.planDate||"",to:data.planDate||""}));return {data:d,evs,push:false}}''')
rep('''if(push){setTimeout(evCheckSheet,300);if((window.evSrc||"ui")==="ui")try{const t=tasks.find(x=>x.id===id),n=evCount(t);if(n)toast(n===1?"اتأجل مرة — اتسجلت":n===2?"اتأجل مرتين — المرة الجاية هتحتاج قرار":"اتأجل "+n+" مرات — لازم قرار")}catch(_){}}''',
    '''if(push){const u=window.toastUndo&&window.toastUndo.tid===id?window.toastUndo:null;setTimeout(evCheckSheet,300);
    if((window.evSrc||"ui")==="ui")try{const t=tasks.find(x=>x.id===id),n=evCount(t);
      if(n&&u){if(n>=2)toast(u.m+" · "+(n===2?"المرة الجاية هتحتاج قرار":"دي المرة رقم "+n+"، لازم قرار"),u.fn,id)}
      else if(n)toast(n===1?"اتأجل مرة — اتسجلت":n===2?"اتأجل مرتين — المرة الجاية هتحتاج قرار":"اتأجل "+n+" مرات — لازم قرار")}catch(_){}}''')

# one undo for any move: puts back the day, skip and the postponement days, logged as «undone»
rep('''const clip=(s,n=40)=>s.length>n?s.slice(0,n)+"…":s;''','''const clip=(s,n=40)=>s.length>n?s.slice(0,n)+"…":s;
/* «لـ» + a word: «الأحد» → «للأحد», «بكره» → «لبكره», «20 ديسمبر» → «لـ20 ديسمبر» */
const lTo=x=>/^ال/.test(x)?"لل"+x.slice(2):/^[0-9٠-٩]/.test(x)?"لـ"+x:"ل"+x;
function undoMove(t){const back={planDate:t.planDate||"",skip:t.skip||"",pp:[...(t.pp||[])]};
  return async()=>{if(!tasks.some(x=>x.id===t.id))return;window.evSrc="undo";const p=write(t.id,back);window.evSrc=null;await p;render()}}''')

# the Today row button «أجّل» (tasks and steps): to tomorrow when it is planned for today or late
rep('''data-plan="${t.id}" type="button">${onT?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}''',
    '''${onT&&view==="today"&&!t.repeat&&t.planDate&&t.planDate<=today()&&!(t.noteId&&t.noteKind!=="task")?`data-tomorrow="${esc(t.id)}" title="لبكره" aria-label="أجّل لبكره"`:`data-plan="${esc(t.id)}"`} type="button">${onT?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}''')
rep('''data-plan="${s.id}" type="button">${planned||late?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}''',
    '''${(planned||late)&&view==="today"&&!s.repeat&&s.planDate&&s.planDate<=today()?`data-tomorrow="${esc(s.id)}" title="لبكره" aria-label="أجّل لبكره"`:`data-plan="${esc(s.id)}"`} type="button">${planned||late?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}''')
rep('''"أجّل (شيله من النهارده)"''','''"شيله من النهارده (من غير يوم)"''')

# to tomorrow (row button or row menu): toast first, then save
rep('''await write(t.id,{planDate:plusDays(1)});toast("اتنقل لبكره");render()}''',
    '''if((t.planDate||"")===plusDays(1)){toast("هو أصلاً بكره");return}const was=t.planDate||"";
    toast(was&&was<=today()?"اتأجل لبكره":"اتنقل لبكره",undoMove(t),t.id);if(!await write(t.id,{planDate:plusDays(1)}))return;render()}''')

# take off today / put on today (row menu, other views)
rep('''if(t.repeat){if(inToday(t)){write(t.id,{skip:today(),planDate:""});toast("اتشال النهارده بس، وراجع في يومه")}else{write(t.id,{skip:"",planDate:today()});toast("اتحط في خطة النهارده")}return}''',
    '''const un=undoMove(t);
    if(t.repeat){if(inToday(t)){write(t.id,{skip:today(),planDate:""});toast("اتشال النهارده بس، وراجع في يومه",un,t.id)}else{write(t.id,{skip:"",planDate:today()});toast("اتحط في خطة النهارده",un,t.id)}return}''')
rep('''write(t.id,{planDate:on?"":today()});toast(on?"اتشال من النهارده":"اتحط في خطة النهارده");return}''',
    '''toast(on?(t.planDate>today()?"اتشال من يومه":"اتشال من النهارده، ومالوش يوم"):"اتحط في خطة النهارده",un,t.id);write(t.id,{planDate:on?"":today()});return}''')

# another day («يوم تاني…» and the editor's day picker): toast first, with undo
rep('''  if(!await write(id,{planDate:d},false))return;
  if(inEd){const c=$("#f-today");if(c)c.checked=!!(d&&d<=today());try{paintEd()}catch(_){}}
  toast(d?(d===today()?"اتحط في النهارده":"اتنقل لـ"+dayLabel(d)):"اتشال من يومه");render()}''',
    '''  toast(d?(d===today()?"اتحط في النهارده":"اتنقل "+lTo(dayLabel(d))):"اتشال من يومه",undoMove(t),id);
  if(!await write(id,{planDate:d},false))return;
  if(inEd){const c=$("#f-today");if(c)c.checked=!!(d&&d<=today());try{paintEd()}catch(_){}}
  render()}''')

# quick add: undo deletes the task just added (logged as «deleted»); no toast when the save failed (writeRaw said so)
rep('''await write("t"+sid(),{title,area:$("#qa-area").value''','''const nid="t"+sid();await write(nid,{title,area:$("#qa-area").value''')
rep('''render();paintQa();toast(qaDay===today()?"اتضاف للنهارده":qaDay?`اتضاف لـ${dayLabel(qaDay)==="بكره"?"بكره":"يوم "+dayLabel(qaDay)}`:"اتضاف لـ«"+(AREA[$("#qa-area").value]||"")+"»");''',
    '''render();paintQa();if(tasks.some(x=>x.id===nid))toast(qaDay===today()?"اتضاف للنهارده":qaDay?"اتضاف "+lTo(dayLabel(qaDay)==="بكره"?"بكره":"يوم "+dayLabel(qaDay)):"اتضاف لـ«"+(AREA[$("#qa-area").value]||"")+"»",
    async()=>{const t=tasks.find(x=>x.id===nid);if(!t)return;if(editing&&editing.id===nid)closeEditor();
      try{if(evActive())evSave(evBase("deleted",t,{}))}catch(_){}await col.doc(nid).delete();tasks=tasks.filter(x=>x.id!==nid&&x.parentId!==nid);render()},nid);''')

# a meeting from quick add: undo removes it (and from the calendar when one is connected)
rep('''if(calCfg)calSave(id);else toast(`الميتنج اتسجل: ${dayName(mt.date)} ${fmtTime(mt.time)}`);return}''',
    '''if(calCfg)calSave(id);else toast(`الميتنج اتسجل: ${dayName(mt.date)} ${fmtTime(mt.time)}`,async()=>{await meetCol.doc(id).delete();toast("الميتنج اتشال من الدفتر. لو حفظته في جوجل كالندر، امسحه من هناك كمان")});return}''')
rep('''async function calSave(id){const t=meetings.find(x=>x.id===id);if(!t||!calCfg)return;''',
    '''async function calSave(id){const t=meetings.find(x=>x.id===id);if(!t||!calCfg)return;const isNew=!t.calId;''')
rep('''toast(t.calId?"اتعدل على الكالندر ✓":"الميتنج اتسجل واتضاف على الكالندر ✓")''',
    '''toast(isNew?"الميتنج اتسجل واتضاف على الكالندر ✓":"اتعدل على الكالندر ✓",isNew?async()=>{await calDelete(j.id);await meetCol.doc(id).delete();toast("الميتنج اتشال")}:null)''')

# the forced decision sheet never covers a «رجوع» that is still on screen: it checks again once the toast is gone
rep('''function evCheckSheet(){''','''function evCheckSheet(){const tu=window.toastUndo,te=document.getElementById("toast");
  if(tu&&te&&!te.hidden){setTimeout(evCheckSheet,800);return}''')

# 16 Dec (UI check): a keyboard user could not reach «رجوع» before the toast closed (it sits at the end of the page). Ctrl+Z (⌘Z),
# or Z outside a text field, presses the «رجوع» that is on screen; the button says so to screen readers.
rep('''b.onclick=()=>{window.toastUndo=null;t.hidden=true;undo()};''','''b.onclick=()=>{window.toastUndo=null;t.hidden=true;undo()};b.setAttribute("aria-keyshortcuts","Control+Z");b.title="Ctrl+Z";''')
before_section(r"""document.addEventListener("keydown",e=>{const te=document.getElementById("toast"),b=te&&!te.hidden&&te.querySelector(".toast-undo");if(!b)return;
  const inField=e.target.closest&&e.target.closest("input,textarea,select,[contenteditable]");
  if(e.code==="KeyZ"&&!inField&&!e.shiftKey&&!e.altKey){e.preventDefault();b.click()}});""")  # KeyZ: the physical key, so it works on an Arabic layout too)
