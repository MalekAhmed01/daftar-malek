# 3 Dec 2026: Jira-inspired project layer (phase 1), see PLAN-projects-jira.md.
# Same `tasks` collection, nothing moves. Two optional fields, no migration needed:
#   project:{goal,targetDate}  on a project task: goal line + target date shown in the project page header
#                              (older projects keep their goal in `notes`, which still shows).
#   waitingOn:{who,since}      on any step: «مستني فلان» with the number of days; set/clear from the step line on a project page.
# The projects list shows the target date and how many steps are waiting.

before_section(r"""let pjMetaOpen=false;
const dayGap=(a,b)=>Math.round((new Date(b+"T12:00")-new Date(a+"T12:00"))/864e5);
const ar=n=>String(n);
function pjDue(t){const d=t.project&&t.project.targetDate;if(!d)return null;const g=dayGap(today(),d);
  return {d,g,late:g<0&&isOpen(t),txt:g<0?"فات "+ar(-g)+" يوم":g===0?"النهارده":g===1?"بكره":g>365?"":"باقي "+ar(g)+" يوم"}}
const pjWaiting=t=>subsOf(t.id).filter(x=>x.status!=="done"&&x.waitingOn);
function waitTxt(w){const g=w.since?Math.max(0,dayGap(w.since,today())):0;return "مستني "+(w.who||"حد")+(g?" · "+ar(g)+" يوم":"")}
async function setWaiting(id){const t=tasks.find(x=>x.id===id);if(!t)return;
  if(t.waitingOn){await write(id,{waitingOn:null});render();toast("مبقاش مستني");return}
  const par=t.parentId&&tasks.find(x=>x.id===t.parentId);
  const who=window.prompt("مستني مين؟",(par&&par.client)||t.client||"");if(who===null)return;
  await write(id,{waitingOn:{who:who.trim(),since:today()}});render();toast("اتسجل إنك مستني")}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-wait]");if(!b)return;e.stopPropagation();e.preventDefault();await setWaiting(b.dataset.wait)},true);
document.addEventListener("click",e=>{const b=e.target.closest("[data-pjmeta]");if(!b)return;e.stopPropagation();pjMetaOpen=b.dataset.pjmeta==="open";render();
  if(pjMetaOpen){const i=$("#pjm-goal");if(i)i.focus()}},true);
document.addEventListener("submit",async e=>{const f=e.target.closest("#pjm-form");if(!f)return;e.preventDefault();e.stopPropagation();
  const t=tasks.find(x=>x.id===projId);if(!t)return;
  const goal=$("#pjm-goal").value.trim().slice(0,200),targetDate=$("#pjm-date").value||"";
  await write(t.id,{project:{goal,targetDate}});pjMetaOpen=false;render();toast("اتحفظ")},true);
""")

# header of the project page: goal, target date, waiting count, edit form
rep('''      ${t.notes?`<div class="pj-notes" dir="auto">${esc(t.notes)}</div>`:""}
      <div class="pj-acts"><button type="button" class="h-link" data-edit="${t.id}">${t.notes?"عدّل الهدف والتفاصيل":"اكتب الهدف والتفاصيل"}</button></div></section>''',
    '''      ${pjMetaBlock(t)}
      ${t.notes?`<div class="pj-notes" dir="auto">${esc(t.notes)}</div>`:""}
      <div class="pj-acts"><button type="button" class="h-link" data-edit="${t.id}">${t.notes?"عدّل الهدف والتفاصيل":"اكتب الهدف والتفاصيل"}</button></div></section>''')
before_section(r"""function pjMetaBlock(t){if(t.course||t.book)return "";
  const due=pjDue(t),w=pjWaiting(t),goal=t.project&&t.project.goal||"";
  if(pjMetaOpen)return `<form id="pjm-form" class="pj-meta-form"><label for="pjm-goal">الهدف (سطر واحد)</label><input id="pjm-goal" maxlength="200" value="${esc(goal)}" placeholder="إيه اللي يعتبر المشروع خلص؟">
    <label for="pjm-date">الديدلاين</label><input id="pjm-date" type="date" value="${esc((t.project&&t.project.targetDate)||"")}">
    <div class="pj-acts"><button class="btn" type="submit">احفظ</button><button type="button" class="h-link" data-pjmeta="close">إلغاء</button></div></form>`;
  const bits=[];
  if(goal)bits.push(`<div class="pj-goal" dir="auto">${esc(goal)}</div>`);
  if(due)bits.push(`<span class="pj-due ${due.late?"late":""}">${esc(fmtShort(due.d))}${due.txt?" · "+due.txt:""}</span>`);
  if(w.length)bits.push(`<span class="pj-wt">${w.length} مستنيين: ${esc(w.map(x=>(x.waitingOn.who||"حد")).filter((v,i,a)=>a.indexOf(v)===i).join("، "))}</span>`);
  return `<div class="pj-metabox">${bits.join("")}<button type="button" class="h-link" data-pjmeta="open">${goal||due?"عدّل الهدف والديدلاين":"حدد هدف وديدلاين"}</button></div>`}
""")

# step line: waiting badge always, and on a project page a small button to set/clear it
rep('''  if(t.lessonOf&&!inProj){''', '''  if(t.waitingOn)meta.push(`<span class="tag pj-wtag">${esc(waitTxt(t.waitingOn))}</span>`);
  if(inProj&&t.status!=="done")meta.push(`<button type="button" class="tag pj-wbtn" data-wait="${t.id}">${t.waitingOn?"مبقتش مستني":"+ مستني"}</button>`);
  if(t.lessonOf&&!inProj){''')

# the projects list: target date and waiting count next to the progress
rep('''${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:"لسه مفيش خطوات"}</span></span>''',
    '''${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:"لسه مفيش خطوات"}</span></span>${pjCardMeta(t)}''')
rep('''<span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span>${shut&&p.next''',
    '''<span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span>${pjCardMeta(t)}${shut&&p.next''')
before_section(r"""function pjCardMeta(t){if(t.course||t.book)return "";const due=pjDue(t),w=pjWaiting(t).length;
  return (due||w)?`<span class="pj-cm">${due?`<span class="${due.late?"late":""}">${esc(fmtShort(due.d))}${due.txt?" · "+due.txt:""}</span>`:""}${w?`<span>${w} مستنيين</span>`:""}</span>`:""}
""")

css(r"""/* 3 Dec: project goal / deadline / waiting */
.pj-metabox{display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;font-size:14px}
.pj-goal{flex:1 1 100%;font-size:15px;font-weight:600;line-height:1.7}
.pj-due{color:var(--muted)}.pj-due.late,.pj-cm .late{color:var(--red)}
.pj-wt{color:var(--accent)}
.pj-cm{display:flex;gap:12px;font-size:13px;color:var(--muted)}
.pj-meta-form{display:flex;flex-direction:column;gap:6px;font-size:14px}
.pj-meta-form input{font:inherit;padding:8px 10px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:inherit;min-height:40px}
.pj-wtag{color:var(--accent)}
body .pj-wbtn{all:unset;cursor:pointer;font-size:12.5px;color:var(--muted);padding:2px 6px;border-radius:6px}
body .pj-wbtn:hover{background:var(--accent-soft);color:var(--accent)}
body .pj-wbtn:focus-visible{box-shadow:0 0 0 2px var(--accent)}""")
