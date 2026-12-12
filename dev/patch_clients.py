import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---- tab ----
rep('''<button role="tab" data-view="all" aria-selected="false">كل التسكات</button>''',
    '''<button role="tab" data-view="all" aria-selected="false">كل التسكات</button>
    <button role="tab" data-view="clients" aria-selected="false">العملاء</button>''')
rep('''["today","all","personal","projects","notes","week","done"]''', '''["today","all","clients","personal","projects","notes","week","done"]''')

# ---- css ----
rep('''.legend{display:flex;''', '''.cl-form{display:flex;flex-wrap:wrap;gap:8px;align-items:flex-end}
.cl-form label{display:flex;flex-direction:column;gap:3px;font-size:12.5px;color:var(--muted)}
.cl-form input{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:7px 9px;min-width:0}
.cl-form input[type=number]{width:90px}
.cl-tasks{margin:0 -16px}
.cl-tasks .task:first-child{border-top:1px solid var(--line)}
.legend{display:flex;''')

# ---- keep focus/value of any input in the main view across live re-renders ----
rep('''const ae=document.activeElement;const keepId=ae&&ae.id&&ae.id.startsWith("addsub-")?ae.id:null;''',
    '''const ae=document.activeElement;const keepId=ae&&ae.id&&ae.closest&&ae.closest("#view")&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA")?ae.id:null;''')

# ---- editor: live client info under the client field ----
rep('''<input id="f-client" maxlength="60" placeholder="اختياري" list="clients-list"><datalist id="clients-list"></datalist></div>''',
    '''<input id="f-client" maxlength="60" placeholder="اختياري" list="clients-list"><datalist id="clients-list"></datalist><span class="note" id="client-info" style="font-size:12.5px"></span></div>''')
rep('''const names=[...new Set(tasks.map(x=>x.client).filter(Boolean))];''', '''const names=clientNames();''')
rep('''  $("#client-lab").textContent=a==="work"?"العميل":"المشروع أو تفاصيل (اختياري)"}''',
    '''  $("#client-lab").textContent=a==="work"?"العميل":"المشروع أو تفاصيل (اختياري)";clientInfo()}
function clientInfo(){const el=$("#client-info");const n=cname($("#f-client").value);
  if($("#f-area").value!=="work"||!n){el.textContent="";return}
  const s=clientStats(n);if(!s.c&&!s.open.length&&!s.done.length){el.textContent="عميل جديد، هيتضاف لصفحة العملاء.";return}
  el.textContent=[`${s.open.length} مفتوح`,`${s.done.length} خلص`,s.pkg?`الباكدج ${s.pkg.done} من ${s.pkg.target}`:""].filter(Boolean).join(" · ")}''')
rep('''$("#f-kind").addEventListener("change",syncStage);''', '''$("#f-kind").addEventListener("change",syncStage);$("#f-client").addEventListener("input",clientInfo);''')

# ---- data + helpers ----
rep('''let notes=[], notesCol=null;''', '''let notes=[], notesCol=null;
let clients=[], clientsCol=null, clEdit=null;
const cname=s=>String(s||"").trim();
function clientNames(){const s=new Set(clients.map(c=>cname(c.name)));
  tasks.forEach(t=>{if(t.area==="work"&&t.kind!=="leads"&&!t.parentId&&cname(t.client))s.add(cname(t.client))});return [...s].filter(Boolean)}
function clientStats(name){const n=cname(name);const c=clients.find(x=>cname(x.name)===n)||null;
  const ts=tasks.filter(t=>!t.parentId&&cname(t.client)===n);
  const open=ts.filter(t=>t.status!=="done"), done=ts.filter(t=>t.status==="done");
  let pkg=null;if(c&&c.mode!=="single"&&c.target>0){const since=c.since||"";
    pkg={target:c.target,since,done:done.filter(t=>t.kind!=="leads"&&(!since||(t.doneDate||"")>=since)).length}}
  return {c,open,done,pkg}}''')

# ---- view ----
rep('''  }else if(view==="week"){''', '''  }else if(view==="clients"){
    const names=clientNames().sort((a,b)=>clientStats(b).open.length-clientStats(a).open.length||a.localeCompare(b,"ar"));
    v.innerHTML=(names.length?names.map(clientCard).join(""):`<div class="empty" style="padding-top:16px">لسه مفيش عملاء. أي تاسك في «شغل» عليه اسم عميل هيظهر هنا، أو ضيف عميل من تحت.</div>`)+
      `<form class="proj" id="new-client"><div class="proj-head"><h2>عميل جديد</h2></div>
        <div class="cl-form"><label style="flex:1 1 160px">الاسم<input id="nc-name" maxlength="60" required></label>
        <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-ncmode="single" aria-pressed="true">بالقطعة</button><button type="button" class="chip" data-ncmode="package" aria-pressed="false">باكدج</button></div>
        <label id="nc-target-wrap" hidden>عدد الفيديوهات<input id="nc-target" type="number" min="1" max="999"></label>
        <button class="btn primary" type="submit">أضف</button></div></form>`;
  }else if(view==="week"){''')
rep('''const fmtShort=s=>''', '''function clientCard(name){
  const {c,open,done,pkg}=clientStats(name);
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?"<b>الباكدج خلصت.</b>":`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · محسوبة من ${esc(fmtDay(pkg.since))}`:""}${open.length?` · ${open.length} مفتوحين دلوقتي`:""}</div>`
    :`<div class="note">بالقطعة: كل تاسك لوحده، من غير باكدج.</div>`;
  const form=clEdit===name?`<form class="cl-form" data-clsave="${esc(name)}">
      <label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${pkg?pkg.target:""}" required></label>
      <label>محسوبة من يوم<input id="cl-since" type="date" value="${esc(pkg?pkg.since:today().slice(0,8)+"01")}"></label>
      <button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2>${esc(name)}</h2><span class="tag" style="font-size:12.5px;color:var(--muted)">${open.length} مفتوح · ${done.length} خلص</span></div>
    ${pkgHtml}${form}
    <div class="note-actions">${clEdit===name?"":`<button class="mini" type="button" data-clpkg="${esc(name)}">${pkg?"عدّل الباكدج":"حوّله لباكدج"}</button>${pkg?`<button class="mini" type="button" data-cldel="${esc(name)}">حوّله بالقطعة</button>`:""}`}<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك للعميل ده</button></div>
    ${open.length?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t)).join("")}</div>`:""}
  </article>`;
}
const fmtShort=s=>''')

# ---- events ----
rep('''try{const v=localStorage.getItem("view")''', '''async function writeClient(name,data){
  if(!clientsCol){toast("الحفظ مش متاح هنا");return false}
  const c=clients.find(x=>cname(x.name)===cname(name));
  try{if(c)await clientsCol.doc(c.id).update(data);else await clientsCol.doc("c"+sid()).set({name:cname(name),createdAt:Date.now(),target:null,since:"",...data});return true}
  catch(e){toast("ماتحفظش، جرّب تاني");return false}
}
document.addEventListener("click",async e=>{
  const pk=e.target.closest("[data-clpkg]");if(pk){clEdit=pk.dataset.clpkg;render();const el=$("#cl-target");el&&el.focus();return}
  if(e.target.closest("[data-clcancel]")){clEdit=null;render();return}
  const dl=e.target.closest("[data-cldel]");if(dl){if(await writeClient(dl.dataset.cldel,{mode:"single",target:null,since:""})){clEdit=null;toast("بقى بالقطعة")}return}
  const nm=e.target.closest("[data-ncmode]");if(nm){$("#new-client").dataset.mode=nm.dataset.ncmode;$("#nc-target-wrap").hidden=nm.dataset.ncmode!=="package";
    document.querySelectorAll("[data-ncmode]").forEach(b=>b.setAttribute("aria-pressed",b===nm));if(nm.dataset.ncmode==="package")$("#nc-target").focus();return}
  const ad=e.target.closest("[data-cladd]");if(ad){openEditor(null);$("#f-area").value="work";fillKinds("");$("#f-client").value=ad.dataset.cladd;clientInfo();return}
});
document.addEventListener("submit",async e=>{
  const f=e.target;
  if(f.dataset&&f.dataset.clsave){e.preventDefault();const target=parseInt($("#cl-target").value,10);if(!(target>0))return;
    if(await writeClient(f.dataset.clsave,{mode:"package",target,since:$("#cl-since").value||""})){clEdit=null;toast("الباكدج اتحفظت")}return}
  if(f.id==="new-client"){e.preventDefault();const name=cname($("#nc-name").value);if(!name)return;
    const pk=f.dataset.mode==="package", target=parseInt($("#nc-target").value,10);
    if(pk&&!(target>0)){toast("اكتب عدد الفيديوهات");$("#nc-target").focus();return}
    if(clientNames().includes(name)&&!pk){toast("العميل ده موجود");return}
    if(await writeClient(name,pk?{mode:"package",target,since:today().slice(0,8)+"01"}:{mode:"single"})){$("#nc-name").value="";$("#nc-target").value="";toast("العميل اتضاف")}}
});
try{const v=localStorage.getItem("view")''')

# ---- subscription ----
rep('''    if(keep)pendingRender=true;else render();
  },()=>{});
})();''', '''    if(keep)pendingRender=true;else render();
  },()=>{});
  clientsCol=db.collection("clients");
  clientsCol.onSnapshot(snap=>{clients=snap.docs.map(d=>({id:d.id,...d.data()}));render()},()=>{});
})();''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
