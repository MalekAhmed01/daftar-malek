const NI={ // nav icons, 18px strokes
  today:'<svg viewBox="0 0 24 24"><rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/><circle cx="12" cy="15" r="1.6" fill="currentColor" stroke="none"/></svg>',
  clients:'<svg viewBox="0 0 24 24"><circle cx="9" cy="8.5" r="3.5"/><path d="M2.8 20c.6-3.4 3.2-5.5 6.2-5.5s5.6 2.1 6.2 5.5"/><path d="M15.5 5.3a3.3 3.3 0 0 1 0 6.4M17.6 14.8c2 .8 3.3 2.6 3.7 5.2"/></svg>',
  focus:'<svg viewBox="0 0 24 24"><circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4l2.5 2M10 2.5h4"/></svg>',
  watch:'<svg viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="3"/><path d="m10 9 5 3-5 3z"/></svg>',
  analytics:'<svg viewBox="0 0 24 24"><path d="M4 4v16h16"/><path d="M7.5 15l3.5-4 3 2.5 5-6"/></svg>',
  money:'<svg viewBox="0 0 24 24"><rect x="2.5" y="6" width="19" height="12" rx="2"/><circle cx="12" cy="12" r="2.6"/><path d="M6 9.5v.01M18 14.5v.01"/></svg>',
  countdown:'<svg viewBox="0 0 24 24"><path d="M6 3.5h12M6 20.5h12M7.5 3.5v3.2c0 2.2 4.5 3.6 4.5 5.3s-4.5 3.1-4.5 5.3v3.2M16.5 3.5v3.2c0 2.2-4.5 3.6-4.5 5.3s4.5 3.1 4.5 5.3v3.2"/></svg>',
  habits:'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M14 17.5l2.5 2.5 4.5-5"/></svg>',
  notes:'<svg viewBox="0 0 24 24"><path d="M5 3.5h10l4 4V20.5H5z"/><path d="M14.5 3.5v4.5H19M8.5 12.5h7M8.5 16h5"/></svg>',
  settings:'<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>',
  add:'<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  more:'<svg viewBox="0 0 24 24"><circle cx="5.5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="18.5" cy="12" r="1.7" fill="currentColor" stroke="none"/></svg>'};
function navKey(){if(view==="project")return "proj";if(view==="all")return areaFilter?"area:"+areaFilter:"all";if(view==="notes")return notesMode==="journal"?"journal":notesMode==="files"?"files":"notes";return view}
function goView(k){
  if(k!=="focus"){focDay="";if(focForm)focForm.day=""}   // the timer's page opens on today
  if(view==="settings")setsFlush();   // a name typed there and not left yet
  if(k==="more"){openSide();return}closeMenu(true);ibxClose();if(kmId)kClose();   // a menu does not stay over another page; an open note is saved and closed before the page changes
  if(view==="watch"){wvKeep();wvLeave()}
  if(k==="watch"||k.startsWith("watch:")){wvAt(k.slice(6));k="watch"}else wvAt(null);
  if(k!=="notes")kcShutEmpty();   // an empty new note does not wait, tied to the client it was opened for
  if(k==="habits")hbBack=0;   // the card opens on today
  if(jSaveT){clearTimeout(jSaveT);jSave()}   // typed in the journal a moment ago: save it while its box is still there
  if(k==="week"){anTab="week";k="analytics"}   // «week» is the old page of the first tab
  else if(k==="analytics"&&!routeLock)anTab="week";   // the menu opens the week tab; Back returns to the tab that was open
  if(k==="work")k=workKeys()[0]||"today";closeSide();expanded.clear();document.body.classList.remove("v-keep","v-content");
  if(k.startsWith("project:")){projId=k.slice(8);k="project"}
  if(k.startsWith("area:")){view="all";areaFilter=k.slice(5)}else if(k==="all"){view="all";areaFilter=""}
  else if(k==="notes"||k==="journal"||k==="files"){view="notes";notesMode=k==="notes"?"notes":k;try{localStorage.setItem("notesMode",notesMode)}catch(_){}if(k!=="notes")vaultBoot()}
  else view=k;
  if(view==="settings")setDraft=null;
  meetEdit=null;hbMonth="";   // a form left open elsewhere would stop the redraws; habits opens on this month
  try{localStorage.setItem("view",view);localStorage.setItem("areaFilter",areaFilter)}catch(_){}
  setTabs();renderChips&&renderChips();render();paintPomo&&paintPomo();scrollTo(0,0);
  const t=document.getElementById("view-title");if(t&&!document.activeElement?.closest?.("#side,#segs,#chips"))t.focus({preventScroll:true})}
function upDays(){const out=[];for(let i=1;i<=14;i++){const d=plusDays(i);const dow=new Date(d+"T12:00").getDay();
  const l=tasks.filter(t=>isOpen(t)&&(t.repeat?(t.repeat.days||[]).includes(dow):(t.planDate===d||(!t.planDate&&t.due===d))));if(l.length)out.push([d,l])}return out}
/* the tasks of the next two weeks, and every meeting after today, however far (#98) */
const laterMeets=()=>upcoming().filter(m=>m.date>today());
function upcomingView(){const by=new Map(upDays().map(([d,l])=>[d,{l,ms:[]}]));
  for(const m of laterMeets()){if(!by.has(m.date))by.set(m.date,{l:[],ms:[]});by.get(m.date).ms.push(m)}
  const days=[...by].sort((a,b)=>a[0]<b[0]?-1:1);
  if(!days.length)return `<div class="empty big-empty">مفيش حاجة متخططة للأيام الجاية.<br>افتح أي تاسك واختارله يوم، أو اكتب «بكره» في الخانة السريعة.</div>`;
  const t1=plusDays(1);
  return days.map(([d,{l,ms}])=>{const t=`<span class="h-t">${d===t1?"بكره":esc(fmtDay(d).split("،")[0])}<small class="h-date">${esc(fmtShort(d))}${d>plusDays(14)&&d.slice(0,4)!==today().slice(0,4)?" "+d.slice(0,4):""}</small></span>`,rows=ms.map(m=>meetRow(m)).join("");
    if(!l.length)return `<section class="section meets"><h2>${t}<small>${ms.length}</small></h2>${rows}</section>`;
    const s=section(t,sortTasks(l),{},"");return ms.length?s.replace(`<small>${l.length}</small></h2>`,()=>`<small>${l.length+ms.length}</small></h2>`+rows):s}).join("")}
function navCounts(){const open=tasks.filter(isOpen);
  return {today:dayPlan().front.length,upcoming:upDays().reduce((a,[,l])=>a+l.length,0)+laterMeets().length,all:open.filter(isTop).length,
    areas:Object.fromEntries(AREAS.map(([k])=>[k,open.filter(t=>t.area===k&&isTop(t)).length])),notes:notes.filter(n=>!n.resolved).length}}
/* #22: three places and «+» on a phone, one side list on a computer. Each place belongs to one of three groups, and the
   places of a group are switched between at the top of the page (#segs). */
const NV_DAY=["today","upcoming","all"],NV_NOTES=["notes","journal","files"];
const NV_NAME={today:"اليوم",upcoming:"القادم",all:"الكل",work:"العمل",clients:"العملاء",proj:"المشاريع",team:"الفريق",notes:"الملاحظات",journal:"اليوميات",files:"الملفات",
  focus:"التركيز",analytics:"التحليلات",watch:"المشاهدة",content:"المحتوى",habits:"العادات",money:"المالية",countdown:"العد التنازلي",settings:"الإعدادات"};
const workKeys=()=>["clients","proj",...(team.length||view==="team"?["team"]:[])].filter(k=>!mnHidden(k));
const noteKeys=()=>NV_NOTES.filter(k=>!mnHidden(k));
const navGroup=k=>NV_DAY.includes(k)||k.startsWith("area:")?"today":["clients","shared","proj","team"].includes(k)?"work":"more";
function paintSegs(cur){const box=$("#segs"),g=navGroup(cur);
  const keys=ghScreen?[]:g==="today"?NV_DAY:g==="work"&&view!=="project"?workKeys():NV_NOTES.includes(cur)?noteKeys():[];
  const on=cur.startsWith("area:")?"all":cur==="shared"?"clients":cur;
  const html=keys.map(k=>`<button type="button" data-nav="${esc(k)}" aria-pressed="${k===on}">${NV_NAME[k]}</button>`).join("");
  const had=box.contains(document.activeElement)&&document.activeElement.dataset.nav;
  box.hidden=keys.length<2;
  if(box.painted!==html){box.painted=html;box.innerHTML=html;if(had){const b=box.querySelector(`[data-nav="${had}"]`);if(b)b.focus({preventScroll:true})}}}
function paintShell(){const box=document.getElementById("side-list");if(!box)return;const c=navCounts(),cur=navKey(),desk=isDesk(),g=navGroup(cur);
  const it=(key,nav,ic,on,extra="")=>`<button type="button" class="nv" data-nav="${esc(nav)}" ${on?'aria-current="page"':""}><span class="ni">${NI[ic]}</span><span class="nn">${NV_NAME[key]}</span>${extra}</button>`;
  const work=workKeys(),nk=noteKeys(),cl=claudeNotes();
  const rows=(nk.length?it("notes",nk[0],"notes",NV_NOTES.includes(cur),cl?`<i class="nc">${cl} من Claude</i>`:""):"")+
    ["focus","analytics","watch","content","habits","money","countdown"].filter(k=>!mnHidden(k)).map(k=>it(k,k,k,cur===k)).join("");
  const main=it("today","today","today",g==="today",c.today?`<i class="nc">${c.today}</i>`:"")+(work.length?it("work",work[0],"clients",g==="work"):"")+(ibxDoc&&(work.length||ibxList().all.length)?ibxNav():"");
  const foot=it("settings","settings","settings",cur==="settings");
  const html=desk?`<div class="ng">${main}</div><div class="ng">${rows}</div><div class="ng ng-foot">${foot}</div>`:`<div class="ng">${rows}${foot}</div>`;
  if(box.painted!==html){box.painted=html;const a=document.activeElement,had=box.contains(a)&&(a.dataset.ibx?"[data-ibx]":a.dataset.nav&&`[data-nav="${a.dataset.nav}"]`);box.innerHTML=html;if(had){const b=box.querySelector(had);if(b)b.focus({preventScroll:true})}}
  if(ibxDoc)ibxTop();   // the first draw comes before 60_client_inbox.js has run
  paintSegs(cur);
  const vt=document.getElementById("view-title");if(vt){const pt=view==="project"&&tasks.find(x=>x.id===projId);
    vt.textContent=pt?pt.title:g==="today"?NV_NAME[NV_DAY.includes(cur)?cur:"all"]:g==="work"?shAlone?"العملاء المشتركون":NV_NAME.work:NV_NOTES.includes(cur)?NV_NAME.notes:(NV_NAME[cur]||"");vt.classList.toggle("long",!!pt&&pt.title.length>10);vt.tabIndex=-1}
  const tl=document.getElementById("today-label");if(tl)tl.textContent=view==="today"?fmtDay(today()):view==="all"?`${areaFilter?c.areas[areaFilter]||0:c.all} مفتوح`:"";
  const cn=document.getElementById("counts");if(cn)cn.hidden=view!=="today";
  const add=document.querySelector("#tabs .tab-add");if(add){add.title=view==="watch"?"إضافة رابط":"إضافة";add.setAttribute("aria-label",add.title)}
  document.querySelectorAll("#tabs [data-view]").forEach(b=>{const v=b.dataset.view;if(v===g)b.setAttribute("aria-current","page");else b.removeAttribute("aria-current");if(v==="work")b.hidden=!work.length});
  document.querySelectorAll("#tabs .ti").forEach(s=>{if(!s.firstChild)s.innerHTML=NI[s.dataset.ic]})}
function sideState(open){document.body.classList.toggle("side-open",open);const o=$("#side-ov");if(o)o.hidden=!open;const m=$('#tabs [data-view="more"]');if(m)m.setAttribute("aria-expanded",open)}
function openSide(){sideState(true);const f=document.querySelector("#side .nv");if(f)f.focus()}
function closeSide(){sideState(false)}
document.addEventListener("click",e=>{const n=e.target.closest("[data-nav]");if(n){e.preventDefault();e.stopPropagation();goView(n.dataset.nav);return}
  const qa=e.target.closest("[data-quickadd]");
  if(qa){e.preventDefault();e.stopPropagation();
    /* on the watch page a phone's «+» adds what that page holds */
    if(view==="watch"&&qa.classList.contains("tab-add"))wvAddOpen();else capOpen();
    return}
  const tb=e.target.closest("#tabs button");if(tb){e.preventDefault();e.stopPropagation();goView(tb.dataset.view);return}
  if(e.target.closest("#side-ov")){closeSide();return}
  if(e.target.closest("#open-settings")){e.preventDefault();e.stopPropagation();goView(view==="settings"?"today":"settings");return}},true);
document.addEventListener("keydown",e=>{if(e.key!=="Escape"||!document.body.classList.contains("side-open"))return;
  closeSide();const m=$('#tabs [data-view="more"]');if(m)m.focus({preventScroll:true})});

let menuEl=null,menuAnchor=null;
function openMenu(anchor,html,label){closeMenu(true);menuEl=document.createElement("div");menuEl.className="pop";menuEl.dir="rtl";menuEl.setAttribute("role","menu");if(label)menuEl.setAttribute("aria-label",label);
  menuEl.innerHTML=html;document.body.appendChild(menuEl);menuAnchor=anchor;anchor.setAttribute("aria-expanded","true");
  const r=anchor.getBoundingClientRect(),w=menuEl.offsetWidth,h=menuEl.offsetHeight;
  let left=r.right-w;left=Math.max(8,Math.min(left,innerWidth-8-w));let top=r.bottom+6;if(top+h>innerHeight-8)top=Math.max(8,r.top-6-h);
  menuEl.style.left=left+"px";menuEl.style.top=top+"px";const f=menuEl.querySelector('[aria-checked="true"]')||menuEl.querySelector("button,input");if(f)f.focus()}
function closeMenu(silent){if(!menuEl)return;menuEl.remove();menuEl=null;if(menuAnchor){menuAnchor.setAttribute("aria-expanded","false");if(!silent&&document.contains(menuAnchor))menuAnchor.focus({preventScroll:true})}menuAnchor=null}
document.addEventListener("click",e=>{if(!menuEl)return;if(menuEl.contains(e.target)){if(e.target.closest("button")){const m=menuEl;setTimeout(()=>{if(menuEl===m)closeMenu()},0)}return}
  if(menuAnchor&&menuAnchor.contains(e.target))return;closeMenu(true)},true);
document.addEventListener("keydown",e=>{if(!menuEl)return;if(e.key==="Escape"){e.preventDefault();e.stopPropagation();closeMenu();return}
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();const b=[...menuEl.querySelectorAll("button")];const i=b.indexOf(document.activeElement);b[(i+(e.key==="ArrowDown"?1:-1)+b.length)%b.length].focus()}},true);
addEventListener("resize",()=>{if(!wvTyping)closeMenu(true)});   // a menu opened while writing puts the keyboard away, and that is a new size in some browsers
addEventListener("scroll",()=>{if(menuEl&&!menuEl.contains(focusEl()))closeMenu(true)},true);
const mi=(attrs,label,{checked,dot,hint}={})=>`<button type="button" role="menuitemradio" aria-checked="${!!checked}" ${attrs}>${dot?`<i class="pdot ${dot}"></i>`:""}<span>${label}</span>${hint?`<small>${hint}</small>`:""}${checked?'<b class="ck" aria-hidden="true">✓</b>':""}</button>`;

const PRI_N={red:"مهم جداً",blue:"أقل أهمية",black:"ممكن يتأجل"};
let qaAreaSel="", qaDaySel=null, qaCtx="";
let qaPicked=false;   // the day was chosen from the button, not filled in by the page
const DAYW=[["الحد","الأحد"],["الاتنين","الإثنين","الاثنين"],["التلات","الثلاثاء","التلاتاء"],["الأربع","الأربعاء","الاربع","الاربعاء"],["الخميس"],["الجمعة","الجمعه"],["السبت"]];
function qaParseDay(s,now){const W="(^|\\s)(%s)(?=[\\s،,.:؟?!！]|$)[،,.:؟?]*";
  now=now||new Date(today()+"T12:00");
  const plusDays=n=>ymd(new Date(now.getFullYear(),now.getMonth(),now.getDate()+n)),today0=plusDays(0);
  const tryW=(re,day)=>{const r=new RegExp(W.replace("%s",re));if(r.test(s)){return [day,s.replace(r," ").replace(/\s+/g," ").trim()]}return null};
  const ar=()=>{const w=arDayWord(s);return w&&[plusDays(w[0]),w[1]]};
  const written=()=>{const w=arDate(s,now);return w&&w.day?[ymd(w.day),showNum(w.rest)]:null};
  return tryW("بعد بكره|بعد بكرة",plusDays(2))||tryW("بكره|بكرة|بكرا",plusDays(1))||tryW("النهارده|النهاردة",today0)||ar()||written()||
    DAYW.reduce((acc,names,dow)=>acc||tryW("(?:يوم )?(?:"+names.join("|")+")(?! (?:اللي فات|الماضي|السابق))",(()=>{for(let i=1;i<=7;i++){const d=plusDays(i);if(new Date(d+"T12:00").getDay()===dow)return d}})()),null)||[null,s]}
/* What the quick boxes read in a title (#37): the day, a deadline («قبل الخميس»), and the title without them.
   unread: the words are a date but not one we can place, so the task gets no day and the page says so. */
function qaDates(s,now){
  now=now||new Date(today()+"T12:00");
  let due="",rest=s;
  const b=s.match(/(^|\s)قبل\s+/);
  if(b){
    // the longest words right after «قبل» that are nothing but a date
    const tail=s.slice(b.index+b[0].length).trim().split(/\s+/),head=s.slice(0,b.index).trim(),t0=ymd(now);
    for(let k=Math.min(tail.length,6);k&&!due;k--){
      const words=tail.slice(0,k).join(" "),[d,left]=qaParseDay(words,now),after=tail.slice(k).join(" ");
      const stop=/^ل?يوم [\d٠-٩]+$/.test(words)?NOT_A_DAY:/^(اللي فات|الماضي|السابق)(?=\s|$)/;
      if(d&&d>t0&&!left&&(head||after)&&!stop.test(after)){due=d;rest=(head+" "+after).trim()}}}
  const [day,title]=qaParseDay(rest,now);
  const w=day||due?null:meetDate(rest,now);
  return {day:day||"",due,rest:day&&title?title:rest,unread:!!(w&&w.bad)}}
/* the day the new task gets: the one written, the one chosen in the box, or none when a date was written but not read */
const qaDayFor=(r,chosen,picked)=>r.day||(r.unread&&!picked?"":chosen);
/* the line under the box about a deadline or a date that was not read */
const qaNote=(r,picked)=>r.due?`<b>الموعد النهائي:</b> <span>${esc(fmtDay(r.due))}</span>`:
  r.unread?`<span>لم نفهم التاريخ، ${picked?"وسيبقى اليوم الذي اخترته":"فستُحفظ المهمة بدون يوم. اختر اليوم من الزر"}.</span>`:"";
function qaDefaults(){const k=navKey()+"|"+today();if(qaCtx===k)return;qaCtx=k;
  qaDaySel=qaDayDefault();qaPicked=false;qaAreaSel=qaAreaDefault()}
/* where I am decides the day and the section: today's box and the «+» sheet (#121) share this */
const qaDayDefault=()=>view==="today"?today():view==="upcoming"?plusDays(1):"";
function qaAreaDefault(){let a="work";try{a=localStorage.getItem("qaArea")||"work"}catch(_){}
  return view==="all"&&areaFilter?areaFilter:(AREA[a]?a:"work")}
function quickAdd2(){qaDefaults();const read=qaDates(qaState.t||"");const day=qaDayFor(read,qaDaySel,qaPicked);const bang=qaBang(qaState.t||"");const pri=bang?"red":qaPick;
  return `<form class="qa2" id="quick-add" autocomplete="off">
    <span class="qa-plus" aria-hidden="true">+</span>
    <input id="qa-title" maxlength="160" placeholder="ضيف تاسك… مثلاً: تسليم فيديو فيا بكره !" aria-label="تاسك جديد" value="${esc(qaState.t)}">
    <select id="qa-area" hidden aria-hidden="true" tabindex="-1">${AREAS.map(([k,n])=>`<option value="${esc(k)}" ${k===qaAreaSel?"selected":""}>${esc(n)}</option>`).join("")}</select>
    <div class="qa-tools">
      <button type="button" class="qa-t qa-pri p-${pri}" id="qa-pri" aria-haspopup="menu" aria-expanded="false" aria-label="اللون: ${PRI_N[pri]}" title="اللون: ${PRI_N[pri]}"><i class="pdot p-${pri}"></i></button>
      <button type="button" class="qa-t" id="qa-areabtn" aria-haspopup="menu" aria-expanded="false" title="القسم"><span class="qa-hash">#</span><span id="qa-arealbl">${esc(AREA[qaAreaSel]||"")}</span></button>${qaKindAdding?`<input id="qa-kindnew" class="qa-kindnew" maxlength="24" placeholder="اسم النوع" aria-label="اسم النوع الجديد">`:`<button type="button" class="qa-t" id="qa-kindbtn" aria-haspopup="menu" aria-expanded="false" title="النوع"><span id="qa-kindlbl">${esc(qaKindName()||"النوع")}</span></button>`}
      <button type="button" class="qa-t ${day?"on":""}" id="qa-daybtn" aria-haspopup="menu" aria-expanded="false" title="اليوم"><span id="qa-daylbl">${esc(dayLabel(day))}</span></button>
      <button type="button" class="qa-t qa-more" data-qamore="1" aria-label="افتحه بكل التفاصيل" title="بكل التفاصيل"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M14 4h6v6M20 4l-8 8M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg></button>
      <button class="btn${meetEdit?"":" primary"} qa-go" type="submit">أضف</button></div>
  </form><div class="qa-meet" id="qa-meet" ${meetPreview()?"":"hidden"}>${meetPreview()}</div>`}
function paintQa(){const inp=$("#qa-title");if(!inp)return;const s=inp.value;const read=qaDates(s),pd=read.day;const day=qaDayFor(read,qaDaySel,qaPicked);const pri=qaBang(s)?"red":qaPick;
  const pb=$("#qa-pri");if(pb){pb.className="qa-t qa-pri p-"+pri;pb.innerHTML=`<i class="pdot p-${pri}"></i>`;pb.setAttribute("aria-label","اللون: "+PRI_N[pri]);pb.title="اللون: "+PRI_N[pri]}
  const dl=$("#qa-daylbl");if(dl){dl.textContent=dayLabel(day);dl.parentElement.classList.toggle("on",!!day);dl.parentElement.classList.toggle("auto",!!pd)}
  const al=$("#qa-arealbl");if(al)al.textContent=AREA[qaAreaSel]||"";const kl=$("#qa-kindlbl");if(kl)kl.textContent=qaKindName()||"النوع";const sel=$("#qa-area");if(sel)sel.value=qaAreaSel;
  const f=$("#quick-add");if(f)f.classList.toggle("has-text",!!s.trim())}
document.addEventListener("input",e=>{if(e.target.id==="qa-title")paintQa()});
document.addEventListener("click",e=>{
  const pb=e.target.closest("#qa-pri");if(pb){e.stopImmediatePropagation();openMenu(pb,["red","blue","black"].map(p=>mi(`data-qapri="${p}"`,PRI_N[p],{checked:qaPick===p,dot:"p-"+p})).join(""),"اللون");return}
  const ab=e.target.closest("#qa-areabtn");if(ab){openMenu(ab,AREAS.map(([k,n])=>mi(`data-qaarea="${esc(k)}"`,esc(n),{checked:qaAreaSel===k})).join(""),"القسم");return}
  const db=e.target.closest("#qa-daybtn");if(db){const opts=[[today(),"النهارده"]];
    for(let i=3;i<=7;i++){const d=plusDays(i);if(new Date(d+"T12:00").getDay()===6){opts.push([d,"السبت الجاي"]);break}}
    openMenu(db,opts.map(([d,n])=>mi(`data-qaday="${d}"`,n,{checked:qaDaySel===d,hint:esc(fmtShort(d))})).join("")+mi('data-qaday=""',"من غير يوم",{checked:!qaDaySel})+
      `<label class="pop-date">يوم تاني<input type="date" id="qa-date-in" min="${today()}" value="${qaDaySel&&qaDaySel>today()?qaDaySel:""}"></label>`,"اليوم");return}
  const p=e.target.closest("[data-qapri]");if(p){qaPick=p.dataset.qapri;paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}
  const a=e.target.closest("[data-qaarea]");if(a){qaAreaSel=a.dataset.qaarea;qaKindSel="";try{localStorage.setItem("qaArea",qaAreaSel)}catch(_){}paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}
  const d=e.target.closest("[data-qaday]");if(d){qaDaySel=d.dataset.qaday;qaPicked=true;paintQa();qaMeetLine();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}},true);
document.addEventListener("change",e=>{if(e.target.id==="qa-date-in"&&e.target.value){qaDaySel=e.target.value;qaPicked=true;paintQa();qaMeetLine();closeMenu(true);const i=$("#qa-title");if(i)i.focus()}});

