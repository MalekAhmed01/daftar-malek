function bookPace(b){const since=daysAgo(13);const log=(b.log||[]).filter(x=>x.d>=since);
  const pages=log.reduce((a,x)=>a+Math.max(0,(x.to||0)-(x.from||0)),0);const days=new Set(log.map(x=>x.d)).size;
  return {pages,days,perDay:days?pages/14:0}}
function bookBlock(t){const b=t.book||{},total=b.total||0,page=Math.min(b.page||0,total),left=Math.max(0,total-page);
  const pc=bookPace(b),eta=pc.perDay>0&&left?Math.ceil(left/pc.perDay):0;
  const on=t.planDate===today();
  const byDay={};(b.log||[]).forEach(x=>{const r=byDay[x.d]||(byDay[x.d]={from:x.from,to:x.to});r.from=Math.min(r.from,x.from);r.to=Math.max(r.to,x.to)});
  const days=Object.keys(byDay).sort().reverse();const shut=!folded.has("bk-log:"+t.id);
  return `${bookFileBlock(t)}<section class="section bk"><div class="bk-now">
      ${b.author?`<div class="bk-author">${esc(b.author)}</div>`:""}
      <form class="bk-log" data-bklog="${esc(t.id)}"><label for="bk-page-${esc(t.id)}">وصلت لصفحة</label><input id="bk-page-${esc(t.id)}" type="number" min="0" max="${total||5000}" value="${page||""}" placeholder="${page}" inputmode="numeric"><span class="bk-of">من ${total}</span><button class="btn primary" type="submit">سجّل</button>
        <button type="button" class="c-today ${on?"on":""}" data-plan="${esc(t.id)}" data-plan-on="${on?1:0}" aria-pressed="${on}">${on?"✓ النهارده":"+ النهارده"}</button></form>
      <div class="bk-stats">${left?`<span>فاضل <b>${left}</b> صفحة</span>`:`<span><b>وصلت لآخر الكتاب.</b></span>`}
        ${pc.pages?`<span>آخر أسبوعين: ${pc.pages} صفحة في ${pc.days===1?"يوم واحد":pc.days===2?"يومين":pc.days+(pc.days<=10?" أيام":" يوم")}</span>`:""}
        ${eta?`<span>بالمعدل ده هتخلصه في حوالي ${eta} ${eta===1?"يوم":eta===2?"يومين":eta<=10?"أيام":"يوم"}</span>`:""}</div>
      ${!left&&total&&t.status!=="done"?`<div class="next"><button class="mini" type="button" data-toggle="${esc(t.id)}">علّم الكتاب خلص</button></div>`:""}
      <div class="bk-set"><label>عدد الصفحات<input type="number" min="1" max="5000" value="${total}" data-bktotal="${esc(t.id)}"></label><label>الكاتب<input maxlength="60" value="${esc(b.author||"")}" data-bkauthor="${esc(t.id)}" placeholder="اختياري"></label></div></div></section>
    ${days.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="bk-log:${esc(t.id)}" aria-expanded="${!shut}">${ARR}أيام القراية</button><small>${days.length}</small></h2>
      ${shut?"":`<div class="bk-days">${days.map(d=>`<div class="bk-day"><span>${esc(dayName(d))} ${esc(fmtShort(d))}</span><span>ص ${byDay[d].from} ← ${byDay[d].to} · <b>${byDay[d].to-byDay[d].from}</b> صفحة</span></div>`).join("")}</div>`}</section>`:""}`}
async function setBook(id,fn){const t=tasks.find(x=>x.id===id);if(!t||!t.book){toast("الكتاب لم يعد موجودًا");return false}const b=JSON.parse(JSON.stringify(t.book));fn(b);return write(id,{book:b})}
// «I reached page N»: the form on the book's page and the reader both come here
async function bookSetPage(t,n){const total=t.book.total||5000,to=Math.min(total,Math.max(0,n||0)),from=t.book.page||0;
  if(to===from){toast("ده نفس المكان اللي كنت فيه");return}
  if(await setBook(t.id,b=>{b.page=to;if(to>from)(b.log=b.log||[]).push({d:today(),from,to})})===false)return;
  toast(to>from?`اتسجل: ${to-from} صفحة`+(to>=total?" · وصلت لآخر الكتاب":""):"رجعت لصفحة "+to)}
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset)return;
  if(f.dataset.bkadd){e.preventDefault();e.stopPropagation();const title=$("#bk-title").value.trim(),total=Math.min(5000,Math.max(0,parseInt($("#bk-total").value)||0));
    if(!title){$("#bk-title").focus();return}if(!total){toast("اكتب عدد صفحات الكتاب");$("#bk-total").focus();return}
    const id="t"+sid();await write(id,{title,area:"study",kind:"",pri:"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,book:{total,page:0,author:"",log:[]}},true);
    goView("project:"+id);return}
  if(f.dataset.bklog){e.preventDefault();const id=f.dataset.bklog,t=tasks.find(x=>x.id===id);if(!t)return;const inp=f.querySelector("input");
    await bookSetPage(t,parseInt(inp.value)||0)}},true);
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.bktotal){const v=Math.min(5000,Math.max(1,parseInt(el.value)||0));if(v)await setBook(el.dataset.bktotal,b=>{b.total=v})}
  if(el.dataset.bkauthor!==undefined){const v=el.value.trim().slice(0,60);await setBook(el.dataset.bkauthor,b=>{b.author=v})}});
let team=[],teamEdit="",teamCopyAt={},tmNewOpen=false;
NI.team='<svg viewBox="0 0 24 24"><circle cx="9" cy="8.5" r="3.2"/><path d="M3.5 19.5c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5"/><circle cx="16.8" cy="9.5" r="2.4"/><path d="M15.8 14.6c2.4-.2 4.2 1.3 4.7 4.4"/></svg>';
const personOf=t=>t&&t.assignee?team.find(p=>p.id===t.assignee):null;
const SHEET_COLS=["Video Name","Client","Video Link","Start Date","Deadline","Task Week","Review Link","Video Length","Final Video","Status Video","Price","Payment","Notes"];
function sheetRows(p){const m=today().slice(0,8)+"01";
  const list=tasks.filter(t=>t.assignee===p.id&&!t.parentId&&(t.status!=="done"||(t.doneDate||"")>=m)).sort((a,b)=>(a.createdAt||0)-(b.createdAt||0));
  const wk=d=>{const x=new Date(d+"T12:00");return "W"+Math.ceil(x.getDate()/7)};
  return list.map(t=>{const start=ymd(new Date(t.createdAt||Date.now()));
    return [t.title,t.client||"","",start,t.due||"",wk(t.due||start),"","","",t.status==="done"?"Done":"In Progress","","",(t.notes||"").replace(/\s+/g," ").slice(0,200)].map(x=>String(x).replace(/\t/g," ")).join("\t")}).join("\n")}
async function saveTeam(){try{await db.collection("config").doc("team").set({people:team});toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}}
function teamCard(p){const m=today().slice(0,8)+"01";
  const open=sortTasks(tasks.filter(t=>t.assignee===p.id&&isOpen(t))),doneM=tasks.filter(t=>t.assignee===p.id&&t.status==="done"&&(t.doneDate||"")>=m);
  const ed=teamEdit===p.id;
  return `<section class="section tm-card"><h2><span class="h-t">${esc(p.name)}</span><small>${open.length} مفتوح · ${doneM.length} خلص الشهر ده</small></h2>
    ${ed?`<form class="tm-form" data-tmsave="${esc(p.id)}"><label>الاسم<input type="text" id="tm-name-${esc(p.id)}" maxlength="40" value="${esc(p.name)}" required></label>
        <label>لينك الشيت<input type="url" id="tm-sheet-${esc(p.id)}" maxlength="300" value="${esc(p.sheet||"")}" placeholder="https://docs.google.com/spreadsheets/…" dir="ltr"></label>
        <div class="tm-acts"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-tmedit="">إلغاء</button><span style="flex:1"></span><button class="mini danger" type="button" data-tmdel="${esc(p.id)}">شيله من الفريق</button></div></form>`:""}
    ${open.map(t=>row(t,{timer:true})).join("")||`<div class="empty">مفيش فيديوهات مفتوحة معاه.</div>`}
    <form class="inline pj-add" data-tmadd="${esc(p.id)}"><input type="text" id="tmadd-${esc(p.id)}" maxlength="160" placeholder="فيديو جديد لـ${esc(p.name)}" aria-label="فيديو جديد لـ${esc(p.name)}"><button class="btn" type="submit">أضف</button></form>
    <div class="tm-foot">${p.sheet&&/^\s*https?:\/\//i.test(p.sheet)?`<a class="h-link" href="${esc(p.sheet.trim())}" target="_blank" rel="noopener">افتح الشيت ↗</a>`:`<span class="note">مفيش لينك شيت.</span>`}
      <button type="button" class="h-link" data-tmcopy="${esc(p.id)}">${teamCopyAt[p.id]&&Date.now()-teamCopyAt[p.id]<4000?"✓ اتنسخ":"انسخ فيديوهات الشهر للشيت"}</button>
      ${ed?"":`<button type="button" class="h-link" data-tmedit="${esc(p.id)}">تعديل</button>`}</div></section>`}
function teamView(){
  return (team.length?team.map(teamCard).join(""):`<div class="empty big-empty">ضيف اللي بيشتغلوا معاك، وبعدين ادّي أي فيديو لحد منهم من نافذة التاسك («مع مين») أو من هنا.</div>`)+
    (team.length&&!tmNewOpen?`<button type="button" class="btn tm-open" data-tmnew="1">+ حد جديد في الفريق</button>`:
    `<form class="section tm-new" id="tm-new"><h2><span class="h-t">حد جديد في الفريق</span></h2><div class="tm-form">
      <label>الاسم<input type="text" id="tm-new-name" maxlength="40" required placeholder="مثلاً: معاذ"></label>
      <label>لينك الشيت (اختياري)<input type="url" id="tm-new-sheet" maxlength="300" placeholder="https://docs.google.com/spreadsheets/…" dir="ltr"></label>
      <div class="tm-acts"><button class="btn${teamEdit?"":" primary"}" type="submit">أضف</button></div></div>
      <p class="note tm-note">«انسخ للشيت» بينسخ فيديوهات الشهر بنفس ترتيب أعمدة الشيت (${SHEET_COLS.length} عمود، من Video Name لحد Notes). افتح تاب الشهر في الشيت، اقف على أول خانة فاضية في Video Name، والزق.</p></form>`)}
document.addEventListener("click",async e=>{
  if(e.target.closest("[data-tmnew]")){tmNewOpen=true;render();const n=$("#tm-new-name");if(n)n.focus();return}
  const ed=e.target.closest("[data-tmedit]");if(ed){teamEdit=ed.dataset.tmedit;render();const f=teamEdit&&document.getElementById("tm-name-"+teamEdit);if(f)f.focus();return}
  const d=e.target.closest("[data-tmdel]");if(d){if(d.dataset.sure!=="1"){d.dataset.sure="1";d.textContent="متأكد؟ تسكاته هتفضل بس من غير اسم";setTimeout(()=>{d.dataset.sure="";d.textContent="شيله من الفريق"},3000);return}
    const id=d.dataset.tmdel;team=team.filter(p=>p.id!==id);teamEdit="";await saveTeam();
    for(const t of tasks.filter(x=>x.assignee===id))await write(t.id,{assignee:""});render();return}
  const c=e.target.closest("[data-tmcopy]");if(c){const p=team.find(x=>x.id===c.dataset.tmcopy);if(!p)return;const txt=sheetRows(p);
    if(!txt){toast("مفيش فيديوهات الشهر ده معاه");return}
    try{await navigator.clipboard.writeText(txt);teamCopyAt[p.id]=Date.now();render();toast(`اتنسخ ${txt.split("\n").length} فيديو. الزقهم في الشيت`)}catch(_){toast("مقدرتش أنسخ، جرّب تاني")}}});
document.addEventListener("submit",async e=>{const f=e.target;
  if(f.id==="tm-new"){e.preventDefault();const name=$("#tm-new-name").value.trim().slice(0,40);if(!name)return;
    if(team.some(p=>p.name===name)){toast("الاسم ده موجود");return}
    team=[...team,{id:"p"+sid(),name,sheet:$("#tm-new-sheet").value.trim()}];tmNewOpen=false;await saveTeam();render();return}
  if(f.dataset&&f.dataset.tmsave){e.preventDefault();const id=f.dataset.tmsave,name=document.getElementById("tm-name-"+id).value.trim().slice(0,40);if(!name)return;
    team=team.map(p=>p.id===id?{...p,name,sheet:document.getElementById("tm-sheet-"+id).value.trim()}:p);teamEdit="";await saveTeam();render();return}
  if(f.dataset&&f.dataset.tmadd){e.preventDefault();const inp=f.querySelector("input"),title=inp.value.trim();if(!title)return;const p=team.find(x=>x.id===f.dataset.tmadd);
    inp.value="";   // the redraw keeps what is in a box that has the cursor
    const id="t"+sid();if(!await write(id,{title,area:"work",kind:"",pri:"blue",client:findClient(title)||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,assignee:f.dataset.tmadd},true)){if(!inp.value)inp.value=title;return}
    toast(`اتضاف لـ${p?p.name:""}`,undoAdd(id),id);const n=document.querySelector(`[data-tmadd="${CSS.escape(f.dataset.tmadd)}"] input`);if(n)n.focus()}});
