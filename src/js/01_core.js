/* the address that names what the device keeps for one copy of the notebook: its Obsidian folder, the books' files, a note not finished. A copy that moved keeps its
   old names (#45): /old/ was at the main address, and the accounts page was at /beta/ (scripts/patch_beta.py) */
const AT=location.pathname.replace(/\/old\/$/,"/");
const AREAS=[["work","شغل"],["content","محتوى"],["study","مذاكرة"],["side","مشاريع جانبية"],["personal","شخصي"]];
const KINDS={work:[],
  content:[["script","اسكريبت"],["shoot","تصوير"],["edit","إيديت"],["visual","تغذية بصرية"]],
  study:[["edit","إيديت"],["cyber","سايبر"]],
  side:[["spices","بهارات"],["cake","كيك"],["claude","كلود والدفتر"]],
  personal:[["family","عيلة ومشاوير"],["health","صحة ورياضة"]]};
const kindName=t=>((KINDS[t.area]||[]).find(k=>k[0]===t.kind)||[])[1]||"";
const LEGACY={clients:["work",""],leads:["work",""],content:["content",""],edit:["study","edit"],cyber:["study","cyber"],
  spices:["side","spices"],cake:["side","cake"],claude:["side","claude"],personal:["personal","family"],health:["personal","health"]};
/* tasks from before there were types have no «kind» at all and are given one here. An empty one was chosen: it stays empty (#87) */
const normArea=x=>{const m=LEGACY[x.area];if(m&&m[0]!==x.area){x.area=m[0];x.kind=x.kind||m[1]}else if(m&&x.kind==null&&m[1])x.kind=m[1];if(x.ctype&&!x.kind)x.kind=x.ctype;return x};
/* 22 Dec (#11 review): days and minutes are printed as they are, so a stored value of another shape (a crafted import) is read as empty */
const safeDays=x=>{for(const k of ["planDate","due","doneDate"])if(x[k]&&!/^\d{4}-\d\d-\d\d$/.test(x[k]))x[k]="";return x};
const safeSession=x=>({...x,min:Math.max(0,+x.min||0),date:/^\d{4}-\d\d-\d\d$/.test(x.date||"")?x.date:""});
const safeNums=(def,x)=>{const o={...def};for(const k in def){const v=x[k];if(typeof def[k]==="boolean"?typeof v==="boolean":v!==""&&v!=null&&isFinite(+v))o[k]=typeof def[k]==="boolean"?v:+v}return o};
const AREA=Object.fromEntries(AREAS);
const PRI=[["red","مهم جداً"],["blue","أقل أهمية"],["black","ممكن يتأجل"]];
const PRI_RANK={red:0,yellow:1,blue:2,black:3};
const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
/* by hand: toLocaleDateString is slow, and a draw asks for the day thousands of times (#12) */
const ymd=d=>isNaN(d)?"Invalid Date":d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
const today=()=>ymd(new Date());
const fmtDay=s=>{try{return new Date(s+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"})}catch(e){return s}};
const fmtShort=s=>{try{return new Date(s+"T12:00").toLocaleDateString("ar-u-nu-latn",{day:"numeric",month:"short"})}catch(e){return s}};
/* counted from noon: a day is 23 or 25 hours long when the clock changes, so «now + 24 hours» can skip a day or stay on the same one (#13) */
const plusDays=n=>ymd(new Date(new Date(today()+"T12:00").getTime()+n*864e5));
function dayLabel(d){if(!d)return "من غير يوم";if(d===today())return "النهارده";if(d===plusDays(1))return "بكره";if(d===plusDays(2))return "بعد بكره";
  const diff=Math.round((new Date(d+"T12:00")-new Date(today()+"T12:00"))/864e5);return diff>0&&diff<7?fmtDay(d).split("،")[0]:fmtShort(d)}
const sid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,6);

/* data that arrives by itself (opening the notebook, an answer from the server): a redraw it asks for waits a moment, so what comes together is drawn once (#12).
   What you write here is still drawn at once. render() in 28_render.js does the waiting. */
let arriving=0,drawWait=0;
function onArrival(f){arriving++;try{f()}finally{arriving--}}
let projects=[], projCol=null, pendingRender=false;
let routineItems=[{id:"ward",t:"الورد اليومي"},{id:"sabah",t:"أذكار الصباح"},{id:"masaa",t:"أذكار المساء"}], routineDays={}, routCol=null;
// what has arrived, by collection: true, or "bad" when it could not be loaded and this device has no copy ("not loaded" is not "nothing yet")
const arrived={};
let notes=[], notesCol=null;
let clients=[], clientsCol=null, clEdit=null;
const cname=s=>String(s||"").trim();
function clientNames(){const s=new Set(clients.map(c=>cname(c.name)));
  tasks.forEach(t=>{if(t.area==="work"&&t.kind!=="leads"&&!t.parentId&&cname(t.client))s.add(cname(t.client))});
  notes.forEach(n=>{if(!n.resolved&&cname(n.client))s.add(cname(n.client))});   // a client known only from a note keeps a card
  return [...s].filter(Boolean)}
function clientStats(name){const n=cname(name);const c=clients.find(x=>cname(x.name)===n)||null;
  const ts=tasks.filter(t=>!t.parentId&&cname(t.client)===n);
  const open=ts.filter(t=>t.status!=="done"), done=ts.filter(t=>t.status==="done");
  const list=dealsOf(n);   // an agreement (#167) takes the place of the old package
  let pkg=null;if(!list.length&&c&&c.mode!=="single"&&c.target>0){const since=c.since||"";
    pkg={target:c.target,since,done:done.filter(t=>t.kind!=="leads"&&!t.noPkg&&(!since||(t.doneDate||"")>=since)).length}}
  return {c,open,done,pkg,deals:list}}
/* not while a library file is being edited: a redraw between the press and the release would take «احفظ» away from under the finger, and saving redraws anyway */
document.addEventListener("focusout",()=>{if(pendingRender){setTimeout(()=>{const a=focusEl();if(!(fEdit&&view==="notes"&&notesMode==="files")&&!(a&&(a.tagName==="INPUT"||a.tagName==="TEXTAREA"))){pendingRender=false;render()}},0)}});
/* a time limit for a fetch that is not one of the stores': {signal:inTime(20000)}. AbortSignal.timeout does the same, but is not in browsers before
   iOS 16 and Chrome 103, where calling it stops the script */
function inTime(ms){const c=new AbortController();setTimeout(()=>c.abort(),ms);return c.signal}
let tasks=[], loaded=false, db=null, col=null, view="today", areaFilter="", editing=null, edPri="blue";
let anTab="week";   // the tab of «التحليلات»: "week" or "month" (49_analytics.js)

function setTabs(){const g=document.getElementById("open-settings");if(g)g.setAttribute("aria-pressed",view==="settings")}
/* a press on «رجوع» leaves the cursor in the box being written in, or the redraw after it would empty that box */
function toast(m,undo,tid){window.toastUndo=undo?{fn:undo,m,tid:tid||""}:null;const t=$("#toast");t.textContent=m;if(undo){const b=document.createElement("button");b.type="button";b.className="toast-undo";b.textContent="رجوع";b.onclick=()=>toastBack(undo,tid);b.onmousedown=e=>e.preventDefault();b.setAttribute("aria-keyshortcuts","Control+Z");b.title="Ctrl+Z";t.append(" ",b)}
  t.hidden=false;flSay(m);toastSay(m);clearTimeout(toast._t);toast._t=setTimeout(()=>t.hidden=true,undo?5000:2200)}
/* read aloud from a place that is always in the page: a box that was hidden a moment ago is often not read. Emptied first, or the same words are not said twice */
function toastSay(m){const s=$("#toast-say");if(!s)return;s.textContent="";clearTimeout(toastSay.t);toastSay.t=setTimeout(()=>{s.textContent=m},60)}
/* «رجوع» was pressed. An undo that could not be saved throws: it is said, and can be pressed again */
async function toastBack(undo,tid){window.toastUndo=null;$("#toast").hidden=true;
  try{await undo()}catch(_){toast("تعذّر التراجع",undo,tid)}}
const undone=saved=>{if(!saved)throw new Error("not saved")};

/* #12: a draw asks for the parent, the steps and the focus time of every task. While it runs, and only then, the lists are read once into maps
   (drawIx), so 3000 tasks are not looked through 3000 times. Nothing is kept after the draw, so nothing has to be told when a task changes. */
let drawIx=null;
function drawing(fn){const was=drawIx;drawIx=was||{};try{return fn()}finally{drawIx=was}}
/* one map of a list. Made again if the list was replaced or grew in the middle of a draw */
function drawMap(name,list,make){const x=drawIx[name];if(x&&x.list===list&&x.n===list.length)return x.map;
  const map=make();drawIx[name]={list,n:list.length,map};return map}
const oldFirst=(a,b)=>(a.createdAt||0)-(b.createdAt||0);
const subsMap=()=>drawMap("subs",tasks,()=>{const m=new Map();
  for(const t of tasks){const l=m.get(t.parentId);l?l.push(t):m.set(t.parentId,[t])}
  return m});
const hasSubs=id=>drawIx?subsMap().has(id):tasks.some(t=>t.parentId===id);
function subsOf(id){
  if(!drawIx)return tasks.filter(t=>t.parentId===id).sort(oldFirst);
  const of=subsMap().get(id);
  return of?of.slice().sort(oldFirst):[]}
function parentOf(t){if(!t||!t.parentId)return null;
  if(!drawIx)return tasks.find(p=>p.id===t.parentId)||null;
  // the first of two rows with one id, as find() gives
  return drawMap("ids",tasks,()=>{const m=new Map();for(const p of tasks)if(!m.has(p.id))m.set(p.id,p);return m}).get(t.parentId)||null}
const isTop=t=>!parentOf(t)&&!(t.lessonOf&&t.status!=="done"&&!t.planDate);
const clip=(s,n=40)=>s.length>n?s.slice(0,n)+"…":s;
/* «لـ» + a word: «الأحد» → «للأحد», «بكره» → «لبكره», «20 ديسمبر» → «لـ20 ديسمبر» */
const lTo=x=>/^ال/.test(x)?"لل"+x.slice(2):/^[0-9٠-٩]/.test(x)?"لـ"+x:"ل"+x;
function undoMove(t){const back={planDate:t.planDate||"",skip:t.skip||"",pp:[...(t.pp||[])],ppFrom:t.ppFrom||"",park:t.park||null,stage:t.stage||"",pick:t.pick||"",out:t.out||""};
  return async()=>{if(!tasks.some(x=>x.id===t.id))return;window.evSrc="undo";const p=write(t.id,back);window.evSrc=null;undone(await p);render()}}
/* «رجوع» for any other change of tasks (#94): undoOf(ids) before the action, and what it gives is called after it, for the undo. Every field the action
   changed in them goes back to its value from before, unless it was changed again since: what was typed meanwhile stays.
   The note a task was made from comes along, because finishing the task archives it */
function undoOf(...ids){
  const same=(a,b)=>JSON.stringify(a||null)===JSON.stringify(b||null),task=id=>tasks.find(x=>x.id===id)||{},note=t=>t.noteId&&notes.find(x=>x.id===t.noteId)||{};
  const copy=()=>ids.map(id=>{const t={...task(id)},{resolved,resolvedAt}=note(t);return {t,n:{resolved,resolvedAt}}}),was=copy();
  /* a client's work has a status or a day, and one without the other can be in no list: changed again since, both stay */
  const kept=(w,n,c)=>["stage","planDate"].some(k=>!same(w[k],n[k])&&!same(c[k],n[k]))?["stage","planDate"]:[];
  const back=(w,n,c)=>Object.fromEntries(Object.keys({...w,...n}).filter(k=>!same(w[k],n[k])&&same(c[k],n[k])&&!kept(w,n,c).includes(k)).map(k=>[k,w[k]??null]));
  const inEd=()=>!!editing&&ids.includes(editing.id)&&!$("#overlay").hidden;
  return()=>{
    const now=copy();
    const fn=async()=>{
      if(inEd())edFlush();
      for(let i=0;i<ids.length;i++){
        const c=task(ids[i]),w=was[i],n=now[i];if(!c.id||!w.t.id)continue;
        const t=back(w.t,n.t,c),x=back(w.n,n.n,note(c));
        if(Object.keys(t).length){window.evSrc="undo";const p=write(c.id,t);window.evSrc=null;undone(await p)}
        if(Object.keys(x).length)undone(await writeNote(c.noteId,x))}
      render();
      /* the task window fills its boxes when it opens */
      if(inEd())openEditor(task(editing.id))};
    fn.changed=ids.some((_,i)=>was[i].t.id&&now[i].t.id&&(Object.keys(back(was[i].t,now[i].t,now[i].t)).length||Object.keys(back(was[i].n,now[i].n,now[i].n)).length));
    return fn}}
/* «رجوع» for a task this action added: it goes away. back: the undo of what adding it changed (its main task opened again) */
function undoAdd(id,back){const born=JSON.stringify(tasks.find(x=>x.id===id));return async()=>{let t=tasks.find(x=>x.id===id);
  if(t){if(editing&&editing.id===id){closeEditor(true);await edWrite;t=tasks.find(x=>x.id===id)||t}
    if(JSON.stringify(t)!==born)await toTrash("task",t,subsOf(id));   // written in since it was added: kept in the bin
    await col.doc(id).delete();tasks=tasks.filter(x=>x.id!==id);
    try{if(evActive())evSave(evBase("deleted",t,{}))}catch(_){}}
  if(back)await back();render()}}
let expanded=new Set();try{localStorage.removeItem("expanded")}catch(_){}

const saveExpanded=()=>{};
const sortTasks=a=>a.slice().sort((x,y)=>(PRI_RANK[x.pri]??9)-(PRI_RANK[y.pri]??9)||(x.due||"9999").localeCompare(y.due||"9999")||(x.createdAt||0)-(y.createdAt||0));
const isOpen=t=>t.status!=="done";
const DOW=["الحد","الاتنين","التلات","الأربع","الخميس","الجمعة","السبت"];
const repDue=t=>!!(t.repeat&&(t.repeat.days||[]).includes(new Date().getDay()));
const isLong=t=>!!t&&!t.parentId&&(!!t.long||!!t.course||!!t.book||hasSubs(t.id));
const inToday=t=>isOpen(t)&&(t.repeat?(t.lastDone!==today()&&t.skip!==today()&&(repDue(t)||(t.planDate&&t.planDate<=today()))):(!inReview(t)&&!needsDay(t)&&(dueSoon(t)||(t.planDate&&(isLong(t)?t.planDate===today():t.planDate<=today())))));
const repText=r=>{const d=(r&&r.days)||[];if(d.length===7)return "كل يوم";return "كل "+[6,0,1,2,3,4,5].filter(x=>d.includes(x)).map(x=>DOW[x]).join(" و")};

function row(t,{showPlan=true,noArea=false,noClient=false,timer=false,noDone=false,rest=false,inProj=false,extra=null}={}){
  const done=t.status==="done";
  const late=!done&&t.planDate&&t.planDate<today()&&!isLong(t);
  const overdue=!done&&t.due&&t.due<today();
  const parent=parentOf(t);
  const subs=parent?[]:subsOf(t.id);
  const meta=[];
  if(parent&&!inProj)meta.push(`<span class="tag parent-of" data-crumb="${esc(parent.id)}" role="link" tabindex="0">↳ ${esc(clip(parent.title))}</span>`);
  if(t.waitingOn)meta.push(`<span class="tag pj-wtag">${esc(waitTxt(t.waitingOn))}</span>`);
  if(inProj&&t.status!=="done")meta.push(`<button type="button" class="tag pj-wbtn" data-wait="${esc(t.id)}">${t.waitingOn?"مبقتش مستني":"+ مستني"}</button>`);
  if(t.lessonOf&&!inProj){const lc=tasks.find(x=>x.id===t.lessonOf);if(lc)meta.push(`<span class="tag parent-of">↳ ${esc(clip(lc.title))}</span>`)}
  if(t.course){const [d,n]=courseCount(t.course);
    meta.push(`<button type="button" class="subprog" data-expand="c:${esc(t.id)}" aria-expanded="${expanded.has("c:"+t.id)}"><span class="track"><span class="fill" style="width:${n?d/n*100:0}%"></span></span>${n?`${d}/${n} درس`:"ضيف الفصول"}</button>`);
    {const nx=courseNext(t.course);if(nx&&t.status!=="done")meta.push(`<span class="tag next-les">الجاي: <bdi>${esc(clip(nx.l.t,34))}</bdi></span>`)}}
  {const p=personOf(t);if(p)meta.push(`<span class="tag who">مع ${esc(p.name)}</span>`)}
  if(t.book&&t.status!=="done"&&t.book.total)meta.push(`<span class="tag next-les">ص ${Math.min(t.book.page||0,t.book.total)} من ${t.book.total}</span>`);
  if(subs.length){const d=subs.filter(s=>s.status==="done").length;
    meta.push(`<button type="button" class="subprog" data-expand="${esc(t.id)}" aria-expanded="${expanded.has(t.id)}"><span class="track"><span class="fill" style="width:${d/subs.length*100}%"></span></span>${d}/${subs.length}</button>`)}
  if(!noArea&&!(view==="today"&&t.client&&!parent))meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);
  if(t.client&&!parent&&!noClient)meta.push(`<span class="tag">${esc(t.client)}</span>`);
  meta.push(stWord(t));
  if(kindName(t)&&!parent&&view!=="today")meta.push(`<span class="tag">${esc(kindName(t))}</span>`);
  if(t.due)meta.push(`<span class="tag ${overdue?"late":""}">ديدلاين ${esc(fmtDay(t.due))}</span>`);
  if(done&&t.doneDate&&t.doneDate!==today()&&!noDone)meta.push(`<span class="tag">خلص ${esc(fmtDay(t.doneDate))}</span>`);
  if(late&&!t.repeat&&view!=="today")meta.push(`<span class="tag">من ${esc(fmtDay(t.planDate).split("،")[0])}</span>`);
  if(!done&&view!=="today"&&!late&&t.planDate&&t.planDate>today())meta.push(`<span class="tag day">${esc(dayLabel(t.planDate))}</span>`);
  if(t.repeat&&!done)meta.push(`<span class="tag rep">↻ ${esc(repText(t.repeat))}</span>`);
  if(t.park&&!done)meta.push(`<span class="tag">لاحقاً</span>`);
  if(view!=="today"&&needsDay(t))meta.push(`<span class="tag day">تحتاج إلى موعد</span>`);
  const fm=focusOf(t);if(fm)meta.push(`<span class="tag" title="وقت التركيز">⏱ ${fmtMin(fm)}</span>`);
  const planned=t.planDate&&t.planDate>=today();
  /* in the box it is not «today» whatever its old day says; with a deadline at hand it is, with no day at all */
  const onT=t.repeat?inToday(t):!needsDay(t)&&(planned||late||(view==="today"&&dueSoon(t)));
  /* shown by its deadline while given a later day: nothing to press would change the page */
  const held=view==="today"&&!t.repeat&&t.planDate>today()&&dueSoon(t);
  const planBtn=rest?`<button class="mini fd-up" type="button" data-fdup="${esc(t.id)}" aria-label="${esc(t.title)}: إلى اليوم">إلى اليوم</button>`:(!done&&showPlan&&!held&&!inReview(t))?`<button class="mini ${onT?"on":""}" ${onT&&view==="today"&&!t.repeat&&!(t.planDate>today())&&!(t.noteId&&t.noteKind!=="task"&&!dueHolds(t))?`data-tomorrow="${esc(t.id)}" title="لبكره" aria-label="أجّل لبكره"`:`data-plan="${esc(t.id)}"`} type="button">${onT?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`:"";
  return `<div class="task p-${esc(t.pri||"black")} ${done?"is-done":""} ${!done&&justAdded&&Date.now()-justAdded<1500&&t.createdAt>=justAdded-50?"fresh":""}">
    ${subs.length?`<button type="button" class="sub-chev" data-expand="${esc(t.id)}" aria-expanded="${expanded.has(t.id)}" aria-label="${expanded.has(t.id)?"اقفل":"افتح"} خطوات ${esc(t.title)}">${ARR}</button>`:""}<button class="check" data-toggle="${esc(t.id)}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}: ${esc(t.title)}، ${PRI_N[PRI_KEY(t)]}">${done?"✓":""}</button>
    <div class="body" data-edit="${esc(t.id)}"><div class="title" role="button" tabindex="0" dir="auto">${esc(t.title)}</div>${t.closeNote?`<div class="closed-note">اتقفل بنوت: ${esc(t.closeNote)}</div>`:""}<div class="meta">${meta.join("")}${extra?extra(t):""}</div></div>
    ${done?(nightFix(t)||"<span></span>"):`<div class="tools">${timer||pomo&&pomo.id===t.id?`<button class="mini pomo-go ${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?"live":""}" type="button" data-pomo="${esc(t.id)}" aria-label="ابدأ التايمر على ${esc(t.title)}" title="ابدأ التايمر">${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play}</button>`:""}${planBtn}<button class="mini row-more" type="button" data-rowmenu="${esc(t.id)}" aria-haspopup="menu" aria-expanded="false" aria-label="حاجات تانية لـ ${esc(t.title)}"><svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></svg></button></div>`}${!parent&&expanded.has(t.id)?subsBlock(t,subs):""}${t.course&&expanded.has("c:"+t.id)?courseBlock2(t):""}</div>`;
}
function subRow(s){
  const done=s.status==="done";
  const planned=!done&&s.planDate&&s.planDate===today(), late=!done&&s.planDate&&s.planDate<today(), onS=(planned||late)&&!needsDay(s);
  const meta=[];
  if(s.due)meta.push(`<span class="tag ${!done&&s.due<today()?"late":""}">ديدلاين ${esc(fmtDay(s.due))}</span>`);
  if(late)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(s.planDate))}</span>`);
  if(!done&&s.planDate&&s.planDate>today())meta.push(`<span class="tag">${esc(dayLabel(s.planDate))}</span>`);
  if(s.park&&!done)meta.push(`<span class="tag">لاحقاً</span>`);
  return `<div class="sub p-${esc(s.pri||"black")} ${done?"is-done":""}">
    <button class="check" data-toggle="${esc(s.id)}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}: ${esc(s.title)}، ${PRI_N[PRI_KEY(s)]}">${done?"✓":""}</button>
    <div class="body" data-edit="${esc(s.id)}"><div class="title" role="button" tabindex="0" dir="auto">${esc(s.title)}</div>${s.closeNote?`<div class="closed-note">اتقفل بنوت: ${esc(s.closeNote)}</div>`:""}${meta.length?`<div class="meta">${meta.join("")}</div>`:""}</div>
    ${done?"<span></span>":`<button class="mini ${onS?"on":""}" ${onS&&view==="today"&&!s.repeat&&s.planDate&&s.planDate<=today()?`data-tomorrow="${esc(s.id)}" title="لبكره" aria-label="أجّل لبكره"`:`data-plan="${esc(s.id)}" data-plan-on="${onS?1:0}"`} type="button">${onS?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`}</div>`;
}
function subsBlock(t,subs){
  return `<div class="subs">${subs.map(subRow).join("")}
    <form class="inline" data-addsub="${esc(t.id)}"><input id="addsub-${esc(t.id)}" placeholder="تاسك فرعي جديد" maxlength="160" aria-label="تاسك فرعي جديد"><button class="btn" type="submit">أضف</button></form></div>`;
}

let folded=new Set();try{folded=new Set(JSON.parse(localStorage.getItem("folded")||"[]"))}catch(_){}
try{if(!localStorage.getItem("folded2")){folded.add("t:done");localStorage.setItem("folded2","1");localStorage.setItem("folded",JSON.stringify([...folded]))}}catch(_){}
const ARR=`<span class="arr" aria-hidden="true"><svg width="12" height="8" viewBox="0 0 12 8"><path d="M1 1.5l5 5 5-5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg></span>`;
function foldSection(key,title,list,opts,emptyMsg){
  const shut=folded.has(key);
  return `<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="${esc(key)}" aria-expanded="${!shut}">${ARR}${title}</button><small>${list.length}</small></h2>${shut?"":list.length?listRows(key,list,opts):`<div class="empty">${emptyMsg}</div>`}</section>`;
}
document.addEventListener("click",e=>{const b=e.target.closest("[data-fold]");if(!b)return;const k=b.dataset.fold;
  folded.has(k)?folded.delete(k):folded.add(k);try{localStorage.setItem("folded",JSON.stringify([...folded]))}catch(_){}
  render();const nb=document.querySelector(`[data-fold="${CSS.escape(k)}"]`);if(nb)nb.focus()});
let doneDay="";
const prevDay=d=>ymd(new Date(new Date(d+"T12:00").getTime()-864e5));
const nextDay=d=>ymd(new Date(new Date(d+"T12:00").getTime()+864e5));
const dayName=d=>d===today()?"النهارده":d===prevDay(today())?"امبارح":d===nextDay(today())?"بكره":fmtDay(d);
function doneDayView(){
  const d=doneDay&&doneDay<today()?doneDay:today();
  const l=tasks.filter(t=>t.status==="done"&&isTop(t)&&t.doneDate===d).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0));
  return `<section class="section"><h2><span class="h-t">اللي خلص${d<today()?`<button type="button" class="h-link" data-dday="0">ارجع للنهارده</button>`:""}</span><small>${l.length}</small></h2><div class="dnav">
    <button type="button" data-dday="-1" aria-label="اليوم اللي قبله">${pkArr(-1)}</button>
    <span class="dlab"><button type="button" data-dpick="1" title="اختار يوم">${esc(dayName(d))} <span aria-hidden="true" class="car">▾</span></button><input type="date" id="dpick" max="${today()}" value="${d}" aria-label="اختار يوم" tabindex="-1"></span>
    <button type="button" data-dday="1" aria-label="اليوم اللي بعده" ${d>=today()?"disabled":""}>${pkArr(1)}</button></div>
    ${l.length?l.map(t=>row(t,{showPlan:false,noDone:true})).join(""):`<div class="empty">مفيش حاجة خلصت ${d===today()?"النهارده لسه":"اليوم ده"}.</div>`}</section>`;
}
document.addEventListener("click",e=>{if(!e.target.closest("[data-dpick]"))return;const i=$("#dpick");if(pkOpen(i))return;try{i.showPicker()}catch(_){i.style.pointerEvents="auto";i.focus();i.click()}});
document.addEventListener("change",e=>{if(e.target.id!=="dpick"||!e.target.value)return;doneDay=e.target.value>=today()?"":e.target.value;render()});
document.addEventListener("click",e=>{const b=e.target.closest("[data-dday]");if(!b||b.disabled)return;const k=+b.dataset.dday;
  const d=doneDay&&doneDay<today()?doneDay:today();doneDay=k===0?"":k<0?prevDay(d):nextDay(d);if(doneDay>=today())doneDay="";
  render();const nb=document.querySelector(`[data-dday="${CSS.escape(k)}"]`);if(nb&&!nb.disabled)nb.focus()});
function nightFix(t){
  if(t.status!=="done"||!t.doneAt||!t.doneDate)return "";const at=new Date(t.doneAt);if(at.getHours()>=6)return "";const real=ymd(at);
  if(t.doneDate===real)return `<button class="mini night" type="button" data-nday="${esc(t.id)}" data-to="${prevDay(real)}" title="خلص الساعة ${at.getHours()||12} بالليل">احسبه على ${esc(dayName(prevDay(real)))}</button>`;
  if(t.doneDate===prevDay(real))return `<button class="mini night on" type="button" data-nday="${esc(t.id)}" data-to="${real}" title="محسوب على اليوم اللي قبله">رجّعه لـ${esc(dayName(real))}</button>`;
  return "";
}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-nday]");if(!b)return;const t=tasks.find(x=>x.id===b.dataset.nday);
  /* dayAt = the doneAt this choice was made for: tells the daily sheet the day was picked by hand (dsDoneDay) */
  const undo=undoOf(b.dataset.nday);
  if(await write(b.dataset.nday,{doneDate:b.dataset.to,...(evOn()&&t?{dayAt:t.doneAt}:{})}))toast("اتحسب على "+dayName(b.dataset.to),undo(),b.dataset.nday)});
