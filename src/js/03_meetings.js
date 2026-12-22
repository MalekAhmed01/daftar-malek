
const fmtTime=s=>{const [h,m]=String(s).split(":").map(Number);return `${h%12||12}:${String(m).padStart(2,"0")} ${h<12?"ص":"م"}`};
function calUrl(t){const d=t.date.replace(/-/g,""),[h,m]=t.time.split(":").map(Number);const st=new Date(+t.date.slice(0,4),+t.date.slice(5,7)-1,+t.date.slice(8),h,m),en=new Date(st.getTime()+3600e3);
  const f=x=>`${x.getFullYear()}${String(x.getMonth()+1).padStart(2,"0")}${String(x.getDate()).padStart(2,"0")}T${String(x.getHours()).padStart(2,"0")}${String(x.getMinutes()).padStart(2,"0")}00`;
  return "https://calendar.google.com/calendar/render?"+new URLSearchParams({action:"TEMPLATE",text:t.title,dates:f(st)+"/"+f(en),ctz:"Africa/Cairo"})}
/* ---- meetings: their own list (collection meetings), never tasks. Shown as a reminder strip on «النهارده»;
   15 minutes before, a banner (and a browser notification if allowed) says so. Past meetings drop off by themselves. */
let meetings=[], meetCol=null, meetEdit=null;
const meetAt=m=>{const [y,mo,d]=m.date.split("-").map(Number),[h,mi]=m.time.split(":").map(Number);return new Date(y,mo-1,d,h,mi).getTime()};
const upcoming=()=>meetings.filter(m=>m.date&&m.time&&meetAt(m)+3600e3>Date.now()).sort((a,b)=>meetAt(a)-meetAt(b));
function inWords(ms){const m=Math.round(ms/60000);if(m<=0)return "دلوقتي";if(m<60)return `بعد ${m} دقيقة`;const h=Math.round(m/60);if(h<24)return `بعد ${h===1?"ساعة":h===2?"ساعتين":h<=10?h+" ساعات":h+" ساعة"}`;const d=Math.round(h/24);return `بعد ${d===1?"يوم":d===2?"يومين":d<=10?d+" أيام":d+" يوم"}`}
function meetStrip(){const up=upcoming().filter(m=>m.date<=ymd(new Date(Date.now()+6*864e5)));if(!up.length)return "";
  return `<section class="section meets"><h2>الميتنجات<small>${up.length}</small></h2>${up.map(m=>meetRow(m,true)).join("")}</section>`}
function meetRow(m,showDay){const at=meetAt(m),now=Date.now(),live=at<=now;
    if(meetEdit===m.id)return `<form class="inline meet-ed" data-meetsave="${m.id}"><input id="me-title" value="${esc(m.title)}" maxlength="120" aria-label="اسم الميتنج"><input id="me-date" type="date" value="${esc(m.date)}" aria-label="اليوم"><input id="me-time" type="time" value="${esc(m.time)}" aria-label="الساعة"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-meetcancel="1">إلغاء</button></form>`;
    return `<div class="meet ${at-now<3*3600e3?"soon":""}"><button type="button" class="meet-b" data-meetedit="${m.id}"><span class="meet-t">${showDay?esc(dayName(m.date))+" ":""}${fmtTime(m.time)}</span><span class="meet-n">${esc(m.title)}</span><span class="meet-w">${live?"شغال دلوقتي":inWords(at-now)}</span></button>
      <button type="button" class="x" data-meetdel="${m.id}" aria-label="امسح الميتنج">×</button></div>`}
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
    const m=meetings.find(x=>x.id===dl.dataset.meetdel);if(!m)return;calDelete(m.calId);try{await meetCol.doc(m.id).delete();toast("الميتنج اتشال")}catch(_){toast("ماتشالش")}return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.meetsave)return;e.preventDefault();const id=f.dataset.meetsave;
  const d={title:$("#me-title").value.trim()||"ميتنج",date:$("#me-date").value,time:$("#me-time").value};if(!d.date||!d.time)return;d.time=pmFix(d.date,d.time);
  meetEdit=null;try{await meetCol.doc(id).update(d);if(calCfg)calSave(id);else toast("اتعدل")}catch(_){toast("ماتعدلش")}render()});
let calCfg=null;
const calKey=()=>{const a=new Uint8Array(18);crypto.getRandomValues(a);return [...a].map(x=>"abcdefghijkmnpqrstuvwxyz23456789"[x%32]).join("")};
const meetLine=m=>`${esc(m.title)} · ${esc(dayName(m.date))}${m.date>nextDay(today())?"":""} · ${fmtTime(m.time)}`;
async function calCall(body){
  const r=await fetch(calCfg.url,{method:"POST",body:JSON.stringify({...body,key:calCfg.key})});
  const j=await r.json();if(!j.ok)throw new Error(j.err||"failed");return j}
function calTimes(t){const [y,mo,d]=t.date.split("-").map(Number),[h,mi]=t.time.split(":").map(Number);const st=new Date(y,mo-1,d,h,mi);return {start:st.toISOString(),end:new Date(st.getTime()+3600e3).toISOString()}}
async function calSave(id){const t=meetings.find(x=>x.id===id);if(!t||!calCfg)return;const isNew=!t.calId;
  try{const j=await calCall({action:"save",id:t.calId||"",title:t.title,...calTimes(t),details:""});
    if(j.id&&j.id!==t.calId)await meetCol.doc(id).update({calId:j.id});toast(isNew?"الميتنج اتسجل واتضاف على الكالندر ✓":"اتعدل على الكالندر ✓",isNew?async()=>{await calDelete(j.id);await meetCol.doc(id).delete();toast("الميتنج اتشال")}:null)}
  catch(e){toast(e.message==="key"?"مفتاح الكالندر مش مظبوط، اربطه تاني":"الميتنج اتسجل، بس ماتضافش على الكالندر")}}
async function calDelete(calId){if(!calId||!calCfg)return;try{await calCall({action:"delete",id:calId})}catch(_){}}
function calScript(key){return `// دفتر مالك: بيضيف الميتنجات على Google Calendar بتاعك
const KEY = "${key}";
function doPost(e) {
  let d; try { d = JSON.parse(e.postData.contents); } catch (_) { return out({ok:false, err:"bad"}); }
  if (d.key !== KEY) return out({ok:false, err:"key"});
  const cal = CalendarApp.getDefaultCalendar();
  if (d.action === "ping") return out({ok:true, name: cal.getName()});
  let ev = null; if (d.id) { try { ev = cal.getEventById(d.id); } catch (_) {} }
  if (d.action === "delete") { if (ev) ev.deleteEvent(); return out({ok:true}); }
  const st = new Date(d.start), en = new Date(d.end);
  if (ev) { ev.setTitle(d.title); ev.setTime(st, en); ev.setDescription(d.details || ""); }
  else { ev = cal.createEvent(d.title, st, en, {description: d.details || ""}); ev.addPopupReminder(30); }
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
    <textarea id="cal-code" readonly style="direction:ltr;text-align:left;font-family:ui-monospace,monospace;font-size:12px;height:110px;background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:9px;padding:8px">${esc(calScript(calDraftKey))}</textarea>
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
  toast("الكالندر اتربط ✓");view="today";setTabs();render();
});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&(e.target.id==="qm-time"||e.target.id==="qm-date")){e.preventDefault();$("#quick-add").requestSubmit()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-qmsave]"))$("#quick-add").requestSubmit()});
// quick box: understand meetings as you type
let qaState={t:"",d:"",tm:""};
function meetPreview(){const m=parseMeet(qaState.t);if(!m)return "";
  const to=`<span class="qm-to">${calCfg?"هيتضاف على الكالندر لوحده":`هيفتح الكالندر متكتب · <a href="#" data-calsetup="1">اربطه عشان يتضاف لوحده</a>`}</span>`;
  if(m.partial)return `<b>ميتنج:</b> <span>${esc(m.title)}</span> <span class="qm-need">الساعة (اختياري):</span><input type="date" id="qm-date" value="${qaState.d||m.date}" min="${today()}" aria-label="يوم الميتنج"><input type="time" id="qm-time" value="${qaState.tm}" aria-label="ساعة الميتنج"><button class="mini" type="button" data-qmsave="1">ضيف</button><span class="qm-to">من غير ساعة هيتضاف تاسك عادي، وبالساعة هيتسجل ميتنج.</span>${to}`;
  return `<b>ميتنج:</b> ${meetLine(m)}${to}`}
document.addEventListener("input",e=>{const id=e.target.id;
  if(id==="qm-date"){qaState.d=e.target.value;return}if(id==="qm-time"){qaState.tm=e.target.value;return}
  if(id!=="qa-title")return;const was=parseMeet(qaState.t);qaState.t=e.target.value;const m=parseMeet(qaState.t);if(!m){qaState.d="";qaState.tm=""}
  const el=$("#qa-meet");if(!el)return;el.hidden=!m;
  if(!m||!(was&&was.partial&&m.partial&&$("#qm-time")))el.innerHTML=meetPreview();});
function notesView(){
  const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");
  const by=(a,b)=>(b.createdAt||0)-(a.createdAt||0);
  const open=notes.filter(n=>!n.resolved).sort(by), closed=notes.filter(n=>n.resolved).sort((a,b)=>(b.resolvedAt||b.createdAt||0)-(a.resolvedAt||a.createdAt||0)).slice(0,60);
  const card=n=>`<article class="note-card">
      <div class="note-top"><span class="by ${n.by==="claude"?"claude":""}">${n.by==="claude"?"كلود":"أنا"}</span><span>${esc(fmtShort(n.d||""))}</span>${n.area?`<span>${esc(AREA[n.area]||"")}</span>`:""}${n.resolved?`<span>${n.taskId||tasks.some(t=>t.noteId===n.id&&t.noteKind==="task")?"اتعملت تاسك":"خلصت"}</span>`:""}</div>
      <div class="note-text">${esc(n.text)}</div>
      <div class="note-actions">${n.resolved?`<button class="mini" type="button" data-nreopen="${n.id}">رجّعها</button>`
        :`<button class="mini" type="button" data-ntask="${n.id}">اعملها تاسك</button><button class="mini" type="button" data-nresolve="${n.id}">خلصت</button>`}
        <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`;
  const shut=!folded.has("notes-done-open");
  return `<form class="compose" id="note-form">
      <textarea id="n-text" maxlength="2000" placeholder="اكتب أي حاجة عايز ترجعلها، فكرة أو حاجة تقراها أو تعملها بعدين" aria-label="نوت جديدة"></textarea>
      <div class="compose-row"><select id="n-area" aria-label="القسم">${areaOpts}</select><span style="flex:1"></span><button class="btn primary" type="submit">احفظ النوت</button></div></form>
    <section class="section"><h2>النوتس<small>${open.length}</small></h2>${open.length?open.map(card).join(""):`<div class="empty">مفيش نوتس مفتوحة.</div>`}</section>
    ${closed.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="notes-done-open" aria-expanded="${!shut}">${ARR}خلصت</button><small>${closed.length}</small></h2>${shut?"":closed.map(card).join("")}</section>`:""}`;
}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-nreopen]");if(!b)return;if(await writeNote(b.dataset.nreopen,{resolved:false,resolvedAt:null}))toast("رجعت للنوتس")});
function clientMonthMin(n){const m=today().slice(0,8)+"01";return sessions.filter(s=>cname(s.client)===n&&s.date>=m).reduce((a,s)=>a+(s.min||0),0)}
function clientLast(n){let d="";tasks.forEach(t=>{if(cname(t.client)!==n)return;const x=t.status==="done"?t.doneDate:ymd(new Date(t.createdAt||0));if(x&&x>d)d=x});
  sessions.forEach(s=>{if(cname(s.client)===n&&s.date>d)d=s.date});return d}
function findClient(text){const t=" "+String(text).toLowerCase()+" ";return clientNames().sort((a,b)=>b.length-a.length).find(n=>n.length>1&&t.includes(n.toLowerCase()))||""}
function clientsList(names){
  const rows=names.map(n=>({n,...clientStats(n)}));
  const busy=rows.filter(r=>r.open.length||(r.pkg&&r.pkg.done<r.pkg.target)).sort((a,b)=>b.open.length-a.open.length||a.n.localeCompare(b.n,"ar"));
  const idle=rows.filter(r=>!busy.includes(r)).map(r=>({...r,last:clientLast(r.n)})).sort((a,b)=>(b.last||"").localeCompare(a.last||""));
  const shut=!folded.has("cl-idle-open");
  return busy.map(r=>clientCard2(r.n)).join("")+(busy.length?"":`<div class="empty" style="padding-top:16px">مفيش شغل مفتوح لأي عميل دلوقتي.</div>`)+
    (idle.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="cl-idle-open" aria-expanded="${!shut}">${ARR}مفيش ليهم شغل مفتوح</button><small>${idle.length}</small></h2>
      ${shut?"":idle.map(r=>clOpen===r.n?clientCard2(r.n):`<button type="button" class="cl-line" data-clopen="${esc(r.n)}"><b>${esc(r.n)}</b><span>${r.done.length} خلص${r.last?` · آخر شغل ${esc(dayName(r.last))}`:""}${r.pkg?` · باكدج ${r.pkg.done}/${r.pkg.target}`:""}</span></button>`).join("")}</section>`:"");
}
let clOpen=null;
function clientCard2(name){
  const {c,open,done,pkg}=clientStats(name);const mm=clientMonthMin(name);const shutC=folded.has("cl:"+name)&&clEdit!==name;
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const sub=[`${open.length} مفتوح`,`${done.length} خلص`,mm?`⏱ ${fmtMin(mm)} الشهر ده`:""].filter(Boolean).join(" · ");
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?`<b>الباكدج خلصت.</b> <button class="mini" type="button" data-clrenew="${esc(name)}">ابدأ باكدج جديدة</button>`:`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · من ${esc(fmtDay(pkg.since))}`:""}</div>`:"";
  const mode=clEdit===name?(clMode||(pkg?"package":"single")):"";
  const form=clEdit===name?`<form class="cl-form" data-clsave2="${esc(name)}">
      <label style="flex:1 1 160px">الاسم<input id="cl-name" maxlength="60" value="${esc(name)}" required></label>
      <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-clmode="single" aria-pressed="${mode==="single"}">بالقطعة</button><button type="button" class="chip" data-clmode="package" aria-pressed="${mode==="package"}">باكدج</button></div>
      ${mode==="package"?`<label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${pkg?pkg.target:""}" required></label>
      <label>من يوم<input id="cl-since" type="date" value="${esc(pkg&&pkg.since?pkg.since:today().slice(0,8)+"01")}"></label>`:""}
      <button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2><button type="button" class="fold" data-fold="cl:${esc(name)}" aria-expanded="${!shutC}">${ARR}${esc(name)}</button></h2><span class="cl-tools">${clEdit===name?"":`<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك</button><button class="mini" type="button" data-cledit="${esc(name)}">تعديل</button>`}</span></div>
    <div class="note">${sub}${pkg?"":" · بالقطعة"}</div>
    ${shutC?"":pkgHtml+form}
    ${open.length&&!shutC?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true})).join("")}</div>`:""}
  </article>`;
}
let clMode="";
document.addEventListener("click",async e=>{
  const o=e.target.closest("[data-clopen]");if(o){clOpen=o.dataset.clopen;render();return}
  const ed=e.target.closest("[data-cledit]");if(ed){clEdit=ed.dataset.cledit;clMode="";render();const el=$("#cl-name");el&&el.focus();return}
  const md=e.target.closest("[data-clmode]");if(md){clMode=md.dataset.clmode;const keep=$("#cl-name").value;render();$("#cl-name").value=keep;return}
  const rn=e.target.closest("[data-clrenew]");if(rn){if(await writeClient(rn.dataset.clrenew,{since:today()}))toast("باكدج جديدة من النهارده");return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.clsave2)return;e.preventDefault();
  const old=f.dataset.clsave2, nw=cname($("#cl-name").value);if(!nw)return;
  const pkgOn=!!$("#cl-target");
  const data=pkgOn?{mode:"package",target:parseInt($("#cl-target").value,10)||null,since:$("#cl-since").value||""}:{mode:"single",target:null,since:""};
  if(pkgOn&&!(data.target>0))return;
  if(nw!==old){
    for(const t of tasks.filter(x=>cname(x.client)===old))await write(t.id,{client:nw});
    for(const x of sessions.filter(x=>cname(x.client)===old))try{await sesCol.doc(x.id).update({client:nw})}catch(_){}
    const oc=clients.find(x=>cname(x.name)===old), nc=clients.find(x=>cname(x.name)===nw);
    if(oc&&!nc){try{await clientsCol.doc(oc.id).update({name:nw})}catch(_){}}else if(oc&&nc){try{await clientsCol.doc(oc.id).delete()}catch(_){}}
  }
  if(await writeClient(nw,data)){clEdit=null;clMode="";if(clOpen===old)clOpen=nw;toast(nw!==old?`اتغير لـ«${nw}» في كل التسكات`:"اتحفظ");render()}
});
document.addEventListener("click",async e=>{if(e.target.id!=="ed-promote"||!editing)return;
  const s=editing,p=parentOf(s);if(!p)return;closeEditor();
  if(await write(s.id,{parentId:"",splitFrom:p.id,notes:[s.notes,`كان تاسك فرعي تحت: ${p.title}`].filter(Boolean).join("\n")})){toast("بقى تاسك أساسي");await syncParent(p.id);render()}});
const courseCount=c=>{let d=0,n=0;(c&&c.chapters||[]).forEach(ch=>(ch.lessons||[]).forEach(l=>{n++;if(l.done)d++}));return [d,n]};
function courseBlock(t){const chs=t.course.chapters||[];const [d,n]=courseCount(t.course);
  return `<div class="course">${chs.map((ch,ci)=>{const ld=ch.lessons.filter(l=>l.done).length;
    return `<div class="chap"><div class="chap-h"><b>${esc(ch.t)}</b><span>${ld}/${ch.lessons.length}</span>
      <button class="mini" type="button" data-lesadd="${t.id}|${ch.id}">+ درس</button><button class="mini danger" type="button" data-chdel="${t.id}|${ch.id}">امسح</button></div>
      <div class="lessons">${ch.lessons.map((l,li)=>`<button type="button" class="les ${l.done?"on":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="${!!l.done}" title="${esc(l.t)}">${li+1}</button>`).join("")}</div></div>`}).join("")}
    ${n&&d===n&&t.status!=="done"?`<div class="next"><b>كل الدروس خلصت.</b> <button class="mini" type="button" data-toggle="${t.id}">علّم الكورس خلص</button></div>`:""}
    <form class="inline" data-chadd="${t.id}"><input id="chname-${t.id}" placeholder="اسم الفصل، مثلاً: الفصل ${chs.length+1}" maxlength="80" aria-label="اسم الفصل"><input id="chn-${t.id}" type="number" min="1" max="200" placeholder="كام درس" aria-label="عدد الدروس" style="width:6.5em;flex:0 0 auto"><button class="btn" type="submit">+ فصل</button></form></div>`}
async function setCourse(id,fn){const t=tasks.find(x=>x.id===id);if(!t||!t.course)return;const c=JSON.parse(JSON.stringify(t.course));fn(c);await write(id,{course:c});render()}
document.addEventListener("click",async e=>{
  const l=e.target.closest("[data-les]");if(l){const [tid,cid,lid]=l.dataset.les.split("|");
    const lt=lessonTask(tid,cid,lid);
    await setCourse(tid,c=>{const x=c.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);x.done=!x.done;x.doneDate=x.done?today():null});
    {const c=tasks.find(x=>x.id===tid);const x=c&&c.course.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);
     if(lt&&x&&x.done&&lt.status!=="done"){await applyDone(lt,true);render()}
     else if(lt&&x&&!x.done&&lt.status==="done"){await applyDone(lt,false,{closeNote:""});render()}}return}
  const a=e.target.closest("[data-lesadd]");if(a){const [tid,cid]=a.dataset.lesadd.split("|");
    await setCourse(tid,c=>{const h=c.chapters.find(x=>x.id===cid);h.lessons.push({id:"l"+sid(),t:"درس "+(h.lessons.length+1),done:false,doneDate:null})});return}
  const dl=e.target.closest("[data-chdel]");if(dl){if(dl.dataset.sure!=="1"){dl.dataset.sure="1";dl.textContent="متأكد؟";setTimeout(()=>{dl.dataset.sure="";dl.textContent="امسح"},2500);return}
    const [tid,cid]=dl.dataset.chdel.split("|");await setCourse(tid,c=>{c.chapters=c.chapters.filter(x=>x.id!==cid)});return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.chadd)return;e.preventDefault();const id=f.dataset.chadd;
  const t=tasks.find(x=>x.id===id);const name=$("#chname-"+id).value.trim()||("الفصل "+(((t.course||{}).chapters||[]).length+1));const n=parseInt($("#chn-"+id).value,10);
  if(!(n>=1&&n<=200)){toast("اكتب عدد الدروس");$("#chn-"+id).focus();return}
  await setCourse(id,c=>{c.chapters.push({id:"ch"+sid(),t:name,lessons:[...Array(n)].map((_,i)=>({id:"l"+sid()+i,t:"درس "+(i+1),done:false,doneDate:null}))})});
  const el=$("#chname-"+id);if(el)el.focus()});
