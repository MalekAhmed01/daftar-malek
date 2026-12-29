/* #121: the quick add sheet. «+» (phone), «+ إضافة» above the side list and the N key (computer) open it on any screen.
   The options are rows inside the sheet, not pop-up menus: a menu takes the focus, and the phone's keyboard closes with it. */
let cap={kind:"task",day:"",area:"work",client:"",project:"",opts:"",undo:null,date:"",time:"",opener:null};
function capDay(d){if(!d)return "بدون يوم";if(d===today())return "اليوم";if(d===plusDays(1))return "غداً";if(d===plusDays(2))return "بعد غد";return dayLabel(d)}
const capProject=()=>{const p=cap.project&&tasks.find(x=>x.id===cap.project);return p&&!p.parentId&&!p.course&&!p.book&&!p.repeat&&!p.repeatOf?p:null};
function capBuild(){
  const el=document.createElement("div");el.id="cap-back";el.className="cap-back";el.dir="rtl";el.hidden=true;
  el.innerHTML=`<form class="cap" id="cap" role="dialog" aria-modal="true" aria-label="إضافة" autocomplete="off">
    <div class="cap-head" aria-live="polite"><div class="cap-done" id="cap-done" hidden><span id="cap-done-t"></span><button type="button" class="h-link" id="cap-undo">تراجع</button></div>
      <button type="button" class="cap-x" id="cap-x" aria-label="إغلاق">✕</button></div>
    <div class="cap-err" id="cap-err" role="alert" hidden>تعذّر الحفظ. تحقق من الاتصال ثم أعد المحاولة.</div>
    <div class="cap-row"><input id="cap-title" enterkeyhint="done" dir="auto"><button type="submit" class="btn primary">حفظ</button></div>
    <div class="cap-meet" id="cap-meet" aria-live="polite" hidden></div>
    <div class="cap-tools"><span class="cap-kinds" role="group" aria-label="النوع"><button type="button" data-capkind="task">مهمة</button><button type="button" data-capkind="idea">فكرة</button></span>
      <button type="button" class="qa-t" id="cap-day" aria-expanded="false"><span id="cap-daylbl"></span></button>
      <button type="button" class="qa-t" id="cap-area" aria-expanded="false"><span class="qa-hash">#</span><span id="cap-arealbl"></span></button>
      <button type="button" class="qa-t on" id="cap-ctx"></button></div>
    <div class="cap-opts" id="cap-opts" hidden></div>
    <div class="cap-hint" id="cap-hint"></div></form>`;
  document.body.appendChild(el);
  // a press on a button must not take the focus from the field, or the keyboard closes
  el.addEventListener("mousedown",e=>{if(e.target.closest("button")||e.target===el)e.preventDefault()});
  el.addEventListener("click",capClick);
  el.addEventListener("submit",e=>{e.preventDefault();e.stopPropagation();capSubmit()});
  el.addEventListener("input",e=>{if(e.target.id==="cap-title")capPaint();if(e.target.id==="cap-day-in")capTyped(e.target.value);if(e.target.id==="cap-date")cap.date=e.target.value;if(e.target.id==="cap-time")cap.time=e.target.value});
  return el}
/* a typed date passes through years like 0002: only a day that has not passed counts, and nothing is rebuilt under the field */
function capTyped(v){if(v<today())return;cap.day=v;cap.picked=true;cap.date="";$("#cap-daylbl").textContent=capDay(v);$("#cap-day").classList.add("on");$("#cap-day").setAttribute("aria-label","اليوم: "+capDay(v));
  document.querySelectorAll("#cap [data-capday]").forEach(b=>b.setAttribute("aria-pressed","false"))}
function capFit(){const el=$("#cap-back"),v=window.visualViewport;if(!el||el.hidden||!v)return;el.style.top=v.offsetTop+"px";el.style.height=v.height+"px"}
if(window.visualViewport){visualViewport.addEventListener("resize",capFit);visualViewport.addEventListener("scroll",capFit)}
const capIsOpen=()=>{const el=$("#cap-back");return !!el&&!el.hidden};
/* called inside the tap itself: iOS opens the keyboard only then, so no timer and no animation before the focus */
function capOpen(){if(ghScreen)return;if(!loaded){toast("جارٍ التحميل…");return}
  const el=$("#cap-back")||capBuild();if(!el.hidden){$("#cap-title").focus();return}
  const draft=!!$("#cap-title").value;   // words kept from last time keep their kind, day, meeting fields and error line
  cap={...cap,...(draft?{}:{kind:"task",day:qaDayDefault(),picked:false,date:"",time:""}),area:qaAreaDefault(),client:view==="clients"&&clOpen?clOpen:"",project:view==="project"?projId:"",opts:"",undo:null,opener:document.activeElement};
  if(cap.client)cap.area="work";
  closeSide();$("#cap-done").hidden=true;if(!draft)$("#cap-err").hidden=true;el.hidden=false;document.body.classList.add("cap-on");
  capFit();capPaint();$("#cap-title").focus()}
function capClose(){if(!capIsOpen())return;$("#cap-back").hidden=true;document.body.classList.remove("cap-on");
  const o=cap.opener;if(o&&o!==document.body&&document.contains(o)&&o.focus)o.focus()}
function capPaint(){const inp=$("#cap-title"),text=inp.value,idea=cap.kind==="idea",p=capProject();
  inp.placeholder=idea?"اكتب الفكرة":"اكتب المهمة";inp.setAttribute("aria-label",inp.placeholder);inp.maxLength=idea?1000:160;
  document.querySelectorAll("#cap [data-capkind]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.capkind===cap.kind));
  document.querySelector('#cap [data-capkind="idea"]').hidden=mnHidden("notes");
  const read=qaDates(idea?"":text),pd=read.day,day=qaDayFor(read,cap.day,cap.picked),note=qaNote(read,cap.picked);
  $("#cap-day").hidden=idea;$("#cap-daylbl").textContent=capDay(day);$("#cap-day").classList.toggle("on",!!day);$("#cap-day").setAttribute("aria-label","اليوم: "+capDay(day));$("#cap-day").setAttribute("aria-expanded",cap.opts==="day");
  $("#cap-area").hidden=idea||!!p;$("#cap-arealbl").textContent=AREA[cap.area]||"";$("#cap-area").setAttribute("aria-label","القسم: "+(AREA[cap.area]||""));$("#cap-area").setAttribute("aria-expanded",cap.opts==="area");
  const ctx=p?"المشروع: "+clip(p.title,28):cap.client&&cap.area==="work"?"العميل: "+clip(cap.client,28):"",cb=$("#cap-ctx");
  cb.hidden=idea||!ctx;cb.textContent=ctx?ctx+" ✕":"";cb.setAttribute("aria-label",ctx?"إزالة "+ctx:"");
  $("#cap-hint").textContent=idea?"تُحفظ في الملاحظات كما كتبتها.":"اكتب «غداً» لتحديد اليوم، و«!» للمهم.";
  const box=$("#cap-meet"),m=idea?null:parseMeet(text);
  if(!m||(m.partial&&read.due)){if(idea||!MEET_RE.test(text)){cap.date="";cap.time=""}box.hidden=!note;box.innerHTML=note}
  else if(!m.partial){box.hidden=false;box.innerHTML=`<b>اجتماع:</b> ${meetLine(m)}`}
  else{const d=cap.date||pd||cap.day||m.date;   // the field shows the day this would be saved on
    if(!$("#cap-time")){box.hidden=false;box.innerHTML=`<b>اجتماع:</b> <label>اليوم <input type="date" id="cap-date" min="${today()}" value="${esc(d)}"></label> <label>الساعة (اختياري) <input type="time" id="cap-time" value="${esc(cap.time)}"></label>`}
    else if(!cap.date)$("#cap-date").value=d}
  const opts=$("#cap-opts");opts.hidden=!cap.opts||idea;
  if(cap.opts==="area")opts.innerHTML=AREAS.map(([k,n])=>`<button type="button" class="qa-t" data-caparea="${esc(k)}" aria-pressed="${cap.area===k}">${esc(n)}</button>`).join("");
  else if(cap.opts==="day")opts.innerHTML=[today(),plusDays(1),plusDays(2),""].map(d=>`<button type="button" class="qa-t" data-capday="${d}" aria-pressed="${cap.day===d}">${esc(capDay(d))}</button>`).join("")+
    `<label class="cap-other">يوم آخر <input type="date" id="cap-day-in" min="${today()}"></label>`;
  else opts.innerHTML=""}
function capClick(e){
  if(e.target.id==="cap-back"||e.target.closest("#cap-x")){capClose();return}
  if(e.target.closest("#cap-undo")){const u=cap.undo;cap.undo=null;$("#cap-done").hidden=true;$("#cap-title").focus();if(u)Promise.resolve(u()).catch(()=>toast("تعذّر الحذف"));return}
  const b=e.target.closest("button");if(!b||b.type==="submit")return;e.stopPropagation();
  if(b.dataset.capkind){cap.kind=b.dataset.capkind;cap.opts=""}
  else if(b.id==="cap-day")cap.opts=cap.opts==="day"?"":"day";
  else if(b.id==="cap-area")cap.opts=cap.opts==="area"?"":"area";
  else if(b.id==="cap-ctx"){cap.client="";cap.project=""}
  else if(b.dataset.caparea){cap.area=b.dataset.caparea;cap.opts="";try{localStorage.setItem("qaArea",cap.area)}catch(_){}}
  else if(b.dataset.capday!==undefined){cap.day=b.dataset.capday;cap.picked=true;cap.date="";cap.opts=""}
  capPaint();$("#cap-title").focus()}
/* #92: never a plain «saved» while the words are only on this device. GitHub's store tells it in held(), an account in onlyHere(). */
function capHeld(){if(!db)return "";if(db.lsBad)return " (لم يُحفظ على الجهاز: لا تغلق الصفحة)";
  if(!(db.onlyHere?db.onlyHere():db.held&&db.held()))return "";
  return db.authBad||(db.fatal&&db.fatal())?" (على هذا الجهاز فقط، راجع التنبيه أعلى الصفحة)":" (على هذا الجهاز، ويُرسل لاحقاً)"}
async function capSubmit(){const inp=$("#cap-title"),text=inp.value.trim();if(!text)return;
  const idea=cap.kind==="idea";let r=null,p=null,read=null;
  if(!idea){read=qaRead(idea?text:text.slice(0,160),{day:cap.day,picked:cap.picked,pri:"blue",date:cap.date,shown:$("#cap-date")&&$("#cap-date").value,time:cap.time});if(!read)return;p=capProject()}
  inp.value="";$("#cap-err").hidden=true;$("#cap-done").hidden=true;cap.opts="";
  const def=qaDayDefault();
  if(idea){const id="n"+sid();
    if(await writeNote(id,{text:text.slice(0,1000),area:"",review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()},true))
      r={label:"في الملاحظات",undo:async()=>{try{await notesCol.doc(id).delete()}catch(_){toast("تعذّر الحذف")}}}}
  else{const area=p?p.area:cap.area,k=wtKindFor(area);
    r=await qaStore(read,p?{area,kind:p.kind||"",client:p.client||"",extra:{parentId:p.id}}
      :{area,kind:k&&(KINDS[area]||[]).some(x=>x[0]===k)?k:"",client:area==="work"?cap.client||findClient(read.title):""});
    if(r)r.label=r.meet?`اجتماع ${dayName(r.meet.date)} ${fmtTime(r.meet.time)}`:capDay(read.day)+(read.unread?" (لم نفهم التاريخ المكتوب)":read.due?" · الموعد النهائي: "+fmtDay(read.due):"")}
  if(!r){inp.value=inp.value?text+" "+inp.value:text;$("#cap-err").hidden=false;capPaint();return}
  cap.day=def;cap.picked=false;cap.date="";cap.time="";cap.undo=r.undo;
  $("#cap-done-t").textContent="✓ تم الحفظ: "+r.label+capHeld();
  $("#cap-undo").hidden=!r.undo;$("#cap-done").hidden=false;
  render();capPaint()}
/* a window or a menu is over the page, so its letter keys are not the page's (also 56_keys.js). A panel beside the page is not over it */
function pageCovered(){
  const docked=el=>(document.body.classList.contains("dock-on")&&el.closest("#overlay"))||(document.body.classList.contains("k-docked")&&el.closest("#kmodal"));
  return [...document.querySelectorAll('[role="dialog"],[role="alertdialog"],.overlay,.pop,.ct-pop,.k-pop,#hd-menu')].some(el=>el.getClientRects().length&&!docked(el))}
document.addEventListener("keydown",e=>{
  if(capIsOpen()){e.stopPropagation();   // no shortcut of the page behind (N, S, space) from inside the sheet
    if(e.key==="Escape"){e.preventDefault();capClose()}
    else if(e.key==="Tab"){const f=[...document.querySelectorAll("#cap input,#cap button")].filter(x=>x.getClientRects().length);
      const i=f.indexOf(document.activeElement),n=e.shiftKey?(i<=0?f.length-1:i-1):(i+1)%f.length;e.preventDefault();f[n].focus()}
    return}
  // e.code, not e.key: the Arabic keyboard sends «ى» for the same key
  if(e.code!=="KeyN"||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey||e.repeat||e.defaultPrevented)return;
  const t=e.target;if(t.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))return;
  if(pageCovered())return;
  e.preventDefault();capOpen()},true);
addEventListener("hashchange",capClose);
