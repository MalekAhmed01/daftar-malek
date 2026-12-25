// A PDF for a book (#54): the file is kept on this device only (IndexedDB, not in the notebook: GitHub is no place for big files, #53).
// What syncs is what is in the book itself: my page, the reading log and the notes tied to a page.
var BK_MAX=200*1024*1024, BK_DB="daftar-books:"+location.pathname;
var bkMeta=bkMeta||{}, bkOpen="", bkUrl="";   // var: the first render can run before this file is reached   // bkMeta: task id → {name,size} | null (no file) | undefined (not looked yet)
function bkStore(mode,fn){return new Promise((res,rej)=>{const o=indexedDB.open(BK_DB,2);o.onupgradeneeded=()=>["files","covers"].forEach(n=>{if(!o.result.objectStoreNames.contains(n))o.result.createObjectStore(n)});o.onerror=()=>rej(o.error);
  o.onsuccess=()=>{const db=o.result,tx=db.transaction(["files","covers"],mode),r=fn(tx.objectStore("files"),tx.objectStore("covers"));db.onversionchange=()=>db.close();
    tx.oncomplete=()=>{db.close();res(r&&r.result)};tx.onabort=tx.onerror=()=>{db.close();rej(tx.error)}}})}
const bkGet=id=>bkStore("readonly",s=>s.get(id));
async function bkLook(id){if(bkMeta[id]!==undefined)return;bkMeta[id]=null;let f,c;try{f=await bkGet(id);c=await bkStore("readonly",(s,cs)=>cs.get(id))}catch(_){}
  if(!f||bkMeta[id])return;bkMeta[id]={name:f.name,size:f.blob.size,cover:c&&c.at===f.at?c.data:""};
  if(view==="project")render();else bkPaintCover(id);
  if(!bkMeta[id].cover)bkCover(id)}
/* a cover is the first page, drawn once. One book at a time, and none while a book is being read: each may be a 200 MB scan */
var bkCovers=Promise.resolve(),bkWait=new Set();
function bkCover(id){bkCovers=bkCovers.then(()=>bkOpen?void bkWait.add(id):bkDrawCover(id)).catch(()=>{});return bkCovers}
async function bkDrawCover(id){const f=await bkGet(id);if(!f)return;const lib=await bkLoad(),task=lib.getDocument({data:new Uint8Array(await f.blob.arrayBuffer()),useWasm:false,wasmUrl:bkHere("")});
  try{const page=await(await task.promise).getPage(1),vp=page.getViewport({scale:320/page.getViewport({scale:1}).width}),c=document.createElement("canvas");
    c.width=Math.floor(vp.width);c.height=Math.floor(Math.min(vp.height,2000));await page.render({canvas:c,viewport:vp}).promise;const data=c.toDataURL("image/jpeg",.8);let same=false;
    // looked at and written in one step: the file may have been deleted or replaced while its page was drawn
    await bkStore("readwrite",(s,cs)=>{const q=s.get(id);q.onsuccess=()=>{same=!!q.result&&q.result.at===f.at;if(same)cs.put({at:f.at,data},id)}});
    if(same&&bkMeta[id]){bkMeta[id].cover=data;bkPaintCover(id)}}
  finally{task.destroy()}}
// only the picture changes: a redraw of the page would take what is being typed on it
function bkPaintCover(id){const t=tasks.find(x=>x.id===id);if(t)document.querySelectorAll(`[data-bkcover="${CSS.escape(id)}"]`).forEach(e=>{e.outerHTML=bkCoverHtml(t)})}
function bkHue(s){let h=0;for(const c of String(s))h=(h*31+c.codePointAt(0))%360;return h};
function bkCoverHtml(t){const f=(bkMeta||{})[t.id];if(f&&f.cover)return `<img class="bk-cover" data-bkcover="${esc(t.id)}" src="${esc(f.cover)}" alt="">`;
  return `<span class="bk-cover bk-cloth" data-bkcover="${esc(t.id)}" style="--h:${bkHue(t.title)}" aria-hidden="true"><b dir="auto">${esc(t.title)}</b><small dir="auto">${esc((t.book||{}).author||"")}</small></span>`}
function bkPct(b){return b.total?Math.round(Math.min(b.page||0,b.total)/b.total*100):0}
// the shelf on top of «المشاريع»
function bookShelf(list){bkMeta=bkMeta||{};list.forEach(t=>{if(bkMeta[t.id]===undefined)setTimeout(()=>bkLook(t.id))});
  return `<section class="section bk-lib"><h2><span class="h-t">مكتبتي</span><small>${list.length}</small></h2><div class="bk-shelf">${list.map(t=>`<button type="button" class="bk-item" data-bkopen="${esc(t.id)}">${bkCoverHtml(t)}<span class="bk-t" dir="auto">${esc(t.title)}</span><span class="bk-prog"><i style="width:${bkPct(t.book)}%"></i></span><small>${bkPct(t.book)}%</small></button>`).join("")}</div></section>`}
function bkSize(n){return n<1048576?Math.max(1,Math.round(n/1024))+" ك.ب":(n/1048576).toFixed(1)+" م.ب"}
function bookFileBlock(t){bkMeta=bkMeta||{};const id=t.id,f=bkMeta[id],notesList=[...((t.book||{}).notes||[])].sort((a,b)=>a.p-b.p);
  if(f===undefined)setTimeout(()=>bkLook(id));
  return `<section class="section bk-file"><div class="bk-hero">${bkCoverHtml(t)}<div class="bk-hinfo">
    ${f?`<button type="button" class="btn primary bk-go" data-bkread="${esc(id)}">متابعة القراءة · ص ${esc((t.book||{}).page||1)}</button>
      <div class="bk-f"><bdi>${esc(f.name)}</bdi><small>${bkSize(f.size)}</small><button type="button" class="mini danger" data-bkfiledel="${esc(id)}">حذف الملف</button></div>`
     :`<label class="btn bk-up">رفع ملف PDF<input type="file" accept="application/pdf,.pdf" data-bkfile="${esc(id)}" class="sr-only"></label>`}
    <p class="note">الملف محفوظ على هذا الجهاز فقط ولا ينتقل إلى أجهزتك الأخرى. موضع القراءة والملاحظات تنتقل مع الدفتر. احتفظ بنسخة من الملف عندك.</p></div></div></section>
  ${notesList.length?`<section class="section bk-notes"><h2><span class="h-t">ملاحظات الكتاب</span><small>${notesList.length}</small></h2>
    ${notesList.map(n=>`<div class="bk-note"><button type="button" class="bk-p" data-bkgo="${esc(n.p)}" ${f?"":"disabled"}>ص ${esc(n.p)}</button><div dir="auto">${esc(n.text)}</div><button type="button" class="kl-x" data-bknotedel="${esc(n.id)}" aria-label="حذف الملاحظة">×</button></div>`).join("")}
    <button type="button" class="h-link" data-bkexport="${esc(id)}">تصدير الملاحظات (md.)</button></section>`:""}`}
const bkPageNow=()=>{const t=tasks.find(x=>x.id===bkOpen),max=bkDoc?bkDoc.numPages:(t&&t.book&&t.book.total)||5000;return Math.min(max,Math.max(1,parseInt($("#br-page").value)||1))};
// pdf.js (#54) is a separate file next to the page, loaded the first time a book is opened. If it can't load, the browser's own viewer is used.
const BK_PDFJS="vendor/pdfjs-6.5.438/";
var bkLib=null,bkDoc=null,bkTask=null,bkSeq=0,bkRtl=true,bkStart=0,bkFromNote=false,bkZoom=1,bkToc=[],bkTab="notes",bkSess=0,bkLoading=false,bkWide=true;
const BK_LOOK="daftar-reader:"+location.pathname;
const bkTheme=()=>{try{const v=localStorage.getItem(BK_LOOK);return v==="white"||v==="night"?v:"paper"}catch(_){return "paper"}};
// where I am: the count, the slider and the side panel follow the page box
function bkSync(){const box=$("#br-page"),t=tasks.find(x=>x.id===bkOpen);if(!box||!t)return;const max=bkDoc?bkDoc.numPages:(t.book.total||5000),p=Math.min(max,bkPageNow()),r=$("#br-range");
  if(bkDoc&&+box.value!==p)box.value=p;$("#bkread .br-count").textContent=p+" من "+max;r.max=box.max=max;r.value=p;r.dir=bkRtl?"rtl":"ltr"}
function bkSide(){const box=$("#br-list"),t=tasks.find(x=>x.id===bkOpen);if(!box||!t)return;
  $("#bkread [data-bktab='toc']").hidden=!bkToc.length;$("#bkread .br-add").hidden=bkTab!=="notes";
  $("#bkread").querySelectorAll("[data-bktab]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.bktab===bkTab));
  const ns=[...(t.book.notes||[])].sort((a,b)=>a.p-b.p);
  box.innerHTML=bkTab==="toc"?`<div class="br-toc">${bkToc.map((x,i)=>`<button type="button" data-bktoc="${i}" style="--d:${x.depth}" dir="auto">${esc(x.title)}</button>`).join("")}</div>`
    :ns.length?ns.map(n=>`<button type="button" class="br-n" data-bkjump="${esc(n.p)}"><small>ص ${esc(n.p)}</small><span dir="auto">${esc(n.text)}</span></button>`).join(""):`<p class="note">لا توجد ملاحظات بعد.</p>`}
async function bkOutline(){const doc=bkDoc,out=[];if(!doc)return;try{const walk=(l,d)=>(l||[]).forEach(x=>{if(out.length<300){out.push({title:x.title,dest:x.dest,depth:d});if(d<2)walk(x.items,d+1)}});walk(await doc.getOutline(),0)}catch(_){}
  if(doc===bkDoc){bkToc=out;const b=$("#bkread [data-bktab='toc']");if(b)b.hidden=!out.length}}
async function bkTocGo(i){const x=bkToc[i],doc=bkDoc;if(!x||!doc)return;try{const d=typeof x.dest==="string"?await doc.getDestination(x.dest):x.dest;if(!d||doc!==bkDoc)return;
  const n=d[0]&&typeof d[0]==="object"?await doc.getPageIndex(d[0]):d[0];if(doc===bkDoc&&Number.isInteger(n))bkGo(n+1)}catch(_){}}
function bkGo(p){const box=$("#br-page");if(!box)return;box.value=p;box.value=bkPageNow();bkShow(bkPageNow());const br=$("#bkread .br");if(innerWidth<900&&br.classList.contains("br-open")){br.classList.remove("br-open");$("#bkread [data-bkpanel]").focus()}}
const bkHere=f=>new URL(BK_PDFJS+f,location.href).href;
function bkLoad(){return bkLib=bkLib||import(bkHere("pdf.min.mjs")).then(m=>{m.GlobalWorkerOptions.workerSrc=bkHere("pdf.worker.min.mjs");return m}).catch(e=>{bkLib=null;throw e})}
function bkDrop(){bkSeq++;if(bkTask){bkTask.cancel();bkTask=null}if(bkDoc){bkDoc.loadingTask.destroy();bkDoc=null}}
async function bkOpenDoc(blob){bkDrop();const seq=bkSeq;let task;try{const lib=await bkLoad(),data=new Uint8Array(await blob.arrayBuffer());
    if(seq!==bkSeq)return;task=lib.getDocument({data,useWasm:false,wasmUrl:bkHere("")});const d=await task.promise;
    if(seq!==bkSeq||!d.numPages){task.destroy();return}
    bkDoc=d;const tc=await(await d.getPage(Math.min(d.numPages,2))).getTextContent();   // an English book turns the other way
    if(d===bkDoc)bkRtl=!tc.items.length||tc.items.filter(i=>i.dir==="rtl").length*2>tc.items.length}catch(_){if(task&&!bkDoc)task.destroy()}}
async function bkShow(p){const view=$("#br-view");if(!view)return;bkSync();if(bkLoading)return;$("#bkread a[data-bkout]").href=bkUrl+"#page="+p;
  $("#bkread").classList.toggle("br-plain",!bkDoc);
  if(!bkDoc){const f=document.createElement("iframe");f.title="الكتاب";f.src=bkUrl+"#page="+p;view.replaceChildren(f);return}
  const seq=++bkSeq,n=Math.min(bkDoc.numPages,p);if(bkTask){bkTask.cancel();bkTask=null}
  try{const page=await bkDoc.getPage(n);if(seq!==bkSeq)return;
    const one=page.getViewport({scale:1}),room=n=>Math.max(80,n-24),fit=Math.min(2.5,room(view.clientWidth)/one.width,innerWidth>=900?room(view.clientHeight)/one.height:9)*bkZoom;
    const vp=page.getViewport({scale:Math.min(fit*Math.min(devicePixelRatio||1,2),Math.sqrt(16e6/(one.width*one.height)))});
    const c=document.createElement("canvas");c.width=Math.floor(vp.width);c.height=Math.floor(vp.height);c.style.width=Math.floor(one.width*fit)+"px";
    c.setAttribute("role","img");c.setAttribute("aria-label","صفحة "+n);
    bkTask=page.render({canvas:c,viewport:vp});await bkTask.promise;if(seq!==bkSeq)return;
    view.replaceChildren(c);view.scrollTop=0;view.dataset.page=n}catch(_){}}
function bkTurn(step){const box=$("#br-page"),was=bkPageNow();box.value=was+step;const p=bkPageNow();if(bkDoc&&p>bkDoc.numPages){box.value=was;return}box.value=p;if(p!==was)bkShow(p)}
// my place is kept by itself when I read forward; going back to look something up does not undo it (the button does that)
async function bkKeep(){const t=tasks.find(x=>x.id===bkOpen);if(!t||!bkDoc||bkFromNote)return;const p=bkPageNow();
  if(p!==bkStart&&p>(t.book.page||0)){bkStart=p;await bookSetPage(t,p)}}
async function bkRead(id,page){const t=tasks.find(x=>x.id===id);if(!t||!t.book)return;let f;try{f=await bkGet(id)}catch(_){}
  if(!f){bkMeta[id]=null;render();toast("الملف غير موجود على هذا الجهاز");return}
  const sess=++bkSess;bkLoading=true;bkWide=innerWidth>=900;if(bkUrl)URL.revokeObjectURL(bkUrl);bkOpen=id;bkUrl=URL.createObjectURL(new Blob([f.blob],{type:"application/pdf"}));   // always a PDF to the browser, whatever the file says
  const p=page||t.book.page||1;bkStart=p;bkFromNote=!!page;
  bkZoom=1;bkToc=[];bkTab="notes";const sw=(v,nm)=>`<button type="button" class="br-sw br-sw-${v}" data-bktheme="${v}" aria-pressed="${bkTheme()===v}" aria-label="${nm}" title="${nm}"></button>`;
  $("#bkread").innerHTML=`<div class="br${innerWidth>=900?" br-open":""}" data-theme="${bkTheme()}" role="dialog" aria-modal="true" aria-label="قراءة الكتاب">
    <div class="br-top"><button type="button" class="br-b" data-bkclose="1">رجوع</button><b dir="auto">${esc(t.title)}</b>
      <span class="br-tools">${sw("paper","ورقي")}${sw("white","أبيض")}${sw("night","ليلي")}<button type="button" class="br-b" data-bkzoom="-1" aria-label="تصغير">−</button><button type="button" class="br-b" data-bkzoom="1" aria-label="تكبير">+</button><button type="button" class="br-b" data-bkpanel="1">الملاحظات</button></span></div>
    <div class="br-mid"><div id="br-view"><p class="br-load" role="status">جارٍ فتح الكتاب…</p></div>
      <aside class="br-side" aria-label="ملاحظات الكتاب"><div class="br-tabs"><button type="button" data-bktab="notes">الملاحظات</button><button type="button" data-bktab="toc" hidden>الفهرس</button></div>
        <div id="br-list"></div><div class="br-add"><textarea id="br-note" dir="auto" rows="3" maxlength="4000" placeholder="ملاحظة على هذه الصفحة" aria-label="ملاحظة على هذه الصفحة"></textarea><button type="button" class="btn primary" data-bknote="1">حفظ الملاحظة</button></div></aside></div>
    <div class="br-bar"><button type="button" class="br-b br-nav" data-bkturn="-1">السابقة</button><input type="range" id="br-range" min="1" max="${esc(t.book.total||5000)}" value="${esc(p)}" aria-label="التنقل في الكتاب"><button type="button" class="br-b br-nav" data-bkturn="1">التالية</button>
      <div class="br-pos"><label>صفحة <input type="number" id="br-page" min="1" max="${esc(t.book.total||5000)}" value="${esc(p)}" inputmode="numeric"></label><span class="br-count"></span><button type="button" class="br-b" data-bkplace="1">حفظ الموضع</button><a class="br-b" data-bkout="1" target="_blank" rel="noopener">فتح خارج الدفتر</a></div></div></div>`;
  $("#bkread").hidden=false;$("#bkread [data-bkclose]").focus();bkSide();
  await bkOpenDoc(f.blob);if(sess!==bkSess)return;bkLoading=false;bkShow(bkPageNow());bkOutline()}
// true = nothing left unsaved in the box. It is emptied only after the store took it; a second press or «back» meanwhile does nothing
let bkSaving=false;
async function bkNote(){const box=$("#br-note"),text=box?box.value.trim():"";if(!text||bkSaving)return !text;const p=bkPageNow();bkSaving=true;
  const done=await setBook(bkOpen,b=>{(b.notes=b.notes||[]).push({id:"h"+sid(),p,text,d:today()})});
  bkSaving=false;if(done===false)return false;if(box.value.trim()===text)box.value="";bkSide();toast("الملاحظة اتحفظت");return true}
async function bkClose(){if(!bkOpen)return;if(!await bkNote())return;   // not saved: stay, so it is not lost
  await bkKeep();bkDrop();bkSess++;bkLoading=false;bkOpen="";const wait=[...bkWait];bkWait.clear();wait.forEach(bkCover);$("#bkread").hidden=true;$("#bkread").innerHTML="";URL.revokeObjectURL(bkUrl);bkUrl="";render()}
function bkExport(id){const t=tasks.find(x=>x.id===id);if(!t||!t.book)return;
  const md=`# ${t.title}\n\n`+[...(t.book.notes||[])].sort((a,b)=>a.p-b.p).map(n=>`## ص ${n.p}\n\n${n.text}\n`).join("\n");
  const u=URL.createObjectURL(new Blob([md],{type:"text/markdown"})),a=document.createElement("a");a.href=u;a.download=t.title.replace(/[\\/:*?"<>|]/g," ").slice(0,60)+".md";
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000)}
async function bkUpload(id,file){
  if(file.size>BK_MAX){toast("الملف أكبر من 200 م.ب");return}
  let head="";try{head=await file.slice(0,5).text()}catch(_){}
  if(head!=="%PDF-"){toast("هذا ليس ملف PDF");return}
  try{await bkStore("readwrite",(s,cs)=>{cs.delete(id);s.put({name:file.name,blob:file,at:Date.now()+"-"+sid(),of:(db&&db.uid)||""},id)})}catch(_){toast("لم يُحفظ الملف: المساحة على الجهاز لا تكفي أو المتصفح يمنع الحفظ");return}
  try{navigator.storage&&navigator.storage.persist&&navigator.storage.persist()}catch(_){}
  bkMeta[id]={name:file.name,size:file.size,cover:""};render();bkCover(id)}
// the account is being deleted: its books' files go too. The store is shared by every account opened in this browser, so only the files this account added, or whose book it has
const bkWipe=uid=>bkStore("readwrite",(s,cs)=>{const ids=new Set([...tasks.map(t=>t.id),...trash.map(x=>x.oid)]),q=s.openCursor();
  q.onsuccess=()=>{const c=q.result;if(!c)return;if(c.value.of?c.value.of===uid:ids.has(c.key)){c.delete();cs.delete(c.key)}c.continue()}});
// a second press confirms
function bkSure(btn,ask){if(btn.dataset.sure==="1")return true;const was=btn.textContent;btn.dataset.sure="1";btn.textContent=ask;setTimeout(()=>{btn.dataset.sure="";btn.textContent=was},3000);return false}
document.addEventListener("change",e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.bkfile&&el.files&&el.files[0]){bkUpload(el.dataset.bkfile,el.files[0]);el.value=""}   // the same file can be picked again
  if(el.id==="br-page"&&bkOpen)bkShow(bkPageNow());
  if(el.id==="br-range"&&bkOpen)bkGo(+el.value)});
document.addEventListener("click",async e=>{const t=e.target;
  const r=t.closest("[data-bkread]");if(r){bkRead(r.dataset.bkread);return}
  const g=t.closest("[data-bkgo]");if(g){bkRead(projId,+g.dataset.bkgo);return}
  if(t.closest("[data-bkclose]")){bkClose();return}
  const bo=t.closest("[data-bkopen]");if(bo){goView("project:"+bo.dataset.bkopen);return}
  const th=t.closest("[data-bktheme]");if(th){try{localStorage.setItem(BK_LOOK,th.dataset.bktheme)}catch(_){}$("#bkread .br").dataset.theme=th.dataset.bktheme;$("#bkread").querySelectorAll("[data-bktheme]").forEach(b=>b.setAttribute("aria-pressed",b===th));return}
  const z=t.closest("[data-bkzoom]");if(z){bkZoom=Math.max(1,Math.min(3,bkZoom+ +z.dataset.bkzoom*.25));bkShow(bkPageNow());return}
  if(t.closest("[data-bkpanel]")){$("#bkread .br").classList.toggle("br-open");if(innerWidth>=900)bkShow(bkPageNow());return}
  const tb=t.closest("[data-bktab]");if(tb){bkTab=tb.dataset.bktab;bkSide();return}
  const tc=t.closest("[data-bktoc]");if(tc){bkTocGo(+tc.dataset.bktoc);return}
  const j=t.closest("[data-bkjump]");if(j){bkGo(+j.dataset.bkjump);return}
  const tu=t.closest("[data-bkturn]");if(tu){bkTurn(+tu.dataset.bkturn);return}
  if(t.closest("[data-bknote]")){bkNote();return}
  if(t.closest("[data-bkplace]")){const b=tasks.find(x=>x.id===bkOpen);if(b)await bookSetPage(b,bkPageNow());return}
  const x=t.closest("[data-bkexport]");if(x){bkExport(x.dataset.bkexport);return}
  const nd=t.closest("[data-bknotedel]");if(nd){if(bkSure(nd,"حذف؟"))await setBook(projId,b=>{b.notes=(b.notes||[]).filter(n=>n.id!==nd.dataset.bknotedel)});return}
  const fd=t.closest("[data-bkfiledel]");if(fd&&bkSure(fd,"حذف من هذا الجهاز؟")){const id=fd.dataset.bkfiledel;
    try{await bkStore("readwrite",(s,cs)=>{cs.delete(id);s.delete(id)});bkMeta[id]=null;render()}catch(_){toast("لم يُحذف الملف")}}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&bkOpen&&e.target.id==="br-page"){e.preventDefault();bkShow(bkPageNow());return}
  if(bkOpen&&bkDoc&&(e.key==="ArrowLeft"||e.key==="ArrowRight")&&!e.target.matches("input,textarea")){e.preventDefault();bkTurn((e.key==="ArrowLeft")===bkRtl?1:-1);return}
  if(e.key==="Escape"&&bkOpen){e.preventDefault();e.stopPropagation();bkClose()}},true);
// a sideways swipe turns the page (not while zoomed in: the finger is moving around the page then)
var bkSw=null;
document.addEventListener("pointerdown",e=>{bkSw=bkOpen&&bkDoc&&e.pointerType!=="mouse"&&e.target.closest("#br-view")?{x:e.clientX,y:e.clientY}:null});
document.addEventListener("pointerup",e=>{const s=bkSw;bkSw=null;if(!s||(window.visualViewport&&visualViewport.scale>1.05)||bkZoom>1)return;const dx=e.clientX-s.x,dy=e.clientY-s.y;
  if(Math.abs(dx)>60&&Math.abs(dx)>2*Math.abs(dy))bkTurn((dx>0)===bkRtl?1:-1)});
document.addEventListener("visibilitychange",()=>{if(document.hidden&&bkOpen)bkKeep()});
let bkRe=0;
addEventListener("resize",()=>{if(!bkOpen)return;const wide=innerWidth>=900;if(bkWide&&!wide)$("#bkread .br").classList.remove("br-open");bkWide=wide;   // turned upright: the panel does not cover the page
  clearTimeout(bkRe);bkRe=setTimeout(()=>{if(bkOpen&&bkDoc)bkShow(bkPageNow())},150)});
document.addEventListener("input",e=>{if(e.target.id==="br-range"&&bkOpen)$("#bkread .br-count").textContent=e.target.value+" من "+e.target.max});
