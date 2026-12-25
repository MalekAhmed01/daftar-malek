// A PDF for a book (#54): the file is kept on this device only (IndexedDB, not in the notebook: GitHub is no place for big files, #53).
// What syncs is what is in the book itself: my page, the reading log and the notes tied to a page.
var BK_MAX=200*1024*1024, BK_DB="daftar-books:"+location.pathname;
var bkMeta=bkMeta||{}, bkOpen="", bkUrl="";   // var: the first render can run before this file is reached   // bkMeta: task id → {name,size} | null (no file) | undefined (not looked yet)
function bkStore(mode,fn){return new Promise((res,rej)=>{const o=indexedDB.open(BK_DB,1);o.onupgradeneeded=()=>o.result.createObjectStore("files");o.onerror=()=>rej(o.error);
  o.onsuccess=()=>{const db=o.result,tx=db.transaction("files",mode),r=fn(tx.objectStore("files"));
    tx.oncomplete=()=>{db.close();res(r.result)};tx.onabort=tx.onerror=()=>{db.close();rej(tx.error)}}})}
const bkGet=id=>bkStore("readonly",s=>s.get(id));
async function bkLook(id){if(bkMeta[id]!==undefined)return;bkMeta[id]=null;try{const f=await bkGet(id);if(f)bkMeta[id]={name:f.name,size:f.blob.size}}catch(_){}if(bkMeta[id])render()}
const bkSize=n=>n<1048576?Math.max(1,Math.round(n/1024))+" ك.ب":(n/1048576).toFixed(1)+" م.ب";
function bookFileBlock(t){bkMeta=bkMeta||{};const id=t.id,f=bkMeta[id],notesList=[...((t.book||{}).notes||[])].sort((a,b)=>a.p-b.p);
  if(f===undefined)setTimeout(()=>bkLook(id));
  return `<section class="section bk-file"><h2><span class="h-t">ملف الكتاب</span></h2>
    ${f?`<div class="bk-f"><bdi>${esc(f.name)}</bdi><small>${bkSize(f.size)}</small></div>
      <div class="bk-acts"><button type="button" class="btn primary" data-bkread="${esc(id)}">قراءة</button><button type="button" class="mini danger" data-bkfiledel="${esc(id)}">حذف الملف</button></div>`
     :`<label class="btn bk-up">رفع ملف PDF<input type="file" accept="application/pdf,.pdf" data-bkfile="${esc(id)}" class="sr-only"></label>`}
    <p class="note">الملف محفوظ على هذا الجهاز فقط ولا ينتقل إلى أجهزتك الأخرى. موضع القراءة والملاحظات تنتقل مع الدفتر. احتفظ بنسخة من الملف عندك.</p></section>
  ${notesList.length?`<section class="section bk-notes"><h2><span class="h-t">ملاحظات الكتاب</span><small>${notesList.length}</small></h2>
    ${notesList.map(n=>`<div class="bk-note"><button type="button" class="bk-p" data-bkgo="${esc(n.p)}" ${f?"":"disabled"}>ص ${esc(n.p)}</button><div dir="auto">${esc(n.text)}</div><button type="button" class="kl-x" data-bknotedel="${esc(n.id)}" aria-label="حذف الملاحظة">×</button></div>`).join("")}
    <button type="button" class="h-link" data-bkexport="${esc(id)}">تصدير الملاحظات (md.)</button></section>`:""}`}
const bkPageNow=()=>{const t=tasks.find(x=>x.id===bkOpen),max=(t&&t.book&&t.book.total)||5000;return Math.min(max,Math.max(1,parseInt($("#br-page").value)||1))};
function bkFrame(p){const old=$("#bkread iframe"),f=document.createElement("iframe");f.title="الكتاب";f.src=bkUrl+"#page="+p;old.replaceWith(f);$("#bkread a[data-bkout]").href=f.src}
async function bkRead(id,page){const t=tasks.find(x=>x.id===id);if(!t||!t.book)return;let f;try{f=await bkGet(id)}catch(_){}
  if(!f){bkMeta[id]=null;render();toast("الملف غير موجود على هذا الجهاز");return}
  if(bkUrl)URL.revokeObjectURL(bkUrl);bkOpen=id;bkUrl=URL.createObjectURL(new Blob([f.blob],{type:"application/pdf"}));   // always a PDF to the browser, whatever the file says
  const p=page||t.book.page||1;
  $("#bkread").innerHTML=`<div class="br" role="dialog" aria-modal="true" aria-label="قراءة الكتاب">
    <div class="br-top"><button type="button" class="btn" data-bkclose="1">رجوع</button><b dir="auto">${esc(t.title)}</b><a class="h-link" data-bkout="1" target="_blank" rel="noopener">فتح خارج الدفتر</a></div>
    <iframe></iframe>
    <div class="br-bar"><label>صفحة <input type="number" id="br-page" min="1" max="${esc(t.book.total||5000)}" value="${esc(p)}" inputmode="numeric"></label><button type="button" class="btn" data-bkplace="1">حفظ الموضع</button>
      <textarea id="br-note" dir="auto" rows="1" maxlength="4000" placeholder="ملاحظة على هذه الصفحة" aria-label="ملاحظة على هذه الصفحة"></textarea><button type="button" class="btn primary" data-bknote="1">حفظ الملاحظة</button></div></div>`;
  $("#bkread").hidden=false;bkFrame(p);$("#bkread [data-bkclose]").focus()}
// true = nothing left unsaved in the box. It is emptied only after the store took it; a second press or «back» meanwhile does nothing
let bkSaving=false;
async function bkNote(){const box=$("#br-note"),text=box?box.value.trim():"";if(!text||bkSaving)return !text;const p=bkPageNow();bkSaving=true;
  const done=await setBook(bkOpen,b=>{(b.notes=b.notes||[]).push({id:"h"+sid(),p,text,d:today()})});
  bkSaving=false;if(done===false)return false;if(box.value.trim()===text)box.value="";toast("الملاحظة اتحفظت");return true}
async function bkClose(){if(!bkOpen)return;if(!await bkNote())return;   // not saved: stay, so it is not lost
  bkOpen="";$("#bkread").hidden=true;$("#bkread").innerHTML="";URL.revokeObjectURL(bkUrl);bkUrl="";render()}
function bkExport(id){const t=tasks.find(x=>x.id===id);if(!t||!t.book)return;
  const md=`# ${t.title}\n\n`+[...(t.book.notes||[])].sort((a,b)=>a.p-b.p).map(n=>`## ص ${n.p}\n\n${n.text}\n`).join("\n");
  const u=URL.createObjectURL(new Blob([md],{type:"text/markdown"})),a=document.createElement("a");a.href=u;a.download=t.title.replace(/[\\/:*?"<>|]/g," ").slice(0,60)+".md";
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000)}
async function bkUpload(id,file){
  if(file.size>BK_MAX){toast("الملف أكبر من 200 م.ب");return}
  let head="";try{head=await file.slice(0,5).text()}catch(_){}
  if(head!=="%PDF-"){toast("هذا ليس ملف PDF");return}
  try{await bkStore("readwrite",s=>s.put({name:file.name,blob:file},id))}catch(_){toast("لم يُحفظ الملف: المساحة على الجهاز لا تكفي أو المتصفح يمنع الحفظ");return}
  try{navigator.storage&&navigator.storage.persist&&navigator.storage.persist()}catch(_){}
  bkMeta[id]={name:file.name,size:file.size};render()}
// a second press confirms
function bkSure(btn,ask){if(btn.dataset.sure==="1")return true;const was=btn.textContent;btn.dataset.sure="1";btn.textContent=ask;setTimeout(()=>{btn.dataset.sure="";btn.textContent=was},3000);return false}
document.addEventListener("change",e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.bkfile&&el.files&&el.files[0]){bkUpload(el.dataset.bkfile,el.files[0]);el.value=""}   // the same file can be picked again
  if(el.id==="br-page"&&bkOpen)bkFrame(bkPageNow())});
document.addEventListener("click",async e=>{const t=e.target;
  const r=t.closest("[data-bkread]");if(r){bkRead(r.dataset.bkread);return}
  const g=t.closest("[data-bkgo]");if(g){bkRead(projId,+g.dataset.bkgo);return}
  if(t.closest("[data-bkclose]")){bkClose();return}
  if(t.closest("[data-bknote]")){bkNote();return}
  if(t.closest("[data-bkplace]")){const b=tasks.find(x=>x.id===bkOpen);if(b)await bookSetPage(b,bkPageNow());return}
  const x=t.closest("[data-bkexport]");if(x){bkExport(x.dataset.bkexport);return}
  const nd=t.closest("[data-bknotedel]");if(nd){if(bkSure(nd,"حذف؟"))await setBook(projId,b=>{b.notes=(b.notes||[]).filter(n=>n.id!==nd.dataset.bknotedel)});return}
  const fd=t.closest("[data-bkfiledel]");if(fd&&bkSure(fd,"حذف من هذا الجهاز؟")){const id=fd.dataset.bkfiledel;
    try{await bkStore("readwrite",s=>s.delete(id));bkMeta[id]=null;render()}catch(_){toast("لم يُحذف الملف")}}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&bkOpen&&e.target.id==="br-page"){e.preventDefault();bkFrame(bkPageNow());return}
  if(e.key==="Escape"&&bkOpen){e.preventDefault();e.stopPropagation();bkClose()}},true);
