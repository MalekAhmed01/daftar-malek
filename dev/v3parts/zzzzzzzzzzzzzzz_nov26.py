# 26 Nov 2026: Malek's Daftar tasks + FEEDBACK-inbox M1..M7, in one round.
# M1 / t1117oneday : «النهارده» is one list (no separate «شخصي» group).
# M2              : course lessons that were taken off today stay inside the course only (not loose tasks in the lists).
# M4              : a client card opened from «مفيش ليهم شغل مفتوح» closes again (its arrow, or tapping the name).
# M5              : projects on the projects page start closed (one line: name, progress, next step); tap opens it.
# M6 (a)+(c)      : the projects page lists projects; courses and books sit in one closed group under them.
#                   On area pages / كل التسكات a project, course or book is one line that opens its page (no steps).
# M3              : task details get «تبع مشروع»: pick an open project of the same area and the task becomes its step.
# M7 / tm7dayp88977 : the day button in task details opens a day menu (النهارده، بكره، بعد بكره، يوم تاني، من غير يوم);
#                   «اتعمل الاتنين» is now «اتضاف يوم الاتنين ...».
# tmvvqrmsll94x   : long task titles wrap in the details panel (textarea that grows) instead of being cut.
# tmvvqt286p92l   : the laptop side panel can be resized (drag its edge) and hidden («اخفي»), and shown again.
# tmvwgucvehr4a   : right click on a task opens its quick menu; the menu now has «يوم تاني» and «امسح».

# ---------- M1: one Today list ----------
rep('''const plan=sortTasks(now.filter(t=>!PERSONAL.has(t.area))), mine=sortTasks(now.filter(t=>PERSONAL.has(t.area)));''',
    '''const plan=sortTasks(now), mine=[];''')

# ---------- M2: unplanned open lesson tasks are not top-level tasks ----------
rep('''const isTop=t=>!parentOf(t);''',
    '''const isTop=t=>!parentOf(t)&&!(t.lessonOf&&t.status!=="done"&&!t.planDate);''')

# ---------- M5: projects start closed (key «pjo:» = opened by hand) ----------
rep('''shut=folded.has("pj:"+t.id);let inner="";''', '''shut=!folded.has("pjo:"+t.id);let inner="";''')
rep('''<button type="button" class="fold" data-fold="pj:${t.id}" aria-expanded="${!shut}">''',
    '''<button type="button" class="fold" data-fold="pjo:${t.id}" aria-expanded="${!shut}">''')
rep('''<span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span><button type="button" class="h-link pj-go"''',
    '''<span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span>${shut&&p.next?`<span class="pj-next pj-nx1">الجاي: ${esc(clip(p.next,50))}</span>`:""}<button type="button" class="h-link pj-go"''')

# ---------- M6 (a): projects first, courses + books in one closed group ----------
rep('''  return grp("مشاريع",pj,"proj","مشروع جديد")+grp("كورسات",cs,"course","كورس جديد")+''',
    '''  const lrn=folded.has("pjo:learn");
  return grp("مشاريع",pj,"proj","مشروع جديد")+`<section class="section pj-learn ${lrn?"":"folded"}"><h2><button type="button" class="fold" data-fold="pjo:learn" aria-expanded="${lrn}">${ARR}<span class="h-t">كورسات وكتب</span></button><small>${cs.length+bk.length}</small></h2>${lrn?"":`<div class="pj-lhint">الكورسات والكتب بتظهر في قسمها كمان. افتح هنا عشان تضيف كورس أو كتاب.</div>`}</section>`+(lrn?grp("كورسات",cs,"course","كورس جديد")+''')
# close the (lrn? ...) after the books section (the last thing projectsView returns)
rep('''<button class="btn" type="submit">أضف</button></form></section>`}
function projectView(){''', '''<button class="btn" type="submit">أضف</button></form></section>`:"")}
function projectView(){''')

# ---------- M6 (c): a long task on area pages is one line that opens its page ----------
before_section(r'''{const _row=row;row=function(t,o){const h=_row.apply(this,arguments);
  if(view==="all"&&t&&!t.parentId&&t.status!=="done"&&isLong(t)&&!(o&&o.inProj))
    return h.replace(`<div class="task `,`<div class="task long-line `).replace(`<div class="meta">`,`<div class="meta"><button type="button" class="tag pj-link" data-nav="project:${t.id}" aria-label="افتح صفحة ${esc(t.title)}">${t.course?"صفحة الكورس":t.book?"صفحة الكتاب":"صفحة المشروع"} ›</button>`);
  return h}}''')

# ---------- M4: the opened idle client card closes again ----------
before_section(r'''document.addEventListener("click",e=>{
  const f=e.target.closest('[data-fold^="cl:"]');
  if(f&&clOpen&&f.dataset.fold==="cl:"+clOpen){e.preventDefault();e.stopImmediatePropagation();const n=clOpen;clOpen=null;render();
    const b=[...document.querySelectorAll("[data-clopen]")].find(x=>x.dataset.clopen===n);if(b)b.focus()}},true);''')

# ---------- M3: «تبع مشروع» in task details ----------
rep('''<select id="f-kind"></select></div>
    </div>''', '''<select id="f-kind"></select></div>
    </div>
    <div class="field" id="proj-field" hidden><label for="f-proj">تبع مشروع</label><select id="f-proj"></select></div>''')
before_section(r'''const projsIn=(area,selfId)=>tasks.filter(p=>isOpen(p)&&!p.parentId&&!p.course&&!p.book&&p.area===area&&p.id!==selfId&&(p.long||subsOf(p.id).length));
function fillProj(){const f=$("#proj-field");if(!f)return;const t=editing&&tasks.find(x=>x.id===editing.id);
  if(!t||t.lessonOf||t.repeat||subsOf(t.id).length||isLong(t)){f.hidden=true;return}
  const par=parentOf(t),cur=par?par.id:"",area=par?par.area:$("#f-area").value;
  const ps=projsIn(area,t.id);if(par&&!ps.some(p=>p.id===par.id))ps.unshift(par);
  if(!ps.length){f.hidden=true;return}
  f.hidden=false;$("#f-proj").innerHTML=`<option value="">مش تبع مشروع</option>`+ps.map(p=>`<option value="${p.id}">${esc(clip(p.title,44))}</option>`).join("");$("#f-proj").value=cur}
{const _o=openEditor;openEditor=function(t){_o.apply(this,arguments);try{fillProj()}catch(_){}}}
document.addEventListener("change",async e=>{
  if(e.target.id==="f-area"){try{fillProj()}catch(_){}return}
  if(e.target.id!=="f-proj"||!editing)return;const t=tasks.find(x=>x.id===editing.id);if(!t)return;
  const old=t.parentId||"",nw=e.target.value;if(old===nw)return;
  try{edFlush()}catch(_){}
  const p=nw?tasks.find(x=>x.id===nw):null;
  const ok=await write(t.id,p?{parentId:nw,area:p.area,client:p.client||"",kind:p.kind||""}:{parentId:""},false);if(!ok)return;
  if(old)await syncParent(old);if(nw)await syncParent(nw);
  toast(p?`بقى خطوة في «${clip(p.title,30)}»`:"بقى تاسك لوحده");
  const fresh=tasks.find(x=>x.id===t.id);if(fresh&&!$("#overlay").hidden)openEditor(fresh);render()});''')

# ---------- M7: day menu in task details + «اتضاف يوم ...» ----------
rep('''$("#ed-made").textContent=t&&t.createdAt?"اتعمل "+new Date(t.createdAt).toLocaleDateString("ar-u-nu-latn",{weekday:"long"}):"";''',
    '''$("#ed-made").textContent=t&&t.createdAt?"اتضاف يوم "+new Date(t.createdAt).toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"}):"";''')
rep('''$("#ed-today").setAttribute("aria-pressed",on);$("#ed-today").textContent=on?"✓ النهارده":"النهارده";''',
    '''{const pd=t&&!t.repeat&&!edT?t.planDate:"";const fut=!on&&pd&&pd>today();
  $("#ed-today").setAttribute("aria-pressed",on||!!fut);$("#ed-today").textContent=on?"✓ النهارده":fut?"✓ "+dayLabel(pd):t&&!t.repeat?"اختار يوم":"النهارده";
  if(t&&!t.repeat){$("#ed-today").setAttribute("aria-haspopup","menu")}else $("#ed-today").removeAttribute("aria-haspopup")}''')
rep('''if(e.target.closest("#ed-today")){const c=$("#f-today");''',
    '''if(e.target.closest("#ed-today")&&editing&&!editing.repeat){edDayMenu($("#ed-today"),editing.id);return}
  if(e.target.closest("#ed-today")){const c=$("#f-today");''')
before_section(r'''function dayMenuHtml(id){const t=tasks.find(x=>x.id===id)||{};const cur=t.planDate||"";
  const it=(d,l)=>`<button type="button" role="menuitemradio" aria-checked="${cur===d||(d===today()&&cur&&cur<today())}" data-setday="${id}|${d}"><span>${l}</span></button>`;
  return it(today(),"النهارده")+
    `<label class="pop-date"><span>يوم تاني</span><input type="date" data-setdayin="${id}" min="${today()}" value="${cur&&cur>today()?cur:""}" aria-label="اختار يوم"></label>`+
    (cur?it("","من غير يوم"):"")}
function edDayMenu(anchor,id){openMenu(anchor,dayMenuHtml(id),"يوم التاسك")}
async function setDay(id,d){const t=tasks.find(x=>x.id===id);if(!t)return;closeMenu(true);
  const inEd=editing&&editing.id===id&&!$("#overlay").hidden;if(inEd){try{edFlush()}catch(_){}}
  if(!await write(id,{planDate:d},false))return;
  if(inEd){const c=$("#f-today");if(c)c.checked=!!(d&&d<=today());try{paintEd()}catch(_){}}
  toast(d?(d===today()?"اتحط في النهارده":"اتنقل لـ"+dayLabel(d)):"اتشال من يومه");render()}
document.addEventListener("click",e=>{const b=e.target.closest("[data-setday]");if(!b)return;e.preventDefault();e.stopPropagation();
  const i=b.dataset.setday.indexOf("|");setDay(b.dataset.setday.slice(0,i),b.dataset.setday.slice(i+1))},true);
document.addEventListener("change",e=>{const el=e.target;if(!el.dataset||!el.dataset.setdayin||!el.value)return;setDay(el.dataset.setdayin,el.value)});''')

# ---------- row menu: «يوم تاني» + «امسح», and right click opens it ----------
rep('''      <button type="button" role="menuitem" data-edit="${t.id}"><span>افتح التفاصيل</span></button>`,"حاجات تانية");return}''',
    '''      ${t.repeat?"":`<button type="button" role="menuitem" data-dayother="${t.id}"><span>يوم تاني…</span></button>`}
      <button type="button" role="menuitem" data-edit="${t.id}"><span>افتح التفاصيل</span></button>
      <button type="button" role="menuitem" class="pop-del" data-rowdel="${t.id}"><span>امسح</span></button>`,"حاجات تانية");return}''')
before_section(r'''document.addEventListener("click",async e=>{
  const dy=e.target.closest("[data-dayother]");if(dy){e.preventDefault();e.stopPropagation();const a=menuAnchor;const id=dy.dataset.dayother;
    openMenu(a&&document.contains(a)?a:dy,dayMenuHtml(id),"يوم التاسك");return}
  const del=e.target.closest("[data-rowdel]");if(!del)return;e.preventDefault();e.stopPropagation();
  const id=del.dataset.rowdel,t=tasks.find(x=>x.id===id);closeMenu(true);if(!t)return;
  const subs=subsOf(id),pid=t.parentId;if(editing&&editing.id===id)closeEditor();
  try{await toTrash("task",t,subs);for(const s of subs)await col.doc(s.id).delete();await col.doc(id).delete();
    tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);
    toast("اتمسح",()=>{const tr=trash.filter(x=>x.kind==="task"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];if(tr)restoreTrash(tr.id)});
    if(pid)await syncParent(pid);else render()}catch(_){toast("ماتمسحش، جرّب تاني")}},true);
document.addEventListener("contextmenu",e=>{if(e.shiftKey)return;const r=e.target.closest(".task,.sub");if(!r||e.target.closest("input,textarea,a"))return;
  const b=r.querySelector("[data-rowmenu]");if(!b)return;e.preventDefault();b.click();
  if(menuEl){const w=menuEl.offsetWidth,h=menuEl.offsetHeight;menuEl.style.position="fixed";menuEl.style.right="auto";menuEl.style.bottom="auto";
    menuEl.style.left=Math.max(8,Math.min(e.clientX,innerWidth-w-8))+"px";menuEl.style.top=Math.max(8,Math.min(e.clientY,innerHeight-h-8))+"px"}});''')

# ---------- long titles wrap in task details ----------
rep('''<input id="f-title" required maxlength="160" placeholder="مثلاً: تسليم فيديو الطعمية">''', '''<textarea id="f-title" rows="1" required maxlength="160" placeholder="مثلاً: تسليم فيديو الطعمية"></textarea>''')
before_section(r'''{const ti=document.getElementById("f-title");if(ti&&ti.tagName==="TEXTAREA"&&!ti.dataset.grow){ti.dataset.grow="1";
  const g=()=>{ti.style.height="auto";ti.style.height=ti.scrollHeight+"px"};
  ti.addEventListener("input",()=>{if(/[\r\n]/.test(ti.value)){const p=ti.selectionStart;ti.value=ti.value.replace(/[\r\n]+/g," ");try{ti.setSelectionRange(p,p)}catch(_){}}g()});
  ti.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing&&!editing){e.preventDefault();try{$("#editor").requestSubmit()}catch(_){}}});
  window.titleGrow=g}}
{const _o=openEditor;openEditor=function(){_o.apply(this,arguments);setTimeout(()=>{try{titleGrow()}catch(_){}},0)}}''')

# ---------- resizable / hideable side panel (laptop) ----------
rep('''document.body.classList.toggle("dock-on",task&&matchMedia("(min-width:1280px)").matches);''',
    '''document.body.classList.toggle("dock-on",task&&!dockHidden&&matchMedia("(min-width:1280px)").matches);
  document.body.classList.toggle("dock-off",task&&dockHidden&&matchMedia("(min-width:1280px)").matches);''')
rep('''<div class="ds-top"><b>ملخص النهارده</b>''', '''<div class="ds-top"><button type="button" class="mini dk-hide" data-dkhide="1" title="اخفي اللوحة اللي في الجنب">اخفي</button><b>ملخص النهارده</b>''')
before_section(r'''let dockHidden=false,dockW=0;try{dockHidden=localStorage.getItem("dockHidden")==="1";dockW=+localStorage.getItem("dockW")||0}catch(_){}
function dockApply(){const def=innerWidth>=1440?440:400;const w=Math.round(Math.max(320,Math.min(dockW||def,Math.min(760,innerWidth-560))));
  document.body.style.setProperty("--dockw",w+"px");document.body.classList.add("dk-w")}
addEventListener("resize",()=>{try{dockApply()}catch(_){}});
document.addEventListener("DOMContentLoaded",()=>{try{dockApply()}catch(_){}});
{const g=document.createElement("div");g.id="dk-grip";g.setAttribute("role","separator");g.setAttribute("aria-orientation","vertical");g.setAttribute("aria-label","غيّر عرض اللوحة");g.tabIndex=0;
  const s=document.createElement("button");s.type="button";s.id="dk-show";s.textContent="اللوحة";s.title="رجّع اللوحة اللي في الجنب";
  const add=()=>{document.body.appendChild(g);document.body.appendChild(s);dockApply()};document.body?add():document.addEventListener("DOMContentLoaded",add);
  let drag=false;
  g.addEventListener("pointerdown",e=>{drag=true;g.setPointerCapture(e.pointerId);document.body.classList.add("dk-drag");e.preventDefault()});
  g.addEventListener("pointermove",e=>{if(!drag)return;dockW=e.clientX;dockApply()});
  const end=()=>{if(!drag)return;drag=false;document.body.classList.remove("dk-drag");try{localStorage.setItem("dockW",String(Math.round(parseFloat(getComputedStyle(document.body).getPropertyValue("--dockw"))||0)))}catch(_){}};
  g.addEventListener("pointerup",end);g.addEventListener("pointercancel",end);
  g.addEventListener("dblclick",()=>{dockW=0;try{localStorage.removeItem("dockW")}catch(_){}dockApply()});
  g.addEventListener("keydown",e=>{if(e.key!=="ArrowLeft"&&e.key!=="ArrowRight")return;e.preventDefault();
    const cur=parseFloat(getComputedStyle(document.body).getPropertyValue("--dockw"))||400;dockW=cur+(e.key==="ArrowRight"?24:-24);dockApply();try{localStorage.setItem("dockW",String(dockW))}catch(_){}});
  s.addEventListener("click",()=>{dockHidden=false;try{localStorage.setItem("dockHidden","0")}catch(_){}render()})}
document.addEventListener("click",e=>{if(!e.target.closest("[data-dkhide]"))return;e.preventDefault();dockHidden=true;try{localStorage.setItem("dockHidden","1")}catch(_){}
  toast("اللوحة اتخفت. زرار «اللوحة» فوق على الشمال يرجّعها");render()},true);''')

css(r'''
html body.dz.dock-on.dk-w .wrap{--dock:var(--dockw)!important}
html body.dz.dock-on.dk-w #dock-empty,html body.dz.dock-on.dk-w #overlay,html body.dz.dock-on.dk-w #overlay .editor{width:var(--dockw)!important}
html body.dz.dock-on.dk-w header #ai-fab{inset-inline-end:calc(var(--dockw) + 22px)!important}
html body.dz.dock-on.dk-w .ai-ov .ai-panel{margin-inline-end:calc(var(--dockw) + 22px)!important}
#dk-grip,#dk-show{display:none}
html body.dz.dock-on #dk-grip{display:block;position:fixed;top:0;bottom:0;left:calc(var(--dockw,400px) - 5px);width:10px;cursor:col-resize;z-index:32;touch-action:none}
html body.dz.dock-on #dk-grip:hover,html body.dz.dock-on #dk-grip:focus-visible,html body.dk-drag #dk-grip{background:linear-gradient(90deg,transparent 4px,var(--accent) 4px,var(--accent) 6px,transparent 6px);outline:none}
html body.dk-drag,html body.dk-drag *{cursor:col-resize!important;user-select:none!important}
html body.dz.dock-off #dk-show{display:block;position:fixed;left:14px;top:12px;z-index:32;min-height:36px;padding:6px 14px;border-radius:999px;border:1px solid var(--line);background:var(--paper);color:var(--ink);font:inherit;font-size:13.5px;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.08)}
html body .ds-top .dk-hide{float:left;margin-inline-start:8px}
html body #editor #f-title{display:block;width:100%;resize:none;overflow:hidden;min-height:0;font-family:inherit;line-height:1.4;word-break:break-word}
html body .task.long-line .pj-link{cursor:pointer;color:var(--accent);background:transparent;border:0;font:inherit;font-size:inherit;padding:0 2px}
html body .pj-nx1{font-size:12.5px;color:var(--muted);margin-inline-start:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:40%}
html body .pj-learn .pj-lhint{font-size:13px;color:var(--muted);padding:2px 4px 6px}
html body .pop .pop-date{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:6px 12px;min-height:40px}
html body .pop .pop-date input{width:auto;min-height:34px;font-size:14px}
html body .pop .pop-del{color:var(--red,#c0392b)}
''')
