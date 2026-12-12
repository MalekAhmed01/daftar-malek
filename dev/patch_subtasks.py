import sys
src = open(sys.argv[1], encoding="utf8").read()
TEST = len(sys.argv) > 3 and sys.argv[3] == "test"

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---------- CSS ----------
rep(".legend{display:flex;", """/* subtasks */
.subprog{display:inline-flex;align-items:center;gap:6px;font:inherit;font-size:12.5px;color:var(--muted);background:transparent;border:1px solid var(--line);border-radius:999px;padding:1px 9px 1px 8px;cursor:pointer;font-variant-numeric:tabular-nums}
.subprog .track{width:44px;height:6px;display:block}
.subprog .fill{display:block;background:var(--done)}
.subprog[aria-expanded="true"]{border-color:var(--accent);color:var(--accent)}
.subs{grid-column:1/-1;display:flex;flex-direction:column;gap:2px;margin-inline-start:32px;padding-inline-start:12px;border-inline-start:2px solid var(--line)}
.sub{display:grid;grid-template-columns:auto 1fr auto;gap:8px;align-items:start;padding:6px 0;border-top:1px dashed var(--line)}
.sub:first-child{border-top:0}
.sub .check{width:19px;height:19px;font-size:12px}
.sub.is-done .check{background:var(--done);border-color:var(--done)}
.sub.is-done .title{text-decoration:line-through;color:var(--muted)}
.sub .title{font-weight:400;font-size:14px}
.subs form{padding-top:6px}
.parent-of{color:var(--accent)}
.closed-note{font-size:12.5px;color:var(--muted)}
.rs{display:flex;flex-direction:column;gap:6px;padding:10px 0;border-top:1px solid var(--line)}
.rs:first-of-type{border-top:0}
.rs .title{font-weight:500}
.test-flag{font-size:13px;background:var(--accent-soft);color:var(--accent);border-radius:8px;padding:7px 10px}
.legend{display:flex;""")

# ---------- editor markup ----------
rep('<h3 id="ed-title">تاسك جديد</h3>',
    '<h3 id="ed-title">تاسك جديد</h3>\n    <div class="note parent-of" id="ed-parent" hidden></div>')
rep('<div class="row2">\n      <div class="field"><label for="f-area">',
    '<div class="row2" id="area-row">\n      <div class="field"><label for="f-area">')
rep('<div class="grow"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" id="ed-cancel">إلغاء</button></div>',
    '<div class="grow"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" id="ed-cancel">إلغاء</button><button class="btn" type="button" id="ed-subs" hidden>+ تسكات فرعية</button></div>')

# resolve dialog
rep('<div class="toast" id="toast" hidden></div>', '''<div class="overlay" id="resolve-ov" hidden>
  <div class="editor" id="resolve-box"></div>
</div>
<div class="toast" id="toast" hidden></div>''')

if TEST:
    rep('<div class="counts" id="counts"></div>\n  </header>',
        '<div class="counts" id="counts"></div>\n  </header>\n  <div class="test-flag">نسخة تجربة فيها نسخة من تسكاتك الحقيقية. أي تعديل هنا مش بيوصل للدفتر الأصلي.</div>')
    rep('<title>دفتر مالك</title>', '<title>دفتر مالك تجربة</title>')

# ---------- JS helpers ----------
rep("const sortTasks=", """const subsOf=id=>tasks.filter(t=>t.parentId===id).sort((a,b)=>(a.createdAt||0)-(b.createdAt||0));
const parentOf=t=>t&&t.parentId?tasks.find(p=>p.id===t.parentId)||null:null;
const isTop=t=>!parentOf(t);
const clip=(s,n=40)=>s.length>n?s.slice(0,n)+"…":s;
let expanded=new Set();try{expanded=new Set(JSON.parse(localStorage.getItem("expanded")||"[]"))}catch(_){}
const saveExpanded=()=>{try{localStorage.setItem("expanded",JSON.stringify([...expanded]))}catch(_){}};
const sortTasks=""")

# ---------- row ----------
rep("""  const meta=[`<span class="tag">${esc(AREA[t.area]||"")}</span>`];""",
"""  const parent=parentOf(t);
  const subs=parent?[]:subsOf(t.id);
  const meta=[];
  if(parent)meta.push(`<span class="tag parent-of">↳ ${esc(clip(parent.title))}</span>`);
  if(subs.length){const d=subs.filter(s=>s.status==="done").length;
    meta.push(`<button type="button" class="subprog" data-expand="${t.id}" aria-expanded="${expanded.has(t.id)}"><span class="track"><span class="fill" style="width:${d/subs.length*100}%"></span></span>${d}/${subs.length}</button>`)}
  meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);""")
rep("""  if(t.client)meta.push(`<span class="tag">${esc(t.client)}</span>`);""",
    """  if(t.client&&!parent)meta.push(`<span class="tag">${esc(t.client)}</span>`);""")
rep("""    <div class="body" data-edit="${t.id}"><div class="title">${esc(t.title)}</div><div class="meta">${meta.join("")}</div></div>
    ${planBtn}</div>`;
}""", """    <div class="body" data-edit="${t.id}"><div class="title">${esc(t.title)}</div>${t.closeNote?`<div class="closed-note">اتقفل بنوت: ${esc(t.closeNote)}</div>`:""}<div class="meta">${meta.join("")}</div></div>
    ${planBtn||"<span></span>"}${!parent&&expanded.has(t.id)?subsBlock(t,subs):""}</div>`;
}
function subRow(s){
  const done=s.status==="done";
  const planned=!done&&s.planDate&&s.planDate>=today(), late=!done&&s.planDate&&s.planDate<today();
  const meta=[];
  if(s.due)meta.push(`<span class="tag ${!done&&s.due<today()?"late":""}">ديدلاين ${esc(fmtDay(s.due))}</span>`);
  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(s.planDate))}</span>`);
  return `<div class="sub p-${s.pri||"black"} ${done?"is-done":""}">
    <button class="check" data-toggle="${s.id}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}">${done?"✓":""}</button>
    <div class="body" data-edit="${s.id}"><div class="title">${esc(s.title)}</div>${s.closeNote?`<div class="closed-note">اتقفل بنوت: ${esc(s.closeNote)}</div>`:""}${meta.length?`<div class="meta">${meta.join("")}</div>`:""}</div>
    ${done?"<span></span>":`<button class="mini ${planned||late?"on":""}" data-plan="${s.id}" type="button">${planned||late?"شيل من النهارده":"للنهارده"}</button>`}</div>`;
}
function subsBlock(t,subs){
  return `<div class="subs">${subs.map(subRow).join("")}
    <form class="inline" data-addsub="${t.id}"><input id="addsub-${t.id}" placeholder="تاسك فرعي جديد" maxlength="160" aria-label="تاسك فرعي جديد"><button class="btn" type="submit">أضف</button></form></div>`;
}""")

# ---------- render: keep focus in add-subtask input ----------
rep("""function render(){
  $("#today-label")""", """function render(){
  const ae=document.activeElement;const keepId=ae&&ae.id&&ae.id.startsWith("addsub-")?ae.id:null;const keepVal=keepId?ae.value:"";
  renderInner();
  if(keepId){const el=document.getElementById(keepId);if(el){el.value=keepVal;el.focus()}}
}
function renderInner(){
  $("#today-label")""")
rep("""v.innerHTML=areas.map(a=>section(AREA[a],sortTasks(open.filter(t=>t.area===a)),{},"مفيش تسكات مفتوحة هنا.")).join("");""",
    """v.innerHTML=areas.map(a=>section(AREA[a],sortTasks(open.filter(t=>t.area===a&&isTop(t))),{},"مفيش تسكات مفتوحة هنا.")).join("");""")
rep("""  }else if(view==="personal"){
    const open=tasks.filter(isOpen);""", """  }else if(view==="personal"){
    const open=tasks.filter(t=>isOpen(t)&&isTop(t));""")

# ---------- write returns success + local patch ----------
rep("""async function write(id,data,isNew){
  if(!col){toast("الحفظ مش متاح هنا");return}
  try{ isNew?await col.doc(id).set(data):await col.doc(id).update(data) }
  catch(e){ if(e&&e.code==="unavailable"){await new Promise(r=>setTimeout(r,600+Math.random()*600));try{isNew?await col.doc(id).set(data):await col.doc(id).update(data);return}catch(e2){}}
    toast(e&&e.code==="quota_exceeded"?"المساحة اتملت، امسح تسكات قديمة":"ماتحفظش، جرّب تاني") }
}""", """async function write(id,data,isNew){
  if(!col){toast("الحفظ مش متاح هنا");return false}
  const patch=()=>{const t=tasks.find(x=>x.id===id);if(t)Object.assign(t,data);else if(isNew)tasks.push({id,...data});return true};
  try{ isNew?await col.doc(id).set(data):await col.doc(id).update(data);return patch() }
  catch(e){ if(e&&e.code==="unavailable"){await new Promise(r=>setTimeout(r,600+Math.random()*600));try{isNew?await col.doc(id).set(data):await col.doc(id).update(data);return patch()}catch(e2){}}
    toast(e&&e.code==="quota_exceeded"?"المساحة اتملت، امسح تسكات قديمة":"ماتحفظش، جرّب تاني");return false }
}
const doneFields=d=>d?{status:"done",doneAt:Date.now(),doneDate:today()}:{status:"open",doneAt:null,doneDate:null};
async function applyDone(t,done,extra={}){
  if(!await write(t.id,{...doneFields(done),...extra}))return false;
  if(t.projectId&&t.stepId)await setStep(t.projectId,t.stepId,done);
  if(done&&t.noteId&&notes.some(n=>n.id===t.noteId))await writeNote(t.noteId,{resolved:true,resolvedAt:Date.now()});
  return true;
}
async function syncParent(pid){
  const p=tasks.find(x=>x.id===pid);if(!p)return;
  const subs=subsOf(pid);if(!subs.length)return;
  const all=subs.every(s=>s.status==="done");
  if(all&&p.status!=="done"){if(await applyDone(p,true))toast(`كل الفرعيين خلصوا، فاتقفل «${clip(p.title,30)}»`)}
  else if(!all&&p.status==="done"){if(await applyDone(p,false))toast("التاسك الأساسي رجع مفتوح")}
  render();
}
async function toggleTask(t){
  const done=t.status!=="done";
  if(done&&!t.parentId&&subsOf(t.id).some(s=>s.status!=="done")){openResolve(t.id);return}
  await applyDone(t,done,done?{}:{closeNote:""});
  if(t.parentId)await syncParent(t.parentId);else render();
}

/* closing a main task that still has open subtasks */
let resolving=null, noteOpen=null;
function openResolve(pid){resolving=pid;noteOpen=null;paintResolve();$("#resolve-ov").hidden=false}
function closeResolve(){resolving=null;$("#resolve-ov").hidden=true}
function paintResolve(){
  const p=tasks.find(x=>x.id===resolving);if(!p){closeResolve();return}
  const open=subsOf(p.id).filter(s=>s.status!=="done");
  $("#resolve-box").innerHTML=`<h3>فاضل ${open.length} عشان «${esc(clip(p.title,50))}» يخلص</h3>
    <p class="note" style="margin:0">كل تاسك فرعي مفتوح لازم يتحل: يخلص، أو يتقفل بنوت، أو يبقى تاسك لوحده.</p>
    ${open.map(s=>`<div class="rs"><div class="title">${esc(s.title)}</div>
      <div class="note-actions"><button class="mini" type="button" data-rdone="${s.id}">خلص</button><button class="mini" type="button" data-rnote="${s.id}">اقفله بنوت</button><button class="mini" type="button" data-rsplit="${s.id}">حوّله لتاسك لوحده</button></div>
      ${noteOpen===s.id?`<form class="inline" data-rnoteform="${s.id}"><input id="rnote-${s.id}" required maxlength="300" placeholder="ليه اتقفل؟ مثلاً: العميل لغاه"><button class="btn primary" type="submit">اقفل</button></form>`:""}</div>`).join("")}
    <div class="actions"><span></span><button class="btn" type="button" id="resolve-close">رجوع</button></div>`;
  if(noteOpen){const el=document.getElementById("rnote-"+noteOpen);el&&el.focus()}
}
async function afterResolveStep(){
  const p=tasks.find(x=>x.id===resolving);if(!p){closeResolve();return}
  const left=subsOf(p.id).filter(s=>s.status!=="done");
  if(left.length){paintResolve();render();return}
  closeResolve();
  if(p.status!=="done"&&await applyDone(p,true))toast(`«${clip(p.title,30)}» خلص`);
  render();
}
$("#resolve-ov").addEventListener("click",async e=>{
  if(e.target.id==="resolve-ov"||e.target.id==="resolve-close"){closeResolve();return}
  const d=e.target.closest("[data-rdone]");if(d){const s=tasks.find(x=>x.id===d.dataset.rdone);if(s&&await applyDone(s,true))afterResolveStep();return}
  const n=e.target.closest("[data-rnote]");if(n){noteOpen=n.dataset.rnote;paintResolve();return}
  const sp=e.target.closest("[data-rsplit]");if(sp){const s=tasks.find(x=>x.id===sp.dataset.rsplit);const p=parentOf(s);
    if(s&&await write(s.id,{parentId:"",splitFrom:p?p.id:"",notes:[s.notes,p?`كان تاسك فرعي تحت: ${p.title}`:""].filter(Boolean).join("\\n")})){toast("بقى تاسك لوحده");afterResolveStep()}return}
});
$("#resolve-ov").addEventListener("submit",async e=>{
  const f=e.target.closest("[data-rnoteform]");if(!f)return;e.preventDefault();
  const id=f.dataset.rnoteform;const txt=document.getElementById("rnote-"+id).value.trim();if(!txt)return;
  const s=tasks.find(x=>x.id===id);noteOpen=null;
  if(s&&await applyDone(s,true,{closeNote:txt}))afterResolveStep();
});""")

# ---------- click handler for toggle ----------
rep("""  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;
    const done=t.status!=="done";
    write(t.id,{status:done?"done":"open",doneAt:done?Date.now():null,doneDate:done?today():null})
      .then(()=>{if(t.projectId&&t.stepId)return setStep(t.projectId,t.stepId,done)})
      .then(()=>{if(done&&t.noteId&&notes.some(n=>n.id===t.noteId))return writeNote(t.noteId,{resolved:true,resolvedAt:Date.now()})});return}""",
"""  if(tg){const t=tasks.find(x=>x.id===tg.dataset.toggle);if(!t)return;toggleTask(t);return}
  const ex=e.target.closest("[data-expand]");
  if(ex){const id=ex.dataset.expand;expanded.has(id)?expanded.delete(id):expanded.add(id);saveExpanded();render();return}""")

# step checkbox in projects: route through syncParent if the linked task is a subtask
rep("""    if(t)await write(t.id,{status:val?"done":"open",doneAt:val?Date.now():null,doneDate:val?today():null});return}""",
    """    if(t){await write(t.id,doneFields(val));if(t.parentId)await syncParent(t.parentId)}return}""")

# add-subtask form
rep("""document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.id==="new-proj"){""", """document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.dataset&&f.dataset.addsub){e.preventDefault();const inp=f.querySelector("input");const title=inp.value.trim();if(!title)return;
    const p=tasks.find(x=>x.id===f.dataset.addsub);if(!p)return;inp.value="";
    await write("t"+sid(),{title,area:p.area,pri:p.pri||"yellow",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true);
    if(p.status==="done"){await applyDone(p,false);toast("التاسك الأساسي رجع مفتوح")}
    render();return}
  if(f.id==="new-proj"){""")

# ---------- editor ----------
rep("""  $("#ed-title").textContent=t?"تعديل التاسك":"تاسك جديد";""",
"""  const par=parentOf(t);
  $("#ed-title").textContent=par?"تعديل تاسك فرعي":(t?"تعديل التاسك":"تاسك جديد");
  $("#ed-parent").hidden=!par;$("#ed-parent").textContent=par?`↳ تحت: ${par.title}`:"";
  $("#area-row").hidden=!!par;
  const subs=t&&!par?subsOf(t.id):[];
  $("#ed-subs").hidden=!t||!!par;
  $("#ed-subs").textContent=subs.length?`التسكات الفرعية (${subs.filter(s=>s.status==="done").length}/${subs.length})`:"+ تسكات فرعية";""")
rep("""  $("#ed-delete").hidden=!t;""", """  $("#ed-delete").hidden=!t;$("#ed-delete").dataset.sure="";$("#ed-delete").textContent="امسح";""")
rep("""$("#ed-cancel").addEventListener("click",closeEditor);""",
"""$("#ed-cancel").addEventListener("click",closeEditor);
$("#ed-subs").addEventListener("click",()=>{const id=editing&&editing.id;closeEditor();if(!id)return;
  expanded.add(id);saveExpanded();if(view==="today"&&!tasks.find(x=>x.id===id&&inToday(x))){view="all";setTabs()}render();
  const el=document.getElementById("addsub-"+id);if(el){el.scrollIntoView({block:"center"});el.focus()}});""")
rep("""  const b=$("#ed-delete");
  if(b.dataset.sure!=="1"){b.dataset.sure="1";b.textContent="متأكد؟ اضغط تاني";setTimeout(()=>{b.dataset.sure="";b.textContent="امسح"},3000);return}
  const id=editing.id;closeEditor();try{await col.doc(id).delete();toast("اتمسح")}catch(e){toast("ماتمسحش، جرّب تاني")}""",
"""  const b=$("#ed-delete");const subs=subsOf(editing.id);
  if(b.dataset.sure!=="1"){b.dataset.sure="1";b.textContent=subs.length?`متأكد؟ هيتمسح معاه ${subs.length} فرعي`:"متأكد؟ اضغط تاني";setTimeout(()=>{b.dataset.sure="";b.textContent="امسح"},3000);return}
  const id=editing.id, pid=editing.parentId;closeEditor();
  try{for(const s of subs)await col.doc(s.id).delete();await col.doc(id).delete();tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);toast("اتمسح");if(pid)await syncParent(pid);else render()}catch(e){toast("ماتمسحش، جرّب تاني")}""")

# save: subtask keeps parent's area/client; parent changes flow down; closing a parent with open subs opens the resolver
rep("""  const title=$("#f-title").value.trim();if(!title)return;
  const area=$("#f-area").value;""", """  const title=$("#f-title").value.trim();if(!title)return;
  const par=parentOf(editing);
  const area=par?par.area:$("#f-area").value;""")
rep("""  const data={title,area,pri:edPri,client:$("#f-client").value.trim(),stage:area==="clients"?$("#f-stage").value:"",due:$("#f-due").value,notes:$("#f-notes").value.trim()};
  const doneOn=$("#f-done").value;""", """  const data={title,area,pri:edPri,client:par?(par.client||""):$("#f-client").value.trim(),stage:area==="clients"?$("#f-stage").value:"",due:$("#f-due").value,notes:$("#f-notes").value.trim()};
  let doneOn=$("#f-done").value, needResolve=false;
  if(doneOn&&editing&&!par&&editing.status!=="done"&&subsOf(editing.id).some(s=>s.status!=="done")){doneOn="";needResolve=true}""")
rep("""    const id=editing.id;closeEditor();await write(id,data,false);toast("اتحفظ");""",
"""    const id=editing.id, subs=par?[]:subsOf(id);closeEditor();
    if(await write(id,data,false)){
      for(const s of subs)if(s.area!==data.area||(s.client||"")!==data.client)await write(s.id,{area:data.area,client:data.client});
      if(par)await syncParent(par.id);
      if(needResolve)openResolve(id);else toast("اتحفظ")}""")

# paper text
rep("""g.forEach(t=>lines.push(`☐ ${t.title}${t.client?" — "+t.client:""}`));""",
    """g.forEach(t=>{const p=parentOf(t);lines.push(`${t.title}${p?" ← "+p.title:(t.client?" — "+t.client:"")}`)});""")

# escape key also closes resolver
rep("""if(e.key==="Escape"){closeEditor();$("#paper-ov").hidden=true}""",
    """if(e.key==="Escape"){closeEditor();closeResolve();$("#paper-ov").hidden=true}""")

# done subtasks live under their main task, not as separate rows
rep("""const done=tasks.filter(t=>t.status==="done").sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,60);""",
    """const done=tasks.filter(t=>t.status==="done"&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,60);""")
rep("""(doneToday.length?section("خلص النهارده",doneToday,{showPlan:false},""):"");""",
    """(doneShown.length?section("خلص النهارده",doneShown,{showPlan:false},""):"");""")
rep("""    const rd=(routineDays[today()]||{}).done||{};""",
    """    const doneShown=doneToday.filter(isTop);
    const rd=(routineDays[today()]||{}).done||{};""")

# paper dialog: the textarea was squeezed to 64px by ".editor textarea"; give it room and size it to the plan
rep(""".paper-out{width:100%;min-height:200px;""", """.editor .paper-out{min-height:min(62vh,560px);max-height:70vh;line-height:1.9;font-size:15px;resize:vertical}
.paper-out{width:100%;min-height:200px;""")
rep("""$("#paper-btn").addEventListener("click",()=>{$("#paper-text").value=paperText();$("#paper-ov").hidden=false});""",
    """$("#paper-btn").addEventListener("click",()=>{const ta=$("#paper-text");ta.value=paperText();$("#paper-ov").hidden=false;ta.style.height="auto";ta.style.height=Math.min(ta.scrollHeight+4,window.innerHeight*0.7)+"px";ta.scrollTop=0});""")

# paper text: no box before lines; textarea right-to-left so the colons sit right
rep("""...routineItems.map(i=>`☐ ${i.t}`)""", """...routineItems.map(i=>i.t)""")
rep("""<textarea class="paper-out" id="paper-text" readonly></textarea>""", """<textarea class="paper-out" id="paper-text" dir="rtl" readonly></textarea>""")

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok", len(src))
