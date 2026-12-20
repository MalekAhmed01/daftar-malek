let nFilter="",nNewLabels=[],nPick="",nEdit="",kd=null,kNoClick=0;
const kOrd=n=>typeof n.order==="number"?n.order:-(n.createdAt||0);
// masonry: cards go round the columns in order, so the order reads row by row like Keep
function kLayout(g){const ids=g._ids||[];const cards={};g.querySelectorAll(".kcard").forEach(c=>cards[c.dataset.nid]=c);
  const w=g.clientWidth,n=kListView?1:w<600?2:Math.max(1,Math.floor((w+16)/256));g.textContent="";const cols=[...Array(n)].map(()=>{const c=document.createElement("div");c.className="kcol";g.appendChild(c);return c});
  ids.forEach((id,i)=>{if(cards[id])cols[i%n].appendChild(cards[id])})}
function kAfter(){document.querySelectorAll(".kgrid").forEach(g=>{g._ids=[...g.querySelectorAll(".kcard")].map(c=>c.dataset.nid);kLayout(g)})}
addEventListener("resize",()=>{if(view==="notes"&&notesMode==="notes"&&!kd)kAfter()});
function kPlace(x,y){const c=kd.card;c.style.transform="none";const r=c.getBoundingClientRect();c.style.transform=`translate(${x-kd.gx-r.left}px,${y-kd.gy-r.top}px) rotate(1.5deg)`}
function kStart(){kd.on=true;const r=kd.card.getBoundingClientRect();kd.gx=kd.x0-r.left;kd.gy=kd.y0-r.top;kd.start=[...kd.grid._ids];
  kd.card.classList.add("kdragging");document.body.classList.add("kdrag-on");try{navigator.vibrate&&navigator.vibrate(15)}catch(_){}kPlace(kd.x,kd.y)}
function kEnd(save){const k=kd;kd=null;if(!k)return;clearTimeout(k.timer);if(!k.on)return;
  k.card.classList.remove("kdragging");k.card.style.transform="";document.body.classList.remove("kdrag-on");kNoClick=Date.now();
  if(!save){k.grid._ids=k.start;kLayout(k.grid);return}
  const ids=k.grid._ids;if(ids.join()===k.start.join())return;
  const vals=ids.map(id=>kOrd(notes.find(n=>n.id===id)||{})).sort((a,b)=>a-b);
  for(let i=1;i<vals.length;i++)if(vals[i]<=vals[i-1])vals[i]=vals[i-1]+1;
  ids.forEach((id,i)=>{const n=notes.find(x=>x.id===id);if(n&&kOrd(n)!==vals[i]){n.order=vals[i];writeNote(id,{order:vals[i]})}})}
document.addEventListener("pointerdown",e=>{if(e.button!==0)return;const c=e.target.closest&&e.target.closest(".kcard[data-kdrag]");
  if(!c||e.target.closest("button,input,textarea,select,a,.lab-pick"))return;const g=c.closest(".kgrid");if(!g||!g._ids)return;
  kd={id:c.dataset.nid,card:c,grid:g,x0:e.clientX,y0:e.clientY,x:e.clientX,y:e.clientY,on:false,touch:e.pointerType!=="mouse",last:0};
  if(kd.touch)kd.timer=setTimeout(()=>{if(kd&&!kd.on)kStart()},380)});
document.addEventListener("pointermove",e=>{if(!kd)return;kd.x=e.clientX;kd.y=e.clientY;const far=Math.hypot(e.clientX-kd.x0,e.clientY-kd.y0);
  if(!kd.on){if(kd.touch){if(far>8){clearTimeout(kd.timer);kd=null}return}if(far<6)return;kStart()}
  e.preventDefault();kPlace(e.clientX,e.clientY);
  if(Date.now()-kd.last<140)return;
  const t=document.elementFromPoint(e.clientX,e.clientY);const o=t&&t.closest(".kcard");
  if(o&&o!==kd.card&&o.closest(".kgrid")===kd.grid){const ids=kd.grid._ids,from=ids.indexOf(kd.id),to=ids.indexOf(o.dataset.nid);
    if(from>-1&&to>-1){ids.splice(from,1);ids.splice(to,0,kd.id);kd.last=Date.now();kLayout(kd.grid);kPlace(e.clientX,e.clientY)}}},{passive:false});
document.addEventListener("pointerup",()=>kEnd(true));
document.addEventListener("pointercancel",()=>kEnd(false));
document.addEventListener("touchmove",e=>{if(kd&&kd.on)e.preventDefault()},{passive:false});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&kd&&kd.on){e.preventDefault();kEnd(false)}},true);
document.addEventListener("click",e=>{if(Date.now()-kNoClick<350&&e.target.closest(".kgrid")){e.stopPropagation();e.preventDefault()}},true);
document.addEventListener("click",async e=>{const p=e.target.closest("[data-npin]");if(!p)return;const n=notes.find(x=>x.id===p.dataset.npin);if(!n)return;
  await writeNote(n.id,{pinned:!n.pinned});toast(n.pinned?"اتشال التثبيت":"اتثبتت فوق")});
try{nFilter=localStorage.getItem("noteLabel")||""}catch(_){}
const nLabelsOf=n=>Array.isArray(n.labels)?n.labels.filter(Boolean):[];
function allLabels(){const c={};notes.forEach(n=>nLabelsOf(n).forEach(l=>c[l]=(c[l]||0)+1));kLabStore.forEach(l=>{if(!(l in c))c[l]=0});return Object.keys(c).sort((a,b)=>c[b]-c[a]||a.localeCompare(b,"ar"))}
function labHue(s){let h=0;for(const ch of String(s))h=(h*31+ch.codePointAt(0))%360;return [12,35,95,150,190,215,265,320][h%8]}
const labChip=(l,attrs="",on=null)=>`<button type="button" class="lab-chip" style="--lh:${labHue(l)}" ${on===null?"":`aria-pressed="${on}"`} ${attrs}>${esc(l)}</button>`;
function labPicker(key,cur){const ls=[...new Set([...allLabels(),...cur])];
  return `<div class="lab-pick" data-labpick="${esc(key)}">${ls.map(l=>labChip(l,`data-labtog="${esc(key)}|${esc(l)}"`,cur.includes(l))).join("")}
    <input class="lab-new" data-labnew="${esc(key)}" maxlength="24" placeholder="+ تصنيف جديد" aria-label="تصنيف جديد"></div>`}
function noteCard2(n){const ls=nLabelsOf(n),ed=nEdit===n.id;
  return `<article class="kcard ${n.resolved?"done":""}" data-nid="${n.id}" ${n.resolved||ed?"":`data-kdrag="1"`}>
    ${ed?`<textarea class="k-ed" data-nedit="${n.id}" maxlength="2000" aria-label="عدّل النوت">${esc(n.text)}</textarea>`
      :`<div class="note-text k-text" ${n.resolved?"":`data-nedit-open="${n.id}" tabindex="0" role="button" aria-label="عدّل النوت"`}>${esc(n.text)}</div>`}
    ${ls.length?`<div class="k-labs">${ls.map(l=>labChip(l,`data-labfilter="${esc(l)}" title="اعرض «${esc(l)}» بس"`)).join("")}</div>`:""}
    <div class="note-top"><span class="by ${n.by==="claude"?"claude":""}">${n.by==="claude"?"كلود":"أنا"}</span><span>${esc(fmtShort(n.d||""))}</span>${n.area?`<span>${esc(AREA[n.area]||"")}</span>`:""}${n.resolved?`<span>${n.taskId||tasks.some(t=>t.noteId===n.id&&t.noteKind==="task")?"اتعملت تاسك":"خلصت"}</span>`:""}</div>
    ${nPick===n.id?labPicker(n.id,ls):""}
    <div class="note-actions">${n.resolved?`<button class="mini" type="button" data-nreopen="${n.id}">رجّعها</button>`
      :`<button class="mini" type="button" data-npin="${n.id}" aria-pressed="${!!n.pinned}">${n.pinned?"شيل التثبيت":"ثبّت"}</button><button class="mini" type="button" data-npick="${n.id}" aria-expanded="${nPick===n.id}">تصنيف</button><button class="mini" type="button" data-ntask="${n.id}">اعملها تاسك</button><button class="mini" type="button" data-nresolve="${n.id}">خلصت</button>`}
      <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`}
function notesView2(){
  const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");
  const labs=allLabels();if(nFilter&&nFilter!=="__none"&&!labs.includes(nFilter))nFilter="";
  const pass=n=>!nFilter||(nFilter==="__none"?!nLabelsOf(n).length:nLabelsOf(n).includes(nFilter));
  const open=notes.filter(n=>!n.resolved&&pass(n)).sort((a,b)=>kOrd(a)-kOrd(b)),pin=open.filter(n=>n.pinned),rest=open.filter(n=>!n.pinned), closed=notes.filter(n=>n.resolved&&pass(n)).sort((a,b)=>(b.resolvedAt||b.createdAt||0)-(a.resolvedAt||a.createdAt||0)).slice(0,60);
  const cnt=l=>notes.filter(n=>!n.resolved&&(l==="__none"?!nLabelsOf(n).length:nLabelsOf(n).includes(l))).length;
  const bar=labs.length?`<div class="lab-bar" role="group" aria-label="التصنيفات"><button type="button" class="lab-chip all" data-labfilter="" aria-pressed="${!nFilter}">الكل</button>${labs.map(l=>labChip(l,`data-labfilter="${esc(l)}"`,nFilter===l).replace("</button>",`<small>${cnt(l)}</small></button>`)).join("")}<button type="button" class="lab-chip none" data-labfilter="__none" aria-pressed="${nFilter==="__none"}">من غير تصنيف<small>${cnt("__none")}</small></button></div>`:"";
  const shut=!folded.has("notes-done-open");
  return `<form class="compose" id="note-form">
      <textarea id="n-text" maxlength="2000" placeholder="اكتب أي حاجة عايز ترجعلها، فكرة أو حاجة تقراها أو تعملها بعدين" aria-label="نوت جديدة"></textarea>
      ${labPicker("new",nNewLabels)}
      <div class="compose-row"><select id="n-area" aria-label="القسم">${areaOpts}</select><span style="flex:1"></span><button class="btn primary" type="submit">احفظ النوت</button></div></form>
    ${bar}
    <section class="section"><h2>${nFilter==="__none"?"من غير تصنيف":nFilter?esc(nFilter):"النوتس"}<small>${open.length}</small></h2>${open.length?(pin.length?`<div class="k-h">مثبتة</div><div class="kgrid" data-kgrid="pin">${pin.map(noteCard2).join("")}</div>${rest.length?`<div class="k-h">التانية</div>`:""}`:"")+(rest.length?`<div class="kgrid" data-kgrid="rest">${rest.map(noteCard2).join("")}</div>`:""):`<div class="empty">${nFilter?"مفيش نوتس مفتوحة في التصنيف ده.":"مفيش نوتس مفتوحة."}</div>`}</section>
    ${closed.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="notes-done-open" aria-expanded="${!shut}">${ARR}خلصت</button><small>${closed.length}</small></h2>${shut?"":`<div class="kgrid">${closed.map(noteCard2).join("")}</div>`}</section>`:""}`}
function setNFilter(v){nFilter=v;try{localStorage.setItem("noteLabel",v)}catch(_){}nNewLabels=v&&v!=="__none"?[v]:[];render()}
async function setNoteLabels(key,ls){if(key==="new"){nNewLabels=ls;const keep=$("#n-text")?$("#n-text").value:"";render();if($("#n-text"))$("#n-text").value=keep;return}
  await writeNote(key,{labels:ls})}
function nKeepText(){return $("#n-text")?$("#n-text").value:""}
document.addEventListener("click",async e=>{
  const f=e.target.closest("[data-labfilter]");if(f){setNFilter(f.dataset.labfilter);return}
  const p=e.target.closest("[data-npick]");if(p){nPick=nPick===p.dataset.npick?"":p.dataset.npick;const keep=nKeepText();render();if($("#n-text"))$("#n-text").value=keep;
    const i=document.querySelector(`[data-labnew="${nPick}"]`);if(i)i.focus();return}
  const t=e.target.closest("[data-labtog]");if(t){const s=t.dataset.labtog,i=s.indexOf("|"),key=s.slice(0,i),l=s.slice(i+1);
    const cur=key==="new"?[...nNewLabels]:nLabelsOf(notes.find(x=>x.id===key)||{});
    await setNoteLabels(key,cur.includes(l)?cur.filter(x=>x!==l):[...cur,l]);return}
  const o=e.target.closest("[data-nedit-open]");if(o){nEdit=o.dataset.neditOpen;const keep=nKeepText();render();if($("#n-text"))$("#n-text").value=keep;
    const ta=document.querySelector(`[data-nedit="${nEdit}"]`);if(ta){ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length);ta.style.height=ta.scrollHeight+"px"}}});
async function nSaveEdit(ta){const id=ta.dataset.nedit,v=ta.value.trim();nEdit="";const n=notes.find(x=>x.id===id);
  if(n&&v&&v!==n.text){await writeNote(id,{text:v});toast("اتعدلت")}else render()}
document.addEventListener("focusout",e=>{const ta=e.target.closest&&e.target.closest("[data-nedit]");if(ta&&nEdit===ta.dataset.nedit)nSaveEdit(ta)});
document.addEventListener("keydown",async e=>{const el=e.target;
  if(el.dataset&&el.dataset.neditOpen!==undefined&&(e.key==="Enter"||e.key===" ")){e.preventDefault();el.click();return}
  if(el.dataset&&el.dataset.nedit){if(e.key==="Escape"){e.preventDefault();e.stopPropagation();nEdit="";render();return}
    if(e.key==="Enter"&&(e.ctrlKey||e.metaKey)){e.preventDefault();el.blur();return}}
  if(el.dataset&&el.dataset.labnew&&e.key==="Enter"){e.preventDefault();const l=el.value.trim().replace(/\s+/g," ").slice(0,24);if(!l)return;const key=el.dataset.labnew;
    const cur=key==="new"?[...nNewLabels]:nLabelsOf(notes.find(x=>x.id===key)||{});if(!cur.includes(l))await setNoteLabels(key,[...cur,l]);
    const i=document.querySelector(`[data-labnew="${key}"]`);if(i)i.focus()}});
document.addEventListener("input",e=>{if(e.target.dataset&&e.target.dataset.nedit){e.target.style.height="auto";e.target.style.height=e.target.scrollHeight+"px"}});
