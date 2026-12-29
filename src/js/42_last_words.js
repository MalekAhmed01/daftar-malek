// what was typed a moment before the page goes away is kept (#14). A phone may drop a page the second you leave it, with no other warning than «hidden».
const LW_KEY="note-draft:"+AT;
// the note being written in «اكتب نوت…» is not a note yet: it is kept on this device, for this notebook only, and its box comes back with it
let lwId="",lwWas="",lwDone=false;   // lwId: the draft this tab keeps; lwWas: what it had when it was kept
const lwRead=()=>{try{return JSON.parse(localStorage.getItem(LW_KEY)||"null")}catch(_){return null}};
function lwDrop(){lwId=lwWas="";try{localStorage.removeItem(LW_KEY)}catch(_){}}
// signed out here or in another tab: nothing of this notebook may be written on the device any more
function lwGone(){try{return !db||!!(db.gone&&db.gone())||(!!db.uid&&(!sbSess||sbOther))}catch(_){return true}}
function lwKeep(){if(!kc.open)return;const t=(kc.add||"").trim();   // an item still being typed counts
  const d={...kc,add:"",items:kc.items.filter(i=>i.t.trim()).concat(t?[{t,done:false}]:[])},had=lwRead();
  if(!(d.title.trim()||d.text.trim()||d.items.length)){if(had&&had.id===lwId)lwDrop();return}
  const now=JSON.stringify([d,nNewLabels]);if(lwId&&now===lwWas&&(!had||had.id!==lwId))return;   // another tab opened this draft and saved it
  lwId=lwId||"d"+sid();lwWas=now;try{localStorage.setItem(LW_KEY,JSON.stringify({id:lwId,of:vOwner(),at:Date.now(),kc:d,labels:nNewLabels}))}catch(_){}}
/* the list item in the «new» box is not in the list before Enter. s: "kc" the composer, "km" the note window */
function lwItem(s){
  const d=kOf(s),t=d&&d.items?(d.add||"").trim():"";if(!t)return;
  d.items.push({id:"i"+sid(),t,done:false});d.add="";
  const a=document.querySelector(`[data-klnew="${s}"]`);if(a)a.value="";
  if(s==="km")kmPaint()}
function lwLeave(){if(lwGone()){lwDrop();keptWipe();return}
  if(jSaveT){clearTimeout(jSaveT);const ta=$("#j-text");if(ta)jWaits(ta.dataset.day,true);jSave()}   // its Obsidian file is still owed, should the page not live to write it
  try{if(edT)edFlush()}catch(_){}try{if(dsDraft&&dsSave.t)dsSave(dsDraft,true)}catch(_){}   // the task window and the daily sheet wait half a second too
  try{wvLeave()}catch(_){}
  try{setsFlush()}catch(_){}
  try{fdKeep()}catch(_){}
  lwKeep()}
document.addEventListener("visibilitychange",()=>{if(document.visibilityState==="hidden")lwLeave()});
addEventListener("pagehide",lwLeave);
function lwBack(){if(lwDone||kc.open||lwGone()||["__arch","__trash"].includes(nFilter))return;lwDone=true;const d=lwRead();
  if(!d)return;const s=x=>typeof x==="string"?x:"",k=d.kc||{},items=(Array.isArray(k.items)?k.items:[]).filter(i=>i&&s(i.t).trim()).map(i=>({id:"i"+sid(),t:i.t,done:!!i.done}));
  if(d.of!==vOwner()||!(s(k.title).trim()||s(k.text).trim()||items.length)){lwDrop();return}
  kc={open:true,title:s(k.title),text:s(k.text),list:!!k.list,items,color:KC.some(c=>c[0]===k.color)?k.color:"",pinned:!!k.pinned,area:Object.hasOwn(AREA,s(k.area))?k.area:"",client:s(k.client)};
  nNewLabels=(Array.isArray(d.labels)?d.labels:[]).filter(l=>s(l).trim());lwId=s(d.id)||"d"+sid()}
{const _v=notesView3;notesView3=function(){lwBack();return _v.apply(this,arguments)}}
{const _c=kcClose;kcClose=async function(){const ro=movedOn();if(ro)lwKeep();await _c.apply(this,arguments);if(!kc.open&&!ro)lwDrop()}}   // still open: it was not saved, the draft stays
{const _f=jForget;jForget=function(){kc={...kc,open:false};lwDrop();keptWipe();return _f.apply(this,arguments)}}   // signed out, or another notebook: the reload that follows must not keep it again
setTimeout(()=>{if(view==="notes"&&notesMode==="notes"&&!lwDone&&loaded){lwBack();if(kc.open)render()}},0);   // the notebook may have been drawn from its copy before this file ran
