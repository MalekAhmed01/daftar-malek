/* ===== Content archive (24 Dec): an idea that was dropped is put away, not deleted. arch = {at, reason} on the same video; the status,
   fields and script stay as they are. Hidden from the board, table and counts; only «استرجاع» brings it back; nothing removes it by itself. */
let ctArchView=false, ctArchQ="", ctPick=null, ctArchAsk=null;
CT_IC.archive='<path d="M3 4h18v4H3zM5 8v12h14V8M10 12h4"/>';
// the video's open tasks and their open sub-tasks: dropping one without the other would leave them behind
const ctOpenTasks=ids=>{
  const own=tasks.filter(t=>t.status!=="done"&&ids.includes(t.videoId));
  return [...own,...own.flatMap(t=>subsOf(t.id).filter(s=>s.status!=="done"&&!own.includes(s)))];
};
// «تحديد»: a press or Enter/Space on a card or row picks it; the focus stays on it
function ctPickToggle(id){
  if(ctPick.has(id))ctPick.delete(id);else ctPick.add(id);
  render();
  const el=[...document.querySelectorAll(".ct-board [data-vid],.ct-tbl tr[data-vid]")].find(x=>x.dataset.vid===id);
  if(el)ctVidFocus(el);
}
const ctArchMenuItem=v=>`<div class="ct-sep"></div>`+(v.arch
  ?`<button type="button" class="ct-mi ct-mi-btn" role="menuitem" data-ctunarch="${esc(v.id)}">${ctIc("archive")}<span>استعادة</span></button>`
  :`<button type="button" class="ct-mi ct-mi-btn" role="menuitem" data-ctarch="${esc(v.id)}">${ctIc("archive")}<span>أرشفة</span></button>`);

function ctArchSheet(){
  const el=document.getElementById("ct-arch"),a=ctArchAsk;
  if(!el)return;
  if(!a){el.hidden=true;el.innerHTML="";return}
  const vs=videos.filter(v=>a.ids.includes(v.id)),open=ctOpenTasks(a.ids);
  const name=vs.length===1?`«${esc(clip(vs[0].title||"بدون عنوان",40))}»`:`${vs.length} فيديوهات`;
  const opt=(k,label)=>`<button type="button" class="ct-chip${a.task===k?" on":""}" data-ctarchtask="${esc(k)}" aria-pressed="${a.task===k}">${label}</button>`;
  el.innerHTML=`<div class="ct-modal ct-arch-box" role="dialog" aria-modal="true" aria-label="أرشفة">
    <b>أرشفة ${name}</b>
    <label for="ct-arch-why">سبب الإلغاء (اختياري)</label>
    <input id="ct-arch-why" class="ct-in" type="text" maxlength="200" value="${esc(a.why)}">
    ${open.length?`<div>يوجد ${open.length===1?`مهمة مفتوحة: «${esc(clip(open[0].title,40))}»`:`${open.length} مهام مفتوحة`}</div>
    <div class="ct-arch-row" role="group" aria-label="المهام المفتوحة">${opt("drop","إغلاقها كملغاة")}${opt("keep","تبقى مفتوحة")}</div>`:""}
    <div class="ct-arch-row"><button type="button" class="ct-btn pri" data-ctarchok="1">${ctIc("archive")}أرشفة</button><button type="button" class="ct-btn" data-ctarchno="1">إلغاء</button></div>
  </div>`;
  el.hidden=false;
}
function ctArchAskFor(ids){
  ids=ids.filter(id=>videos.some(v=>v.id===id&&!v.arch));
  if(!ids.length)return;
  if(ids.includes(ctOpenId))ctFlush();
  ctArchAsk={ids,why:"",task:"drop"};
  ctArchSheet();
  const i=document.getElementById("ct-arch-why");if(i&&!matchMedia("(pointer:coarse)").matches)i.focus();
}
const ctArchClose=()=>{ctArchAsk=null;ctArchSheet()};

async function ctSetArch(id,arch){
  const v=videos.find(x=>x.id===id);
  if(!v)return;
  v.arch=arch;v.updatedAt=Date.now();
  await ctWriteVideo(id,{arch,updatedAt:v.updatedAt},false);
}
async function ctArchive(){
  const a=ctArchAsk;
  if(!a)return;
  const at=Date.now(),reason=(a.why||"").trim();
  const dropped=a.task==="drop"?ctOpenTasks(a.ids).map(({id,closeNote="",dropReason=""})=>({id,was:{closeNote,dropReason}})):[];
  ctArchClose();
  ctPick=null;
  if(a.ids.includes(ctOpenId))ctClose(true);
  for(const id of a.ids)await ctSetArch(id,{at,reason});
  /* dropped, not done: no done date, so no done list or counter has it */
  for(const {id} of dropped)await write(id,{status:"done",dropped:true,droppedDate:today(),dropReason:reason,closeNote:"ملغاة: الفيديو في الأرشيف"+(reason?"، "+reason:""),doneDate:null,doneAt:null});
  render();
  toast(a.ids.length>1?`تمت أرشفة ${a.ids.length}`:"تمت الأرشفة",async()=>{
    for(const id of a.ids)await ctSetArch(id,null);
    for(const {id,was} of dropped)await write(id,{status:"open",dropped:false,droppedDate:null,...was});
    render();
  });
}
async function ctUnarchive(id){
  await ctSetArch(id,null);
  render();ctPaintDetail();
  toast("تمت الاستعادة من الأرشيف");
}

// ---------- the archive list ----------
function ctArchList(){
  const cfg=ctCfg(),q=sNorm(ctArchQ.trim()),selF=cfg.fields.find(f=>f.type==="select");
  const text=v=>vscripts[v.id]?ctBlocksOf(vscripts[v.id],cfg).map(b=>b.x).join(" "):"";
  const list=videos.filter(v=>v.arch&&(!q||sNorm(v.title).includes(q)||sNorm(text(v)).includes(q))).sort((a,b)=>b.arch.at-a.arch.at);
  const miss=q&&!vscriptsLoaded?`<div class="ct-empty" role="status">${vscriptsErr?"تعذّر تحميل نصوص الفيديوهات، والبحث لا يشملها.":"جارٍ تحميل نصوص الفيديوهات…"}</div>`:"";
  if(!list.length)return miss||`<div class="ct-empty">${q?"لا نتائج.":"الأرشيف فارغ."}</div>`;
  return miss+list.map(v=>{
    const meta=[selF&&(v.f||{})[selF.id],ctStObj(v.status,cfg).name,"الأرشفة: "+fmtShort(ymd(new Date(v.arch.at)))].filter(Boolean).map(esc).join(" · ");
    return `<div class="ct-arow" data-ctarow="${esc(v.id)}">
      <button type="button" class="ct-arow-main" data-ctaopen="${esc(v.id)}"><b>${esc(v.title||"بدون عنوان")}</b><small>${meta}</small>${v.arch.reason?`<small>السبب: ${esc(v.arch.reason)}</small>`:""}</button>
      <button type="button" class="ct-btn" data-ctunarch="${esc(v.id)}">استعادة</button></div>`;
  }).join("");
}
{const _cv=contentView;contentView=function(){
  let html=_cv.apply(this,arguments);
  if(!videosLoaded||videosErr)return html;
  const n=videos.filter(v=>v.arch).length;
  const box=document.createElement("div");box.innerHTML=html;
  const main=box.querySelector(".ct-main"),head=box.querySelector(".ct-head"),tools=box.querySelector(".ct-tools"),stage=box.querySelector(".ct-stage");
  if(!main||!tools)return html;
  if(ctArchView){
    head.innerHTML=`<b class="ct-arch-title">الأرشيف (${n})</b><span class="ct-sp"></span><button type="button" class="ct-btn" data-ctarchview="0">رجوع</button>`;
    stage.innerHTML=`<input id="ct-arch-q" class="ct-in ct-arch-q" type="search" placeholder="بحث في العنوان والسكريبت" aria-label="بحث في الأرشيف" value="${esc(ctArchQ)}"><div id="ct-arch-list">${ctArchList()}</div>`;
  }else{
    const add=tools.querySelector("[data-ctnew]");
    (add===tools.lastElementChild?add:add.nextElementSibling).insertAdjacentHTML("beforebegin",`<button type="button" class="ct-chip${ctPick?" on":""}" data-ctpick="1" aria-pressed="${!!ctPick}">${ctIc("check")}تحديد</button><button type="button" class="ct-chip" data-ctarchview="1">${ctIc("archive")}الأرشيف (${n})</button>`);
    if(ctPick){
      add.classList.remove("pri");   // the bar's «أرشفة» is the main button now
      /* a video that a filter hides, or that is gone, is not archived with the ones on screen */
      const seen=new Set(ctFilteredVideos(ctCfg()).map(v=>v.id));ctPick.forEach(id=>{if(!seen.has(id))ctPick.delete(id)});
      box.querySelectorAll("[data-vid]").forEach(el=>{const on=ctPick.has(el.dataset.vid);el.classList.toggle("ct-picked",on);(el.querySelector("button.ct-t")||el).setAttribute("aria-pressed",on)});
      main.insertAdjacentHTML("beforeend",`<div class="ct-pickbar" role="group" aria-label="المحدد"><span>المحدد: ${ctPick.size}</span><span class="ct-sp"></span><button type="button" class="ct-btn pri" data-ctpickarch="1"${ctPick.size?"":" disabled"}>${ctIc("archive")}أرشفة</button><button type="button" class="ct-btn" data-ctpick="1">إلغاء</button></div>`);
    }
  }
  return box.innerHTML;
}}
// an archived card that is open says so. A function, not a text: in a replacement text «$&» in the reason would copy the page's own HTML into it
{const _dh=ctDetailHtml;ctDetailHtml=function(v){
  const html=_dh.apply(this,arguments);
  if(v.tpl||!v.arch)return html;
  return html.replace('<textarea id="ct-title"',()=>`<div class="ct-notice">${ctIc("archive")}<span>هذا الفيديو في الأرشيف.${v.arch.reason?" السبب: "+esc(v.arch.reason):""}</span><button type="button" class="ct-btn" data-ctunarch="${esc(v.id)}">استعادة</button></div><textarea id="ct-title"`);
}}
{const _g=goView;goView=function(k){if(k!=="more"){ctArchView=false;ctPick=null;ctArchQ="";ctArchClose()}return _g.apply(this,arguments)}}   // «المزيد» is a sheet over the section

/* capture: in «تحديد» a press on a card picks it, before the card's own «open» */
document.addEventListener("click",e=>{
  if(view!=="content")return;
  const t=e.target;
  if(t.closest("[data-ctarchno]")||t.id==="ct-arch"){ctArchClose();return}
  if(t.closest("[data-ctarchok]")){ctArchive();return}
  const tk=t.closest("[data-ctarchtask]");
  if(tk){ctArchAsk.task=tk.dataset.ctarchtask;ctArchSheet();return}
  const ar=t.closest("[data-ctarch]");
  if(ar){ctPopClose(false);ctArchAskFor([ar.dataset.ctarch]);return}
  const un=t.closest("[data-ctunarch]");
  if(un){ctPopClose(false);ctUnarchive(un.dataset.ctunarch);return}
  const av=t.closest("[data-ctarchview]");
  if(av){ctArchView=av.dataset.ctarchview==="1";ctPick=null;ctArchQ="";if(ctArchView)ctEnsureScripts();ctClose(true);return}
  const ao=t.closest("[data-ctaopen]");
  if(ao){ctOpen(ao.dataset.ctaopen);return}
  if(t.closest("[data-ctpick]")){ctPick=ctPick?null:new Set();ctClose(true);return}
  if(t.closest("[data-ctpickarch]")){ctArchAskFor([...ctPick]);return}
  const c=ctPick&&t.closest(".ct-board [data-vid],.ct-tbl tr[data-vid]");
  if(c){
    e.stopPropagation();e.preventDefault();
    ctPickToggle(c.dataset.vid);
  }
},true);
document.addEventListener("input",e=>{
  if(e.target.id==="ct-arch-why"&&ctArchAsk){ctArchAsk.why=e.target.value;return}
  if(e.target.id==="ct-arch-q"){ctArchQ=e.target.value;const l=document.getElementById("ct-arch-list");if(l)l.innerHTML=ctArchList()}
});
document.addEventListener("keydown",e=>{
  if(view!=="content")return;
  if(e.target.id==="ct-arch-why"&&e.key==="Enter"){e.preventDefault();ctArchive();return}
  if(e.key!=="Escape")return;
  if(ctArchAsk){e.preventDefault();e.stopImmediatePropagation();ctArchClose()}
  else if(ctPick&&!ctOpenId){e.preventDefault();e.stopImmediatePropagation();ctPick=null;render()}
},true);
