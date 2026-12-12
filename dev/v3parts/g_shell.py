# ROUND 4 — phase 1: the shell. A side list like TickTick on the computer (right side, RTL), a bottom bar on the phone,
# one slim header with the page's own title. Sections become lists you open from the side. New «الجاي» view (next 14 days).
import re as _re

# ---- markup: side nav + main column; header = page title + tools
rep('''<div class="wrap" dir="rtl" lang="ar">
  <header>
    <div>
      <h1 id="app-name">دفتر مالك</h1>
      <div class="date" id="today-label"></div>
    </div>''', '''<div class="wrap" dir="rtl" lang="ar">
  <nav id="side" aria-label="القايمة"><div class="side-top"><span class="logo" aria-hidden="true"></span><b id="app-name">دفتر مالك</b></div>
    <div id="side-list"></div></nav>
  <div class="side-ov" id="side-ov" hidden></div>
  <div class="maincol">
  <header>
    <div class="h-title">
      <h1 id="view-title">النهارده</h1>
      <div class="date" id="today-label"></div>
    </div>''')
rep('''</main>
</div>

<div class="overlay" id="overlay" hidden>''', '''</main>
</div></div>

<div class="overlay" id="overlay" hidden>''')
# bottom bar on the phone = the old tabs element, new buttons
_m = _re.search(r'  <div class="tabs" role="tablist" id="tabs">.*?\n  </div>\n', src, _re.S); assert _m
src = src[:_m.start()] + '''  <div class="tabs" role="tablist" id="tabs" aria-label="التنقل">
    <button role="tab" data-view="today" aria-selected="true"><span class="ti" data-ic="today"></span><span>النهارده</span></button>
    <button role="tab" data-view="upcoming" aria-selected="false"><span class="ti" data-ic="upcoming"></span><span>الجاي</span></button>
    <button role="tab" data-view="all" aria-selected="false"><span class="ti" data-ic="all"></span><span>التسكات</span></button>
    <button role="tab" data-view="focus" aria-selected="false"><span class="ti" data-ic="focus"></span><span>تركيز</span></button>
    <button role="tab" data-view="more" aria-selected="false"><span class="ti" data-ic="more"></span><span>المزيد</span></button>
  </div>
''' + src[_m.end():]
rep('''try{const v=localStorage.getItem("view");if(v&&["today","focus","all","clients","notes","week"].includes(v))view=v}catch(_){}''',
    '''try{const v=localStorage.getItem("view");if(v&&["today","upcoming","focus","all","clients","notes","week"].includes(v))view=v;const af=localStorage.getItem("areaFilter");if(view==="all"&&af)areaFilter=af}catch(_){}''')

# ---- the new view
rep('''  }else if(view==="focus"){
    v.innerHTML=focusView();''', '''  }else if(view==="upcoming"){
    v.innerHTML=upcomingView();
  }else if(view==="focus"){
    v.innerHTML=focusView();''')
# the notes sub-switch goes away: journal and files have their own places in the list now


before_section(r"""const NI={ // nav icons, 18px strokes
  today:'<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/><circle cx="12" cy="15" r="1.6" fill="currentColor" stroke="none"/></svg>',
  upcoming:'<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4M8 14.5h2M12 14.5h2M16 14.5h.5M8 17.5h2M12 17.5h2"/></svg>',
  all:'<svg viewBox="0 0 24 24"><path d="M9 6.5h11M9 12h11M9 17.5h11"/><circle cx="4.8" cy="6.5" r="1.3" fill="currentColor" stroke="none"/><circle cx="4.8" cy="12" r="1.3" fill="currentColor" stroke="none"/><circle cx="4.8" cy="17.5" r="1.3" fill="currentColor" stroke="none"/></svg>',
  area:'<svg viewBox="0 0 24 24"><path d="M9.5 4 7.5 20M16.5 4l-2 16M4.5 9h16M3.5 15h16"/></svg>',
  clients:'<svg viewBox="0 0 24 24"><circle cx="9" cy="8.5" r="3.5"/><path d="M2.8 20c.6-3.4 3.2-5.5 6.2-5.5s5.6 2.1 6.2 5.5"/><path d="M15.5 5.3a3.3 3.3 0 0 1 0 6.4M17.6 14.8c2 .8 3.3 2.6 3.7 5.2"/></svg>',
  focus:'<svg viewBox="0 0 24 24"><circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4l2.5 2M10 2.5h4"/></svg>',
  week:'<svg viewBox="0 0 24 24"><path d="M4 20V10M10 20V4M16 20v-7M21 20H3"/></svg>',
  notes:'<svg viewBox="0 0 24 24"><path d="M5 3.5h10l4 4V20.5H5z"/><path d="M14.5 3.5v4.5H19M8.5 12.5h7M8.5 16h5"/></svg>',
  journal:'<svg viewBox="0 0 24 24"><path d="M5.5 3.5h11a2 2 0 0 1 2 2v15h-11a2 2 0 0 1-2-2z"/><path d="M5.5 18.5a2 2 0 0 1 2-2h11M9.5 8h5M9.5 11.5h5"/></svg>',
  files:'<svg viewBox="0 0 24 24"><path d="M3.5 7a2 2 0 0 1 2-2h4l2 2.5h7a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/></svg>',
  settings:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
  more:'<svg viewBox="0 0 24 24"><circle cx="5.5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="18.5" cy="12" r="1.7" fill="currentColor" stroke="none"/></svg>'};
function navKey(){if(view==="all")return areaFilter?"area:"+areaFilter:"all";if(view==="notes")return notesMode==="journal"?"journal":notesMode==="files"?"files":"notes";return view}
function goView(k){if(k==="more"){openSide();return}closeSide();
  if(k.startsWith("area:")){view="all";areaFilter=k.slice(5)}else if(k==="all"){view="all";areaFilter=""}
  else if(k==="notes"||k==="journal"||k==="files"){view="notes";notesMode=k==="notes"?"notes":k;try{localStorage.setItem("notesMode",notesMode)}catch(_){}if(k!=="notes")vaultBoot()}
  else view=k;
  if(view==="settings")setDraft=null;
  try{localStorage.setItem("view",view);localStorage.setItem("areaFilter",areaFilter)}catch(_){}
  setTabs();renderChips&&renderChips();render();paintPomo&&paintPomo();scrollTo(0,0);
  const t=document.getElementById("view-title");if(t&&!document.activeElement?.closest?.("#side"))t.focus({preventScroll:true})}
function upDays(){const out=[];for(let i=1;i<=14;i++){const d=ymd(new Date(Date.now()+i*864e5));const dow=new Date(d+"T12:00").getDay();
  const l=tasks.filter(t=>isOpen(t)&&(t.repeat?(t.repeat.days||[]).includes(dow):(t.planDate===d||(!t.planDate&&t.due===d))));if(l.length)out.push([d,l])}return out}
function upcomingView(){const days=upDays();
  if(!days.length)return `<div class="empty big-empty">مفيش حاجة متخططة للأيام الجاية.<br>افتح أي تاسك واختارله يوم، أو اكتب «بكره» في الخانة السريعة.</div>`;
  const t1=ymd(new Date(Date.now()+864e5));
  return days.map(([d,l])=>section(`<span class="h-t">${d===t1?"بكره":esc(fmtDay(d).split("،")[0])}<small class="h-date">${esc(fmtShort(d))}</small></span>`,sortTasks(l),{},"")).join("")}
function navCounts(){const open=tasks.filter(isOpen);
  return {today:tasks.filter(t=>inToday(t)).length,upcoming:upDays().reduce((a,[,l])=>a+l.length,0),all:open.filter(isTop).length,
    areas:Object.fromEntries(AREAS.map(([k])=>[k,open.filter(t=>t.area===k&&isTop(t)).length])),notes:notes.filter(n=>!n.resolved).length}}
function paintShell(){const box=document.getElementById("side-list");if(!box)return;const c=navCounts(),cur=navKey();
  const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""}><span class="ni">${NI[ic]}</span><span class="nn">${esc(name)}</span>${n?`<i class="nc">${n}</i>`:""}</button>`;
  box.innerHTML=`<div class="ng">${it("today","today","النهارده",c.today)}${it("upcoming","upcoming","الجاي",c.upcoming)}${it("all","all","كل التسكات",c.all)}</div>
    <div class="ng"><div class="nh">الأقسام</div>${AREAS.map(([k,n])=>it("area:"+k,"area",n,c.areas[k])).join("")}</div>
    <div class="ng">${it("clients","clients","العملاء",0)}${it("focus","focus","تركيز",0)}${it("week","week","الأسبوع",0)}</div>
    <div class="ng">${it("notes","notes","النوتس",c.notes)}${it("journal","journal","يوميات",0)}${it("files","files","ملفات",0)}</div>
    <div class="ng ng-foot">${it("settings","settings","الإعدادات",0)}</div>`;
  const titles={today:"النهارده",upcoming:"الجاي",all:"كل التسكات",clients:"العملاء",focus:"تركيز",week:"الأسبوع",notes:"النوتس",journal:"يوميات",files:"ملفات",settings:"الإعدادات"};
  const vt=document.getElementById("view-title");if(vt){vt.textContent=cur.startsWith("area:")?(AREA[areaFilter]||"قسم"):(titles[cur]||"");vt.tabIndex=-1}
  const tl=document.getElementById("today-label");if(tl)tl.textContent=view==="today"?fmtDay(today()):view==="all"?`${areaFilter?c.areas[areaFilter]||0:c.all} مفتوح`:"";
  const cn=document.getElementById("counts");if(cn)cn.hidden=view!=="today";
  document.querySelectorAll("#tabs button").forEach(b=>{const v=b.dataset.view;const on=v==="more"?!["today","upcoming","all","focus"].includes(cur)&&!cur.startsWith("area:"):v==="all"?(cur==="all"||cur.startsWith("area:")):v===cur;b.setAttribute("aria-selected",on)});
  document.querySelectorAll("#tabs .ti").forEach(s=>{if(!s.firstChild)s.innerHTML=NI[s.dataset.ic]})}
function openSide(){document.body.classList.add("side-open");const o=$("#side-ov");if(o)o.hidden=false;const f=document.querySelector("#side .nv");if(f)f.focus()}
function closeSide(){document.body.classList.remove("side-open");const o=$("#side-ov");if(o)o.hidden=true}
document.addEventListener("click",e=>{const n=e.target.closest("[data-nav]");if(n){e.preventDefault();e.stopPropagation();goView(n.dataset.nav);return}
  const tb=e.target.closest("#tabs button");if(tb){e.preventDefault();e.stopPropagation();goView(tb.dataset.view);return}
  if(e.target.closest("#side-ov")){closeSide();return}
  if(e.target.closest("#open-settings")){e.preventDefault();e.stopPropagation();goView(view==="settings"?"today":"settings");return}},true);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&document.body.classList.contains("side-open"))closeSide()});
""")
# repaint the shell after every render
rep('''  renderInner();
  if(keepId)''', '''  renderInner();try{paintShell()}catch(_){}
  if(keepId)''')
# goto buttons use the same router
rep('''  const g=e.target.closest("[data-goto]");if(g){view=g.dataset.goto;setTabs();render();return}''', '''  const g=e.target.closest("[data-goto]");if(g){goView(g.dataset.goto);return}''')

css(r""".wrap{max-width:1180px}
.maincol{display:flex;flex-direction:column;gap:14px;min-width:0}
#side{display:none}
.side-top{display:flex;align-items:center;gap:10px;padding:6px 12px 14px}
.side-top b{font-size:17px;font-weight:700}
.logo{width:26px;height:28px;flex:none;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect x='7' y='4' width='50' height='56' rx='10' fill='%231B3478'/%3E%3Crect x='7' y='4' width='40' height='56' rx='10' fill='%232747A0'/%3E%3Crect x='37' y='4' width='10' height='56' fill='%232747A0'/%3E%3Cpath d='M15 4h8v16l-4-3.2-4 3.2z' fill='%23E5483B'/%3E%3Cpath d='M19 34l7 7 13-15' fill='none' stroke='%23fff' stroke-width='5.5' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/contain no-repeat}
.ng{display:flex;flex-direction:column;gap:1px;padding:6px 0;border-top:1px solid var(--line)}
.ng:first-child{border-top:0;padding-top:0}
.nh{font-size:12.5px;color:var(--muted);padding:6px 12px 4px}
.nv{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:10px;width:100%;min-height:38px;padding:6px 12px;border-radius:9px;font-size:15px;color:var(--ink)}
.nv:hover{background:color-mix(in srgb,var(--ink) 6%,transparent)}
.nv:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
.nv[aria-current="page"]{background:var(--accent-soft);color:var(--accent);font-weight:600}
.ni{width:20px;height:20px;flex:none;display:grid;place-items:center;color:var(--muted)}.nv[aria-current="page"] .ni{color:var(--accent)}
.ni svg,.ti svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.nn{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.nc{font-style:normal;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
header .h-title{flex:1;min-width:0}
header #view-title{margin:0;font-size:26px;line-height:1.25;outline:none}
header .date:empty{display:none}
.test-flag{align-self:flex-start;font-size:12.5px!important;padding:4px 12px!important;border-radius:99px!important}
.h-date{font-size:13px;color:var(--muted);font-weight:400;margin-inline-start:8px}
.big-empty{padding:48px 16px!important;text-align:center;line-height:2}
/* phone: bottom bar + «المزيد» sheet */
@media (max-width:959px){
  body{padding-bottom:calc(84px + env(safe-area-inset-bottom))!important}
  #tabs.tabs{position:fixed;inset:auto 0 0 0;z-index:40;margin:0;border-radius:0;border:0;border-top:1px solid var(--line);background:var(--sheet);padding:6px 6px calc(6px + env(safe-area-inset-bottom));gap:0;display:flex;overflow:visible}
  #tabs.tabs button{flex:1 1 0!important;display:flex;flex-direction:column;align-items:center;gap:3px;padding:6px 2px!important;min-height:52px;font-size:12px!important;font-weight:500;border-radius:10px;background:transparent!important;color:var(--muted)!important}
  #tabs.tabs button[aria-selected="true"]{color:var(--accent)!important}
  #tabs.tabs button[aria-selected="true"] .ti{background:var(--accent-soft)}
  .ti{width:44px;height:28px;border-radius:99px;display:grid;place-items:center}
  body.side-open #side{display:flex;flex-direction:column;position:fixed;inset:auto 0 0 0;z-index:60;max-height:82vh;overflow-y:auto;background:var(--sheet);border-radius:18px 18px 0 0;padding:10px 10px calc(14px + env(safe-area-inset-bottom));box-shadow:0 -10px 40px rgba(0,0,0,.18);animation:sheetin .2s ease-out}
  .side-ov{position:fixed;inset:0;z-index:55;background:color-mix(in srgb,var(--ink) 35%,transparent)}
  @keyframes sheetin{from{transform:translateY(30px);opacity:.5}to{transform:none;opacity:1}}
}
/* computer: side list on the right, content in the middle */
@media (min-width:960px){
  .wrap{display:grid!important;grid-template-columns:248px minmax(0,1fr);gap:0 36px;align-items:start}
  #side{display:flex;flex-direction:column;position:sticky;top:14px;max-height:calc(100vh - 28px);overflow-y:auto;padding:8px 4px}
  .maincol{max-width:800px;width:100%}
  #tabs.tabs{display:none!important}
  .side-ov{display:none}
  #chips{display:none!important}
}
@media (prefers-reduced-motion:reduce){body.side-open #side{animation:none}}""")
