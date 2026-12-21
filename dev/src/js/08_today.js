function todayView(todayList,doneToday){
  const late=todayList.filter(t=>!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());
  const lateIds=new Set(late.map(t=>t.id));
  const now=todayList.filter(t=>!lateIds.has(t.id));lateFoldable=now.length>0;
  const plan=sortTasks(now), mine=[];
  const doneShown=doneToday.filter(t=>isTop(t)||!doneToday.some(p=>p.id===t.parentId));
  const rd=(routineDays[today()]||{}).done||{};const rdn=routineItems.filter(i=>rd[i.id]).length;
  const pendingReview=notes.filter(n=>n.by==="claude"&&!n.resolved).length;
  const grp=(key,title,list,opts,extra="",act="")=>list.length?foldSectionP(key,`<span class="h-t">${title}${extra}</span>`,list,opts,act):"";
  return dsBar()+dsCards()+cdnPin()+meetStrip()+quickAdd2()+
    `<div class="today-strip">${rtFold()?`<button type="button" class="rt-done" data-rtopen="1" aria-expanded="false" aria-label="الروتين خلص كله، افتحه">الروتين <span aria-hidden="true">✓</span></button>`:""}<div class="rt-strip ${rtFold()?"rt-hide":""}" role="group" aria-label="الروتين"><span class="rt-l"><span class="rt-w">الروتين </span><small>${rdn}/${routineItems.length}</small></span>${routineItems.map(i=>`<button type="button" class="rt ${rd[i.id]?"on":""}" data-rt="${i.id}" aria-pressed="${!!rd[i.id]}"><span class="box">${rd[i.id]?"✓":""}</span><span>${esc(i.t)}</span></button>`).join("")}</div>
      </div>`+
    goalsBox("today")+
    (todayList.length?"":doneShown.length?`<div class="empty big-empty all-done" role="status">${rdn<routineItems.length?"خلصت كل التسكات النهارده":"خلصت كل حاجة النهارده"} <span aria-hidden="true">✓</span> <button type="button" class="h-link" data-nav="upcoming">بص على الجاي</button></div>`
      :`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق<span class="kbd-hint"> ودوس Enter</span>.</div>`)+
    grp("t:late","متأخر",sortTasks(late),{timer:true,lateRow:true},"",`<button type="button" class="late-all" data-lateall="1">كلهم للنهارده</button>`)+
    grp("t:plan","النهارده",plan,{timer:true})+
    grp("t:mine","شخصي",mine,{timer:true})+
    (doneShown.length?foldSection("t:done",`<span class="h-t">خلص النهارده</span>`,doneShown,{showPlan:false},""):"")+
    (()=>{const T=today(),dl=tasks.filter(t=>t.status==="done"&&t.dropped&&!t.doneDate&&t.droppedDate===T&&!tasks.some(p=>p.id===t.parentId&&p.dropped&&p.droppedDate===T));
      return dl.length?foldSection("t:drop",`<span class="h-t">اتشالت النهارده</span>`,dl,{showPlan:false},""):""})()}

document.addEventListener("click",async e=>{
  const rm=e.target.closest("[data-rowmenu]");if(rm){const t=tasks.find(x=>x.id===rm.dataset.rowmenu);if(!t)return;const onT=inToday(t)||(t.planDate&&t.planDate>today());
    openMenu(rm,`<button type="button" role="menuitem" data-pomo="${t.id}">${IC.play}<span>ابدأ التايمر</span></button>
      <button type="button" role="menuitem" data-plan="${t.id}"><span>${onT?(view==="today"?"شيله من النهارده (من غير يوم)":"شيله من يومه"):"حطه النهارده"}</span></button>
      ${!t.repeat&&t.planDate&&t.planDate<today()&&!isLong(t)?`<button type="button" role="menuitem" data-keeptoday="${t.id}"><span>النهارده</span></button>`:""}
      ${t.repeat?"":`<button type="button" role="menuitem" data-tomorrow="${t.id}"><span>بكره</span></button>`}
      ${t.repeat?"":`<button type="button" role="menuitem" data-dayother="${t.id}"><span>يوم تاني…</span></button>`}
      <button type="button" role="menuitem" data-edit="${t.id}"><span>افتح التفاصيل</span></button>
      <button type="button" role="menuitem" class="pop-del" data-rowdel="${t.id}"><span>امسح</span></button>`,"حاجات تانية");return}
  const tm=e.target.closest("[data-tomorrow]");if(tm){const t=tasks.find(x=>x.id===tm.dataset.tomorrow);if(!t)return;if((t.planDate||"")===plusDays(1)){toast("هو أصلاً بكره");return}const was=t.planDate||"";
    toast(was&&was<=today()?"اتأجل لبكره":"اتنقل لبكره",undoMove(t),t.id);if(!await write(t.id,{planDate:plusDays(1)}))return;render()}});

document.addEventListener("change",e=>{if(e.target.id==="snd-on"){tickOn=e.target.checked;try{localStorage.setItem("tickSound",tickOn?"1":"0")}catch(_){}if(tickOn)sndDone()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-sndtest]")){const o=tickOn;tickOn=true;sndDone();setTimeout(sndUndo,700);tickOn=o}});

function settingsIndex(html){const names=[];let i=0;
  html=html.replace(/<section class="section"( id="[^"]*")?( hidden)?>(\s*(?:<details[^>]*>\s*<summary>([^<]+)<\/summary>|<h2>([^<]+)))/g,(m,id,hid,rest,sum,h2)=>{const n=(h2||sum||"").trim();if(hid)return m;const k="set-"+(i++);names.push([k,n]);
    return `<section class="section" id="${id?id.slice(5,-1):k}" data-setsec="${k}">${rest}`});
  html=html.replace(/data-setsec="(set-\d+)"/g,(m,k)=>m);
  const nav=`<nav class="set-nav" aria-label="أجزاء الإعدادات">${names.map(([k,n])=>`<button type="button" class="chip" data-setgo="${k}">${esc(n)}</button>`).join("")}</nav>`;
  return nav+html}
document.addEventListener("click",e=>{const b=e.target.closest("[data-setgo]");if(!b)return;const s=document.querySelector(`[data-setsec="${b.dataset.setgo}"]`);if(s){s.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"start"});const f=s.querySelector("input,button,select,summary");if(f)f.focus({preventScroll:true})}});

const PRI_KEY=t=>t.pri==="red"?"red":t.pri==="black"||!t.pri?"black":"blue";
function priRuns(list,opts){const lv=new Set(list.map(PRI_KEY));let prev=null,out="";
  list.forEach(t=>{const k=PRI_KEY(t);if(k!==prev){prev=k;if(k!=="blue"&&lv.size>1)out+=`<div class="pri-run p-${k}"><i class="pdot p-${k}" aria-hidden="true"></i>${PRI_N[k]}</div>`}out+=row(t,opts)});return out}
function foldSectionP(key,title,list,opts,act=""){const shut=key==="t:late"?lateShut():folded.has(key);
  return `<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="${key}" aria-expanded="${!shut}">${ARR}${title}</button>${act}<small>${list.length}</small></h2>${shut?"":priRuns(list,opts)}</section>`}

{const hs=document.querySelector("header .h-sub"),c=document.getElementById("counts");if(hs&&c)hs.append(c)}

document.addEventListener("click",async e=>{
  const k=e.target.closest("[data-keeptoday]");if(k){const t=tasks.find(x=>x.id===k.dataset.keeptoday);if(!t)return;const was=t.planDate;
    await write(t.id,{planDate:today()});render();toast("اتحط في النهارده",async()=>{await write(t.id,{planDate:was});render()});return}
  if(!e.target.closest("[data-lateall]"))return;
  const late=tasks.filter(t=>inToday(t)&&!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());if(!late.length)return;
  const was=late.map(t=>[t.id,t.planDate]);
  window.evSrc="bulk";try{for(const t of late)await write(t.id,{planDate:today()})}finally{window.evSrc=null}
  render();toast(late.length===1?"اتحط في النهارده":`اتحطوا في النهارده (${late.length})`,async()=>{for(const [id,d] of was)await write(id,{planDate:d});render()})});

let rtOpen=false;
const rtFold=()=>{if(rtOpen||!routineItems.length)return false;const rd=(routineDays[today()]||{}).done||{};return routineItems.every(i=>rd[i.id])};
document.addEventListener("click",e=>{if(!e.target.closest("[data-rtopen]"))return;rtOpen=true;render();const f=document.querySelector("[data-rt]");if(f)f.focus()});

let lateFoldable=false,lateSet=null;try{const v=localStorage.getItem("lateFold")||"";if(v.startsWith(today()+":"))lateSet=v.split(":")[1]}catch(_){}
const lateShut=()=>lateSet?lateSet==="shut":lateFoldable;
document.addEventListener("click",e=>{const b=e.target.closest('[data-fold="t:late"]');if(!b)return;e.stopImmediatePropagation();
  lateSet=lateShut()?"open":"shut";try{localStorage.setItem("lateFold",today()+":"+lateSet)}catch(_){}render();const nb=document.querySelector('[data-fold="t:late"]');if(nb)nb.focus()},true);

let sideWide=false,sideOpenG={areas:false,more:false};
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

