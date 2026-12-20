/* ---- trash ---- */
let trash=[], trashCol=null;
async function toTrash(kind,item,subs){if(!trashCol||!item)return;const {id,...data}=item;
  try{await trashCol.doc("x"+sid()).set({kind,id,data,subs:(subs||[]).map(({id,...d})=>({id,data:d})),title:kind==="note"?item.text:item.title,deletedAt:Date.now()})}catch(_){}}
async function restoreTrash(xid){const x=trash.find(y=>y.id===xid);if(!x)return;
  try{if(x.kind==="note")await notesCol.doc(x.oid).set(x.data);
    else if(x.kind==="video"){await ctRestoreVideo(x)}
    else{if(x.data&&x.data.parentId&&!tasks.some(t=>t.id===x.data.parentId))x.data=Object.assign({},x.data,{parentId:""});
      await col.doc(x.oid).set(x.data);for(const s of x.subs||[])await col.doc(s.id).set(s.data);
      if(x.data&&x.data.parentId){await new Promise(r=>setTimeout(r,0));await syncParent(x.data.parentId)}}
    await trashCol.doc(xid).delete();toast("رجع ✓")}catch(_){toast("مارجعش، جرّب تاني")}}
const WEEK=7*864e5;
/* ---- settings ---- */
let areaCfg=null, setDraft=null;
async function saveSets(){const d=setDraft;if(!d)return;
    const list=d.list.map(([k,n])=>[k,(n||"").trim()||(BASE_AREAS.find(x=>x[0]===k)||[,"قسم"])[1]]);const names=Object.fromEntries(list);
    const kinds={};Object.keys(d.kinds).forEach(k=>{kinds[k]=d.kinds[k].map(([kk,nn])=>[kk,(nn||"").trim()]).filter(x=>x[1])});
    const items=d.routine.map(i=>({id:i.id,t:(i.t||"").trim()})).filter(i=>i.t);
    if(!items.length){toast("الروتين لازم يبقى فيه عنصر واحد على الأقل");return}
    try{await db.collection("config").doc("areas").set({list,names,kinds,hidden:d.hidden});await db.collection("config").doc("routine").set({items});
      const mv=d.moves;d.moves={};for(const t of tasks.filter(t=>mv[t.area]))await write(t.id,{area:mv[t.area],kind:""});
      areaCfg={list,names,kinds,hidden:d.hidden};applyAreaCfg();routineItems=items;renderChips&&renderChips();toast("اتحفظ ✓")}catch(_){toast("ماتحفظش، جرّب تاني")}}
let setsT=null;const queueSave=()=>{clearTimeout(setsT);setsT=setTimeout(saveSets,350)};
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
  const fa=document.getElementById("f-area");if(fa){const v=fa.value;fa.innerHTML=AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");if(AREA[v])fa.value=v}}
function settingsView(){
  if(!setDraft)setDraft={list:AREAS.map(a=>[a[0],a[1]]),kinds:JSON.parse(JSON.stringify(KINDS)),hidden:[...KHIDE],routine:routineItems.map(i=>({...i})),moves:{},ask:-1};
  const d=setDraft;
  const FIXED={work:"كل نوع هنا بيبقى تاب جوه «شغل».",personal:"«شخصي» بيظهر لوحده تحت تسكات اليوم."};
  const TRASH=`<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>`;
  const areasHtml=`<div class="ar-list">`+d.list.map(([k,name],i)=>{const all=tasks.filter(t=>t.area===k).length,open=tasks.filter(t=>t.area===k&&t.status!=="done"&&!t.parentId).length;
    const ask=d.ask===i?`<div class="del-ask"><span>فيه ${all} تاسك في «${esc(name)}». انقلهم لـ</span><select id="sa-move" aria-label="انقلهم لقسم">${d.list.filter((_,j)=>j!==i).map(([kk,nn])=>`<option value="${kk}">${esc(nn)}</option>`).join("")}</select><span class="da-b"><button class="mini danger" type="button" data-sadelok="${i}">انقل وامسح</button><button class="mini" type="button" data-sadelno="1">إلغاء</button></span></div>`:"";
    const kinds=`${(d.kinds[k]||[]).map(([kk,nn],j)=>{const off=d.hidden.includes(k+":"+kk);
        return `<span class="kc ${off?"off":""}"><input type="text" data-skind="${k}|${j}" value="${esc(nn)}" size="${Math.max(3,[...nn].length)}" aria-label="اسم النوع" maxlength="24"><button type="button" class="kx" data-shide="${k}:${kk}" title="${off?"رجّع النوع":"خبّي النوع"}" aria-label="${off?"رجّع النوع":"خبّي النوع"}">${off?"↺":"×"}</button></span>`}).join("")}
        <button type="button" class="kc add" data-skadd="${k}">+ نوع</button>${FIXED[k]?`<span class="ar-note">${FIXED[k]}</span>`:""}`;
    return `<div class="ar" data-ari="${i}"><div class="ar-h">
        <span class="ar-grip" draggable="true" data-ardrag="${i}" title="اسحب عشان ترتّب" aria-hidden="true"><svg width="10" height="16" viewBox="0 0 10 16"><g fill="currentColor"><circle cx="2" cy="3" r="1.4"/><circle cx="8" cy="3" r="1.4"/><circle cx="2" cy="8" r="1.4"/><circle cx="8" cy="8" r="1.4"/><circle cx="2" cy="13" r="1.4"/><circle cx="8" cy="13" r="1.4"/></g></svg></span>
        <input type="text" class="ar-name" data-sname="${i}" value="${esc(name)}" aria-label="اسم القسم" maxlength="30">
        <span class="ar-n">${open?`${open} مفتوح`:"فاضي"}</span>
        <span class="ar-btns"><button type="button" class="x" data-saup="${i}" aria-label="حرّك «${esc(name)}» لفوق" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-sadown="${i}" aria-label="حرّك «${esc(name)}» لتحت" ${i<d.list.length-1?"":"disabled"}>↓</button>
        ${FIXED[k]?`<span class="x ghost" title="القسم ده أساسي ومينفعش يتمسح"></span>`:`<button type="button" class="x del" data-sadel="${i}" aria-label="امسح قسم «${esc(name)}»" title="امسح القسم">${TRASH}</button>`}</span></div>
      ${ask}<div class="ar-kinds">${kinds}</div></div>`}).join("")+`</div><div class="srow"><button type="button" class="mini" data-saadd="1">+ قسم جديد</button></div>`;
  const rtHtml=d.routine.map((it,i)=>`<div class="srow"><input type="text" data-srt="${i}" value="${esc(it.t)}" aria-label="عنصر الروتين" maxlength="40">
      <button type="button" class="x" data-srtup="${i}" aria-label="لفوق" ${i?"":"disabled"}>↑</button><button type="button" class="x" data-srtdel="${i}" aria-label="شيله">×</button></div>`).join("");
  const now=Date.now();
  const tr=trash.slice().sort((a,b)=>b.deletedAt-a.deletedAt);
  focusView();const pomoBox=pomoSetHtml.replace(/<details class="fset" id="fset-box"[^>]*>/,'<details class="fset" id="fset-box" open>').replace("<summary>الإعدادات</summary>","<summary>التايمر</summary>");
  return appSetHtml()+`<section class="section"><h2>الأقسام وأنواعها</h2><div class="sets">${areasHtml}
      <div class="note">أي تعديل بيتحفظ لوحده. الأنواع اللي بتخبّيها مش بتظهر في التسكات الجديدة، والتسكات القديمة بتفضل زي ما هي.</div></div></section>
    <section class="section"><h2>الروتين الثابت</h2><div class="sets">${rtHtml}<div class="srow"><button type="button" class="mini" data-srtadd="1">+ عنصر</button><button type="button" class="mini" data-srtpray="1">+ الصلوات الخمس</button></div></div></section>

    ${goalsSetHtml()}
    <section class="section">${pomoBox}</section>
    <section class="section"><h2>المساعد</h2><div class="sets"><div class="srow"><span style="flex:1">${aiCfg&&aiCfg.key?`متربط ✓ (${esc(AI_PROV[aiCfg.prov]?.name||"")} · ${esc(aiCfg.model||"")})`:"مش متربط. محتاج مفتاح مجاني مرة واحدة."}</span><button class="mini" type="button" data-aisetopen="1">${aiCfg&&aiCfg.key?"عدّل":"اربط"}</button></div></div></section>
    <section class="section"><h2>الكالندر</h2><div class="sets"><div class="srow"><span style="flex:1">${calCfg?"متربط ✓ الميتنجات بتتضاف لوحدها.":"مش متربط. الميتنجات بتفتح الكالندر متكتبة."}</span><button class="mini" type="button" data-calsetup="1">${calCfg?"عدّل":"اربط"}</button></div></div></section>
    <section class="section"><h2>المحذوفات<small>${tr.length}</small></h2>
      <div class="note" style="padding:0 16px 8px">أي حاجة بتمسحها بتفضل هنا أسبوع، وبعدها بتتمسح لوحدها.</div>
      ${tr.length?tr.map(x=>{const left=Math.max(1,Math.ceil((x.deletedAt+WEEK-now)/864e5));return `<div class="trash-row"><span class="tt">${esc(clip(x.title||"",70))}<small>${x.kind==="note"?"نوت":x.kind==="video"?"فيديو":"تاسك"}${(x.subs||[]).length?` ومعاه ${x.subs.length} فرعي`:""} · هيتمسح خالص بعد ${left===1?"يوم":left+" أيام"}</small></span><button class="mini" type="button" data-restore="${x.id}">رجّعه</button></div>`}).join(""):`<div class="empty">مفيش حاجة ممسوحة.</div>`}</section>
    <section class="section"><h2>GitHub</h2><div class="sets"><div class="srow"><span style="flex:1">الداتا بتتحفظ في ريبو daftar-malek-data.</span><button class="mini" type="button" data-ghset="1">الاتصال بـ GitHub</button></div></div></section>`;
}
document.addEventListener("input",e=>{if(!setDraft)return;const t=e.target;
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
  if(b.dataset.srtdel){d.routine.splice(+b.dataset.srtdel,1);render();queueSave();return}
  if(b.dataset.sreset){setDraft=null;render();toast("اترجعت زي ما كانت");return}
  if(b.dataset.restore){restoreTrash(b.dataset.restore);return}
  if(b.dataset.aisetopen){openAi();aiShowSet=!!(aiCfg&&aiCfg.key);paintAi();return}
  if(b.dataset.ghset){const g=$("#gh-settings");if(g)g.click();return}
});
document.addEventListener("keydown",e=>{if(e.key!=="n"&&e.key!=="N"&&e.key!=="ى")return;if(e.ctrlKey||e.metaKey||e.altKey)return;const a=document.activeElement;
  if(a&&(a.tagName==="INPUT"||a.tagName==="TEXTAREA"||a.tagName==="SELECT"||a.isContentEditable))return;if(!$("#overlay").hidden||aiOpen)return;
  e.preventDefault();if(view!=="today"){view="today";setTabs();render()}const q=$("#qa-title");if(q){q.focus();q.scrollIntoView({block:"center"})}});
document.addEventListener("click",e=>{
  if(e.target.closest("[data-paper]")){$("#paper-btn").click();return}
  if(e.target.closest("[data-qamore]")){const t=$("#qa-title").value.trim(),a=$("#qa-area").value;openEditor(null);$("#f-title").value=t;$("#f-area").value=a;fillKinds(qaKindEff());if(a==="work")$("#f-client").value=findClient(t);clientInfo();$("#f-today").checked=true;$("#qa-title").value="";qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;return}
});
