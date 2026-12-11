# 25 Oct: the team (Malek's subtask «جزء تقسيم التسكات على الفريق، مربوط بجوجل شيت»).
# - People live in config/team: {people:[{id, name, sheet}]}; a task given to someone has `assignee:<person id>`.
# - «الفريق» page (side list, next to العملاء): a card per person with the open videos given to them, how many they finished this month,
#   «افتح الشيت», and «انسخ للشيت»: this month's videos as rows in the sheet's column order, ready to paste.
#   A quick line on each card adds a video for that person (in «شغل»).
# - The task window gets «مع مين» (only once there is a team), and the task row says «مع معاذ».
# Writing into the sheets by itself needs an Apps Script on Malek's account (like the calendar); that is the next step, not this one.

before_section(r"""let team=[],teamEdit="",teamCopyAt={},tmNewOpen=false;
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
    ${ed?`<form class="tm-form" data-tmsave="${p.id}"><label>الاسم<input type="text" id="tm-name-${p.id}" maxlength="40" value="${esc(p.name)}" required></label>
        <label>لينك الشيت<input type="url" id="tm-sheet-${p.id}" maxlength="300" value="${esc(p.sheet||"")}" placeholder="https://docs.google.com/spreadsheets/…" dir="ltr"></label>
        <div class="tm-acts"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-tmedit="">إلغاء</button><span style="flex:1"></span><button class="mini danger" type="button" data-tmdel="${p.id}">شيله من الفريق</button></div></form>`:""}
    ${open.map(t=>row(t,{timer:true})).join("")||`<div class="empty">مفيش فيديوهات مفتوحة معاه.</div>`}
    <form class="inline pj-add" data-tmadd="${p.id}"><input type="text" maxlength="160" placeholder="فيديو جديد لـ${esc(p.name)}" aria-label="فيديو جديد لـ${esc(p.name)}"><button class="btn" type="submit">أضف</button></form>
    <div class="tm-foot">${p.sheet?`<a class="h-link" href="${esc(p.sheet)}" target="_blank" rel="noopener">افتح الشيت ↗</a>`:`<span class="note">مفيش لينك شيت.</span>`}
      <button type="button" class="h-link" data-tmcopy="${p.id}">${teamCopyAt[p.id]&&Date.now()-teamCopyAt[p.id]<4000?"✓ اتنسخ":"انسخ فيديوهات الشهر للشيت"}</button>
      ${ed?"":`<button type="button" class="h-link" data-tmedit="${p.id}">تعديل</button>`}</div></section>`}
function teamView(){
  return (team.length?team.map(teamCard).join(""):`<div class="empty big-empty">ضيف اللي بيشتغلوا معاك، وبعدين ادّي أي فيديو لحد منهم من نافذة التاسك («مع مين») أو من هنا.</div>`)+
    (team.length&&!tmNewOpen?`<button type="button" class="btn tm-open" data-tmnew="1">+ حد جديد في الفريق</button>`:
    `<form class="section tm-new" id="tm-new"><h2><span class="h-t">حد جديد في الفريق</span></h2><div class="tm-form">
      <label>الاسم<input type="text" id="tm-new-name" maxlength="40" required placeholder="مثلاً: معاذ"></label>
      <label>لينك الشيت (اختياري)<input type="url" id="tm-new-sheet" maxlength="300" placeholder="https://docs.google.com/spreadsheets/…" dir="ltr"></label>
      <div class="tm-acts"><button class="btn primary" type="submit">أضف</button></div></div>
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
  if(f.dataset&&f.dataset.tmsave){e.preventDefault();const id=f.dataset.tmsave,name=$("#tm-name-"+id).value.trim().slice(0,40);if(!name)return;
    team=team.map(p=>p.id===id?{...p,name,sheet:$("#tm-sheet-"+id).value.trim()}:p);teamEdit="";await saveTeam();render();return}
  if(f.dataset&&f.dataset.tmadd){e.preventDefault();const inp=f.querySelector("input"),title=inp.value.trim();if(!title)return;const p=team.find(x=>x.id===f.dataset.tmadd);
    await write("t"+sid(),{title,area:"work",kind:"",pri:"blue",client:findClient(title)||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,assignee:f.dataset.tmadd},true);
    toast(`اتضاف لـ${p?p.name:""}`);const n=document.querySelector(`[data-tmadd="${f.dataset.tmadd}"] input`);if(n)n.focus()}});""")

# load the team
rep('''  db.doc("config/goals").onSnapshot(''', '''  db.doc("config/team").onSnapshot(d=>{const p=d.exists&&d.data().people;team=Array.isArray(p)?p.filter(x=>x&&x.id&&x.name):[];if(!(view==="team"&&document.activeElement&&document.activeElement.closest("form")))render()},()=>{});
  db.doc("config/goals").onSnapshot(''')

# side list, router, title
rep('''${it("clients","clients","العملاء",0)}''', '''${it("clients","clients","العملاء",0)}${team.length?it("team","team","الفريق",0):""}''')
rep('''  }else if(view==="proj"){''', '''  }else if(view==="team"){
    v.innerHTML=teamView();
  }else if(view==="proj"){''')
rep('''  const titles={proj:"المشاريع",''', '''  const titles={team:"الفريق",proj:"المشاريع",''')

# the task window: «مع مين»
rep('''<div class="field" id="client-field">''', '''<div class="field" id="who-field" hidden><label for="f-who">مع مين</label><select id="f-who"></select></div>
    <div class="field" id="client-field">''')
rep('''$("#f-due").value=t?.due||"";''', '''$("#f-due").value=t?.due||"";
  {const w=$("#f-who"),cur=t?.assignee||"";$("#who-field").hidden=!team.length&&!cur;
   w.innerHTML=`<option value="">أنا</option>`+team.map(p=>`<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("")+(cur&&!team.some(p=>p.id===cur)?`<option value="${esc(cur)}">حد اتشال من الفريق</option>`:"");w.value=cur}''')
rep('''due:$("#f-due").value,notes:$("#f-notes").value.trim()};''', '''due:$("#f-due").value,notes:$("#f-notes").value.trim(),...(!$("#who-field").hidden?{assignee:$("#f-who").value}:{})};''')

# the task row
rep('''  if(t.book&&t.status!=="done"&&t.book.total)''', '''  {const p=personOf(t);if(p)meta.push(`<span class="tag who">مع ${esc(p.name)}</span>`)}
  if(t.book&&t.status!=="done"&&t.book.total)''')

# «الفريق» also gets a way in before anyone is added: a line on the clients page
rep('''    const names=clientNames();
    v.innerHTML=(names.length?clientsList(names)''', '''    const names=clientNames();
    v.innerHTML=(team.length?"":`<div class="hint tm-hint"><span>بتقسّم الشغل على ناس معاك؟</span><button type="button" class="mini" data-nav="team">اعمل الفريق</button></div>`)+(names.length?clientsList(names)''')

css(r"""/* team */
body .tm-card h2 small{font-weight:400}
body .tm-form{display:flex;flex-wrap:wrap;gap:10px;padding:12px 16px;align-items:flex-end}
body .tm-form label{display:flex;flex-direction:column;gap:5px;font-size:13px;color:var(--muted);flex:1 1 200px}
body .tm-form input{font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:8px 10px}
body .tm-acts{display:flex;gap:8px;align-items:center;flex:1 1 100%}
body .tm-foot{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;padding:10px 16px 14px;border-top:1px solid var(--line);font-size:14px}
body .tm-note{padding:0 16px 14px;margin:0;font-size:12.5px}
body .tag.who{color:var(--accent)}
body .tm-card .tag.who{display:none}
body .tm-open{align-self:flex-start}
body .tm-hint{margin-bottom:12px}""")
