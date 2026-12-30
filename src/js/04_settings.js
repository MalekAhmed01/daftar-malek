/* ---- trash ---- */
let trash=[], trashCol=null;
async function toTrash(kind,item,subs){if(!trashCol||!item)return;const {id,...data}=item;
  try{await trashCol.doc("x"+sid()).set({kind,id,data,subs:(subs||[]).map(({id,...d})=>({id,data:d})),title:kind==="note"?item.text:item.title,deletedAt:Date.now()+siteOff})}catch(_){}}
/* the note of a video is made again under the same id (50_watch.js), so there can be a newer one: its words stay, and the old ones come above them, with
   what the newer one lacks. false: the notes have not come, so nobody knows */
async function restoreNote(x){
  if(arrived.notes!==true){toast("لم تُحمَّل الملاحظات بعد. حاول بعد لحظة.");return false}
  const now=notes.find(n=>n.id===x.oid),old=x.data||{};
  if(!now){await notesCol.doc(x.oid).set(old);return true}
  const was=now.text||"",o=old.text||"",text=!was.trim()||o.includes(was)?o:!o.trim()||was.includes(o)?was:o.replace(/\s+$/,"")+"\n\n"+was;
  if(now.items||old.items||text.length>20000){await notesCol.doc("n"+sid()).set(old);return true}
  const more={},own=watchList.find(v=>"n"+v.id===x.oid);
  for(const k of ["client","color","area"])if(old[k]&&!now[k])more[k]=old[k];
  if(old.title&&old.title!==now.title&&(!now.title||own&&now.title===wvTitle(own)))more.title=old.title;
  if(old.labels&&old.labels.length)more.labels=[...new Set([...(now.labels||[]),...old.labels])];
  if(now.resolved&&!old.resolved)more.resolved=false;
  await notesCol.doc(x.oid).patch({text,editedAt:Date.now(),...more},{text:{was}});
  return true}
async function restoreTrash(xid){const x=trash.find(y=>y.id===xid);if(!x)return;
  try{if(x.kind==="note"){if(!await restoreNote(x))return}
    else if(x.kind==="video"){await ctRestoreVideo(x)}
    else{if(x.data&&x.data.parentId&&!tasks.some(t=>t.id===x.data.parentId))x.data=Object.assign({},x.data,{parentId:""});
      /* create: a copy that another device brought back first, and changed since, stays as it is (the demo's store has only set) */
      const put=(id,d)=>{const r=col.doc(id);return (r.create||r.set)(d)};
      await put(x.oid,x.data);for(const s of x.subs||[])await put(s.id,s.data);
      if(x.data&&x.data.parentId){await new Promise(r=>setTimeout(r,0));await syncParent(x.data.parentId)}}
    await trashCol.doc(xid).delete();toast("رجع ✓")}catch(_){toast("مارجعش، جرّب تاني")}}
const WEEK=7*864e5;
/* ---- settings ---- */
let areaCfg=null, setDraft=null;
/* what was changed in the habits since the page was opened, as rows (38_doc_merge.js): one that another device added meanwhile stays */
function setHabits(was,now){
  const left=was.filter(o=>now.some(i=>i.id===o.id)).map(o=>o.id),order=now.filter(i=>left.includes(i.id)).map(i=>i.id),moved=left.join()!==order.join();
  return was.filter(o=>!now.some(i=>i.id===o.id)).map(o=>({id:o.id,_del:true})).concat(now.flatMap((i,at)=>{
    const o=was.find(x=>x.id===i.id);
    return !o?[{...i,_add:at}]:moved?[{id:i.id,_move:at,...(o.t!==i.t?{t:i.t}:{})}]:o.t!==i.t?[{...i}]:[]}))}
async function saveSets(){const d=setDraft;if(!d)return;
    const list=d.list.map(([k,n])=>[k,(n||"").trim()||(BASE_AREAS.find(x=>x[0]===k)||[,"قسم"])[1]]);const names=Object.fromEntries(list);
    const kinds={};Object.keys(d.kinds).forEach(k=>{kinds[k]=d.kinds[k].map(([kk,nn])=>[kk,(nn||"").trim()]).filter(x=>x[1])});
    const items=d.routine.map(i=>({id:i.id,t:(i.t||"").trim()})).filter(i=>i.t),rows=setHabits(d.was,items);
    try{await db.collection("config").doc("areas").set({list,names,kinds,hidden:d.hidden});if(rows.length)await db.collection("config").doc("routine").patch({items:rows},{items:"rows"},{items:d.was});
      const mv=d.moves;d.moves={};for(const t of tasks.filter(t=>mv[t.area]))await write(t.id,{area:mv[t.area],kind:""});
      areaCfg={list,names,kinds,hidden:d.hidden};applyAreaCfg();
      if(rows.length){routineItems=docMerge({items:routineItems},{items:rows},{items:"rows"}).items;d.was=items.map(i=>({...i}))}renderChips&&renderChips();if(setsHush)setsHush=false;else toast("اتحفظ ✓")}catch(_){setsHush=false;if(movedOn()){setDraft=null;render()}toast("ماتحفظش، جرّب تاني")}}
let setsHush=false;   // a message with «رجوع» is up: «saved» would take it away
let setsT=null;let setsTyped=false;   // a name was typed and its box has not been left yet
/* a redraw under the box being typed in also says «change»: a name that is empty while its box is in use is not deleted yet */
const setsEmpty=()=>{const a=document.activeElement,d=a&&a.dataset;
  return !!d&&(d.sname!==undefined||!!d.skind||d.srt!==undefined)&&!a.value.trim()};
const queueSave=()=>{clearTimeout(setsT);setsTyped=false;
  setsT=setTimeout(()=>{setsT=null;if(setsEmpty()){setsTyped=true;return}saveSets()},350)};
/* the page is going away, or signing out */
function setsFlush(){if(!setsT&&!setsTyped)return;
  // a name that is only cleared so far: saving would delete it
  const d=setDraft,blank=n=>!(n||"").trim();
  if(!d||d.list.some(x=>blank(x[1]))||Object.values(d.kinds).some(l=>l.some(x=>blank(x[1])))||d.routine.some(i=>blank(i.t)&&routineItems.some(r=>r.id===i.id)))return;
  clearTimeout(setsT);setsT=null;setsTyped=false;return saveSets()}
document.addEventListener("change",e=>{const t=e.target;if(view==="settings"&&setDraft&&(t.dataset.sname!==undefined||t.dataset.skind||t.dataset.srt!==undefined))queueSave()});

const BASE_AREAS=AREAS.map(a=>a.slice()), BASE_KINDS=JSON.parse(JSON.stringify(KINDS));
let KHIDE=new Set();
function applyAreaCfg(){const c=areaCfg||{};
  const list=Array.isArray(c.list)&&c.list.length?c.list:BASE_AREAS.map(a=>[a[0],(c.names&&c.names[a[0]])||a[1]]);
  AREAS.length=0;Object.keys(AREA).forEach(k=>delete AREA[k]);
  const _okKey=x=>Array.isArray(x)&&typeof x[0]==="string"&&x[0].length>0&&x[0].length<=60&&!/[\s"'<>&`\\]/.test(x[0]);
  list.filter(_okKey).forEach(([k,n])=>{n=String(n??"");AREAS.push([k,n]);AREA[k]=n;if(!KINDS[k])KINDS[k]=[]});
  Object.keys(KINDS).forEach(k=>{const l=(c.kinds&&c.kinds[k])||BASE_KINDS[k]||[];KINDS[k].length=0;l.filter(_okKey).forEach(x=>KINDS[k].push([x[0],String(x[1]??"")]))});
  KHIDE=new Set(c.hidden||[]);
  const fa=document.getElementById("f-area");if(fa){const v=fa.value;fa.innerHTML=AREAS.map(([k,n])=>`<option value="${esc(k)}">${esc(n)}</option>`).join("");if(AREA[v])fa.value=v}}
/* 22 Dec: one card per group, one row per setting: the name (and a line about it) on one side, the control on the other.
   setSec = a group (k: its key in the index, nav: its short name there); setRow = any control; setSwitch = on/off, the whole row is the label. */
const setSec=(k,nav,title,body,o={})=>({k,nav:esc(nav),html:`<section class="section set-sec" id="${esc(o.id||"set-"+k)}" data-setsec="${esc(k)}" tabindex="-1" aria-label="${esc(title)}"><h2>${esc(title)}${o.small?`<small>${o.small}</small>`:""}</h2><div class="sets set-card">${body}</div>${o.note?`<p class="set-note">${o.note}</p>`:""}</section>`});
const setText=(name,desc)=>`<span class="set-t"><span>${esc(name)}</span>${desc?`<small>${desc}</small>`:""}</span>`;
const setRow=(name,desc,ctl,cls="")=>`<div class="set-row ${esc(cls)}" role="group" aria-label="${esc(name)}">${setText(name,desc)}<div class="set-c">${ctl}</div></div>`;
const setSwitch=(name,desc,attrs,on)=>`<label class="set-row">${setText(name,desc)}<input type="checkbox" role="switch" class="swt" ${attrs} ${on?"checked":""}></label>`;
const setNum=(name,desc,attrs,unit="")=>`<label class="set-row">${setText(name,desc)}<span class="set-c"><input type="number" ${attrs}>${unit?`<span class="set-u">${unit}</span>`:""}</span></label>`;
function settingsPage(){const L=settingsGroups();
  return `<div class="set-page"><div class="set-wrap"><nav class="set-nav" aria-label="أجزاء الإعدادات">${L.map(g=>`<button type="button" data-setgo="${esc(g.k)}">${g.nav}</button>`).join("")}</nav><div class="set-main">${L.map(g=>g.html).join("")}</div></div></div>`}
function setGo(k){const s=document.querySelector(`[data-setsec="${CSS.escape(k)}"]`);if(!s)return;
  s.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"auto":"smooth",block:"start"});s.focus({preventScroll:true});setHere(k)}
/* the index marks the group on screen: the last one whose top passed the upper part of the window. A group picked from the index stays marked until the next scroll by hand (the last groups are too short to reach the top). */
let setPick="";
function setHere(pick){if(view!=="settings")return;const secs=[...document.querySelectorAll("[data-setsec]")];if(!secs.length)return;if(pick)setPick=pick;
  const k=setPick||(secs.filter(s=>s.getBoundingClientRect().top<innerHeight*.3).pop()||secs[0]).dataset.setsec;
  document.querySelectorAll("[data-setgo]").forEach(b=>b.dataset.setgo===k?b.setAttribute("aria-current","true"):b.removeAttribute("aria-current"))}
["wheel","touchmove","keydown","pointerdown"].forEach(t=>addEventListener(t,()=>{setPick=""},{passive:true}));
addEventListener("scroll",()=>setHere(),{passive:true});
document.addEventListener("click",e=>{const b=e.target.closest("[data-setgo]");if(b)setGo(b.dataset.setgo)});
function settingsGroups(){
  if(!setDraft)setDraft={list:AREAS.map(a=>[a[0],a[1]]),kinds:JSON.parse(JSON.stringify(KINDS)),hidden:[...KHIDE],routine:routineItems.map(i=>({...i})),was:routineItems.map(i=>({...i})),moves:{},ask:-1};
  const d=setDraft;
  const FIXED={work:"كل نوع هنا بيبقى تاب جوه «شغل».",personal:"«شخصي» بيظهر لوحده تحت تسكات اليوم."};
  const TRASH=`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>`;
  const areasHtml=`<div class="ar-list">`+d.list.map(([k,name],i)=>{const all=tasks.filter(t=>t.area===k).length,open=tasks.filter(t=>t.area===k&&t.status!=="done"&&!t.parentId).length;
    const ask=d.ask===i?`<div class="del-ask"><span>فيه ${all} تاسك في «${esc(name)}». انقلهم لـ</span><select id="sa-move" aria-label="انقلهم لقسم">${d.list.filter((_,j)=>j!==i).map(([kk,nn])=>`<option value="${kk}">${esc(nn)}</option>`).join("")}</select><span class="da-b"><button class="mini danger" type="button" data-sadelok="${i}">انقل وامسح</button><button class="mini" type="button" data-sadelno="1">إلغاء</button></span></div>`:"";
    const kinds=`${(d.kinds[k]||[]).map(([kk,nn],j)=>{const off=d.hidden.includes(k+":"+kk);
        return `<span class="kc ${off?"off":""}"><input type="text" data-skind="${esc(k)}|${j}" value="${esc(nn)}" size="${Math.max(3,[...nn].length)}" aria-label="اسم النوع" maxlength="24"><button type="button" class="kx" data-shide="${esc(k)}:${kk}" title="${off?"رجّع النوع":"خبّي النوع"}" aria-label="${off?"رجّع النوع":"خبّي النوع"}">${off?"↺":"×"}</button></span>`}).join("")}
        <button type="button" class="kc add" data-skadd="${esc(k)}">+ نوع</button>${FIXED[k]?`<span class="ar-note">${FIXED[k]}</span>`:""}`;
    return `<div class="ar" data-ari="${i}"><div class="ar-h">
        <span class="ar-grip" draggable="true" data-ardrag="${i}" title="اسحب عشان ترتّب" aria-hidden="true"><svg width="10" height="16" viewBox="0 0 10 16"><g fill="currentColor"><circle cx="2" cy="3" r="1.4"/><circle cx="8" cy="3" r="1.4"/><circle cx="2" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="2" cy="13" r="1.4"/><circle cx="8" cy="13" r="1.4"/></g></svg></span>
        <input type="text" class="ar-name" data-sname="${i}" value="${esc(name)}" aria-label="اسم القسم" maxlength="30">
        <span class="ar-n">${open?`${open} مفتوح`:"فاضي"}</span>
        <span class="ar-btns"><button type="button" class="x" data-saup="${i}" aria-label="حرّك «${esc(name)}» لفوق" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-sadown="${i}" aria-label="حرّك «${esc(name)}» لتحت" ${i<d.list.length-1?"":"disabled"}>↓</button>
        ${FIXED[k]?`<span class="x ghost" title="القسم ده أساسي ومينفعش يتمسح"></span>`:`<button type="button" class="x del" data-sadel="${i}" aria-label="امسح قسم «${esc(name)}»" title="امسح القسم">${TRASH}</button>`}</span></div>
      ${ask}<div class="ar-kinds">${kinds}</div></div>`}).join("")+`</div><div class="set-add"><button type="button" class="mini" data-saadd="1">+ قسم جديد</button></div>`;
  const rtHtml=d.routine.map((it,i)=>`<div class="set-row set-ed"><input type="text" data-srt="${i}" value="${esc(it.t)}" aria-label="اسم العادة" maxlength="40">
      <button type="button" class="x" data-srtup="${i}" aria-label="نقل «${esc(it.t)}» لأعلى" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-srtdel="${i}" aria-label="حذف «${esc(it.t)}»">×</button></div>`).join("");
  const now=Date.now()+siteOff;
  const tr=trash.slice().sort((a,b)=>b.deletedAt-a.deletedAt);
  const trHtml=tr.length?tr.map(x=>{const left=Math.max(1,Math.ceil((x.deletedAt+WEEK-now)/864e5));
    return `<div class="set-row trash-row"><span class="set-t"><span dir="auto">${esc(clip(x.title||"",70))}</span><small>${x.kind==="note"?"نوت":x.kind==="video"?"فيديو":"تاسك"}${(x.subs||[]).length?` ومعاه ${x.subs.length} فرعي`:""} · هيتمسح خالص بعد ${left===1?"يوم":left+" أيام"}</small></span><button class="mini" type="button" data-restore="${esc(x.id)}">رجّعه</button></div>`}).join(""):`<div class="set-empty">مفيش حاجة ممسوحة.</div>`;
  const link=(on,yes,no)=>`<span class="set-st ${on?"on":""}">${on?"متربط ✓":"مش متربط."}</span> ${on?yes:no}`;
  const links=[
    setRow("المساعد",link(aiCfg&&aiCfg.key,`${esc(AI_PROV[aiCfg&&aiCfg.prov]?.name||"")} · ${esc(aiCfg&&aiCfg.model||"")}`,"محتاج مفتاح مجاني مرة واحدة."),`<button class="mini" type="button" data-aisetopen="1">${aiCfg&&aiCfg.key?"عدّل":"اربط"}</button>`),
    setRow("الكالندر",link(calCfg,"الميتنجات بتتضاف لوحدها.","الميتنجات بتفتح الكالندر متكتبة."),`<button class="mini" type="button" data-calsetup="1">${calCfg?"عدّل":"اربط"}</button>`),
    slSettingsRow(),
    setRow("GitHub","الداتا بتتحفظ في ريبو daftar-malek-data.",`<button class="mini" type="button" data-ghset="1">الاتصال بـ GitHub</button>`),
  ].join("");
  const ds=dsSettingsRow();
  return [
    setSec("app","الدفتر","الدفتر",appSetHtml()),
    setSec("menu","القايمة","الأقسام اللي تظهر في القايمة",menuSetHtml(),{note:"لو شيلت قسم، بياناته بتفضل محفوظة وتقدر ترجّعه في أي وقت."}),
    setSec("areas","الأقسام","الأقسام وأنواعها",areasHtml,{note:"أي تعديل بيتحفظ لوحده. الأنواع اللي بتخبّيها مش بتظهر في التسكات الجديدة، والتسكات القديمة بتفضل زي ما هي."}),
    setSec("routine","العادات","العادات اليومية",`${rtHtml}<div class="set-add"><button type="button" class="mini" data-srtadd="1">+ عادة</button><button type="button" class="mini" data-srtpray="1">+ الصلوات الخمس</button></div>`),
    ds&&setSec("sheet","الشيت اليومي","الشيت اليومي",ds),
    goalsSetHtml(),
    setSec("timer","التايمر","التايمر",pomoSetHtml()),
    setSec("assistant","المساعد","المساعد",aiAboutHtml()),
    setSec("links","الربط","الربط بخدمات تانية",links),
    setSec("news","الجديد","الجديد في الدفتر",newsSetHtml()),
    setSec("trash","المحذوفات","المحذوفات",trHtml,{small:tr.length||"",note:"أي حاجة بتمسحها بتفضل هنا أسبوع، وبعدها بتتمسح لوحدها."}),
  ].filter(Boolean);
}
document.addEventListener("input",e=>{if(!setDraft)return;const t=e.target;
  if(t.dataset.sname!==undefined||t.dataset.skind||t.dataset.srt!==undefined)setsTyped=true;
  if(t.dataset.sname!==undefined)setDraft.list[+t.dataset.sname][1]=t.value;
  if(t.dataset.skind){const [k,i]=t.dataset.skind.split("|");setDraft.kinds[k][+i][1]=t.value}
  if(t.dataset.srt)setDraft.routine[+t.dataset.srt].t=t.value});
document.addEventListener("click",async e=>{
  if(e.target.closest("#open-settings")){view=view==="settings"?"today":"settings";setDraft=null;setTabs();render();scrollTo(0,0);return}
  if(view!=="settings")return;const b=e.target.closest("button");if(!b)return;const d=setDraft;
  if(b.dataset.saadd){const k="a"+sid().slice(-6);d.list.push([k,"قسم جديد"]);d.kinds[k]=[];render();queueSave();const ins=document.querySelectorAll("[data-sname]");const l=ins[ins.length-1];if(l){l.focus();l.select()}return}
  if(b.dataset.saup){const i=+b.dataset.saup;if(i>0){[d.list[i-1],d.list[i]]=[d.list[i],d.list[i-1]];d.ask=-1;render();queueSave();const f=document.querySelector(`[data-saup="${i-1}"]`);if(f&&!f.disabled)f.focus()}return}
  if(b.dataset.sadown){const i=+b.dataset.sadown;if(i<d.list.length-1){[d.list[i+1],d.list[i]]=[d.list[i],d.list[i+1]];d.ask=-1;render();queueSave();const f=document.querySelector(`[data-sadown="${i+1}"]`);if(f&&!f.disabled)f.focus()}return}
  if(b.dataset.sadel){const i=+b.dataset.sadel,k=d.list[i][0];if(tasks.some(t=>t.area===k)){d.ask=i;render();return}d.list.splice(i,1);d.ask=-1;render();queueSave();return}
  if(b.dataset.sadelno){d.ask=-1;render();return}
  if(b.dataset.sadelok){const i=+b.dataset.sadelok,k=d.list[i][0],to=$("#sa-move").value;d.moves[k]=to;Object.keys(d.moves).forEach(x=>{if(d.moves[x]===k)d.moves[x]=to});d.list.splice(i,1);d.ask=-1;render();queueSave();toast("القسم اتمسح وتسكاته اتنقلت");return}
  if(b.dataset.skadd){const k=b.dataset.skadd;(d.kinds[k]=d.kinds[k]||[]).push(["k"+sid().slice(-5),"نوع جديد"]);render();queueSave();const ins=document.querySelectorAll(`[data-skind^="${k}|"]`);const l=ins[ins.length-1];if(l){l.focus();l.select()}return}
  if(b.dataset.shide){const v=b.dataset.shide;d.hidden=d.hidden.includes(v)?d.hidden.filter(x=>x!==v):[...d.hidden,v];render();queueSave();return}
  if(b.dataset.srtpray){const have=new Set(d.routine.map(i=>i.id)),add=DS_PRAY.filter(p=>!have.has(p.id));
    if(!add.length){toast("الصلوات الخمس موجودة");return}d.routine.unshift(...add.map(p=>({...p})));render();queueSave();toast("اتضافت الصلوات الخمس");return}
  if(b.dataset.srtadd){d.routine.push({id:"r"+sid().slice(-6),t:""});render();const ins=document.querySelectorAll("[data-srt]");ins[ins.length-1].focus();return}
  if(b.dataset.srtup){const i=+b.dataset.srtup;if(i>0){[d.routine[i-1],d.routine[i]]=[d.routine[i],d.routine[i-1]];render();queueSave()}return}
  if(b.dataset.srtdel){const at=+b.dataset.srtdel,[it]=d.routine.splice(at,1);render();queueSave();if(it&&it.t.trim()){setsHush=true;toast("تم حذف العادة",()=>rtBack(it,at))}return}
  if(b.dataset.sreset){setDraft=null;render();toast("اترجعت زي ما كانت");return}
  if(b.dataset.restore){restoreTrash(b.dataset.restore);return}
  if(b.dataset.aisetopen){openAi();aiShowSet=!!(aiCfg&&aiCfg.key);paintAi();return}
  if(b.dataset.ghset){const g=$("#gh-settings");if(g)g.click();return}
});
document.addEventListener("click",e=>{
  if(e.target.closest("[data-paper]")){$("#paper-btn").click();return}
  if(e.target.closest("[data-qamore]")){const t=$("#qa-title").value.trim(),a=$("#qa-area").value;openEditor(null);$("#f-title").value=t;$("#f-area").value=a;fillKinds(qaKindEff());if(a==="work")$("#f-client").value=findClient(t);clientInfo();$("#f-today").checked=true;$("#qa-title").value="";qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;return}
});
