# 1 Nov (Malek): the panel on the side of the laptop (1280px and wider) only said «دوس على أي تاسك عشان تشوف تفاصيله هنا» and was empty.
# Now, when no task is open, it is a summary of the day that gathers things from everywhere: progress, late, next meeting, focus time,
# nearest deadlines, routine, and a box to jot down any idea (saved as a note). Tapping a row goes there.
# And a choice (Malek): the task details open in that side panel («side») or in a pop-up window («popup»); a button next to the title
# and a row in Settings switch it; the choice is kept on this device.

rep('''data-tour="1">شوف الجولة التعريفية</button></div>''','''data-tour="1">شوف الجولة التعريفية</button></div>
  <div class="srow dk-set"><span>تفاصيل التاسك على الشاشات الكبيرة</span><select id="dock-sel" aria-label="تفاصيل التاسك"><option value="side" ${detailMode!=="popup"?"selected":""}>لوحة في الجنب</option><option value="popup" ${detailMode==="popup"?"selected":""}>نافذة منبثقة</option></select></div>''')

before_section(r"""let detailMode="side";try{detailMode=localStorage.getItem("detailMode")==="popup"?"popup":"side"}catch(_){}
let ideaDraft="";
const dkMin=m=>m>=60?Math.floor(m/60)+" س"+(m%60?" "+(m%60)+" د":""):(m||0)+" د";
function dockSummary(){
  const t0=today(),open=tasks.filter(isOpen),tl=tasks.filter(inToday);
  const dn=tasks.filter(t=>t.status==="done"&&t.doneDate===t0).filter(t=>!subsOf(t.id).length).length,tot=dn+tl.length;
  const late=tl.filter(t=>t.planDate&&t.planDate<t0).length;
  const m=upcoming()[0];
  const tmin=sumMin(sessions.filter(s=>s.date===t0)),wmin=sumMin(sessions.filter(s=>s.date>=daysAgo(6)));
  const dl=open.filter(t=>t.due&&isTop(t)).sort((a,b)=>a.due<b.due?-1:a.due>b.due?1:0).slice(0,4);
  const rd=(routineDays[t0]||{}).done||{},rdn=routineItems.filter(i=>rd[i.id]).length;
  const nts=notes.filter(n=>!n.resolved).sort((a,b)=>(b.createdAt||0)-(a.createdAt||0)).slice(0,3);
  const when=d=>d===t0?"النهارده":d===plusDays(1)?"بكره":fmtShort(d);
  return `<div class="ds"><div class="ds-top"><b>ملخص النهارده</b><span>${esc(fmtDay(t0))}</span></div>
    ${m?`<div class="ds-card"><span><small>الميتنج الجاي</small><b>${esc(m.title)}</b><small>${when(m.date)} · ${fmtTime(m.time)}</small></span></div>`:""}
    ${tmin?`<button type="button" class="ds-card" data-nav="focus"><span><small>التركيز</small><b>اشتغلت ${dkMin(tmin)} النهارده</b>${wmin?`<small>${dkMin(wmin)} آخر 7 أيام</small>`:""}</span></button>`:""}
    ${dl.length?`<div class="ds-sec"><h2>أقرب ديدلاين</h2>${dl.map(t=>`<button type="button" class="ds-row" data-edit="${t.id}"><i class="ds-dot ds-${PRI_KEY(t)}"></i><span>${esc(clip(t.title,36))}</span><small class="${t.due<t0?"ds-late":""}">${when(t.due)}</small></button>`).join("")}</div>`:""}
    <div class="ds-sec"><h2>فكرة في بالك؟</h2><textarea id="ds-idea" rows="2" maxlength="1000" placeholder="اكتبها هنا وهتتحفظ في النوتس" aria-label="فكرة سريعة"></textarea>
      <div class="ds-act"><small>Enter يحفظ، وShift+Enter سطر جديد</small><button type="button" class="mini" data-ds-idea="1">احفظها</button></div>
      </div>
  </div>`}
function paintDock(){const el=document.getElementById("dock-empty");if(!el||!document.body.classList.contains("dock-on"))return;
  const a=document.activeElement,typing=!!(a&&el.contains(a)&&a.id==="ds-idea");if(typing&&a.value)return;
  el.removeAttribute("aria-hidden");el.innerHTML=dockSummary();const i=document.getElementById("ds-idea");if(i){i.value=ideaDraft;if(typing)i.focus()}}
function ensureDockToggle(){const sm=document.querySelector(".h-row .s-menu");if(!sm)return;let b=document.getElementById("dock-tgl");
  if(!b){b=document.createElement("button");b.type="button";b.id="dock-tgl";b.className="s-menu";b.dataset.dockmode="1";
    b.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.5" y="4.5" width="17" height="15" rx="3"/><path d="M9.5 4.5v15"/></svg>';sm.insertAdjacentElement("afterend",b)}
  const p=detailMode==="popup";b.setAttribute("aria-pressed",String(!p));b.title=p?"رجّع تفاصيل التاسك للوحة اللي في الجنب":"خلّي تفاصيل التاسك نافذة منبثقة";b.setAttribute("aria-label",b.title)}
function setDetailMode(m){detailMode=m==="popup"?"popup":"side";try{localStorage.setItem("detailMode",detailMode)}catch(_){}render()}
{const _p2=paintShell2;paintShell2=function(){_p2();if(isDesk()&&detailMode==="popup")document.body.classList.remove("dock-on")}}
{const _ps=paintShell;paintShell=function(){_ps();try{ensureDockToggle();paintDock()}catch(_){}}}
async function saveIdea(){const i=document.getElementById("ds-idea"),text=((i?i.value:ideaDraft)||"").trim();if(!text)return;ideaDraft="";if(i)i.value="";
  await writeNote("n"+sid(),{text:text.slice(0,1000),area:"",review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()},true);toast("اتحفظت في النوتس ✓")}
document.addEventListener("input",e=>{if(e.target.id==="ds-idea")ideaDraft=e.target.value});
document.addEventListener("keydown",e=>{if(e.target.id==="ds-idea"&&e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();saveIdea()}});
document.addEventListener("change",e=>{if(e.target.id==="dock-sel")setDetailMode(e.target.value)});
document.addEventListener("click",e=>{if(e.target.closest("[data-ds-idea]")){saveIdea();return}
  const d=e.target.closest("[data-dockmode]");if(d){setDetailMode(detailMode==="popup"?"side":"popup")}});
""")

css(r"""html body #dock-tgl{display:none}
@media (min-width:1280px){html body.dz #dock-tgl{display:inline-grid}}
html body.dz.dock-on aside#dock-empty{justify-content:flex-start;align-items:stretch;text-align:start;overflow-y:auto;color:var(--ink);padding:22px 20px 28px;font-size:15px}
html body aside#dock-empty .ds{display:flex;flex-direction:column;gap:12px;width:100%}
html body aside#dock-empty .ds-top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
html body aside#dock-empty .ds-top b{font-size:18px;font-weight:700}
html body aside#dock-empty .ds-top span{font-size:13px;color:var(--muted)}
html body aside#dock-empty .ds-card{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:12px;padding:14px;border:1px solid var(--line);background:var(--sheet);border-radius:14px;cursor:default}
html body aside#dock-empty button.ds-card{cursor:pointer}
html body aside#dock-empty button.ds-card:hover,html body aside#dock-empty .ds-row:hover{background:var(--accent-soft)}
html body aside#dock-empty .ds-card:focus-visible,html body aside#dock-empty .ds-row:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
html body aside#dock-empty .ds-card span{display:flex;flex-direction:column;gap:2px;min-width:0}
html body aside#dock-empty .ds-card b{font-size:15.5px;font-weight:600}
html body aside#dock-empty small{font-size:12.5px;color:var(--muted);font-weight:500}
html body aside#dock-empty .ds-prog .ring{flex:none}
html body aside#dock-empty .ds-sec{display:flex;flex-direction:column;gap:6px;padding-top:4px}
html body aside#dock-empty .ds-sec h2{margin:0 0 2px;font-size:13px;font-weight:600;color:var(--muted)}
html body aside#dock-empty .ds-row{all:unset;box-sizing:border-box;display:flex;align-items:center;gap:10px;min-height:40px;padding:6px 10px;border-radius:10px;cursor:pointer;font-size:14.5px}
html body aside#dock-empty .ds-row span{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html body aside#dock-empty .ds-dot{width:10px;height:10px;border-radius:3px;flex:none;border:2px solid currentColor}
html body aside#dock-empty .ds-red{color:var(--red);background:var(--red)}html body aside#dock-empty .ds-blue{color:var(--blue)}html body aside#dock-empty .ds-black{color:var(--black)}
html body aside#dock-empty .ds-late{color:var(--red);font-weight:600}
html body aside#dock-empty .ds-note{color:var(--muted)}
html body aside#dock-empty textarea{font:inherit;font-size:15px;color:var(--ink);background:var(--sheet);border:1px solid var(--line);border-radius:12px;padding:10px 12px;resize:vertical;min-height:64px;box-sizing:border-box;width:100%;line-height:1.6}
html body aside#dock-empty textarea:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
html body aside#dock-empty .ds-act{display:flex;align-items:center;justify-content:space-between;gap:8px}""")
