# ROUND 7 (22 Oct): a home for long-term work. «المشاريع» lists every project (a task with steps, or marked `long`) and every course,
# one line each with its progress and what's next; each one opens as its own page with its steps (or chapters and lessons),
# its goal/log, an add box, and «حط الجاي في النهارده».
# A lesson goes into Today as its own task linked to the course (`lessonOf` + `lesson:"<chapter>|<lesson>"`), not as a subtask,
# so finishing it never closes the course; ticking it ticks the lesson, and ticking the lesson ticks it.

rep('''const isLong=t=>!!t&&!t.parentId&&(!!t.course||tasks.some(x=>x.parentId===t.id));''',
    '''const isLong=t=>!!t&&!t.parentId&&(!!t.long||!!t.course||tasks.some(x=>x.parentId===t.id));''')

# ---------------- lessons → Today
before_section(r"""const lessonTask=(tid,cid,lid)=>tasks.find(x=>x.lessonOf===tid&&x.lesson===cid+"|"+lid)||null;
function lesTodayBtn(t,ch,l){const lt=lessonTask(t.id,ch.id,l.id);const on=!!lt&&lt.status!=="done"&&!!lt.planDate&&lt.planDate<=today();
  return `<button type="button" class="c-today ${on?"on":""}" data-lestoday="${t.id}|${ch.id}|${l.id}" aria-pressed="${on}" aria-label="${esc(l.t)}: ${on?"شيله من النهارده":"حطه النهارده"}">${on?"✓ النهارده":"+ النهارده"}</button>`}
async function lessonToToday(tid,cid,lid){const c=tasks.find(x=>x.id===tid);if(!c||!c.course)return;
  const ch=c.course.chapters.find(h=>h.id===cid),l=ch&&ch.lessons.find(y=>y.id===lid);if(!l)return;
  const lt=lessonTask(tid,cid,lid);
  if(lt&&lt.status!=="done"){const on=lt.planDate&&lt.planDate<=today();await write(lt.id,{planDate:on?"":today()});render();toast(on?"اتشال من النهارده":"اتحط في النهارده");return}
  await write("t"+sid(),{title:l.t,area:c.area,kind:c.kind||"",pri:c.pri||"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null,lessonOf:tid,lesson:cid+"|"+lid},true);
  render();toast("اتحط في النهارده")}
async function lessonSync(t,done){const c=tasks.find(x=>x.id===t.lessonOf);if(!c||!c.course||!t.lesson)return;const [cid,lid]=t.lesson.split("|");
  const cc=JSON.parse(JSON.stringify(c.course));const l=((cc.chapters.find(h=>h.id===cid)||{}).lessons||[]).find(y=>y.id===lid);if(!l||l.done===done)return;
  l.done=done;l.doneDate=done?today():null;await write(c.id,{course:cc})}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-lestoday]");if(!b)return;e.stopPropagation();const [tid,cid,lid]=b.dataset.lestoday.split("|");await lessonToToday(tid,cid,lid)});
""")
rep('''            :`<button type="button" class="c-l ${l.done?"on":""} ${nx&&nx.l.id===l.id?"nx":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="${!!l.done}"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span>${l.done&&l.doneDate?`<small>${esc(fmtShort(l.doneDate))}</small>`:""}</button>`).join("")}''',
    '''            :`<div class="c-lw"><button type="button" class="c-l ${l.done?"on":""} ${nx&&nx.l.id===l.id?"nx":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="${!!l.done}"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span>${l.done&&l.doneDate?`<small>${esc(fmtShort(l.doneDate))}</small>`:""}</button>${l.done?"":lesTodayBtn(t,ch,l)}</div>`).join("")}''')
# ticking the lesson's task ticks the lesson
rep('''  await applyDone(t,done,done?{}:{closeNote:""});
  if(t.parentId)await syncParent(t.parentId);else render();''', '''  await applyDone(t,done,done?{}:{closeNote:""});
  if(t.lessonOf)await lessonSync(t,done);
  if(t.parentId)await syncParent(t.parentId);else render();''')
# ticking the lesson in the course ticks its open task
rep('''    await setCourse(tid,c=>{const x=c.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);x.done=!x.done;x.doneDate=x.done?today():null});return}''',
    '''    const lt=lessonTask(tid,cid,lid);
    await setCourse(tid,c=>{const x=c.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);x.done=!x.done;x.doneDate=x.done?today():null});
    {const c=tasks.find(x=>x.id===tid);const x=c&&c.course.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);
     if(lt&&x&&x.done&&lt.status!=="done"){await applyDone(lt,true);render()}}return}''')
# the row of a lesson task says which course it belongs to; inside a project page the parent line is dropped
rep('''lateRow=false}={}){''', '''lateRow=false,inProj=false}={}){''')
rep('''  if(parent)meta.push(`<span class="tag parent-of">↳ ${esc(clip(parent.title))}</span>`);''',
    '''  if(parent&&!inProj)meta.push(`<span class="tag parent-of">↳ ${esc(clip(parent.title))}</span>`);
  if(t.lessonOf&&!inProj){const lc=tasks.find(x=>x.id===t.lessonOf);if(lc)meta.push(`<span class="tag parent-of">↳ ${esc(clip(lc.title))}</span>`)}''')

# ---------------- the projects page and one page per project
before_section(r"""let projId="";
NI.projects='<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="6" rx="2"/><rect x="3.5" y="14" width="17" height="6" rx="2"/><path d="M7 7h5M7 17h8"/></svg>';
const projItems=()=>tasks.filter(t=>isOpen(t)&&isLong(t));
function projProg(t){if(t.course){const [d,n]=courseCount(t.course);const nx=courseNext(t.course);return {d,n,next:nx?nx.l.t:"",unit:"درس"}}
  const s=subsOf(t.id);const open=sortTasks(s.filter(x=>x.status!=="done"));return {d:s.length-open.length,n:s.length,next:open[0]?open[0].title:"",unit:""}}
function longCard(t){const p=projProg(t);const pct=p.n?Math.round(p.d/p.n*100):0;
  return `<button type="button" class="pj-card" data-nav="project:${t.id}"><span class="pj-top"><b class="pj-t">${esc(t.title)}</b><span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:"لسه مفيش خطوات"}</span></span>
    ${p.n?`<span class="pj-bar"><i style="width:${pct}%"></i></span>`:""}${p.next?`<span class="pj-next">الجاي: ${esc(clip(p.next,60))}</span>`:""}</button>`}
function projectsView(){const all=projItems();const pj=all.filter(t=>!t.course),cs=all.filter(t=>t.course);
  const grp=(title,list,form,ph)=>`<section class="section pj-sec"><h2><span class="h-t">${title}</span><small>${list.length}</small></h2>
    <div class="pj-list">${list.map(longCard).join("")||`<div class="empty">لسه مفيش.</div>`}</div>
    <form class="inline pj-add" data-pjadd="${form}"><input maxlength="160" placeholder="${ph}" aria-label="${ph}"><button class="btn" type="submit">أضف</button></form></section>`;
  return grp("مشاريع",pj,"proj","مشروع جديد")+grp("كورسات",cs,"course","كورس جديد")}
function projectView(){const t=tasks.find(x=>x.id===projId);if(!t)return `<div class="empty big-empty">المشروع ده مش موجود. <button type="button" class="h-link" data-nav="proj">ارجع للمشاريع</button></div>`;
  const p=projProg(t);const pct=p.n?Math.round(p.d/p.n*100):0;
  let nextBtn="";
  if(t.course){const nx=courseNext(t.course);if(nx){const ch=t.course.chapters.find(h=>h.lessons.includes(nx.l));nextBtn=lesTodayBtn(t,ch,nx.l)}}
  else{const nx=sortTasks(subsOf(t.id).filter(x=>x.status!=="done"))[0];if(nx){const on=nx.planDate&&nx.planDate<=today();nextBtn=`<button type="button" class="c-today ${on?"on":""}" data-plan="${nx.id}" aria-pressed="${!!on}">${on?"✓ النهارده":"+ النهارده"}</button>`}}
  const subs=subsOf(t.id),open=sortTasks(subs.filter(x=>x.status!=="done")),done=subs.filter(x=>x.status==="done");
  return `<button type="button" class="h-link pj-back" data-nav="proj">‹ المشاريع</button>
    <section class="section pj-head"><div class="pj-meta"><span>${esc(AREA[t.area]||"")}${t.client?" · "+esc(t.client):""}</span>${p.n?`<span class="pj-n">${p.d} من ${p.n}${p.unit?" "+p.unit:""}</span>`:""}</div>
      ${p.n?`<span class="pj-bar big"><i style="width:${pct}%"></i></span>`:""}
      ${p.next?`<div class="pj-nx"><span>الجاي: <b>${esc(p.next)}</b></span>${nextBtn}</div>`:""}
      ${t.notes?`<div class="pj-notes" dir="auto">${esc(t.notes)}</div>`:""}
      <div class="pj-acts"><button type="button" class="h-link" data-edit="${t.id}">${t.notes?"عدّل الهدف والتفاصيل":"اكتب الهدف والتفاصيل"}</button></div></section>
    ${t.course?`<section class="section pj-course">${courseBlock2(t)}</section>`
      :`<section class="section"><h2><span class="h-t">الخطوات</span><small>${open.length}</small></h2>${open.map(s=>row(s,{timer:true,inProj:true})).join("")||`<div class="empty">ضيف أول خطوة تحت.</div>`}
        <form class="inline pj-add" data-addsub="${t.id}"><input id="addsub-${t.id}" maxlength="160" placeholder="خطوة جديدة" aria-label="خطوة جديدة"><button class="btn" type="submit">أضف</button></form></section>
        ${done.length?foldSection("pj:done:"+t.id,`<span class="h-t">خلصوا</span>`,done,{showPlan:false,inProj:true},""):""}`}`}
document.addEventListener("submit",async e=>{const f=e.target.closest("[data-pjadd]");if(!f)return;e.preventDefault();e.stopPropagation();
  const inp=f.querySelector("input"),title=inp.value.trim();if(!title)return;const course=f.dataset.pjadd==="course";const id="t"+sid();
  await write(id,{title,area:course?"study":"side",kind:"",pri:"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,...(course?{course:{chapters:[]}}:{long:true})},true);
  goView("project:"+id)},true);
""")
# router + render + titles
rep('''function goView(k){if(k==="more"){openSide();return}closeSide();''', '''function goView(k){if(k==="more"){openSide();return}closeSide();
  if(k.startsWith("project:")){projId=k.slice(8);k="project"}''')
rep('''function navKey(){if(view==="all")''', '''function navKey(){if(view==="project")return "proj";if(view==="all")''')
rep('''  }else if(view==="upcoming"){''', '''  }else if(view==="proj"){
    v.innerHTML=projectsView();
  }else if(view==="project"){
    v.innerHTML=projectView();
  }else if(view==="upcoming"){''')
rep('''  const titles={today:"النهارده",upcoming:"الجاي",all:"كل التسكات",''', '''  const titles={proj:"المشاريع",today:"النهارده",upcoming:"الجاي",all:"كل التسكات",''')
rep('''  const vt=document.getElementById("view-title");if(vt){vt.textContent=cur.startsWith("area:")?(AREA[areaFilter]||"قسم"):(titles[cur]||"");vt.tabIndex=-1}''',
    '''  const vt=document.getElementById("view-title");if(vt){const pt=view==="project"&&tasks.find(x=>x.id===projId);vt.textContent=pt?pt.title:cur.startsWith("area:")?(AREA[areaFilter]||"قسم"):(titles[cur]||"");vt.tabIndex=-1}''')

css(r"""/* round 7: projects */
.pj-list{display:flex;flex-direction:column}
.pj-card{all:unset;box-sizing:border-box;cursor:pointer;display:flex;flex-direction:column;gap:6px;padding:12px 16px;border-top:1px solid var(--line)}
.pj-card:hover{background:var(--paper)}.pj-card:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
.pj-top{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.pj-t{font-size:15.5px;font-weight:600}
.pj-n{font-size:13px;color:var(--muted);white-space:nowrap;font-variant-numeric:tabular-nums}
.pj-bar{display:block;height:4px;border-radius:99px;background:color-mix(in srgb,var(--ink) 12%,transparent);overflow:hidden}
.pj-bar.big{height:6px}
.pj-bar i{display:block;height:100%;background:var(--done);border-radius:99px}
.pj-next{font-size:13.5px;color:var(--muted)}
.pj-add{padding:10px 16px 14px;border-top:1px solid var(--line);margin:0}
body .pj-back{display:inline-flex!important;width:auto!important;align-self:flex-start;border:0!important;background:none!important;box-shadow:none!important;padding:2px 0!important;margin:0 0 -4px!important;font-size:14px;color:var(--accent)}
body .pj-back:hover{text-decoration:underline}
body .pj-course .course2>.c-head{display:none}
body .c-lw:has(.c-l.nx){background:var(--accent-soft)}
body .c-lw .c-l.nx{background:transparent}
.pj-head{display:flex;flex-direction:column;gap:10px;padding:14px 16px}
.pj-meta{display:flex;justify-content:space-between;gap:12px;font-size:14px;color:var(--muted)}
.pj-nx{display:flex;align-items:center;justify-content:space-between;gap:12px;font-size:14.5px}
.pj-notes{white-space:pre-wrap;font-size:14.5px;line-height:1.8;padding-top:10px;border-top:1px solid var(--line)}
.pj-acts{display:flex;gap:12px}
body .pj-course .course2{margin:0;border:0;padding:12px 16px}
.c-lw{display:flex;align-items:center;border-bottom:1px solid var(--line)}
.c-lw:last-of-type{border-bottom:0}
body .c-lw .c-l{flex:1;border-bottom:0}
.c-today{all:unset;cursor:pointer;flex:none;font-size:13px;color:var(--accent);padding:4px 10px;margin-inline-end:8px;border-radius:8px;white-space:nowrap}
.c-today:hover{background:var(--accent-soft)}.c-today:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.c-today.on{background:var(--accent-soft);font-weight:600}
@media (hover:hover){.c-lw .c-today:not(.on){opacity:0;transition:opacity .12s}.c-lw:hover .c-today,.c-lw:focus-within .c-today{opacity:1}}
.pj-nx .c-today{opacity:1!important}""")
