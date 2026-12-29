let menuHide=new Set();
const mnHidden=k=>k==="habits"?!hbOn:k==="money"?!mnyOn:k==="countdown"?!cdnOn:
  k==="analytics"?menuHide.has("analytics")&&menuHide.has("week"):menuHide.has(k);   // whoever kept the old week page keeps this one
function mnApply(d){
  const x=d&&d.exists&&d.data?d.data():null,h=x&&Array.isArray(x.hidden)?x.hidden.filter(k=>typeof k==="string"):[];
  menuHide=new Set(h);
  if(view==="content"&&mnHidden("content"))goView("today");else render();
}
{const _mnGo=goView;goView=function(k){if(k==="content"&&mnHidden("content"))k="today";return _mnGo.call(this,k)}}
document.addEventListener("change",async e=>{
  if(!e.target||e.target.id!=="mn-content")return;
  if(e.target.checked)menuHide.delete("content");else menuHide.add("content");
  render();
  try{await db.collection("config").doc("menu").set({hidden:[...menuHide]})}catch(_){toast("ماتحفظش، جرّب تاني")}
});
let pjMetaOpen=false;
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

function pjMetaBlock(t){if(t.course||t.book)return "";
  const due=pjDue(t),w=pjWaiting(t),goal=t.project&&t.project.goal||"";
  if(pjMetaOpen)return `<form id="pjm-form" class="pj-meta-form"><label for="pjm-goal">الهدف (سطر واحد)</label><input id="pjm-goal" maxlength="200" value="${esc(goal)}" placeholder="إيه اللي يعتبر المشروع خلص؟">
    <label for="pjm-date">الديدلاين</label><input id="pjm-date" type="date" value="${esc((t.project&&t.project.targetDate)||"")}">
    <div class="pj-acts"><button class="btn" type="submit">احفظ</button><button type="button" class="h-link" data-pjmeta="close">إلغاء</button></div></form>`;
  const bits=[];
  if(goal)bits.push(`<div class="pj-goal" dir="auto">${esc(goal)}</div>`);
  if(due)bits.push(`<span class="pj-due ${due.late?"late":""}">${esc(fmtShort(due.d))}${due.txt?" · "+due.txt:""}</span>`);
  if(w.length)bits.push(`<span class="pj-wt">${w.length} مستنيين: ${esc(w.map(x=>(x.waitingOn.who||"حد")).filter((v,i,a)=>a.indexOf(v)===i).join("، "))}</span>`);
  return `<div class="pj-metabox">${bits.join("")}<button type="button" class="h-link" data-pjmeta="open">${goal||due?"عدّل الهدف والديدلاين":"حدد هدف وديدلاين"}</button></div>`}

function pjCardMeta(t){if(t.course||t.book)return "";const due=pjDue(t),w=pjWaiting(t).length;
  return (due||w)?`<span class="pj-cm">${due?`<span class="${due.late?"late":""}">${esc(fmtShort(due.d))}${due.txt?" · "+due.txt:""}</span>`:""}${w?`<span>${w} مستنيين</span>`:""}</span>`:""}

let wtKind="",wtAdding=false;try{wtKind=localStorage.getItem("wtKind")||""}catch(_){}
const wtList=()=>(KINDS.work||[]).filter(k=>!KHIDE.has("work:"+k[0]));
const wtActive=()=>wtKind==="__none"||wtList().some(k=>k[0]===wtKind)?wtKind:"";
function wtFilter(l){const a=wtActive();return !a?l:a==="__none"?l.filter(t=>!t.kind):l.filter(t=>t.kind===a)}
const wtKindFor=area=>area==="work"&&view==="all"&&areaFilter==="work"&&wtActive()&&wtActive()!=="__none"?wtActive():"";
function wtStrip(){if(areaFilter!=="work")return "";
  const ks=wtList(),open=tasks.filter(t=>isOpen(t)&&isTop(t)&&t.area==="work");
  const cnt=k=>open.filter(t=>t.kind===k).length,none=open.filter(t=>!t.kind||!ks.some(k=>k[0]===t.kind)).length,a=wtActive();
  const tab=(key,label,n)=>`<button type="button" class="wt-tab" data-wtk="${esc(key)}" aria-pressed="${a===key}">${esc(label)}${n!=null?`<small>${n}</small>`:""}</button>`;
  const form=wtAdding?`<form class="wt-form" id="wt-form"><input id="wt-name" maxlength="24" placeholder="اسم التاب" aria-label="اسم التاب"><button class="btn" type="submit">أضف</button><button type="button" class="h-link" data-wtadd="0">إلغاء</button></form>`
    :`<button type="button" class="wt-tab wt-add" data-wtadd="1">+ تاب</button>`;
  const presets=!ks.length&&!wtAdding?`<div class="wt-hint">قسّم الشغل لتابات: <button type="button" class="h-link" data-wtpre="شغل الشركة">+ شغل الشركة</button> <button type="button" class="h-link" data-wtpre="شغل خاص">+ شغل خاص</button> أو اكتب اسم تاني.</div>`:"";
  return `<div class="wt-tabs" role="group" aria-label="تابات الشغل">${ks.length?tab("","الكل",open.length)+ks.map(k=>tab(k[0],k[1],cnt(k[0]))).join("")+(none?tab("__none","من غير تاب",none):""):""}${form}${ks.length?`<button type="button" class="h-link wt-edit" data-nav="settings">تعديل التابات</button>`:""}</div>${presets}`}
async function kindAdd(area,name){name=String(name||"").trim().slice(0,24);if(!name||!KINDS[area])return null;
  const ex=KINDS[area].find(k=>k[1]===name);if(ex){toast("النوع ده موجود");return ex[0]}
  const key="k"+sid().slice(-5);KINDS[area].push([key,name]);
  try{const list=AREAS.map(a=>[a[0],a[1]]),names=Object.fromEntries(list),kinds={};Object.keys(KINDS).forEach(k=>{kinds[k]=KINDS[k].map(x=>[x[0],x[1]])});
    await db.collection("config").doc("areas").set({list,names,kinds,hidden:[...KHIDE]});areaCfg={list,names,kinds,hidden:[...KHIDE]};applyAreaCfg()}
  catch(_){KINDS[area].pop();toast("ماتحفظش، جرّب تاني");return null}
  toast("اتضاف «"+name+"»");return key}
async function wtAddTab(name){const key=await kindAdd("work",name);if(!key)return;
  wtKind=key;try{localStorage.setItem("wtKind",wtKind)}catch(_){}wtAdding=false;render()}
document.addEventListener("click",e=>{
  const t=e.target.closest("[data-wtk]");if(t){e.stopPropagation();wtKind=t.dataset.wtk;try{localStorage.setItem("wtKind",wtKind)}catch(_){}render();return}
  const a=e.target.closest("[data-wtadd]");if(a){e.stopPropagation();wtAdding=a.dataset.wtadd==="1";render();if(wtAdding){const i=$("#wt-name");if(i)i.focus()}return}
  const p=e.target.closest("[data-wtpre]");if(p){e.stopPropagation();wtAddTab(p.dataset.wtpre)}},true);
document.addEventListener("submit",e=>{const f=e.target.closest("#wt-form");if(!f)return;e.preventDefault();e.stopPropagation();wtAddTab($("#wt-name").value)},true);

document.addEventListener("change",e=>{if(e.target.id!=="f-kind"||e.target.value!=="__new")return;const n=$("#f-kindnew");n.hidden=false;n.focus()},true);
document.addEventListener("keydown",async e=>{if(e.target.id!=="f-kindnew"||e.key!=="Enter")return;e.preventDefault();e.stopPropagation();
  const key=await kindAdd($("#f-area").value,e.target.value);if(key){fillKinds(key);syncStage()}else{fillKinds("")}},true);
document.addEventListener("blur",e=>{if(e.target.id==="f-kindnew"&&!e.target.value.trim()){fillKinds("")}},true);

let qaKindSel="",qaKindAdding=false;
const qaKindEff=()=>{const a=qaAreaSel||"work";const ok=k=>k&&(KINDS[a]||[]).some(x=>x[0]===k);return ok(qaKindSel)?qaKindSel:(ok(wtKindFor(a))?wtKindFor(a):"")};
const qaKindName=()=>{const k=qaKindEff();return k?(((KINDS[qaAreaSel]||[]).find(x=>x[0]===k))||[])[1]||"":""};
document.addEventListener("click",e=>{
  const b=e.target.closest("#qa-kindbtn");if(b){e.stopPropagation();const a=qaAreaSel||"work";
    openMenu(b,mi('data-qakind=""',"من غير نوع",{checked:!qaKindEff()})+(KINDS[a]||[]).filter(k=>!KHIDE.has(a+":"+k[0])).map(([k,n])=>mi(`data-qakind="${esc(k)}"`,esc(n),{checked:qaKindEff()===k})).join("")+mi('data-qakind="__new"',"+ نوع جديد"),"النوع");return}
  const m=e.target.closest("[data-qakind]");if(m){e.stopPropagation();const v=m.dataset.qakind;closeMenu(true);
    if(v==="__new"){qaKindAdding=true;render();setTimeout(()=>{const i=$("#qa-kindnew");if(i)i.focus()},0);return}
    qaKindSel=v;paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0)}},true);
document.addEventListener("keydown",async e=>{if(e.target.id!=="qa-kindnew")return;
  if(e.key==="Escape"){qaKindAdding=false;render();return}
  if(e.key!=="Enter")return;e.preventDefault();e.stopPropagation();const key=await kindAdd(qaAreaSel||"work",e.target.value);qaKindAdding=false;if(key)qaKindSel=key;render()},true);

function subPick(sel){const cur=tasks.find(x=>x.id===sel);if(!cur)return"";const root=parentOf(cur)||cur;
  const subs=subsOf(root.id).filter(x=>x.status!=="done");if(!subs.length)return"";
  return `<select id="fs-sub" aria-label="الخطوة اللي هتركز عليها"><option value="${esc(root.id)}" ${sel===root.id?"selected":""}>التاسك كله</option>`+
    subs.map(s=>`<option value="${esc(s.id)}" ${sel===s.id?"selected":""}>${esc(s.title)}</option>`).join("")+`</select>`}
document.addEventListener("click",e=>{const b=e.target.closest("[data-fsedit]");if(!b)return;e.preventDefault();e.stopPropagation();
  const id=b.dataset.fsedit==="1"?fsTask:b.dataset.fsedit,t=tasks.find(x=>x.id===id);if(t)openEditor(t)},true);
document.addEventListener("click",async e=>{
  const rb=e.target.closest("[data-pomo-retask]");
  if(rb&&pomo){e.preventDefault();e.stopPropagation();
    const list=drawing(()=>tasks.filter(t=>t.status!=="done").sort((a,b)=>(b.id===pomo.id)-(a.id===pomo.id)||(inToday(b)-inToday(a))||String(a.title).localeCompare(String(b.title),"ar"))).slice(0,40);
    openMenu(rb,list.map(t=>{const p=parentOf(t);return mi(`data-retaskto="${esc(t.id)}"`,esc(t.title),{checked:t.id===pomo.id,hint:p?esc(p.title):""})}).join("")||`<div class="pop-date">مفيش تسكات</div>`,"غيّر التاسك");return}
  const rt=e.target.closest("[data-retaskto]");
  if(rt&&pomo){e.preventDefault();e.stopPropagation();const t=tasks.find(x=>x.id===rt.dataset.retaskto);if(!t)return;closeMenu(true);
    if(pomo.doneAt&&pomo.sesId&&sesCol){try{await sesCol.doc(pomo.sesId).update({taskId:t.id,title:t.title,area:t.area||"",client:t.client||""})}catch(_){toast("ماتغيّرتش، جرّب تاني");return}}
    pomo.id=t.id;pomo.title=t.title;if(view==="focus")fsTask=t.id,fsPicked=true;savePomo();paintPomo();render();toast(pomo.doneAt?"الجلسة اتنقلت على «"+t.title+"»":"التاسك اتغيّر");}
},true);
