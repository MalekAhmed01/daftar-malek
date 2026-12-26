/* ---------- pictures in any note: dropped or pasted on a writing box, kept as a file, written as ![](file:files/pics/<name>.jpg) */
var PIC_WAIT=8*864e5,picBusy=0,PIC_RE=/^file:(files\/pics\/[a-z0-9]+\.jpg)$/,picUrls=new Map();
function picUrl(path){
  if(!picUrls.has(path))picUrls.set(path,blobGet(path,"image/jpeg").then(b=>URL.createObjectURL(b)).catch(e=>{picUrls.delete(path);throw e}));
  return picUrls.get(path)}
function picFill(img){
  if(view==="notes"&&notesMode==="files")picKeep(img.dataset.pic);
  picUrl(img.dataset.pic).then(u=>{img.src=u}).catch(()=>{img.alt="تعذّر عرض الصورة"})}
/* the longest side 1600 at most: a screenshot stays readable and takes little room */
async function picShrink(file){
  const bmp=await createImageBitmap(file),k=Math.min(1,1600/Math.max(bmp.width,bmp.height)),c=document.createElement("canvas");
  c.width=Math.max(1,Math.round(bmp.width*k));c.height=Math.max(1,Math.round(bmp.height*k));
  const g=c.getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);g.drawImage(bmp,0,0,c.width,c.height);
  return await new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(new Error("canvas")),"image/jpeg",0.85))}
const picKey=ta=>ta.id+"|"+(ta.id==="j-text"?ta.dataset.day:ta.id==="n-text"?"new":ta.id==="w-text"?ta.dataset.v:kmId);
/* the box under the pointer, or the one in the panel around it */
function picBox(t){
  if(!t||!t.closest)return null;
  const box=t.closest(".mdx-box");if(box)return box.mdBox.ta;
  if(t.matches("#j-text,#n-text,#km-text,#w-text"))return t;
  return t.closest(".wv-notes")?document.querySelector("#w-text"):null}
async function picAdd(ta,files){
  const pics=[...files].filter(f=>f.type.startsWith("image/"));
  if(!pics.length){toast("يمكن إضافة الصور فقط");return}
  const key=picKey(ta),id=ta.id;
  /* counted, so signing out and closing the page wait for it */
  picBusy++;
  try{
    for(const f of pics){
      let blob;
      try{blob=await picShrink(f)}catch(e){console.warn("picture not read",e);toast("تعذّرت قراءة الصورة. جرّب صورة بصيغة PNG أو JPG.");continue}
      const path="files/pics/"+sid()+sid()+".jpg";
      toast("جارٍ رفع الصورة…");
      try{await blobPut(path,blob,"");picSeen(path);picUrls.set(path,Promise.resolve(URL.createObjectURL(blob)))}
      catch(e){console.warn("picture not saved",e);toast("تعذّر رفع الصورة. تحقق من الاتصال ثم أعد المحاولة.");return}
      /* the same box, on the same note: another one must not get it */
      const now=document.getElementById(id);
      if(!now||picKey(now)!==key){toast("لم تُضف الصورة: أُغلقت الملاحظة أثناء الرفع");return}
      if(picPut(now,path))toast("تمت إضافة الصورة")}
  }finally{picBusy--}}
addEventListener("beforeunload",e=>{if(picBusy){e.preventDefault();e.returnValue=""}});
/* on a line of its own */
function picPut(ta,path){
  const v=ta.value,at=ta.selectionStart??v.length,eol=v.indexOf("\n",at),end=eol<0?v.length:eol;
  const from=end?v.lastIndexOf("\n",end-1)+1:0,line=v.slice(from,end),bare=/^(- )?$/.test(line);
  const put=(bare?"":"\n")+`![](file:${path})`+"\n",a=bare?from:end;
  const to=eol<0?v.length:end+1;
  if(v.length-(to-a)+put.length>(ta.maxLength>0?ta.maxLength:20000)){toast("الملاحظة طويلة جدًا، لا تتسع للصورة");return false}
  mdInsert(ta,a,to,put,a+put.length);
  return true}

/* ---------- a picture that nobody has any more: its file is deleted PIC_WAIT later (longer than the bin's week and a draft's), so an undo, the bin or a draft on
   another device can still bring it back. «pics» on the device: seen: the pictures it uploaded or found in the words; gone: since when one of them is in none;
   keep: shown by a page of the library or of Obsidian, whose words are not here to ask, so never deleted. A file this device knows nothing of is left alone */
function picRefs(){
  const draft=typeof lwRead==="function"?lwRead():null,boxes=[...document.querySelectorAll("textarea")].map(t=>t.value);
  /* every section the store has read, and what is open or typed. The bare name: a link can carry a title, or be escaped */
  const all=Object.values(db.files||{}).map(f=>f.docs),words=JSON.stringify([all,notes,journal,trash,kc,kmD,draft,wvText,jFile,fOpen&&[fOpen.text,fOpen.draft],boxes]);
  return new Set(words.match(/files\/pics\/[a-z0-9]+\.jpg/g)||[])}
function picNotes(){
  let o={};try{o=JSON.parse(localStorage.getItem("pics")||"{}")||{}}catch(_){}
  return {seen:Array.isArray(o.seen)?o.seen:[],keep:Array.isArray(o.keep)?o.keep:[],gone:o.gone&&typeof o.gone==="object"?o.gone:{}}}
function picWrite(o){try{localStorage.setItem("pics",JSON.stringify(o))}catch(_){}}
function picKeep(path){const o=picNotes();if(!o.keep.includes(path)){o.keep.push(path);picWrite(o)}}
/* from its upload on: a wrong picture is often taken out again at once */
function picSeen(path){const o=picNotes();if(!o.seen.includes(path)){o.seen.push(path);picWrite(o)}}
async function picSweep(){
  /* not loaded is not «nobody has it» */
  const cols=["notes","journal","trash"];
  if(!db||!db.current||movedOn()||picBusy||!cols.every(c=>arrived[c]===true))return;
  const old=picNotes();if(!old.seen.length&&!Object.keys(old.gone).length&&!picRefs().size)return;
  /* the site's clock: this device's may be wrong, and a file is deleted by it */
  const t=await siteNow();if(!t||picBusy)return;
  const now=picRefs(),gone={};
  for(const p of new Set([...old.seen,...Object.keys(old.gone)]))if(PIC_RE.test("file:"+p)&&!now.has(p)&&!old.keep.includes(p))gone[p]=Math.min(+old.gone[p]||t,t);
  const due=Object.keys(gone).filter(p=>t-gone[p]>PIC_WAIT);
  if(due.length&&await db.current(cols)){
    const again=picRefs();
    for(const p of due){
      if(again.has(p)){delete gone[p];continue}
      /* GitHub deletes a file by its version */
      try{if(isGH()&&!blobShas.get(p))await blobGet(p,"image/jpeg");await blobDel(p,blobShas.get(p))}
      catch(e){if(!/404|missing/.test(e&&e.message))continue}
      delete gone[p];const u=picUrls.get(p);picUrls.delete(p);if(u)u.then(x=>URL.revokeObjectURL(x)).catch(()=>{})}}
  /* written now, with what was uploaded or shown meanwhile */
  const last=picNotes();picWrite({seen:[...new Set([...now,...last.seen.filter(p=>!old.seen.includes(p))])],keep:last.keep,gone})}
setTimeout(()=>{picSweep();setInterval(picSweep,600000)},60000);
const picFiles=e=>e.dataTransfer&&[...e.dataTransfer.types].includes("Files");
const picOver=on=>document.querySelectorAll(".wv-notes").forEach(x=>x.classList.toggle("over",on));
for(const type of ["dragenter","dragover"])addEventListener(type,e=>{if(picFiles(e)&&picBox(e.target)){e.preventDefault();picOver(true)}},true);
addEventListener("dragleave",e=>{if(!picBox(e.relatedTarget))picOver(false)},true);
addEventListener("drop",e=>{
  picOver(false);if(!picFiles(e))return;
  const ta=picBox(e.target);if(!ta||ta.readOnly)return;
  e.preventDefault();e.stopPropagation();picAdd(ta,e.dataTransfer.files)},true);
addEventListener("paste",e=>{
  const ta=picBox(e.target),files=e.clipboardData?[...e.clipboardData.files].filter(f=>f.type.startsWith("image/")):[];
  if(!ta||ta.readOnly||!files.length||e.clipboardData.getData("text/plain"))return;
  e.preventDefault();e.stopPropagation();picAdd(ta,files)},true);
document.addEventListener("change",e=>{
  if(e.target.id!=="wv-file")return;
  const ta=document.querySelector("#w-text");if(ta&&e.target.files.length)picAdd(ta,[...e.target.files]);e.target.value=""});
/* pictures in the read view of a note or the journal are filled when they appear */
new MutationObserver(()=>document.querySelectorAll("img[data-pic]:not([src])").forEach(img=>{img.src="data:,";picFill(img)}))
  .observe(document.body,{childList:true,subtree:true});
/* a picture dropped beside the boxes must not open in place of the notebook. After every other listener: the library takes its own files */
for(const type of ["dragover","drop"])addEventListener(type,e=>{if(picFiles(e)&&!e.target.matches?.("input[type=file]"))e.preventDefault()});
