# 25 Oct: the design Malek approved on the canvas (https://claude.ai/artifact/DbpGPKbcVE77wQZSsrDEsd), round one «النهارده».
# Way of working borrowed from TickTick, look of his own («مكونش نساخ تيك تيك»):
# - Colours «ج الحبر الأزرق»: his blue pen is the interface colour; orange only for the logo and the assistant's star.
# - Identity: warm paper (light) / neutral dark (dark: warm text on warm charcoal read like a night-shift filter, Malek 25 Oct) with a faint dot grid; his three pens are the task colours;
#   the logo orange is the interface accent.
# - Computer: a thin rail of icons for the big parts (التسكات، تركيز، النوتس، المشاريع، الأسبوع، دوّر، المساعد، الإعدادات);
#   next to it the lists (النهارده، الجاي، كل التسكات، الأقسام، المشاريع، العملاء) only on the task pages (المشاريع came back to the lists 30 Oct: Malek missed it); ☰ next to the title hides/shows the lists.
#   On wide screens (1280+) the task pages keep a detail panel on the side: tapping a task opens it there (the old centred window
#   docks into it), with a quiet empty state when nothing is open. Switching to another task saves the one you were editing.
# - Rows: «متأخر» on top, one line per task with its details at the end, steps under their task with an arrow before the tick box.
# - Phone: the task opens as a full page.

# ---------- markup: the rail, the empty detail panel
rep('''<nav id="side"''', '''<nav id="rail" aria-label="الأجزاء"></nav><nav id="side"''')
rep('''<div class="overlay" id="overlay" hidden>''', '''<aside id="dock-empty" aria-hidden="true"><svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.1" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h9l3 3v14H6z"/><path d="M15 3.5v3h3M9 11h6M9 14h6M9 17h3"/></svg><p>دوس على أي تاسك عشان تشوف تفاصيله هنا</p></aside>
<div class="overlay" id="overlay" hidden>''')

# ---------- rows: «متأخر», and an arrow before the tick box of a task with steps
rep('''grp("t:late","من الأيام اللي فاتت"''', '''grp("t:late","متأخر"''')
rep('''    <button class="check" data-toggle="${t.id}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}، ${PRI_N[PRI_KEY(t)]}">''',
    '''    ${subs.length?`<button type="button" class="sub-chev" data-expand="${t.id}" aria-expanded="${expanded.has(t.id)}" aria-label="${expanded.has(t.id)?"اقفل":"افتح"} خطوات ${esc(t.title)}">${ARR}</button>`:""}<button class="check" data-toggle="${t.id}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}، ${PRI_N[PRI_KEY(t)]}">''')

before_section(r"""const TASKV=k=>["today","upcoming","all","clients","team","proj"].includes(k)||String(k).startsWith("area:");
// 30 Oct: the lists stay on every page and hold everything the old side list had (Malek compared it with the old one)
const LISTV=k=>["focus","notes","journal","files","week","proj"].includes(k);
let listsHidden=false;try{listsHidden=localStorage.getItem("listsHidden")==="1"}catch(_){}
const SPARK='<svg viewBox="0 0 24 24"><path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z" fill="currentColor" stroke="none"/></svg>';
function paintRail2(){const r=document.getElementById("rail");if(!r)return;const cur=navKey();
  const sec=cur==="proj"||view==="project"?"proj":TASKV(cur)?"tasks":["notes","journal","files"].includes(cur)?"notes":cur;
  const it=(key,nav,ic,name)=>`<button type="button" class="rl" ${nav?`data-nav="${nav}"`:""} ${sec===key?'aria-current="page"':""} aria-label="${name}" title="${name}"><span class="ni">${ic}</span></button>`;
  r.innerHTML=`<button type="button" class="rl rl-home" data-nav="today" aria-label="النهارده" title="النهارده"><span class="logo" aria-hidden="true"></span></button>
    ${it("tasks","today",NI.all,"التسكات")}${it("focus","focus",NI.focus,"تركيز")}${it("notes","notes",NI.notes,"النوتس")}${it("proj","proj",NI.projects||NI.all,"المشاريع")}${it("week","week",NI.week,"الأسبوع")}
    <button type="button" class="rl" data-search="1" aria-label="دوّر" title="دوّر (Ctrl+K)"><span class="ni">${NI.search}</span></button>
    <button type="button" class="rl" data-aiopen="1" aria-label="المساعد" title="المساعد"><span class="ni">${SPARK}</span></button>
    <span class="rl-gap"></span>${it("settings","settings",NI.settings,"الإعدادات")}`}
// 1 Nov (Malek): «الأقسام» and «المزيد» can be folded from their titles; the choice is remembered
let sideFold={};try{sideFold=JSON.parse(localStorage.getItem("sideFold")||"{}")||{}}catch(_){}
const secHead=(k,t)=>`<button type="button" class="nh nh-b" data-sidefold="${k}" aria-expanded="${!sideFold[k]}"><span>${t}</span><svg class="nh-a" viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>`;
function paintLists(){const box=document.getElementById("side-list");if(!box)return;const c=navCounts(),cur=navKey();
  const it=(k,ic,name,n)=>`<button type="button" class="nv" data-nav="${k}" ${cur===k?'aria-current="page"':""}><span class="ni">${ic}</span><span class="nn">${esc(name)}</span>${n?`<i class="nc">${n}</i>`:""}</button>`;
  box.innerHTML=`<div class="ng">${it("today",NI.today,"النهارده",c.today)}${it("upcoming",NI.upcoming,"الجاي",c.upcoming||0)}${it("all",NI.all,"كل التسكات",c.all)}</div>
    ${secHead("areas","الأقسام")}${sideFold.areas?"":`<div class="ng">${AREAS.map(([k,n])=>it("area:"+k,'<b class="hash">#</b>',n,c.areas[k]||0)).join("")}</div>`}
    <div class="ng">${it("clients",NI.clients,"العملاء",0)}${team.length?it("team",NI.team,"الفريق",0):""}${it("proj",NI.projects||NI.all,"المشاريع",0)}${it("focus",NI.focus,"تركيز",0)}${it("notes",NI.notes,"النوتس",0)}</div>
    ${secHead("more","المزيد")}${sideFold.more?"":`<div class="ng">${it("week",NI.week,"الأسبوع",0)}${it("journal",NI.journal,"يوميات",0)}${it("files",NI.files,"ملفات",0)}</div>`}`}
function paintShell2(){const desk=isDesk();const cur=navKey();
  document.body.classList.toggle("dz",desk);
  if(!desk){document.body.classList.remove("lists-on","dock-on");return}
  document.body.classList.remove("side-rail");
  paintRail2();
  const task=TASKV(cur)&&view!=="project";
  document.body.classList.toggle("lists-on",(task||LISTV(cur))&&!listsHidden);
  document.body.classList.toggle("dock-on",task&&matchMedia("(min-width:1280px)").matches);
  if(task||LISTV(cur))paintLists()}
{const _p=paintShell;paintShell=function(){_p();paintShell2()}}
addEventListener("resize",()=>{try{paintShell2()}catch(_){}});
document.addEventListener("click",e=>{
  const fb=e.target.closest("[data-sidefold]");if(fb){e.stopImmediatePropagation();const k=fb.dataset.sidefold;sideFold[k]=!sideFold[k];try{localStorage.setItem("sideFold",JSON.stringify(sideFold))}catch(_){}paintShell2();return}
  const w=e.target.closest("[data-sidewide]");if(w&&isDesk()){e.stopImmediatePropagation();listsHidden=!listsHidden;try{localStorage.setItem("listsHidden",listsHidden?"1":"0")}catch(_){}paintShell2();return}
  if(e.target.closest("[data-aiopen]")){e.preventDefault();openAi();return}},true);
// the detail panel: switching to another task saves the open one first
let edDirty=false;
document.addEventListener("input",e=>{if(e.target.closest&&e.target.closest("#editor"))edDirty=true});
document.addEventListener("change",e=>{if(e.target.closest&&e.target.closest("#editor"))edDirty=true});
document.addEventListener("submit",e=>{if(e.target.id==="editor")edDirty=false},true);
{const _o=openEditor;openEditor=function(t){
  if(document.body.classList.contains("dock-on")&&!$("#overlay").hidden&&edDirty&&$("#f-title").value.trim()&&!(t&&editing&&t.id===editing.id)){
    const f=$("#editor");edDirty=false;try{f.requestSubmit()}catch(_){}
    setTimeout(()=>{_o(t);edDirty=false},60);return}
  _o(t);edDirty=false}}""")

css(r"""/* identity: paper + three pens + the logo orange */
:root:root{--paper:#FBF8F1;--sheet:#FFFDF8;--grid:#ECE5D7;--ink:#24201B;--muted:#6E665A;--line:#E3DCCD;--accent:#2557B8;--accent-soft:#E3EAF7;--brand:#2557B8;--brand-ink:#FFFFFF;--logo:#D9691F;
  --red:#C8382B;--blue:#2557B8;--black:#2B2824;--side:#F4EFE5;--rail:#ECE6D9;--dot:rgba(60,40,10,.075);--hair:#EDE7DB}
@media (prefers-color-scheme:dark){:root:root:not([data-theme="light"]){--paper:#17181A;--sheet:#1E1F22;--grid:#26282C;--ink:#F5F6F8;--muted:#B3B7BE;--line:#30333A;
  --accent:#8DB6F7;--accent-soft:#1F2A3D;--brand:#8DB6F7;--brand-ink:#101114;--logo:#F28A3A;--red:#EF5E50;--blue:#6FA3F2;--black:#B4B4B4;--side:#131416;--rail:#101113;--dot:rgba(255,255,255,.045);--hair:#26282C}}
:root:root[data-theme="dark"]{--paper:#17181A;--sheet:#1E1F22;--grid:#26282C;--ink:#F5F6F8;--muted:#B3B7BE;--line:#30333A;
  --accent:#8DB6F7;--accent-soft:#1F2A3D;--brand:#8DB6F7;--brand-ink:#101114;--logo:#F28A3A;--red:#EF5E50;--blue:#6FA3F2;--black:#B4B4B4;--side:#131416;--rail:#101113;--dot:rgba(255,255,255,.045);--hair:#26282C}
/* «ج الحبر الأزرق» (Malek, 25 Oct, after «ب» still looked faded): the blue of his pen is the interface colour
   (selected, links, the main button); the orange is only the logo and the assistant's star. */
html body .btn.primary,html body button.btn.primary{background:var(--brand)!important;border-color:var(--brand)!important;color:var(--brand-ink)!important}
html body header #ai-fab{background:var(--sheet)!important;color:var(--logo)!important;border-color:var(--line)!important}
html body #view [aria-current="page"],html body #side .nv[aria-current="page"],html body .rl[aria-current="page"]{font-weight:600}
/* Readex Pro at 400 is thin in Arabic: base weight 500, titles 600, whiter text, lighter gray. (The dots stay: Malek likes them.) */
html body{font-weight:500}
html body #view .task .body .title,html body #side .nv,html body #view .section>h2,html body .rl{font-weight:600}
html body #view .task .meta{opacity:1!important}
html body .maincol{background-image:radial-gradient(var(--dot) 1.1px,transparent 1.4px);background-size:22px 22px}
/* steps under their task */
html body .sub-chev{all:unset;cursor:pointer;flex:none;width:22px;height:22px;display:grid;place-items:center;border-radius:6px;color:var(--muted);margin-inline-end:-4px}
html body .sub-chev:hover{background:color-mix(in srgb,var(--ink) 7%,transparent);color:var(--ink)}
html body .sub-chev:focus-visible{box-shadow:0 0 0 2px var(--accent)}
html body .sub-chev[aria-expanded="false"] .arr{transform:rotate(90deg)}
html body .task:has(.sub-chev){grid-template-columns:22px 24px minmax(0,1fr) auto}
html body .task .subs{grid-column:1/-1;margin-inline-start:34px;border:0;background:transparent;padding:0}
html body .task .subs .sub{border-bottom:1px solid var(--hair)}
html body #rail,html body #dock-empty{display:none}
/* phone: the task opens as a full page */
@media (max-width:959px){
  html body #overlay{align-items:stretch!important;padding:0!important}
  html body #overlay .editor{max-width:none!important;height:100%;max-height:none!important;border-radius:0!important;padding-top:max(16px,env(safe-area-inset-top,0px))}
  html body #overlay .editor .actions{flex-wrap:wrap;gap:8px;position:sticky;bottom:calc(-18px - env(safe-area-inset-bottom,0px));background:var(--sheet);padding:10px 0 4px;border-top:1px solid var(--line)}
  html body #overlay .editor .actions .grow{display:flex;flex-wrap:wrap;gap:6px}
  html body #overlay .editor .actions .btn{white-space:nowrap;flex:none;padding:8px 14px}
}
@media (min-width:960px){
  html body{padding:0!important}
  html body.dz .wrap{display:grid!important;grid-template-columns:56px var(--lists,0px) minmax(0,1fr) var(--dock,0px)!important;max-width:none!important;margin:0!important;padding:0!important;gap:0!important;min-height:100vh}
  html body.dz.lists-on .wrap{--lists:200px}
  html body.dz.dock-on .wrap{--dock:400px}
  html body.dz #rail{grid-column:1;display:flex;flex-direction:column;align-items:center;gap:4px;position:sticky;top:0;height:100vh;box-sizing:border-box;padding:12px 0;background:var(--rail)}
  html body.dz #side{grid-column:2!important;display:none!important}
  html body.dz.lists-on #side{display:flex!important;flex-direction:column;justify-self:stretch!important;position:sticky;top:var(--side-top,0px);height:calc(100vh - var(--side-top,0px));max-height:none!important;width:auto!important;margin:0!important;box-sizing:border-box;padding:14px 8px!important;overflow-y:auto;background:var(--side);border-radius:0}
  html body.dz #side .side-top,html body.dz #side .ng-foot{display:none!important}
  html body.dz .wrap>.maincol{grid-column:3!important;max-width:none!important;width:100%;box-sizing:border-box;padding:16px 32px 60px;min-height:100vh}
  html body.dz:not(.dock-on) .wrap>.maincol>*:not(.tabs){max-width:980px;width:100%;margin-inline:auto}
  html body.dz.v-keep .wrap>.maincol>*{max-width:1400px!important}
  /* rail */
  html body .rl{all:unset;box-sizing:border-box;cursor:pointer;width:40px;height:40px;border-radius:10px;display:grid;place-items:center;color:var(--muted)}
  html body .rl svg{width:19px;height:19px;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
  html body .rl:hover{color:var(--ink);background:color-mix(in srgb,var(--ink) 7%,transparent)}
  html body .rl[aria-current="page"]{color:var(--accent);background:var(--accent-soft)}
  html body .rl:focus-visible{box-shadow:0 0 0 2px var(--accent)}
  html body .rl-home{margin-bottom:10px}
  html body .rl-home .logo{width:28px;height:28px}
  html body .rl-gap{flex:1}
  /* lists */
  html body.dz #side .nv{min-height:34px;font-size:14px;border-radius:7px;padding-inline:10px;gap:10px}
  html body.dz #side .nv[aria-current="page"]{background:var(--accent-soft);color:var(--accent);font-weight:600}
  html body.dz #side .nh-b{display:flex;align-items:center;justify-content:space-between;width:100%;background:none;border:0;cursor:pointer;font-family:inherit;text-align:start}
  html body.dz #side .nh-b .nh-a{transition:transform .15s;opacity:.7}
  html body.dz #side .nh-b[aria-expanded="false"] .nh-a{transform:rotate(90deg)}
  html body.dz #side .nh{font-size:12px;font-weight:600;color:var(--muted);padding:12px 10px 4px}
  html body.dz #side .hash{font-weight:400;color:var(--muted);width:18px;text-align:center;display:inline-block}
  html body.dz #side .nc{font-style:normal;font-size:12.5px;color:var(--muted);background:none;margin-inline-start:auto}
  html body.dz #side .ng{display:flex;flex-direction:column;gap:1px;padding-bottom:8px;border-top:0;border-bottom:1px solid var(--line);margin-bottom:6px}
  html body.dz #side .ng:last-child{border-bottom:0}
  /* the detail panel */
  html body.dz.dock-on #dock-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;position:fixed;inset:0 auto 0 0;width:400px;color:var(--muted);font-size:14.5px;background:var(--paper);border-inline-start:1px solid var(--line);z-index:5;text-align:center;padding:24px;box-sizing:border-box}
  html body.dz.dock-on #dock-empty svg{opacity:.45}
  html body.dz.dock-on #overlay{position:fixed!important;inset:0 auto 0 0!important;width:400px;background:transparent!important;padding:0!important;display:block;z-index:30!important}
  html body.dz.dock-on #overlay[hidden]{display:none!important}
  html body.dz.dock-on #overlay .editor{max-width:none!important;width:400px;height:100vh;max-height:none!important;border-radius:0!important;box-shadow:none!important;background:var(--paper);border-inline-start:1px solid var(--line);overflow-y:auto;padding:16px 20px 24px;animation:none!important}
  html body.dz.dock-on #overlay .editor h3{font-size:13px;font-weight:500;color:var(--muted)}
  html body.dz.dock-on #overlay .editor .actions{flex-wrap:wrap;gap:8px;position:sticky;bottom:-24px;background:var(--paper);padding:12px 0 6px;margin-top:4px;border-top:1px solid var(--line)}
  html body.dz.dock-on #overlay .editor .actions .grow{display:flex;flex-wrap:wrap;gap:6px}
  html body.dz.dock-on #overlay .editor .actions .btn{min-height:36px;padding:6px 12px;font-size:13.5px;white-space:nowrap;flex:none}
  html body.dz.dock-on header #ai-fab{inset-inline-end:422px}
  html body.dz.dock-on .ai-ov .ai-panel{margin-inline-end:422px}
}
@media (min-width:1440px){
  html body.dz.dock-on .wrap{--dock:440px}
  html body.dz.dock-on #dock-empty,html body.dz.dock-on #overlay,html body.dz.dock-on #overlay .editor{width:440px}
  html body.dz.dock-on header #ai-fab{inset-inline-end:462px}
}""")
