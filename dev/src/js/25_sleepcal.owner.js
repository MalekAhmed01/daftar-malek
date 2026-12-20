/* ===== sleep from calendar (daily sheet), test branch only ===== */
const SL_URL="";
let slCfg={url:SL_URL,key:""},slBusy=false,slSub=false;
function slLoad(){if(!dsOn()||slSub)return;slSub=true;try{db.collection("settings").onSnapshot(snap=>{const d=snap.docs.find(x=>x.id==="sleepcal");if(d){const x=d.data()||{};slCfg={url:okScriptUrl(x.url)?x.url:SL_URL,key:x.key||""}}},()=>{})}catch(_){slSub=false}}
function slSave(){try{db.collection("settings").doc("sleepcal").set({url:slCfg.url||SL_URL,key:slCfg.key||""})}catch(_){}}
/* المدة بالساعات والدقايق بالمصري (للتحليلات ولعرض النوم لما نحتاجه، مش ظاهرة في الشيت دلوقتي): 4 ساعات ونص، 3 ساعات و25 دقيقة، ساعتين، 45 دقيقة */
function slHrs(m){m=Math.round(+m||0);if(m<=0)return"";const h=Math.floor(m/60),r=m%60;
  const hw=h===1?"ساعة":h===2?"ساعتين":h<=10?h+" ساعات":h+" ساعة";
  const mw=r===1?"دقيقة":r===2?"دقيقتين":r<=10?r+" دقايق":r+" دقيقة";
  if(!h)return r===30?"نص ساعة":mw;if(!r)return hw;return hw+(r===30?" ونص":" و"+mw)}
function slSpan(f,t){const a=/^(\d\d):(\d\d)$/.exec(f||""),b=/^(\d\d):(\d\d)$/.exec(t||"");if(!a||!b)return 0;
  return ((+b[1]*60+ +b[2])-(+a[1]*60+ +a[2])+1440)%1440}
function slKeyNew(){const a=new Uint8Array(24);crypto.getRandomValues(a);return [...a].map(b=>b.toString(16).padStart(2,"0")).join("")}
async function slFetch(day){
  if(!slCfg.url||!slCfg.key)throw new Error("setup");
  const r=await fetch(slCfg.url,{method:"POST",headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({action:"sleep",day,key:slCfg.key})});
  const j=await r.json();if(!j||!j.ok)throw new Error((j&&j.err)||"fail");return j.sleep}
async function slGet(){
  slLoad();
  for(let i=0;i<20&&!slCfg.key;i++)await new Promise(r=>setTimeout(r,250));
  const dr=dsDraft;if(!dr||slBusy||dr.sleep.from||dr.sleep.to||!slCfg.key)return;
  slBusy=true;
  try{const s=await slFetch(dr.d);
    if(!s||!dsDraft||dsDraft.d!==dr.d||dsDraft.sleep.from||dsDraft.sleep.to)return;
    dsDraft.sleep={from:s.from,to:s.to,cuts:Math.max(0,+s.cuts||0),auto:true};dsSave(dsDraft)}
  catch(_){}finally{slBusy=false}}
function slSettingsRow(){
  if(!dsOn())return "";slLoad();
  return `<div class="srow" role="group" aria-label="النوم من الكالندر"><span>النوم من الكالندر</span><div class="ds-set"><label>مفتاح النوم <input type="text" id="sl-key" autocomplete="off" spellcheck="false" dir="ltr" style="width:min(100%,320px)" value="${esc(slCfg.key)}" placeholder="اضغط «اعمل مفتاح»"></label>
  <button type="button" class="mini" data-slmk="1">اعمل مفتاح</button><button type="button" class="mini" data-slcp="1">انسخ المفتاح</button></div>
  <p class="ds-dim">الصق المفتاح في Script Properties باسم SLEEP_KEY في سكربت daftar-sleep. السكربت بيقرأ الكالندر بس.</p></div>`}
{const _o=dsOpen;dsOpen=function(d){_o(d);setTimeout(slGet,50)}}
slLoad();
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-slmk],[data-slcp]");if(!b||!dsOn())return;
  if(b.dataset.slmk){if(slCfg.key&&!confirm("ده هيبدّل المفتاح الحالي، ولازم تحط الجديد في السكربت. تكمّل؟"))return;slCfg.key=slKeyNew();slSave();render();toast("اتعمل مفتاح جديد، انسخه وحطه في السكربت");return}
  if(b.dataset.slcp){if(!slCfg.key){toast("اعمل مفتاح الأول");return}
    (navigator.clipboard?navigator.clipboard.writeText(slCfg.key):Promise.reject()).then(()=>toast("اتنسخ ✓")).catch(()=>{const i=document.getElementById("sl-key");if(i){i.select();toast("حدّد المفتاح وانسخه بإيدك")}})}});
document.addEventListener("change",e=>{const t=e.target;if(!t||t.id!=="sl-key"||!dsOn())return;slCfg.key=t.value.trim();slSave();toast("اتحفظ ✓")});
