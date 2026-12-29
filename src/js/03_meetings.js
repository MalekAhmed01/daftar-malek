const okScriptUrl=u=>typeof u==="string"&&(u.startsWith("https://script.google.com/")||u.startsWith("https://script.googleusercontent.com/"));
const fmtTime=s=>{const [h,m]=String(s).split(":").map(Number);return `${h%12||12}:${String(m).padStart(2,"0")} ${h<12?"ص":"م"}`};
/* this device's time zone, "" when the browser does not say */
const devTz=()=>{try{return Intl.DateTimeFormat().resolvedOptions().timeZone||""}catch(_){return ""}};
function calUrl(t){const d=t.date.replace(/-/g,""),[h,m]=t.time.split(":").map(Number);const st=new Date(+t.date.slice(0,4),+t.date.slice(5,7)-1,+t.date.slice(8),h,m),en=new Date(st.getTime()+3600e3);
  const f=x=>`${x.getFullYear()}${String(x.getMonth()+1).padStart(2,"0")}${String(x.getDate()).padStart(2,"0")}T${String(x.getHours()).padStart(2,"0")}${String(x.getMinutes()).padStart(2,"0")}00`;
  return "https://calendar.google.com/calendar/render?"+new URLSearchParams({action:"TEMPLATE",text:t.title,dates:f(st)+"/"+f(en),...(devTz()?{ctz:devTz()}:{})})}
/* ---- meetings: their own list (collection meetings), never tasks. Shown as a reminder strip on «النهارده»;
   15 minutes before, a banner (and a browser notification if allowed) says so. Past meetings drop off by themselves. */
let meetings=[], meetCol=null, meetEdit=null;
const meetAt=m=>{const [y,mo,d]=m.date.split("-").map(Number),[h,mi]=m.time.split(":").map(Number);return new Date(y,mo-1,d,h,mi).getTime()};
const upcoming=()=>meetings.filter(m=>m.date&&m.time&&meetAt(m)+3600e3>Date.now()).sort((a,b)=>meetAt(a)-meetAt(b));
function inWords(ms){const m=Math.round(ms/60000);if(m<=0)return "دلوقتي";if(m<60)return `بعد ${m} دقيقة`;const h=Math.round(m/60);if(h<24)return `بعد ${h===1?"ساعة":h===2?"ساعتين":h<=10?h+" ساعات":h+" ساعة"}`;const d=Math.round(h/24);return `بعد ${d===1?"يوم":d===2?"يومين":d<=10?d+" أيام":d+" يوم"}`}
function meetStrip(){const up=upcoming().filter(m=>m.date<=plusDays(6));if(!up.length)return "";
  return `<section class="section meets"><h2>الميتنجات<small>${up.length}</small></h2>${up.map(m=>meetRow(m,true)).join("")}</section>`}
function meetRow(m,showDay){const at=meetAt(m),now=Date.now(),live=at<=now;
    if(meetEdit===m.id)return `<form class="inline meet-ed" data-meetsave="${esc(m.id)}"><input id="me-title" value="${esc(m.title)}" maxlength="120" aria-label="اسم الميتنج"><input id="me-date" type="date" value="${esc(m.date)}" aria-label="اليوم"><input id="me-time" type="time" value="${esc(m.time)}" aria-label="الساعة"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-meetcancel="1">إلغاء</button></form>`;
    return `<div class="meet ${at-now<3*3600e3?"soon":""}"><button type="button" class="meet-b" data-meetedit="${esc(m.id)}"><span class="meet-t">${showDay?esc(dayName(m.date))+" ":""}${fmtTime(m.time)}</span><span class="meet-n" dir="auto">${esc(m.title)}</span><span class="meet-w">${live?"شغال دلوقتي":inWords(at-now)}</span></button>
      <button type="button" class="x" data-meetdel="${esc(m.id)}" aria-label="امسح الميتنج">×</button></div>`}
function askNotify(){try{if("Notification" in window&&Notification.permission==="default")Notification.requestPermission()}catch(_){}}
let alerted=new Set();try{alerted=new Set(JSON.parse(localStorage.getItem("meetAlerted")||"[]"))}catch(_){}
function meetAlerts(){const now=Date.now();const due=upcoming().filter(m=>{const at=meetAt(m);return at-now<=15*60000&&at>now-5*60000&&!alerted.has(m.id+m.date+m.time)});
  due.forEach(m=>{alerted.add(m.id+m.date+m.time);const txt=`عندك ميتنج «${m.title}» ${inWords(meetAt(m)-now)}، الساعة ${fmtTime(m.time)}`;
    const b=$("#meet-alert");if(b){b.innerHTML=`<span>${esc(txt)}</span><button type="button" class="x" data-meetok="1" aria-label="تمام">×</button>`;b.hidden=false}
    try{beep()}catch(_){}try{if("Notification" in window&&Notification.permission==="granted")new Notification("ميتنج",{body:txt})}catch(_){}});
  if(due.length)try{localStorage.setItem("meetAlerted",JSON.stringify([...alerted].slice(-50)))}catch(_){}}
setInterval(()=>{meetAlerts();if((view==="today"||view==="upcoming")&&meetings.length&&!meetEdit&&!focusEl()?.closest?.("#view form"))render()},30000);
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-meetok]")){$("#meet-alert").hidden=true;return}
  const ed=e.target.closest("[data-meetedit]");if(ed){meetEdit=ed.dataset.meetedit;render();const i=$("#me-title");i&&i.focus();return}
  if(e.target.closest("[data-meetcancel]")){meetEdit=null;render();return}
  const dl=e.target.closest("[data-meetdel]");if(dl){if(dl.dataset.sure!=="1"){dl.dataset.sure="1";dl.textContent="؟";setTimeout(()=>{dl.dataset.sure="";dl.textContent="×"},2500);return}
    const m=meetings.find(x=>x.id===dl.dataset.meetdel);if(!m)return;calGone.add(m.id);calDelete(m.calId,m.id,true);try{await meetCol.doc(m.id).delete();toast("الميتنج اتشال")}catch(_){toast("ماتشالش")}return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.meetsave)return;e.preventDefault();const id=f.dataset.meetsave;
  const d={title:$("#me-title").value.trim()||"ميتنج",date:$("#me-date").value,time:$("#me-time").value};if(!d.date||!d.time)return;d.time=pmFix(d.date,d.time);
  meetEdit=null;
  /* update() does nothing on a row that is gone */
  if(!meetings.some(x=>x.id===id)){toast("حُذف هذا الاجتماع من جهاز آخر، ولم يُحفظ التعديل");render();return}
  try{await meetCol.doc(id).update(d);toast("اتعدل"+capHeld());if(calCfg)calSave(id)}catch(_){toast("ماتعدلش")}render()});
let calCfg=null;
const calKey=()=>{const a=new Uint8Array(18);crypto.getRandomValues(a);return [...a].map(x=>"abcdefghijkmnpqrstuvwxyz23456789"[x%32]).join("")};
const meetLine=m=>`${esc(m.title)} · ${esc(dayName(m.date))}${m.date>nextDay(today())?"":""} · ${fmtTime(m.time)}`;
let CAL_WAIT=20000;   // a calendar that does not answer must not hold the meeting's next save for ever
async function calCall(body){
  if(db&&db.moved)throw new Error("closed");   // the old notebook is to read only: the calendar belongs to the new one
  const r=await fetch(calCfg.url,{method:"POST",signal:inTime(CAL_WAIT),body:JSON.stringify({...body,key:calCfg.key})});
  const j=await r.json();if(!j.ok)throw new Error(j.err||"failed");return j}
function calTimes(t){const [y,mo,d]=t.date.split("-").map(Number),[h,mi]=t.time.split(":").map(Number);const st=new Date(y,mo-1,d,h,mi);return {start:st.toISOString(),end:new Date(st.getTime()+3600e3).toISOString()}}
// one save at a time for a meeting: a second one that starts before the calendar gave the event's id would add another event
const calQ={},calIds={},calWait={},calGone=new Set();   // calWait: saves of a meeting that are not finished; calGone: meetings deleted here
let calBusy=0;   // all of them, and the events on their way out: they are only in this page. Nothing to stay for when the notebook was disconnected (gone)
addEventListener("beforeunload",e=>{if(calBusy>0&&!(db&&db.gone&&db.gone())){e.preventDefault();e.returnValue=""}});
/* made: the meeting was added just now, so «رجوع» takes it away. After an edit it must not, also when this is its first time in the calendar */
function calSave(id,made,quiet){calBusy++;calWait[id]=(calWait[id]||0)+1;
  return calQ[id]=(calQ[id]||Promise.resolve()).then(()=>calSaveNow(id,made,quiet)).finally(()=>{calBusy--;calWait[id]--})}
/* not in the list is not yet deleted: a slow answer of the store can leave a new meeting out for a moment. So the store is asked (the demo's has nothing newer) */
const calDeleted=async id=>calGone.has(id)||(!db.current||await db.current(["meetings"]))&&!meetings.some(x=>x.id===id);
async function calSaveNow(id,made,quiet){let t=meetings.find(x=>x.id===id);if(!t||!calCfg)return;if(!t.calId&&calIds[id])t={...t,calId:calIds[id]};
  /* the calendar can have the event though its answer did not arrive: then there is no id to delete it by */
  const undo=made?async()=>{const c=calIds[id];calGone.add(id);calDelete(c,id);await meetCol.doc(id).delete();
    toast(c?"الميتنج اتشال":"تم حذف الاجتماع. إن وجدته في التقويم فاحذفه من هناك أيضاً")}:null;
  const when=` · ${dayName(t.date)} ${fmtTime(t.time)}`;
  try{const j=await calCall({action:"save",id:t.calId||"",mid:id,title:t.title,...calTimes(t),details:""});
    if(j.id)calIds[id]=j.id;
    crDrop("edit:"+id);
    if(!meetings.some(x=>x.id===id)&&await calDeleted(id)){await calDelete(j.id,id);return}   // deleted meanwhile
    if(j.id&&j.id!==(meetings.find(x=>x.id===id)||{}).calId)await meetCol.doc(id).update({calId:j.id});
    if(calWait[id]>1)return;   // the last one speaks: «رجوع» after a change would take the meeting away
    toast(made?"الميتنج اتسجل واتضاف على الكالندر ✓"+when:t.calId?"اتعدل على الكالندر ✓":"تم التعديل وأضيف الاجتماع إلى التقويم ✓",undo)}
  catch(e){
    // an event that is there and did not change: sent again later (61_kept_on_device.js). Without its id a second one could be made
    const has=t.calId||calIds[id];if(has)crKeep("edit:"+id,has);
    if(quiet)return;   // tried again by itself: nobody is waiting for a word
    if(calWait[id]<2||e.message==="key")toast(e.message==="key"?made?"تم تسجيل الاجتماع، لكن مفتاح التقويم غير صحيح. أعد ربط التقويم"+when:"مفتاح الكالندر مش مظبوط، اربطه تاني"
    :t.calId||calIds[id]?"تم حفظ التعديل، لكن الموعد في التقويم لم يتغير":"الميتنج اتسجل، بس ماتضافش على الكالندر"+when,calWait[id]<2?undo:null)}}
/* mid: the meeting's id. The script knows its event by it too, when the event's own id never arrived */
async function calDelete(calId,mid,say){if(!calCfg||!(calId||mid)||movedOn())return;calBusy++;
  crDrop("edit:"+mid);
  try{await calCall({action:"delete",id:calId||"",mid:mid||""});crDrop("del:"+mid)}
  catch(_){if(mid)crKeep("del:"+mid,calId);
    if(say&&calId)toast("تم حذف الاجتماع من الدفتر. لم يرد التقويم، وسنحاول حذفه منه لاحقاً.")}
  finally{calBusy--}}
function calScript(key){return `// دفتر مالك: بيضيف الميتنجات على Google Calendar بتاعك
const KEY = "${key}";
function doPost(e) {
  let d; try { d = JSON.parse(e.postData.contents); } catch (_) { return out({ok:false, err:"bad"}); }
  if (d.key !== KEY) return out({ok:false, err:"key"});
  const cal = CalendarApp.getDefaultCalendar();
  if (d.action === "ping") return out({ok:true, name: cal.getName()});
  const lock = LockService.getScriptLock(); lock.waitLock(15000);
  try { return save(d, cal); } finally { lock.releaseLock(); }
}
// كل اجتماع له موعد واحد: رقم الموعد محفوظ هنا، فلا يتكرر لو لم يصل الرد إلى الدفتر
function save(d, cal) {
  const props = PropertiesService.getScriptProperties(), k = d.mid ? "m:" + d.mid : "";
  const kept = k && props.getProperty(k);
  let ev = null;
  [d.id, kept].forEach(id => { if (id && !ev) try { ev = cal.getEventById(id); } catch (_) {} });
  if (d.action === "delete") {
    try { if (ev) ev.deleteEvent(); } catch (_) {}
    if (k) props.deleteProperty(k);
    return out({ok:true});
  }
  const st = new Date(d.start), en = new Date(d.end);
  if (ev) { ev.setTitle(d.title); ev.setTime(st, en); ev.setDescription(d.details || ""); }
  else { ev = cal.createEvent(d.title, st, en, {description: d.details || ""}); ev.addPopupReminder(30); }
  if (k) props.setProperty(k, ev.getId());
  return out({ok:true, id: ev.getId()});
}
function doGet() { return out({ok:true, app:"daftar-malek"}); }
function out(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }`}
let calDraftKey="";
function calSetupView(msg){
  calDraftKey=calDraftKey||(calCfg&&calCfg.key)||calKey();
  return `<section class="section"><form class="gh" id="cal-form" autocomplete="off">
    <h2>ربط Google Calendar</h2>
    ${calCfg?`<div class="note" style="color:var(--done)">الكالندر متربط ✓ الميتنجات بتتضاف لوحدها.</div>`:`<div class="note">خطوة واحدة أول مرة بس. بعدها أي ميتنج تكتبه يتضاف على الكالندر لوحده.</div>`}
    <ol>
      <li>افتح <a href="https://script.google.com/home/projects/create" target="_blank" rel="noopener">script.google.com</a> بنفس حساب Google اللي عليه الكالندر.</li>
      <li>امسح الكود اللي هناك، وانسخ الكود ده مكانه: <button class="mini" type="button" id="cal-copy">انسخ الكود</button></li>
      <li>دوس <b>Deploy</b> ← <b>New deployment</b>، واختار النوع <b>Web app</b>.</li>
      <li>خلي <b>Execute as: Me</b>، و<b>Who has access: Anyone</b>، ودوس Deploy.</li>
      <li>هيطلب إذن: Authorize ← اختار حسابك ← Advanced ← Go to … (unsafe) ← Allow. ده سكريبتك انت، محدش غيرك يقدر يستخدمه من غير المفتاح اللي جواه.</li>
      <li>انسخ الـ <b>Web app URL</b> وحطه هنا:</li></ol>
    <textarea id="cal-code" aria-label="كود التقويم" readonly style="direction:ltr;text-align:left;font-family:ui-monospace,monospace;font-size:12px;height:110px;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:9px;padding:8px">${esc(calScript(calDraftKey))}</textarea>
    <label>Web app URL<input id="cal-url" value="${esc(calCfg?calCfg.url:"")}" placeholder="https://script.google.com/macros/s/…/exec" spellcheck="false"></label>
    ${msg?`<div class="err">${esc(msg)}</div>`:""}
    <div class="actions"><div class="grow"><button class="btn primary" type="submit">${calCfg?"احفظ":"اربط"}</button><button class="btn" type="button" data-goto="today">رجوع</button></div>
    ${calCfg?`<button class="btn danger" type="button" id="cal-off">افصل الكالندر</button>`:""}</div>
  </form></section>`}
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-calsetup]")){e.preventDefault();view="calendar";setTabs();render();scrollTo(0,0);return}
  if(e.target.id==="cal-copy"){const ta=$("#cal-code");try{await navigator.clipboard.writeText(ta.value);toast("الكود اتنسخ")}catch(_){ta.select();toast("اتعلّم، اعمل نسخ")}return}
  if(e.target.id==="cal-off"){if(e.target.dataset.sure!=="1"){e.target.dataset.sure="1";e.target.textContent="متأكد؟ اضغط تاني";return}
    try{await setCol.doc("calendar").delete()}catch(_){}calCfg=null;render();toast("الكالندر اتفصل")}
});
document.addEventListener("submit",async e=>{if(e.target.id!=="cal-form")return;e.preventDefault();
  const url=$("#cal-url").value.trim();
  if(!url.startsWith("https://script.google.com/")&&!url.startsWith("https://script.googleusercontent.com/")){$("#view").innerHTML=calSetupView("ده مش لينك Web app. لازم يبدأ بـ https://script.google.com/macros/s/ ويخلص بـ /exec");return}
  const old=calCfg;calCfg={url,key:calDraftKey};
  try{await calCall({action:"ping"})}catch(err){calCfg=old;$("#view").innerHTML=calSetupView(err.message==="key"?"الكود اللي في السكريبت مش نفس الكود اللي هنا. انسخ الكود تاني، ولزقه، واعمل Deploy ← Manage deployments ← Edit ← New version.":"مقدرتش أوصل للسكريبت. اتأكد إنك اخترت Who has access: Anyone، وإن اللينك آخره /exec.");$("#cal-url").value=url;return}
  try{await setCol.doc("calendar").set({url,key:calDraftKey,at:Date.now()})}catch(_){}
  calRetrySoon();toast("الكالندر اتربط ✓");view="today";setTabs();render();
});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.target.id==="qm-time"||e.target.id==="qm-date")){e.preventDefault();$("#quick-add").requestSubmit()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-qmsave]"))$("#quick-add").requestSubmit()});
// quick box: understand meetings as you type
let qaState={t:"",d:"",tm:""};
function meetPreview(){const m=parseMeet(qaState.t),r=qaDates(qaState.t);
  // with a deadline it is a task: no meeting fields
  if(!m||(m.partial&&r.due))return qaNote(r,qaPicked);
  const to=`<span class="qm-to">${calCfg?"هيتضاف على الكالندر لوحده":`هيفتح الكالندر متكتب · <a href="#" data-calsetup="1">اربطه عشان يتضاف لوحده</a>`}</span>`;
  if(m.partial)return `<b>ميتنج:</b> <span>${esc(m.title)}</span> <span class="qm-need">الساعة (اختياري):</span><input type="date" id="qm-date" value="${qaState.d||m.date}" min="${today()}" aria-label="يوم الميتنج"><input type="time" id="qm-time" value="${qaState.tm}" aria-label="ساعة الميتنج"><button class="mini" type="button" data-qmsave="1">ضيف</button><span class="qm-to">من غير ساعة هيتضاف تاسك عادي، وبالساعة هيتسجل ميتنج.</span>${to}`;
  return `<b>ميتنج:</b> ${meetLine(m)}${to}`}
/* the line under the box after a day is picked from the button; the meeting fields, if they are there, stay as they are */
function qaMeetLine(){const el=$("#qa-meet");if(!el||$("#qm-time"))return;const h=meetPreview();el.hidden=!h;el.innerHTML=h}
document.addEventListener("input",e=>{const id=e.target.id;
  if(id==="qm-date"){qaState.d=e.target.value;return}if(id==="qm-time"){qaState.tm=e.target.value;return}
  if(id!=="qa-title")return;const was=parseMeet(qaState.t);qaState.t=e.target.value;const m=parseMeet(qaState.t);if(!MEET_RE.test(qaState.t)){qaState.d="";qaState.tm=""}
  const el=$("#qa-meet");if(!el)return;const h=meetPreview();el.hidden=!h;
  if(!h.includes("qm-time")||!(was&&was.partial&&$("#qm-time")))el.innerHTML=h;
  else if(!qaState.d)$("#qm-date").value=m.date;});
document.addEventListener("click",async e=>{const b=e.target.closest("[data-nreopen]");if(!b)return;if(await writeNote(b.dataset.nreopen,{resolved:false,resolvedAt:null}))toast("رجعت للنوتس")});
