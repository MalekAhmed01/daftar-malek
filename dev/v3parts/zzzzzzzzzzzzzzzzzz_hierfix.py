# 30 Nov 2026 (Jira study): small safety fixes + a clickable parent link. No new data fields, no new levels.
#  1. A course or a book can never get steps by mistake (they would be invisible and closing one hidden step closed the whole course).
#  2. Editing a step (a typo in its notes) no longer closes a project that Malek had just reopened. It closes only when the step's own status changes.
#  3. Restoring a step whose project is gone from the trash makes it a normal task, not an orphan with a dead parentId.
#  4. Reopening a task from its details clears the old «اتقفل بنوت» note; a repeat clone can't be moved into a project.
#  5. Adding a step from a project card on the projects page keeps the keyboard focus.
#  6. «↳ اسم المشروع» (on the step's details and on step rows) opens the project page.

# ---------- 1. no steps on courses / books ----------
rep('''  if(!t||par||t.repeat||t.repeatOf){box.hidden=true;box.innerHTML=""}''',
    '''  if(!t||par||t.repeat||t.repeatOf||((t.course||t.book)&&!subs.length)){box.hidden=true;box.innerHTML=""}''')
rep('''async function syncParent(pid){
  const p=tasks.find(x=>x.id===pid);if(!p)return;''',
    '''async function syncParent(pid){
  const p=tasks.find(x=>x.id===pid);if(!p||p.course||p.book)return;''')
rep('''const p=tasks.find(x=>x.id===f.dataset.addsub);if(!p)return;inp.value="";''',
    '''const p=tasks.find(x=>x.id===f.dataset.addsub);if(!p||p.parentId||p.course||p.book||p.repeat||p.repeatOf)return;inp.value="";''')
rep('''tasks.some(t=>t.id===x.parent&&!t.parentId)''', '''tasks.some(t=>t.id===x.parent&&!t.parentId&&!t.course&&!t.book&&!t.repeat&&!t.repeatOf)''')

# ---------- 2. saving a step closes its project only when the step's own status changed ----------
rep('''const id=editing.id, subs=par?[]:subsOf(id);if(!quiet)closeEditor();''',
    '''const id=editing.id, subs=par?[]:subsOf(id), _stCh=!!(data.status&&data.status!==editing.status);if(!quiet)closeEditor();''')
rep('''      if(par)await syncParent(par.id);
      if(needResolve)''', '''      if(par&&_stCh)await syncParent(par.id);
      if(needResolve)''')

# ---------- 3. restoring a step whose project is gone ----------
rep('''else{await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data);
      if(x.data&&x.data.parentId){''', '''else{if(x.data&&x.data.parentId&&!tasks.some(t=>t.id===x.data.parentId))x.data=Object.assign({},x.data,{parentId:""});
      await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data);
      if(x.data&&x.data.parentId){''')

# ---------- 4. small ones ----------
rep('''else if(editing&&editing.status==="done"){Object.assign(data,{status:"open",doneDate:null,doneAt:null});}''',
    '''else if(editing&&editing.status==="done"){Object.assign(data,{status:"open",doneDate:null,doneAt:null,closeNote:""});}''')
rep('''if(!t||t.lessonOf||t.repeat||subsOf(t.id).length||isLong(t)){f.hidden=true;return}''',
    '''if(!t||t.lessonOf||t.repeat||t.repeatOf||subsOf(t.id).length||isLong(t)){f.hidden=true;return}''')

# ---------- 5. focus stays in «خطوة جديدة» on the projects page ----------
rep('''<form class="inline pj-add pj-in" data-addsub="${t.id}"><input maxlength="160" placeholder=''',
    '''<form class="inline pj-add pj-in" data-addsub="${t.id}"><input id="addsub-${t.id}" maxlength="160" placeholder=''')

# ---------- 6. «↳ المشروع» opens the project page ----------
rep('''  $("#ed-crumb").textContent=t?(par?"↳ "+par.title:[an,t.client].filter(Boolean).join(" › ")):"";''',
    '''  $("#ed-crumb").textContent=t?(par?"↳ "+par.title+" ›":[an,t.client].filter(Boolean).join(" › ")):"";
  {const _c=$("#ed-crumb");if(t&&par){_c.dataset.crumb=par.id;_c.setAttribute("role","link");_c.tabIndex=0}else{delete _c.dataset.crumb;_c.removeAttribute("role");_c.removeAttribute("tabindex")}}''')
rep('''if(parent&&!inProj)meta.push(`<span class="tag parent-of">↳ ${esc(clip(parent.title))}</span>`);''',
    '''if(parent&&!inProj)meta.push(`<span class="tag parent-of" data-crumb="${parent.id}" role="link" tabindex="0">↳ ${esc(clip(parent.title))}</span>`);''')
before_section(r'''function openCrumb(c){const id=c.dataset.crumb;if(!id||!tasks.some(x=>x.id===id))return;
  try{edFlush()}catch(_){}
  if(editing)closeEditor();
  goView("project:"+id)}
document.addEventListener("click",e=>{const c=e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);
document.addEventListener("keydown",e=>{if(e.key!=="Enter"&&e.key!==" ")return;const c=e.target.closest&&e.target.closest("[data-crumb]");if(!c)return;e.preventDefault();e.stopPropagation();openCrumb(c)},true);''')
css('''.tag.parent-of[data-crumb],#editor .ed-crumb[data-crumb]{cursor:pointer}
.tag.parent-of[data-crumb]:hover,#editor .ed-crumb[data-crumb]:hover{text-decoration:underline}
.tag.parent-of[data-crumb]:focus-visible,#editor .ed-crumb[data-crumb]:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}''')
