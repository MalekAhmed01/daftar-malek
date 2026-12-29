function projBlock(t){const p=projProg(t),pct=p.n?Math.round(p.d/p.n*100):0,shut=!folded.has("pjo:"+t.id);let inner="";
  if(!shut){
    if(t.book){const b=t.book,on=t.planDate===today();
      inner=`<form class="bk-log pj-in" data-bklog="${esc(t.id)}"><label for="bk-page-${esc(t.id)}">وصلت لصفحة</label><input id="bk-page-${esc(t.id)}" type="number" min="0" max="${b.total||5000}" value="${b.page||""}" placeholder="${b.page||0}" inputmode="numeric"><span class="bk-of">من ${b.total||0}</span><button class="btn" type="submit">سجّل</button><button type="button" class="c-today ${on?"on":""}" data-plan="${esc(t.id)}" data-plan-on="${on?1:0}" aria-pressed="${on}">${on?"✓ النهارده":"+ النهارده"}</button></form>`}
    else if(t.course){const all=[];(t.course.chapters||[]).forEach(ch=>(ch.lessons||[]).forEach(l=>{if(!l.done)all.push([ch,l])}));
      inner=all.length?`<div class="pj-les">${all.slice(0,4).map(([ch,l],i)=>`<div class="c-lw"><button type="button" class="c-l ${i===0?"nx":""}" data-les="${esc(t.id)}|${esc(ch.id)}|${esc(l.id)}" aria-pressed="false"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span></button>${lesTodayBtn(t,ch,l)}</div>`).join("")}</div>${all.length>4?`<button type="button" class="h-link pj-more" data-nav="project:${esc(t.id)}">كمان ${all.length-4} ›</button>`:""}`
        :`<div class="empty">${p.n?"كل الدروس خلصت.":"لسه مفيش دروس."} <button type="button" class="h-link" data-nav="project:${esc(t.id)}">افتح الكورس</button></div>`}
    else{const open=sortTasks(subsOf(t.id).filter(x=>x.status!=="done"));
      const fresh=Date.now()-120000,shown=open.filter((x,i)=>i<6||(x.createdAt||0)>fresh);
      inner=shown.map(s=>row(s,{timer:true,inProj:true,noArea:true})).join("")+(open.length>shown.length?`<button type="button" class="h-link pj-more" data-nav="project:${esc(t.id)}">كمان ${open.length-shown.length} ›</button>`:"")+
        `<form class="inline pj-add pj-in" data-addsub="${esc(t.id)}"><input id="addsub-${esc(t.id)}" maxlength="160" placeholder="خطوة جديدة في «${esc(clip(t.title,30))}»" aria-label="خطوة جديدة"><button class="btn" type="submit">أضف</button></form>`}}
  return `<div class="pj-blk ${shut?"shut":""}"><div class="pj-bh"><button type="button" class="fold" data-fold="pjo:${esc(t.id)}" aria-expanded="${!shut}">${ARR}<span class="pj-t" dir="auto">${esc(t.title)}</span></button>
      <span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span>${pjCardMeta(t)}${shut&&p.next?`<span class="pj-next pj-nx1"><i>الجاي:</i> <bdi>${esc(clip(p.next,50))}</bdi></span>`:""}<button type="button" class="h-link pj-go" data-nav="project:${esc(t.id)}" aria-label="افتح ${esc(t.title)}">افتح ›</button></div>
    ${p.n?`<span class="pj-bar"><i style="width:${pct}%"></i></span>`:""}${inner}</div>`}
const ROUTES={today:"today",upcoming:"upcoming",all:"all",clients:"clients",team:"team",proj:"projects",focus:"focus",week:"week",analytics:"analytics",watch:"watch",notes:"notes",content:"content",journal:"journal",files:"files",habits:"habits",money:"money",countdown:"countdown",settings:"settings",shared:"shared"};
/* the shared clients (44_shared.js): the token of an invite link that was opened (#/invite/…), and whether the page shows only them, with no notebook */
let shInvite="",shAlone=false,shClient="";   // shClient: the shared client that is open (45_shared_client.js)
function routeKey(){if(view==="shared"&&shInvite)return "invite/"+shInvite;if(view==="shared"&&shClient)return "shared/"+shClient;if(view==="project")return "project/"+projId;if(view==="watch")return wvRoute();if(view==="all"&&areaFilter)return "area/"+areaFilter;
  if(view==="notes")return notesMode==="notes"?"notes":notesMode;return ROUTES[view]||view}
function keyFromHash(h){const p=(h||"").replace(/^#\/?/,"").split("/").filter(Boolean).map(x=>{try{return decodeURIComponent(x)}catch(_){return x}});if(!p.length)return null;
  if(p[0]==="invite"&&p[1]){const t=p[1].slice(0,100);if(!shS||shS.used!==t)shInvite=t;shClient="";return "shared"}shClient=p[0]==="shared"&&p[1]?p[1].slice(0,60):"";if(shAlone)return "shared";
  if(p[0]==="area"&&p[1])return AREA[p[1]]?"area:"+p[1]:null;if(p[0]==="project"&&p[1])return "project:"+p[1];if(p[0]==="projects")return "proj";if(p[0]==="watch"&&p[2]&&(p[1]==="item"||p[1]==="list"))return "watch:"+p.slice(1,4).join("/");
  return ROUTES[p[0]]&&p[0]!=="proj"?p[0]:null}
let routeLock=false;
const ovStep=()=>!!(history.state&&history.state.ov);
function routeSync(push){const h="#/"+routeKey().split("/").map(encodeURIComponent).join("/");
  /* from: the page this one was opened from. A window's own step (below) is taken by the page that was opened from it: closing it then has no step to take back */
  const st={v:1,from:push?location.hash:(history.state||{}).from};
  if(location.hash!==h){try{push&&!ovStep()?history.pushState(st,"",h):history.replaceState(st,"",h)}catch(_){}}
  /* a page is drawn after the browser would have put the scroll back, so the app does that itself */
  try{history.scrollRestoration="manual"}catch(_){}
  routeLast=routeKey();routeTitle()}
function routeTitle(){
  const t=document.getElementById("view-title");if(t)t.classList.toggle("longer",t.textContent.length>45);   // smaller on a phone (#148)
  if(t&&t.textContent){const n=(view==="watch"&&wvPageName()||t.textContent)+" · "+(((typeof appName!=="undefined"&&appName)||"").trim()||APP_DEFAULT);if(document.title!==n)document.title=n}}
/* where each page was left, for «back» (the watch page keeps its own, wvKept). routeLast: the page on screen, as last written in the address:
   on «back» the address has already changed things by the time the page is left (keyFromHash) */
const routeY={};let routeLast="";
function routeLeft(){routeY[routeLast||routeKey()]=scrollY}
/* a reload keeps the place by the browser's own doing, as it did */
addEventListener("pagehide",()=>{try{history.scrollRestoration=view==="watch"?"manual":"auto"}catch(_){}});
addEventListener("pageshow",()=>{try{history.scrollRestoration="manual"}catch(_){}});
{const _go=goView;goView=function(k){routeLeft();_go(k);if(!routeLock&&k!=="more")routeSync(true)}}
/* a menu and the phone's sections sheet take a step of «back» too, so that it closes them and nothing else */
const ovSmall=()=>!!(menuEl||hdMenuEl||document.body.classList.contains("side-open"));
/* after a window closes, the cursor goes back to what had it. ovLast is followed outside windows and menus; a press on plain text forgets it */
let ovLast=null,ovFrom=null;
const ovOut=el=>el&&el.closest&&!el.closest(OVS.join()+",.pop,#hd-menu");
addEventListener("focusin",e=>{if(ovOut(e.target))ovLast=e.target},true);
addEventListener("pointerdown",e=>{if(ovOut(e.target))ovLast=e.target.closest("button,a,input,textarea,select,[tabindex]")},true);
function ovReturn(from){
  if(!from||from.key!==routeKey()||document.activeElement!==document.body)return;
  let el=from.el;
  if(!el.isConnected){   // drawn again: the same id, or the same data-… with the same value
    const d=el.id?"#"+CSS.escape(el.id):[...el.attributes].filter(a=>a.name.startsWith("data-")).map(a=>`[${a.name}="${CSS.escape(a.value)}"]`).join("");
    // a task's title has no name of its own: its row has
    const own=!d&&el.closest("[data-edit]");
    el=d?document.querySelector(el.tagName+d):own&&document.querySelector(`#view [data-edit="${CSS.escape(own.dataset.edit)}"] .title`)}
  if(el&&el.getClientRects().length)el.focus({preventScroll:true})}
// windows (task, note, search, labels, paper) take one step of «back» on the phone
const OVS=["#overlay","#kmodal","#search-ov","#paper-ov","#klab","#bkread","#cap-back","#ct-ov","#ct-arch","#wv-ov","#ldov","#ldimp","#ibx"];let ovDepth=0,ovIgnore=0;
const ovOpen=()=>OVS.some(s=>{const e=document.querySelector(s);return e&&!e.hidden&&!(s==="#kmodal"&&document.body.classList.contains("k-docked"))});   // a note beside the list is not a window
/* the windows that «Escape» left open */
function ovShut(){OVS.forEach(s=>{const e=document.querySelector(s);if(e&&!e.hidden&&s!=="#overlay"&&s!=="#kmodal"&&s!=="#bkread"&&s!=="#ct-ov")e.hidden=true});if(!$("#overlay").hidden&&typeof closeEditor==="function")closeEditor();if(!$("#kmodal").hidden&&!document.body.classList.contains("k-docked")&&typeof kClose==="function")kClose();if(!$("#bkread").hidden)bkClose()}
new MutationObserver(()=>{const o=ovOpen();
  if(o&&!ovFrom&&ovLast)ovFrom={el:ovLast,key:routeKey()};
  else if(!o&&ovFrom){const from=ovFrom;ovFrom=null;setTimeout(()=>{if(!ovOpen())ovReturn(from)},60)}
  const any=o||ovSmall();
  if(any&&!(ovDepth&&ovStep())){ovDepth=1;try{history.pushState({ov:1},"",location.hash)}catch(_){}}
  else if(!any&&ovDepth){ovDepth=0;if(!ovStep())return;ovIgnore++;try{history.back()}catch(_){ovIgnore--}}}).observe(document.body,{subtree:true,attributes:true,attributeFilter:["hidden"],childList:true});   // childList: menus are added and removed
addEventListener("popstate",()=>{if(ovIgnore){ovIgnore--;return}
  /* a menu or the sheet closes alone. A window under it stays, and the watcher above gives it its step again */
  if(ovDepth&&ovSmall()){ovDepth=0;closeMenu();closeHdMenu();closeSide();return}
  if(ovDepth&&ovOpen()){ovDepth=0;document.dispatchEvent(new KeyboardEvent("keydown",{key:"Escape",bubbles:true,cancelable:true}));
    setTimeout(()=>{ovShut();
      /* only a menu inside the window closed: it still takes one «back» */
      if(!ovDepth&&ovOpen()){ovDepth=1;try{history.pushState({ov:1},"",location.hash)}catch(_){}}},0);return}
  const k=keyFromHash(location.hash);if(!k){routeSync(false);return}
  if(wvOutOfFull(k))return;
  routeLock=true;try{goView(k)}finally{routeLock=false}routeSync(false);scrollTo(0,(view==="watch"?(wvKept[wvRoute()]||{}).y:routeY[routeKey()])||0)});
{const _g=goView;let t=0;goView=function(k){document.body.classList.add("v-enter");clearTimeout(t);t=setTimeout(()=>document.body.classList.remove("v-enter"),450);_g(k)}}
document.body.classList.add("v-enter");setTimeout(()=>document.body.classList.remove("v-enter"),900);
const TASKV=k=>["today","upcoming","all","clients","team","proj"].includes(k)||String(k).startsWith("area:");
/* a new key: «listsHidden» left the icon strip on screen, this one leaves no menu, so an old choice must not carry over (#22) */
let listsHidden=false;try{listsHidden=localStorage.getItem("sideHidden")==="1"}catch(_){}
function paintShell2(){const desk=isDesk();const cur=navKey();
  document.body.classList.toggle("dz",desk);
  if(!desk||shAlone){   // shAlone: someone with no notebook has no menu (44_shared.js)
    document.body.classList.remove("lists-on","dock-on");if(shAlone)document.body.classList.remove("dock-off");return}
  const task=TASKV(cur)&&view!=="project";
  document.body.classList.toggle("lists-on",!listsHidden);
  ibxTop();
  const m=document.querySelector("[data-sidewide]");if(m)m.setAttribute("aria-expanded",String(!listsHidden));
  document.body.classList.toggle("dock-on",task&&!dockHidden&&matchMedia("(min-width:1280px)").matches);
  document.body.classList.toggle("dock-off",task&&dockHidden&&matchMedia("(min-width:1280px)").matches)}
{const _p=paintShell;paintShell=function(){_p();paintShell2()}}
addEventListener("resize",()=>{try{paintShell2()}catch(_){}});
document.addEventListener("click",e=>{
  const w=e.target.closest("[data-sidewide]");if(w&&isDesk()){e.stopImmediatePropagation();listsHidden=!listsHidden;try{localStorage.setItem("sideHidden",listsHidden?"1":"0")}catch(_){}paintShell2();return}
  if(e.target.closest("[data-aiopen]")){e.preventDefault();openAi();return}},true);
// the detail panel: switching to another task saves the open one first
let edDirty=false;
document.addEventListener("input",e=>{if(e.target.closest&&e.target.closest("#editor")&&e.target.id!=="ed-subin")edDirty=true});
document.addEventListener("change",e=>{if(e.target.closest&&e.target.closest("#editor")&&e.target.id!=="ed-subin")edDirty=true});
document.addEventListener("submit",e=>{if(e.target.id==="editor")edDirty=false},true);
{const _o=openEditor;openEditor=function(t){
  if(document.body.classList.contains("dock-on")&&!$("#overlay").hidden&&edDirty&&$("#f-title").value.trim()&&!(t&&editing&&t.id===editing.id)){
    const f=$("#editor");edDirty=false;try{f.requestSubmit()}catch(_){}
    setTimeout(()=>{_o(t);edDirty=false},60);return}
  _o(t);edDirty=false}}
const inPick=t=>inToday(t)||tasks.some(s=>s.parentId===t.id&&s.status!=="done"&&inToday(s));
let edQuiet=false,edT=null;
function edSave(now){clearTimeout(edT);edT=null;if(!editing||!$("#f-title").value.trim())return;
  const id=editing.id,go=()=>{edT=null;if(!editing||editing.id!==id||$("#overlay").hidden)return;
    /* the client is being changed: the empty box between the two names is not «no client» */
    const c=$("#f-client");if(!now&&editing.client&&!c.value.trim()&&document.activeElement===c){edT=setTimeout(go,600);return}
    edQuiet=true;try{$("#editor").requestSubmit()}catch(_){edQuiet=false}};
  if(now)go();else edT=setTimeout(go,600)}
function edFlush(){if(edT){clearTimeout(edT);edT=null;if(editing&&!$("#overlay").hidden&&$("#f-title").value.trim()){edQuiet=true;try{$("#editor").requestSubmit()}catch(_){edQuiet=false}}}}
const edDay=d=>{try{return new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"})}catch(_){return d}};
function edGrow(){const a=$("#f-notes");if(!a)return;a.style.height="auto";a.style.height=Math.min(a.scrollHeight+2,420)+"px"}
function paintEd(sync){const t=editing&&tasks.find(x=>x.id===editing.id);const ed=$("#editor");if(!ed)return;
  ed.classList.toggle("ed-new",!t);
  const par=t&&parentOf(t),done=!!t&&t.status==="done";
  const pk=edPri==="red"?"red":edPri==="black"?"black":"blue";
  const b=$("#ed-done");b.hidden=!t;
  if(t){b.dataset.toggle=t.id;b.className="ed-check p-"+pk+(done?" is-done":"");b.textContent=done?"✓":"";b.setAttribute("aria-label",(done?"رجّعه مفتوح":"خلص")+": "+t.title)}
  $("#ed-flag").className="ed-ic ed-flag p-"+pk;$("#ed-flag").setAttribute("aria-label","الأولوية: "+PRI_N[pk]);
  $("#ed-pripop").innerHTML=PRI.map(([k,n])=>`<button type="button" data-edpri="${esc(k)}" aria-pressed="${k===pk}" class="p-${esc(k)}">${'<svg width=\"16\" height=\"16\" viewBox=\"0 0 24 24\" aria-hidden=\"true\" fill=\"currentColor\"><path d=\"M5 21V4h11l-1.5 4L16 12H7v9z\"/></svg>'}<span>${n}</span>${k===pk?"✓":""}</button>`).join("");
  const due=$("#f-due").value;$("#ed-due-t").textContent=due?"ديدلاين "+edDay(due):"ديدلاين";$("#ed-due").classList.toggle("on",!!due);
  $("#ed-due").classList.toggle("late",!!due&&!done&&due<today());$("#ed-due-x").hidden=!due;
  if(sync&&!edT&&t){$("#f-today").checked=onDay(t);$("#f-today").dataset.was=$("#f-today").checked?"1":"";$("#f-done").value=done?(t.doneDate||""):"";$("#f-done").dataset.was=$("#f-done").value;$("#done-field").hidden=!done;paintDoneSum()}
  {const n=t&&!done?ndCount(t):0,c=$("#ed-count");c.hidden=!n;
    c.textContent=!n?"":needsDay(t)?"تحتاج إلى موعد":n===1?"تأجلت مرة":n===2?"تأجلت مرتين":"تأجلت "+n+" مرات"}
  const on=$("#f-today").checked;{const pd=t&&!t.repeat&&!edT?t.planDate:"";const fut=!on&&pd&&pd>today();
  $("#ed-today").setAttribute("aria-pressed",on||!!fut);$("#ed-today").textContent=on?"✓ النهارده":fut?"✓ "+dayLabel(pd):t&&!t.repeat?"اختار يوم":"النهارده";
  if(t&&!t.repeat){$("#ed-today").setAttribute("aria-haspopup","menu")}else $("#ed-today").removeAttribute("aria-haspopup")}$("#ed-today").hidden=done;
  const an=(AREAS.find(a=>a[0]===(t?t.area:$("#f-area").value))||[])[1]||"";
  $("#ed-crumb").textContent=t?(par?"↳ "+par.title+" ›":[an,t.client].filter(Boolean).join(" › ")):"";
  {const _c=$("#ed-crumb");if(t&&par){_c.dataset.crumb=par.id;_c.setAttribute("role","link");_c.tabIndex=0}else{delete _c.dataset.crumb;_c.removeAttribute("role");_c.removeAttribute("tabindex")}}
  const subs=t&&!par?subsOf(t.id):[];const box=$("#ed-sublist");
  if(!t||par||t.repeat||t.repeatOf||((t.course||t.book)&&!subs.length)){box.hidden=true;box.innerHTML="";box.dataset.of=""}else{box.hidden=false;const nd=subs.filter(s=>s.status==="done").length;
    const keep=document.activeElement&&document.activeElement.id==="ed-subin",old=$("#ed-subin"),kv=old&&box.dataset.of===t.id?old.value:"";box.dataset.of=t.id;
    box.innerHTML=(subs.length?`<div class="ed-sh"><b>التسكات الفرعية</b><span>${nd}/${subs.length}</span></div>`:"")+
      subs.map(s=>{const sd=s.status==="done",sk=PRI_KEY(s);return `<div class="ed-sub ${sd?"is-done":""}"><button type="button" class="ed-check sm p-${sk} ${sd?"is-done":""}" data-toggle="${esc(s.id)}" aria-label="${sd?"رجّعه مفتوح":"خلص"}: ${esc(s.title)}">${sd?"✓":""}</button><button type="button" class="ed-st" dir="auto" data-edopen="${esc(s.id)}">${esc(s.title)}</button></div>`}).join("")+
      `<div class="ed-sadd"><span aria-hidden="true">+</span><input id="ed-subin" maxlength="160" placeholder="تاسك فرعي" aria-label="تاسك فرعي جديد" enterkeyhint="done"></div>`;
    {const i=$("#ed-subin");i.value=kv;if(keep)i.focus()}}
  const m=t?focusOf(t):0;$("#ed-pomo-t").textContent="ابدأ التايمر"+(m?" · "+fmtMin(m)+" اتسجلت":"");
  $("#ed-made").textContent=t&&t.createdAt?"اتضاف يوم "+new Date(t.createdAt).toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"}):"";
  const more=!t||edMoreOpen;$("#ed-more").hidden=!more;ed.classList.toggle("more-open",!!t&&more);$("#ed-more-b").setAttribute("aria-expanded",more);$("#ed-more-b").hidden=!t;
  edGrow()}
// 1 Nov (Malek): the details behind ⋯ show open from the start; ⋯ hides them and the choice is remembered
let edMoreOpen=true;try{edMoreOpen=localStorage.getItem("edMore")!=="0"}catch(_){}
{const _o=openEditor;openEditor=function(t){
  if(editing&&!$("#overlay").hidden&&!(t&&t.id===editing.id)){edSubKeep();edFlush()}
  clearTimeout(edT);edT=null;$("#ed-pripop").hidden=true;$("#ed-flag").setAttribute("aria-expanded","false");_o(t);paintEd();
  if(t){setTimeout(()=>{const a=document.activeElement;if(a&&(a.id==="f-title"||a===document.body)&&!$("#overlay").hidden){const ed=$("#editor");ed.tabIndex=-1;ed.focus({preventScroll:true})}},40)}}}
/* a sub-step that is still in its box counts, as an item of a list does */
function edSubKeep(){const i=$("#ed-subin"),v=i&&!$("#overlay").hidden&&editing?i.value.trim():"";if(!v||movedOn())return;i.value="";edAddSub(v)}
{const _c=closeEditor;closeEditor=function(...a){if(!a[0])edSubKeep();edFlush();return _c(...a)}}
{const _r=render;render=function(){_r.apply(this,arguments);if(editing&&!$("#overlay").hidden)try{paintEd(true)}catch(_){}}}
async function edAddSub(title){const p=editing&&tasks.find(x=>x.id===editing.id);if(!p||!title)return;
  const ses=edSes;
  const run=(async()=>{
    const id="t"+sid(),was=undoOf(p.id);
    const saved=await write(id,{title,area:p.area,kind:p.kind||"",pri:p.pri||"blue",client:p.client||"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,parentId:p.id},true);
    if(!saved){if(ses)ses.failed=true;return}
    if(p.status==="done"){
      const ok=await applyDone(p,false);
      if(!ok&&ses)ses.failed=true;
      const fn=undoAdd(id,was());
      edRec(ses,fn);
      if(ok)toast("التاسك الأساسي رجع مفتوح",async()=>{await fn();if(ses)ses.undos=ses.undos.filter(x=>x!==fn)},id);
    }else edRec(ses,undoAdd(id));
    render()})();
  edWrite=Promise.allSettled([edWrite,run]);
  return run}
document.addEventListener("input",e=>{if(!e.target.closest||!e.target.closest("#editor")||e.target.id==="ed-subin")return;if(e.target.id==="f-notes")edGrow();if(editing)edSave(false)});
document.addEventListener("change",e=>{if(!e.target.closest||!e.target.closest("#editor")||e.target.id==="ed-subin")return;if(e.target.id==="f-due")paintEd();if(editing)edSave(e.target.tagName!=="TEXTAREA"&&(e.target.tagName!=="INPUT"||e.target.type!=="text"))});
document.addEventListener("keydown",e=>{if(e.target.id==="ed-subin"&&e.key==="Enter"){e.preventDefault();const v=e.target.value.trim();if(!v)return;if(movedOn()){movedSay();return}e.target.value="";edAddSub(v)}
  else if(e.target.id==="f-title"&&e.key==="Enter"&&editing){e.preventDefault();edSave(true);e.target.blur()}});
document.addEventListener("click",e=>{
  if(e.target.closest("#ed-close")){closeEditor();return}
  if(e.target.closest("#ed-due-b")){const i=$("#f-due");if(pkOpen(i))return;try{i.showPicker()}catch(_){i.focus()}return}
  if(e.target.closest("#ed-due-x")){$("#f-due").value="";paintEd();if(editing)edSave(true);return}
  if(e.target.closest("#ed-today")&&editing&&!editing.repeat){edDayMenu($("#ed-today"),editing.id);return}
  if(e.target.closest("#ed-today")){const c=$("#f-today");c.checked=!c.checked;paintEd();if(editing)edSave(true);return}
  const fl=e.target.closest("#ed-flag");if(fl){const p=$("#ed-pripop");p.hidden=!p.hidden;fl.setAttribute("aria-expanded",!p.hidden);if(!p.hidden){const s=p.querySelector('[aria-pressed="true"]');if(s)s.focus()}return}
  const pr=e.target.closest("[data-edpri]");if(pr){edPri=pr.dataset.edpri;paintPri();$("#ed-pripop").hidden=true;$("#ed-flag").setAttribute("aria-expanded","false");paintEd();if(editing)edSave(true);return}
  if(!e.target.closest("#ed-pripop")&&!$("#ed-pripop").hidden){$("#ed-pripop").hidden=true;$("#ed-flag").setAttribute("aria-expanded","false")}
  if(e.target.closest("#ed-more-b")){edMoreOpen=!edMoreOpen;try{localStorage.setItem("edMore",edMoreOpen?"1":"0")}catch(_){}paintEd();return}
  const so=e.target.closest("[data-edopen]");if(so){const s=tasks.find(x=>x.id===so.dataset.edopen);if(s){edSubKeep();edFlush();openEditor(s)}return}
  if(e.target.closest("#f-pri [data-p]")||e.target.closest("#f-rep button")){setTimeout(()=>{paintEd();if(editing)edSave(true)},0)}
  if(e.target.closest("#ed-delete"))edFlush()},true);   // the last words are saved: the delete may not be confirmed, and the copy in the bin has them
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("#ed-pripop").hidden){e.stopImmediatePropagation();$("#ed-pripop").hidden=true;$("#ed-flag").setAttribute("aria-expanded","false");$("#ed-flag").focus()}},true);
const LONG_AT=6;let moreOpen=new Set();
function listRows(key,list,opts){
  const rows=l=>l.map(t=>row(t,opts)).join("");
  if(!(opts&&opts.noArea)||list.length<=LONG_AT+1)return rows(list);
  if(moreOpen.has(key))return rows(list)+`<button type="button" class="h-link more-l" data-more="${esc(key)}" aria-expanded="true">أقل</button>`;
  return rows(list.slice(0,LONG_AT))+`<button type="button" class="h-link more-l" data-more="${esc(key)}" aria-expanded="false">عرض ${list.length-LONG_AT} كمان</button>`}
document.addEventListener("click",e=>{const b=e.target.closest("[data-more]");if(!b)return;const k=b.dataset.more;
  moreOpen.has(k)?moreOpen.delete(k):moreOpen.add(k);render();
  const nb=[...document.querySelectorAll("[data-more]")].find(x=>x.dataset.more===k);if(nb)nb.focus()});
{const _g=goView;goView=function(){moreOpen.clear();return _g.apply(this,arguments)}}
const LI={
  note:'<path d="M6 3.5h9l3 3v14H6z"/><path d="M15 3.5v3h3M9 12h6M9 15.5h6"/>',
  copy:'<rect x="8.5" y="8.5" width="11" height="11" rx="2.5"/><path d="M15.5 8.5V6A2.5 2.5 0 0 0 13 3.5H6A2.5 2.5 0 0 0 3.5 6v7A2.5 2.5 0 0 0 6 15.5h2.5"/>',
  gear:'<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  dots:'<circle cx="5.5" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="18.5" cy="12" r="1.7" fill="currentColor" stroke="none"/>',
  cal:'<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4"/>',
  calchk:'<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4M9 15.2l2.2 2.2 4-4.4"/>',
  clock:'<circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/>'};
const lsvg=(n,w=16)=>`<svg class="li" width="${w}" height="${w}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${LI[n]}</svg>`;
let rtShow=false,hdMenuEl=null;
const claudeNotes=()=>notes.filter(n=>n.by==="claude"&&!n.resolved).length;
function closeHdMenu(){if(hdMenuEl){hdMenuEl.remove();hdMenuEl=null}const b=document.getElementById("hd-more");if(b)b.setAttribute("aria-expanded","false")}
function openHdMenu(){const b=document.getElementById("hd-more");if(!b)return;closeHdMenu();
  const n=claudeNotes(),it=(ic,t,a,x="")=>`<button type="button" role="menuitem" ${a}>${lsvg(ic,19)}<span>${t}</span>${x}</button>`;
  const m=document.createElement("div");m.id="hd-menu";m.setAttribute("role","menu");m.setAttribute("aria-label","حاجات تانية");
  m.innerHTML=it("note",n?"ملاحظات من Claude":"الملاحظات",'data-goto="notes"',n?`<i class="hd-n">${n}</i>`:"")+it("copy","انسخ للورقة",'data-paper="1"')+it("gear","الإعدادات",'data-hdset="1"');
  document.body.appendChild(m);hdMenuEl=m;b.setAttribute("aria-expanded","true");
  const r=b.getBoundingClientRect();m.style.top=Math.round(r.bottom+8)+"px";m.style.left=Math.max(10,Math.round(r.left))+"px";
  const f=m.querySelector("button");if(f)f.focus()}
document.addEventListener("click",e=>{
  const mb=e.target.closest("#hd-more");if(mb){e.stopPropagation();hdMenuEl?closeHdMenu():openHdMenu();return}
  const hs=e.target.closest("[data-hdset]");if(hs){closeHdMenu();document.getElementById("open-settings").click();return}
  const rl=e.target.closest(".rt-l");if(rl&&!isDesk()){rtShow=!rtShow;render();const n=document.querySelector(".rt-l");if(n)n.focus();return}
  if(hdMenuEl&&!e.target.closest("#hd-menu"))closeHdMenu();
  else if(hdMenuEl)setTimeout(closeHdMenu,0)},true);
/* leaving the quick box shrinks it; hold it open a moment so the tap that caused it still lands on the row under the finger */
document.addEventListener("focusout",e=>{const q=e.target.closest&&e.target.closest(".qa2");if(q&&!isDesk()){q.classList.add("qa-hold");setTimeout(()=>q.classList.remove("qa-hold"),450)}},true);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&hdMenuEl){closeHdMenu();const b=document.getElementById("hd-more");if(b)b.focus()}});
function paintLighter(){
  if(!document.getElementById("hd-more")){const s=document.getElementById("open-settings");if(s){
    const b=document.createElement("button");b.type="button";b.className="gear";b.id="hd-more";b.setAttribute("aria-label","حاجات تانية");b.setAttribute("aria-haspopup","menu");b.setAttribute("aria-expanded","false");b.innerHTML=lsvg("dots",18);s.insertAdjacentElement("afterend",b)}}
  document.querySelectorAll(".dprog:not(.has-ring)").forEach(d=>{const m=/(\d+)\D+(\d+)/.exec(d.getAttribute("aria-label")||"");if(!m)return;const n=+m[1],t=+m[2]||1,c=56.5;
    d.classList.add("has-ring");d.insertAdjacentHTML("afterbegin",`<span class="dp-ring" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="none" stroke="var(--line)" stroke-width="3"/><circle cx="12" cy="12" r="9" fill="none" stroke="var(--accent)" stroke-width="3" stroke-linecap="round" stroke-dasharray="${(Math.min(n,t)/t*c).toFixed(1)} ${c}" transform="rotate(-90 12 12)"/></svg><b>${n}/${t}</b></span>`)});
  document.querySelectorAll(".late-all:not(.la-done)").forEach(b=>{b.classList.add("la-done");b.setAttribute("aria-label","كلهم للنهارده");b.innerHTML=`<span class="la-i">${lsvg("calchk",21)}</span><span class="la-t">كلهم للنهارده</span>`});
  const rs=document.querySelector(".rt-strip");if(rs){rs.classList.toggle("rt-open",rtShow);
    const l=rs.querySelector(".rt-l");if(l&&l.tagName!=="BUTTON"){const dots=[...rs.querySelectorAll(".rt")].map(x=>`<i class="rt-d${x.getAttribute("aria-pressed")==="true"?" on":""}"></i>`).join("");
      const sm=l.querySelector("small"),b=document.createElement("button");b.type="button";b.className="rt-l";b.setAttribute("aria-expanded",String(rtShow));
      b.innerHTML=`<span class="rt-w">الروتين</span><span class="rt-ds" aria-hidden="true">${dots}</span>${sm?sm.outerHTML:""}`;l.replaceWith(b)}}
  document.querySelectorAll("#view .task .meta .tag:not([data-li])").forEach(t=>{t.dataset.li="1";const x=t.textContent;
    if(x.startsWith("⏱ "))t.innerHTML=lsvg("clock",14)+`<span>${esc(x.slice(2))}</span>`;
    else if(x.startsWith("ديدلاين "))t.innerHTML=lsvg("cal",14)+`<span>${esc(x.slice(8))}</span>`;
    else if(x.startsWith("متأجل من "))t.innerHTML=lsvg("cal",14)+`<span>${esc(x.slice(5))}</span>`;
    else return;t.classList.add("tag-i")});
  const q=document.getElementById("qa-title");if(q&&!isDesk())q.placeholder="ضيف تاسك…";
  const mt=document.querySelector('#tabs [data-view="more"]');if(mt)mt.classList.toggle("has-dot",claudeNotes()>0)}
{const _ri=renderInner;renderInner=function(){const r=_ri.apply(this,arguments);try{paintLighter()}catch(_){}return r}}
{const _g=goView;goView=function(){closeHdMenu();return _g.apply(this,arguments)}}
let tourEl=null,tourKeys=null;
function startTour(o){o=o||{};if(tourEl)return;
  if(typeof view==="string"&&view!=="today"){try{goView("today")}catch(_){}}
  const desk=isDesk(),nav=k=>desk?`#side .nv[data-nav="${esc(k)}"]`:`#tabs [data-view="${esc(k)}"]`;
  const S=[
    {t:"أهلاً في دفترك",b:"ده مكان تفضّي فيه دماغك. هنفرجك عليه في دقيقة، وتقدر تتخطى في أي وقت."},
    {sel:"#qa-title",t:"اكتب أي حاجة في دماغك",b:"اكتب التاسك هنا واضغط Enter. اكتب «بكره» أو اسم يوم عشان يتحط في يومه، واكتب «!» في أولها لو مهم جداً."},
    {sel:"#view .task .check",t:"علّم لما تخلص",b:"دوس على الدايرة لما تخلص التاسك. ودوس على التاسك نفسه تفتح تفاصيله وتضيف تاسكات فرعية. الألوان: أحمر مهم جداً، أزرق أقل أهمية، أسود ممكن يتأجل."},
    {sel:nav("today"),t:"اليوم",b:"مهام اليوم فقط. بقية المهام في «القادم» و«الكل» أعلى الصفحة."},
    {sel:'#segs [data-nav="upcoming"]',t:"القادم",b:"المهام التي لها موعد في الأسبوعين القادمين، وكل الاجتماعات القادمة."},
    {sel:'#segs [data-nav="all"]',t:"الكل",b:"كل المهام المفتوحة مقسّمة على الأقسام."},
    {sel:desk?nav("clients"):nav("work"),t:"العمل",b:"العملاء والمشاريع."},
    desk?{sel:nav("focus"),t:"التركيز",b:"مؤقت للعمل: اختيار مهمة ثم البدء، والوقت يُسجّل تلقائياً."}
        :{sel:nav("more"),t:"المزيد",b:"الملاحظات، والتركيز، والتحليلات، والإعدادات."},
    desk?{sel:nav("notes"),t:"الملاحظات",b:"الملاحظات واليوميات في مكان واحد. لا يلزم استخدام كل شيء."}:null,
    desk?null:{sel:"#hd-more",t:"النقط التلاتة",b:"فيها الإعدادات و«انسخ للورقة»، اللي بتطلّع خطة يومك كنص تنقله على ورقة."},
    {sel:"#ai-fab",t:"المساعد",b:"قوله مثلاً «صحيت 10 الصبح وقدامي 8 ساعات، رتّبلي اليوم» وهو يقترح عليك خطة."},
    {t:"جاهز",b:o.feedback?"ابدأ بأول تاسك. ولو حاجة لخبطتك أو عايز تغيّرها، دوس «ابعت رأيك» في آخر الصفحة. تقدر تشوف الجولة دي تاني من «حسابي»."
                           :"ابدأ بأول تاسك. تقدر تشوف الجولة دي تاني من الإعدادات."}
  ].filter(Boolean);
  const el=document.createElement("div");el.id="tour";el.setAttribute("role","dialog");el.setAttribute("aria-modal","true");el.setAttribute("aria-labelledby","tour-t");
  el.innerHTML=`<div class="tour-hole" hidden></div><div class="tour-card"><div class="tour-n" id="tour-n"></div><h2 id="tour-t"></h2><p id="tour-b"></p>
    <div class="tour-act"><button type="button" class="tour-skip">تخطّي</button><span></span><button type="button" class="tour-prev">رجوع</button><button type="button" class="tour-next">التالي</button></div></div>`;
  document.body.appendChild(el);tourEl=el;
  const hole=el.querySelector(".tour-hole"),card=el.querySelector(".tour-card"),nx=el.querySelector(".tour-next"),pv=el.querySelector(".tour-prev");
  let i=0,dir=1;
  const target=s=>{if(!s.sel)return null;const t=document.querySelector(s.sel);if(!t)return null;const r=t.getBoundingClientRect();return r.width>0&&r.height>0?t:null};
  function place(s,t){
    const w=Math.min(340,innerWidth-24);card.style.width=w+"px";
    const h=card.offsetHeight;let top,left;
    if(!t){hole.hidden=true;top=Math.max(12,(innerHeight-h)/2);left=(innerWidth-w)/2;el.classList.add("tour-dim")}
    else{el.classList.remove("tour-dim");const r=t.getBoundingClientRect(),p=6;hole.hidden=false;
      Object.assign(hole.style,{top:(r.top-p)+"px",left:(r.left-p)+"px",width:(r.width+2*p)+"px",height:(r.height+2*p)+"px"});
      if(s.sel.startsWith("#side")){top=Math.min(Math.max(12,r.top+r.height/2-h/2),innerHeight-h-12);left=r.left-w-18;if(left<12)left=r.right+18}
      else{left=r.left+r.width/2-w/2;
        if(innerHeight-r.bottom-p>=h+14)top=r.bottom+p+10;else if(r.top-p>=h+14)top=r.top-p-10-h;else top=Math.max(12,(innerHeight-h)/2)}}
    left=Math.min(Math.max(12,left),innerWidth-w-12);card.style.top=Math.round(top)+"px";card.style.left=Math.round(left)+"px"}
  function show(){
    while(i>=0&&i<S.length&&S[i].sel&&!target(S[i]))i+=dir;
    if(i>=S.length||i<0){if(i<0){i=0;dir=1;return show()}return end()}
    const s=S[i],t=target(s);
    if(t&&!s.sel.startsWith("#tabs")&&!s.sel.startsWith("#side")){t.scrollIntoView({block:"center"})}
    const shown=S.filter(x=>!x.sel||target(x));const pos=shown.indexOf(s)+1;
    document.getElementById("tour-n").textContent=pos+" من "+shown.length;
    document.getElementById("tour-t").textContent=s.t;document.getElementById("tour-b").textContent=s.b;
    nx.textContent=i===S.length-1?"يلا نبدأ":"التالي";pv.hidden=pos===1;
    place(s,t);nx.focus()}
  function end(){if(!tourEl)return;tourEl.remove();tourEl=null;removeEventListener("resize",onR);document.removeEventListener("keydown",tourKeys,true);tourKeys=null;scrollTo(0,0);if(o.onDone)try{o.onDone()}catch(_){}}
  const onR=()=>{if(tourEl){const s=S[i];place(s,target(s))}};
  addEventListener("resize",onR);
  tourKeys=e=>{if(e.key==="Escape"){e.preventDefault();end()}
    else if(e.key==="Tab"){const b=[...card.querySelectorAll("button:not([hidden])")];const k=b.indexOf(document.activeElement);e.preventDefault();b[(k+(e.shiftKey?-1:1)+b.length)%b.length].focus()}};
  document.addEventListener("keydown",tourKeys,true);
  el.addEventListener("click",e=>{e.stopPropagation();
    if(e.target.closest(".tour-skip"))end();
    else if(e.target.closest(".tour-prev")){dir=-1;i--;show()}
    else if(e.target.closest(".tour-next")){if(i>=S.length-1)end();else{dir=1;i++;show()}}},true);
  show()}
document.addEventListener("click",e=>{const b=e.target.closest("[data-tour]");if(b){e.preventDefault();startTour()}});
let detailMode="side";try{detailMode=localStorage.getItem("detailMode")==="popup"?"popup":"side"}catch(_){}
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
  const when=d=>d===t0?"النهارده":d===plusDays(1)?"بكره":fmtShort(d);
  return `<div class="ds"><div class="ds-top"><button type="button" class="mini dk-hide" data-dkhide="1" title="اخفي اللوحة اللي في الجنب">اخفي</button><b>ملخص النهارده</b><span>${esc(fmtDay(t0))}</span></div>
    ${dsBar()}${dsCards()}${cdnPin()}${m?`<div class="ds-card"><span><small>الميتنج الجاي</small><b>${esc(m.title)}</b><small>${when(m.date)} · ${fmtTime(m.time)}</small></span></div>`:""}
    ${tmin?`<button type="button" class="ds-card" data-nav="focus"><span><small>التركيز</small><b>اشتغلت ${dkMin(tmin)} النهارده</b>${wmin?`<small>${dkMin(wmin)} آخر 7 أيام</small>`:""}</span></button>`:""}
    ${dl.length?`<div class="ds-sec"><h2>أقرب ديدلاين</h2>${dl.map(t=>`<button type="button" class="ds-row" data-edit="${esc(t.id)}"><i class="ds-dot ds-${PRI_KEY(t)}"></i><span>${esc(clip(t.title,36))}</span><small class="${t.due<t0?"ds-late":""}">${when(t.due)}</small></button>`).join("")}</div>`:""}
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
/* also called by itself, when the window changes its size: the side list and the summary read every task then too (#12) */
{const _ps=paintShell;paintShell=function(){drawing(()=>{_ps();try{ensureDockToggle();paintDock()}catch(_){}})}}
async function saveIdea(){const i=document.getElementById("ds-idea"),text=((i?i.value:ideaDraft)||"").trim();if(!text)return;ideaDraft="";if(i)i.value="";
  if(await writeNote("n"+sid(),{text:text.slice(0,1000),area:"",review:false,resolved:false,by:"malek",d:today(),createdAt:Date.now()},true)){toast("اتحفظت في النوتس ✓");return}
  const b=document.getElementById("ds-idea");if(!ideaDraft){ideaDraft=text;if(b&&!b.value)b.value=text}}   // not saved: the words go back in the box
document.addEventListener("input",e=>{if(e.target.id==="ds-idea")ideaDraft=e.target.value});
document.addEventListener("keydown",e=>{if(e.target.id==="ds-idea"&&e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();saveIdea()}});
document.addEventListener("change",e=>{if(e.target.id==="dock-sel")setDetailMode(e.target.value)});
document.addEventListener("click",e=>{if(e.target.closest("[data-ds-idea]")){saveIdea();return}
  const d=e.target.closest("[data-dockmode]");if(d){setDetailMode(detailMode==="popup"?"side":"popup")}});

let edRepOpen=false,edRepLocked=false;
{const _o=openEditor;openEditor=function(t){edRepOpen=false;edRepLocked=!!(t&&(t.parentId||subsOf(t.id).length||t.status==="done"||t.repeatOf));_o(t)}}   // locked: steps, done tasks and copies never repeat
{const _p=paintEd;paintEd=function(){_p.apply(this,arguments);
  const f=document.getElementById("rep-field");if(!f)return;
  let a=document.getElementById("ed-rep-add");if(!a){a=document.createElement("button");a.type="button";a.id="ed-rep-add";a.className="ed-link";a.textContent="+ خليه يتكرر";f.after(a)}
  if(edRepLocked){a.hidden=true;return}
  if(edRep.length)edRepOpen=true;
  f.hidden=!edRepOpen;a.hidden=edRepOpen}}
document.addEventListener("click",e=>{if(!e.target.closest("#ed-rep-add"))return;edRepOpen=true;paintEd()});
function tidyPages(){
  document.querySelectorAll("h2").forEach(h=>{const t=h.textContent.trim();
    if(t==="البومودورو"&&view==="focus")h.hidden=true;                                    // the page is already called «تركيز»
    if(/^اللي خلص آخر 7 أيام/.test(t)&&/^0\s*تاسك/.test(t.replace(/^اللي خلص آخر 7 أيام\s*/,""))){      // nothing finished: one sentence, no five empty bars
      const s=h.closest("section");if(s)[...s.children].forEach(c=>{if(c!==h&&!c.classList.contains("empty"))c.hidden=true})}});
  document.querySelectorAll("a,button,.h-link").forEach(b=>{if(b.textContent.trim()==="إعدادات التايمر")b.hidden=true})}   // the timer settings live in الإعدادات
{const _r=render;render=function(){_r.apply(this,arguments);try{tidyPages()}catch(_){}}}
const meetFull=s=>{const m=parseMeet(s);return m&&!m.partial?m:null};
{const _row=row;row=function(t,o){const h=_row.apply(this,arguments);
  if(view==="all"&&t&&!t.parentId&&t.status!=="done"&&isLong(t)&&!(o&&o.inProj))
    return h.replace(`<div class="task `,`<div class="task long-line `).replace(`<div class="meta">`,`<div class="meta"><button type="button" class="tag pj-link" data-nav="project:${esc(t.id)}" aria-label="افتح صفحة ${esc(t.title)}">${t.course?"صفحة الكورس":t.book?"صفحة الكتاب":"صفحة المشروع"} ›</button>`);
  return h}}
document.addEventListener("click",e=>{
  const f=e.target.closest('[data-fold^="cl:"]');
  if(f&&clOpen&&f.dataset.fold==="cl:"+clOpen){e.preventDefault();e.stopImmediatePropagation();const n=clOpen;clOpen=null;render();
    const b=[...document.querySelectorAll("[data-clopen]")].find(x=>x.dataset.clopen===n);if(b)b.focus()}},true);
/* a step that leaves or joins a project can leave it with nothing open, and then it closes (syncParent): called after that, this names it for the message */
function shutBy(...ids){const by=id=>tasks.find(x=>x.id===id),open=ids.filter(id=>by(id)&&isOpen(by(id)));
  return()=>open.map(by).filter(p=>p&&!isOpen(p)).map(p=>` · «${clip(p.title,20)}» خلص`).join("")}
const projsIn=(area,selfId)=>tasks.filter(p=>isOpen(p)&&!p.parentId&&!p.course&&!p.book&&p.area===area&&p.id!==selfId&&(p.long||subsOf(p.id).length));
function fillProj(){const f=$("#proj-field");if(!f)return;const t=editing&&tasks.find(x=>x.id===editing.id);
  if(!t||t.lessonOf||t.repeat||t.repeatOf||subsOf(t.id).length||isLong(t)){f.hidden=true;return}
  const par=parentOf(t),cur=par?par.id:"",area=par?par.area:$("#f-area").value;
  const ps=projsIn(area,t.id);if(par&&!ps.some(p=>p.id===par.id))ps.unshift(par);
  if(!ps.length){f.hidden=true;return}
  f.hidden=false;$("#f-proj").innerHTML=`<option value="">مش تبع مشروع</option>`+ps.map(p=>`<option value="${esc(p.id)}">${esc(clip(p.title,44))}</option>`).join("");$("#f-proj").value=cur}
{const _o=openEditor;openEditor=function(t){_o.apply(this,arguments);try{fillProj()}catch(_){}}}
document.addEventListener("change",async e=>{
  if(e.target.id==="f-area"){try{fillProj()}catch(_){}return}
  if(e.target.id!=="f-proj"||!editing)return;const t=tasks.find(x=>x.id===editing.id);if(!t)return;
  const old=t.parentId||"",nw=e.target.value;if(old===nw)return;
  try{edFlush()}catch(_){}
  const ses=edSes;await edWrite;
  const p=nw?tasks.find(x=>x.id===nw):null,undo=undoOf(t.id,old,nw),shut=shutBy(old,nw);
  const ok=await write(t.id,p?{parentId:nw,area:p.area,client:p.client||"",kind:p.kind||""}:{parentId:""},false);if(!ok)return;
  if(old)await syncParent(old);if(nw)await syncParent(nw);
  toast((p?`بقى خطوة في «${clip(p.title,30)}»`:"بقى تاسك لوحده")+shut(),undo(),t.id);
  edRec(ses,undo());   // and with what else was changed in the window, when it closes
  const fresh=tasks.find(x=>x.id===t.id);if(fresh&&editing&&editing.id===t.id&&!$("#overlay").hidden)openEditor(fresh);render()});
function dayMenuHtml(id){const t=tasks.find(x=>x.id===id)||{};const cur=needsDay(t)?"":t.planDate||"";
  const it=(d,l)=>`<button type="button" role="menuitemradio" aria-checked="${cur===d||!!(d===today()&&cur&&cur<today())}" data-setday="${esc(id)}|${d}"><span>${l}</span></button>`;
  return it(today(),"النهارده")+
    `<label class="pop-date"><span>يوم تاني</span><input type="date" data-setdayin="${esc(id)}" min="${today()}" value="${cur&&cur>today()?cur:""}" aria-label="اختار يوم"></label>`+
    (cur?it("","من غير يوم"):"")}
function edDayMenu(anchor,id){openMenu(anchor,dayMenuHtml(id),"يوم التاسك")}
async function setDay(id,d,picked){let t=tasks.find(x=>x.id===id);if(!t)return;closeMenu(true);
  const inEd=editing&&editing.id===id&&!$("#overlay").hidden,ses=inEd?edSes:null;
  if(inEd){try{edFlush()}catch(_){}await edWrite;t=tasks.find(x=>x.id===id);if(!t)return}
  const undo=ses&&undoOf(id);
  /* a deadline can keep it in «اليوم» all the same */
  toast(d?(d===today()?"اتحط في النهارده":"اتنقل "+lTo(dayLabel(d))+(d>today()&&!t.repeat&&dueSoon({...t,planDate:d,park:null})?`، وتبقى ظاهرة لأن موعدها النهائي ${t.due<=today()?"حلّ":"قريب"}`:"")):dueHolds(t)?"أُزيل يومها، وتبقى ظاهرة لأن موعدها النهائي قريب":"اتشال من يومه",undoMove(t),id);
  /* a day chosen from the calendar is a new appointment: the count starts again */
  if(!await write(id,picked&&d?{planDate:d,ppFrom:ndFresh(d)}:{planDate:d},false))return;
  if(ses)edRec(ses,undo());
  if(inEd){const c=$("#f-today");if(c){c.checked=!!(d&&d<=today());c.dataset.was=c.checked?"1":""}try{paintEd()}catch(_){}}
  render()}
document.addEventListener("click",e=>{const b=e.target.closest("[data-setday]");if(!b)return;e.preventDefault();e.stopPropagation();
  const i=b.dataset.setday.indexOf("|");setDay(b.dataset.setday.slice(0,i),b.dataset.setday.slice(i+1))},true);
document.addEventListener("change",e=>{const el=e.target;if(!el.dataset||!el.dataset.setdayin||!el.value)return;setDay(el.dataset.setdayin,el.value,true)});
document.addEventListener("click",async e=>{
  const dy=e.target.closest("[data-dayother]");if(dy){e.preventDefault();e.stopPropagation();const a=menuAnchor;const id=dy.dataset.dayother;
    openMenu(a&&document.contains(a)?a:dy,dayMenuHtml(id),"يوم التاسك");return}
  const del=e.target.closest("[data-rowdel]");if(!del)return;e.preventDefault();e.stopPropagation();
  const id=del.dataset.rowdel,t=tasks.find(x=>x.id===id);closeMenu();if(!t)return;   // the cursor goes to the row's button, and from it to the next row (kbReturn)
  const subs=subsOf(id),pid=t.parentId;if(editing&&editing.id===id){if(edSes)edSes.own=true;closeEditor(true)}
  try{await toTrash("task",t,subs);for(const s of subs)await col.doc(s.id).delete();await col.doc(id).delete();
    tasks=tasks.filter(x=>x.id!==id&&x.parentId!==id);
    toast("اتمسح",()=>{const tr=trash.filter(x=>x.kind==="task"&&x.oid===id).sort((a,b)=>b.deletedAt-a.deletedAt)[0];if(tr)restoreTrash(tr.id)});
    if(pid)await syncParent(pid);else render()}catch(_){toast("ماتمسحش، جرّب تاني")}},true);
document.addEventListener("contextmenu",e=>{if(e.shiftKey)return;const r=e.target.closest(".task,.sub");if(!r||e.target.closest("input,textarea,a"))return;
  const b=r.querySelector("[data-rowmenu]");if(!b)return;e.preventDefault();b.click();
  if(menuEl){const w=menuEl.offsetWidth,h=menuEl.offsetHeight;menuEl.style.position="fixed";menuEl.style.right="auto";menuEl.style.bottom="auto";
    menuEl.style.left=Math.max(8,Math.min(e.clientX,innerWidth-w-8))+"px";menuEl.style.top=Math.max(8,Math.min(e.clientY,innerHeight-h-8))+"px"}});
{const ti=document.getElementById("f-title");if(ti&&ti.tagName==="TEXTAREA"&&!ti.dataset.grow){ti.dataset.grow="1";
  const g=()=>{ti.style.height="auto";ti.style.height=ti.scrollHeight+"px"};
  ti.addEventListener("input",()=>{if(/[\r\n]/.test(ti.value)){const p=ti.selectionStart;ti.value=ti.value.replace(/[\r\n]+/g," ");try{ti.setSelectionRange(p,p)}catch(_){}}g()});
  ti.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing&&!editing){e.preventDefault();try{$("#editor").requestSubmit()}catch(_){}}});
  window.titleGrow=g}}
{const _o=openEditor;openEditor=function(){_o.apply(this,arguments);setTimeout(()=>{try{titleGrow()}catch(_){}},0)}}
let dockHidden=false,dockW=0;try{dockHidden=localStorage.getItem("dockHidden")==="1";dockW=+localStorage.getItem("dockW")||0}catch(_){}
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
  toast("اللوحة اتخفت. زرار «اللوحة» فوق على الشمال يرجّعها");render()},true);
