# ROUND 6 (22 Oct): the side list on the computer, «على قد الاستخدام».
# - A thin icon rail by default (names on hover); one button widens it to names, and the choice is remembered.
# - Wide: the top three, «الأقسام ▸» folded, العملاء + المشاريع + تركيز + النوتس, «المزيد ▸» folded (الأسبوع، يوميات، ملفات), الإعدادات at the bottom.
#   A group opens by itself when the page you are on is inside it. Only «النهارده» keeps its number.
# - The header gear goes away on the computer (الإعدادات is in the list); the phone keeps it, and its «المزيد» sheet shows everything open.

rep('''<b id="app-name">دفتر مالك</b></div>''', '''<b id="app-name">دفتر مالك</b><button type="button" class="side-tg" id="side-tg" aria-expanded="false" aria-label="كبّر القايمة" title="كبّر القايمة"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><rect x="3.5" y="4.5" width="17" height="15" rx="3"/><path d="M15 4.5v15"/></svg></button></div>''')

before_section(r"""let sideWide=false,sideOpenG={areas:false,more:false};
try{sideWide=localStorage.getItem("sideWide")==="1";Object.assign(sideOpenG,JSON.parse(localStorage.getItem("sideGroups")||"{}"))}catch(_){}
const isDesk=()=>matchMedia("(min-width:960px)").matches;
function paintRail(){const rail=isDesk()&&!sideWide;document.body.classList.toggle("side-rail",rail);
  const b=document.getElementById("side-tg");if(b){const l=rail?"كبّر القايمة":"صغّر القايمة";b.setAttribute("aria-expanded",String(!rail));b.setAttribute("aria-label",l);b.title=l}}
function setWide(w){sideWide=w;try{localStorage.setItem("sideWide",w?"1":"0")}catch(_){}paintRail();paintShell()}
document.addEventListener("click",e=>{
  if(e.target.closest("#side-tg")){setWide(!sideWide);const b=document.getElementById("side-tg");if(b)b.focus();return}
  const g=e.target.closest("[data-sidegroup]");if(g){const k=g.dataset.sidegroup;
    if(document.body.classList.contains("side-rail")){sideOpenG[k]=true;setWide(true)}else{sideOpenG[k]=!sideOpenG[k];paintShell()}
    try{localStorage.setItem("sideGroups",JSON.stringify(sideOpenG))}catch(_){}
    const nb=document.querySelector(`[data-sidegroup="${k}"]`);if(nb)nb.focus()}});
addEventListener("resize",()=>{paintRail();try{paintShell()}catch(_){}});
""")

# the list itself
rep('''  const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""}><span class="ni">${NI[ic]}</span><span class="nn">${esc(name)}</span>${n?`<i class="nc">${n}</i>`:""}</button>`;
  box.innerHTML=`<div class="ng">${it("today","today","النهارده",c.today)}${it("upcoming","upcoming","الجاي",c.upcoming)}${it("all","all","كل التسكات",c.all)}</div>
    <div class="ng"><div class="nh">الأقسام</div>${AREAS.map(([k,n])=>it("area:"+k,"area",n,c.areas[k])).join("")}</div>
    <div class="ng">${it("clients","clients","العملاء",0)}${it("focus","focus","تركيز",0)}${it("week","week","الأسبوع",0)}</div>
    <div class="ng">${it("notes","notes","النوتس",c.notes)}${it("journal","journal","يوميات",0)}${it("files","files","ملفات",0)}</div>
    <div class="ng ng-foot">${it("settings","settings","الإعدادات",0)}</div>`;''',
'''  paintRail();const desk=isDesk(),rail=document.body.classList.contains("side-rail");
  const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""} ${rail?`title="${esc(name)}"`:""}><span class="ni">${NI[ic]}</span><span class="nn">${esc(name)}</span>${n?`<i class="nc">${n}</i>`:""}</button>`;
  const MORE=["week","journal","files"];
  const grp=(key,ic,name,inner,here)=>{if(!desk)return `<div class="nh">${name}</div>${inner}`;
    const open=!rail&&(sideOpenG[key]||here);
    return `<button type="button" class="nv nv-g" data-sidegroup="${key}" aria-expanded="${open}" ${rail?`title="${esc(name)}"`:""}><span class="ni">${NI[ic]}</span><span class="nn">${name}</span><span class="g-arr" aria-hidden="true">${ARR}</span></button>${open?`<div class="ng-in">${inner}</div>`:""}`};
  box.innerHTML=`<div class="ng">${it("today","today","النهارده",c.today)}${it("upcoming","upcoming","الجاي",0)}${it("all","all","كل التسكات",0)}</div>
    <div class="ng">${grp("areas","area","الأقسام",AREAS.map(([k,n])=>it("area:"+k,"area",n,0)).join(""),cur.startsWith("area:"))}</div>
    <div class="ng">${it("clients","clients","العملاء",0)}${(NI.projects?it("proj","projects","المشاريع",0):"")}${it("focus","focus","تركيز",0)}${it("notes","notes","النوتس",0)}</div>
    <div class="ng">${grp("more","more","المزيد",it("week","week","الأسبوع",0)+it("journal","journal","يوميات",0)+it("files","files","ملفات",0),MORE.includes(cur))}</div>
    <div class="ng ng-foot">${it("settings","settings","الإعدادات",0)}</div>`;''')

css(r"""/* round 6: side list */
.side-tg{all:unset;cursor:pointer;margin-inline-start:auto;width:32px;height:32px;display:none;place-items:center;border-radius:8px;color:var(--muted)}
.side-tg:hover{background:color-mix(in srgb,var(--ink) 6%,transparent);color:var(--ink)}.side-tg:focus-visible{box-shadow:inset 0 0 0 2px var(--accent)}
.nv-g .g-arr{display:inline-flex;color:var(--muted);transition:transform .15s}
.nv-g[aria-expanded="false"] .g-arr{transform:rotate(90deg)}
.ng-in{display:flex;flex-direction:column;gap:1px;padding-inline-start:14px}
@media (min-width:960px){
  .side-tg{display:grid}
  #side .ng-foot{margin-top:auto}
  /* the content column stays in the middle of the screen; the side list sits right next to it */
  body .wrap{max-width:none!important;grid-template-columns:minmax(284px,1fr) minmax(0,800px) minmax(0,1fr)!important;gap:0!important}
  body.side-rail .wrap{grid-template-columns:minmax(100px,1fr) minmax(0,800px) minmax(0,1fr)!important}
  body .wrap>#side{grid-column:1;justify-self:end;width:248px;box-sizing:border-box;margin-inline-end:36px}
  body.side-rail .wrap>#side{width:64px}
  body .wrap>.maincol{grid-column:2}
  body.side-rail #side{padding:8px 6px;align-items:center;overflow-x:hidden}
  body.side-rail .side-top{flex-direction:column;padding:6px 0 12px;gap:8px}
  body.side-rail .side-top b,body.side-rail #side .nn,body.side-rail #side .g-arr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
  body.side-rail #side .ng{align-items:center;width:100%}
  body.side-rail #side .nv{width:44px;justify-content:center;padding:6px;position:relative}
  body.side-rail #side .nc{position:absolute;top:1px;inset-inline-start:0;min-width:16px;height:16px;padding:0 4px;box-sizing:border-box;border-radius:99px;background:var(--accent);color:var(--sheet);font-size:10.5px;line-height:16px;text-align:center}
  body header #open-settings{display:none!important}
}
@media (prefers-reduced-motion:reduce){body .wrap{transition:none}.nv-g .g-arr{transition:none}}""")
