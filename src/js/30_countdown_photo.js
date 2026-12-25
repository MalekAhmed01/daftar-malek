/* ===== a picture of your own behind a countdown (Malek, 22 Dec) =====
   The picture is made smaller on this device (which also drops where and when it was taken) and kept with the notebook's files, in
   files/cdn/<img>.jpg of the private data repo (or of the account). The card holds {bg:"photo", img, sha, mini}. mini is 16 dots wide: the only thing a shared link carries.
   In an account the same name is used in Supabase Storage (patch_beta.py). */
const CDN_SIDE=1600,cdnFile=id=>`files/cdn/${id}.jpg`;
let cdnNew=null,cdnTurn=0,cdnMake=null; // the picture picked and not sent yet {id,blob}; cdnTurn: only the last one picked counts; cdnMake: one is being made smaller
/* random, not sid(): it is in the shared link, and sid() tells when the picture was chosen */
const cdnId=()=>[...crypto.getRandomValues(new Uint8Array(10))].map(b=>b.toString(16).padStart(2,"0")).join("");
const cdnBlob=(c,type,q)=>new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(new Error("blob")),type,q));
function cdnDraw(im,side){const k=Math.min(1,side/Math.max(im.width,im.height)),c=document.createElement("canvas");c.width=Math.max(1,Math.round(im.width*k));c.height=Math.max(1,Math.round(im.height*k));
  const x=c.getContext("2d");x.fillStyle="#2B2824";x.fillRect(0,0,c.width,c.height);x.imageSmoothingQuality="high";x.drawImage(im,0,0,c.width,c.height);return c}
async function cdnShrink(file){const im=await createImageBitmap(file);
  try{const big=cdnDraw(im,CDN_SIDE),dots=cdnDraw(cdnDraw(im,160),16);let mini=dots.toDataURL("image/webp",.3);if(!mini.startsWith("data:image/webp"))mini=dots.toDataURL("image/jpeg",.6);
    return {blob:await cdnBlob(big,"image/jpeg",.82),mini}}finally{im.close()}}
cdnX.field=x=>`<span id="cdn-own">${x.img?`<label><input type="radio" name="cdn-bg" data-cdnf="bg" value="photo" ${x.bg==="photo"?"checked":""}>${(()=>{const s=cdnBack(cdnEl("span","cdn-sw cdn-pic cdn-photo"),{...x,bg:"photo"});s.setAttribute("aria-hidden","true");return s.outerHTML})()}صورتك</label>`:""}<label class="cdn-up"><input type="file" id="cdn-file" accept="image/*"><span aria-hidden="true">+</span>${x.img?"غيّر الصورة":"صورة من عندك"}</label></span>`;
const cdnSay=m=>{const e=document.getElementById("cdn-err");if(e)e.textContent=m};
function cdnPaint(){const o=document.getElementById("cdn-own"),p=document.getElementById("cdn-prev");if(o)o.outerHTML=cdnX.field(cdnDraft);if(p)p.innerHTML=cdnSample()}
document.addEventListener("change",async e=>{
  if(!e.target||e.target.id!=="cdn-file"||!cdnDraft)return;
  if(cdnSending){e.target.value="";return}   // the form is being saved: the card must name the picture that is on its way
  const f=e.target.files&&e.target.files[0],x=cdnDraft,turn=++cdnTurn;e.target.value="";if(!f)return;
  if(f.size>F_MAX)return cdnSay("الصورة أكبر من 20 ميجا. اختار واحدة أصغر.");
  cdnSay("بيجهّز الصورة…");let r;const make=cdnShrink(f);cdnMake=make.catch(()=>{});try{r=await make}catch(_){if(cdnDraft===x&&turn===cdnTurn)cdnSay("مقدرتش أفتح الصورة دي. جرّب صورة JPG أو PNG.");return}
  if(cdnDraft!==x||turn!==cdnTurn)return;
  if(cdnNew)cdnForget(cdnNew.id);
  const id=cdnId();cdnNew={id,blob:r.blob};cdnPics[id]=URL.createObjectURL(r.blob);Object.assign(x,{bg:"photo",img:id,mini:r.mini,sha:""});cdnSay("");cdnPaint();cdnFocus('#cdn-own input[type=radio]')});
function cdnForget(id){if(cdnPics[id])URL.revokeObjectURL(cdnPics[id]);delete cdnPics[id];blobCache.delete(cdnFile(id))}
/* the picture goes first, then the card that names it: a card never points at a picture that was not kept */
cdnX.send=async x=>{
  if(cdnMake){await cdnMake;await 0;cdnMake=null}   // saved before the picture was ready: wait for it
  if(x.bg!=="photo"||!cdnNew||cdnNew.id!==x.img)return true;const {id,blob}=cdnNew;cdnSay("بيرفع الصورة…");
  try{const sha=await blobPut(cdnFile(id),blob,"");cdnKeep("put",id,blob).catch(()=>{});x.sha=sha;cdnNew=null;
    if(cdnDraft!==x||x.bg!=="photo")cdnX.gone({img:id,sha});   // cancelled, or a colour chosen meanwhile: no card will name this file
    return true}
  catch(_){ // it may have arrived although the answer was lost: the next try goes under a new name
    if(cdnNew&&cdnNew.id===id){const n=cdnId();cdnPics[n]=cdnPics[id];delete cdnPics[id];blobCache.delete(cdnFile(id));cdnNew.id=n;x.img=n}cdnSay("الصورة ماترفعتش. اتأكد من النت وجرّب تاني، أو اختار لون.");return false}};
/* a card was deleted or its picture changed: its file goes too, once «رجوع» is no longer there to bring it back */
cdnX.gone=old=>{if(!old||!old.img)return;setTimeout(async()=>{if(!cdnReady||cdnItems.some(x=>x.img===old.img)||cdnDraft&&cdnDraft.img===old.img)return;
  try{await blobDel(cdnFile(old.img),old.sha)}catch(_){return}cdnForget(old.img);cdnKeep("delete",old.img).catch(()=>{})},8000)};
/* pictures this page does not have yet: from this device, else from the data repo. One that fails is tried again a minute later */
const cdnBusy=new Set();
async function cdnFetch(){if(document.hidden||!cdnOn)return;
  await Promise.all(cdnItems.filter(x=>x.img&&!cdnPics[x.img]&&!cdnBusy.has(x.img)).map(async({img})=>{cdnBusy.add(img);
    try{let b=await cdnKeep("get",img).catch(()=>null);if(!b){b=await blobGet(cdnFile(img),"image/jpeg");cdnKeep("put",img,b).catch(()=>{})}
      if(!cdnPics[img])cdnPics[img]=URL.createObjectURL(b);cdnShow(img);cdnBusy.delete(img)}
    catch(e){if(!/404|missing/.test(e&&e.message||""))cdnBusy.delete(img)}}))}
cdnX.load=cdnFetch;setInterval(cdnFetch,60000);
