/* #14: what would be lost if the page is dropped now is kept on this device, for this notebook only (vOwner), and removed at sign-out (jForget).
   1. The draft of an open file: fOpen.draft is only in the page until it is saved.
   2. Calendar requests that did not arrive: a deleted meeting leaves no row to try again from. */
const FD_KEY="file-draft:"+AT,CR_KEY="cal-retry:"+AT;
function keptRead(key){try{const a=JSON.parse(localStorage.getItem(key)||"null");return a&&a.of===vOwner()&&a.files&&typeof a.files==="object"?a.files:{}}catch(_){return {}}}
function keptWrite(key,files){
  try{Object.keys(files).length?localStorage.setItem(key,JSON.stringify({of:vOwner(),files})):localStorage.removeItem(key)}catch(_){}}
function keptWipe(){for(const k of [FD_KEY,CR_KEY])try{localStorage.removeItem(k)}catch(_){}}

const fdId=f=>f.src+":"+(f.src==="vault"?f.path:f.id);
/* the version of the file that is open: a folder's file has only its time */
const fdVer=f=>f.src==="vault"?String(f.mod):fVer(f);
function fdKeep(){const f=fOpen;if(!f||!fEdit||f.draft===undefined)return;if(f.draft===f.text){fdDrop(f);return}
  const all=keptRead(FD_KEY);all[fdId(f)]={ver:f.base||fdVer(f),draft:f.draft};keptWrite(FD_KEY,all)}
function fdDrop(f){if(!f)return;const all=keptRead(FD_KEY),k=fdId(f);if(!Object.hasOwn(all,k))return;delete all[k];keptWrite(FD_KEY,all)}
/* the file has just been opened: its draft comes back. stale: the file changed after the draft was written, so a save is refused (fSave) */
function fdBack(f){const k=keptRead(FD_KEY)[fdId(f)];if(!k||typeof k.draft!=="string"||f.text===undefined)return;
  if(k.draft===f.text){fdDrop(f);return}
  f.draft=k.draft;f.base=String(k.ver);f.stale=f.base!==fdVer(f);fEdit=true;fDirty=true;
  toast(f.stale?"هذا تعديل لم يُحفظ، وقد تغيّر الملف بعده. انسخ ما تحتاجه، ثم اضغط «إلغاء» لترى النص الجديد.":"رجع تعديلك الذي لم يُحفظ. اضغط «احفظ» لحفظه.")}

/* k: "del:<meeting>" or "edit:<meeting>". Given up after 10 tries */
function crKeep(k,calId){const all=keptRead(CR_KEY);all[k]={calId:calId||"",n:(all[k]&&all[k].n||0)+1};if(all[k].n>10)delete all[k];keptWrite(CR_KEY,all)}
function crDrop(k){const all=keptRead(CR_KEY);if(!Object.hasOwn(all,k))return;delete all[k];keptWrite(CR_KEY,all)}
let crBusy=false;
async function calRetry(){
  if(crBusy||!calCfg||!db||lwGone())return;crBusy=true;
  try{
    /* another device may have moved a meeting, or brought a deleted one back: nothing is sent from a list that may be old (the demo's has nothing newer) */
    const kept=Object.entries(keptRead(CR_KEY));if(!kept.length||navigator.onLine===false||movedOn())return;
    if(db.current&&!await db.current(["meetings"])){calRetrySoon(60000);return}
    for(const [k,x] of kept){
      const id=k.slice(k.indexOf(":")+1),there=meetings.some(m=>m.id===id),del=k.startsWith("del:");
      if(del===there)crDrop(k);
      else if(del)await calDelete(x.calId,id);
      else await calSave(id,false,true)}}
  finally{crBusy=false}}
/* the link to the calendar was read, or the connection is back: a moment later, when the meetings are here too */
function calRetrySoon(ms=4000){clearTimeout(calRetrySoon.t);calRetrySoon.t=setTimeout(calRetry,ms)}
addEventListener("online",()=>calRetrySoon());
