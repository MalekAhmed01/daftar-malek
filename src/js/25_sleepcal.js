/* ===== sleep from calendar (daily sheet). The script's address is in settings/sleepcal; Malek's own builds carry it too (SL_URL) ===== */
const SL_URL="";
let slCfg={url:SL_URL,key:""},slBusy=false,slSub=false;
function slLoad(){if(!dsOn()||slSub)return;slSub=true;try{db.collection("settings").onSnapshot(snap=>{const d=snap.docs.find(x=>x.id==="sleepcal");if(d){const x=d.data()||{},k=slCfg.key;slCfg={url:okScriptUrl(x.url)?x.url:SL_URL,key:x.key||""};slCfg.key!==k?slAgain(!!k):slFill()}},()=>{})}catch(_){slSub=false}}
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
  const r=await fetch(slCfg.url,{method:"POST",...(AbortSignal.timeout?{signal:AbortSignal.timeout(25000)}:{}),headers:{"Content-Type":"text/plain;charset=utf-8"},body:JSON.stringify({action:"sleep",day,key:slCfg.key})});
  const j=await r.json().catch(()=>null);/* a script that crashed answers with an error page */
  if(!j||!j.ok){const e=new Error((j&&j.err)||"fail");e.reply=true;throw e}return j.sleep}
async function slGet(){
  slLoad();
  for(let i=0;i<20&&!slCfg.key;i++)await new Promise(r=>setTimeout(r,250));
  const dr=dsDraft;if(!dr||slBusy||dr.sleep.from||dr.sleep.to||!slCfg.key)return;
  slBusy=true;
  try{const s=slClean(await slFetch(dr.d));
    if(!s||!dsDraft||dsDraft.d!==dr.d||dsDraft.sleep.from||dsDraft.sleep.to)return;
    slGot.push([dr.d,s]);slFlush()}/* only the sleep is written, never the whole draft */
  catch(_){}finally{slBusy=false}}
/* 22 Dec: sleep of finished days comes from the calendar by itself, also for a day whose sheet was never opened. Newest first, a few days
   a round, on the sheet's own minute tick. Only an empty sleep is filled; the round is saved together (one commit), with update()
   so the rest of the sheet is never touched, and create() for a day that has no sheet: update() drops an edit to a missing document, and
   create() does nothing when another device made the sheet meanwhile (the sleep is asked for again later). A day with no sleep block is remembered in this browser and asked for again later; a day the
   script failed on is only left alone for 6 hours, in this page. */
const SL_DAYS=60,SL_BATCH=10,SL_HOUR=36e5,SL_NONE="sl-none",SL_HM=/^([01]\d|2[0-3]):[0-5]\d$/;
let slNext=0,slTry=0,slErr="",slFilling=false,slGot=[],slNoneMem=null,slBad={};
const slHas=d=>{const s=(dsDocs[d]||{}).sleep||{};return !!(s.from||s.to)};
function slClean(s){
  if(!s||!SL_HM.test(s.from)||!SL_HM.test(s.to))return null;const m=Math.round(+s.minutes);
  return {from:s.from,to:s.to,cuts:Math.max(0,Math.round(+s.cuts)||0),...(m>0&&m<=1440?{min:m}:{}),auto:true}}
/* kept in memory too, so a full localStorage does not make it ask for the same days every minute */
function slNone(){if(!slNoneMem)try{const x=JSON.parse(localStorage.getItem(SL_NONE)||"{}");slNoneMem=x&&typeof x==="object"?x:{}}catch(_){slNoneMem={}}return slNoneMem}
function slNoneSave(){try{localStorage.setItem(SL_NONE,JSON.stringify(slNone()))}catch(_){}}
function slFlush(){const l=slGot;slGot=[];l.forEach(([d,s])=>{
  if(slHas(d))return;if(dsDraft&&dsDraft.d===d&&!dsDraft.sleep.from&&!dsDraft.sleep.to)dsDraft.sleep=s;
  const r=db.collection("daysheet").doc(d);if(dsDocs[d]||!r.create)r.update({d,sleep:s});else r.create({d,sleep:s});
  if(!slHas(d))slBad[d]=Date.now()})}/* not taken by the store: leave the day alone for a while instead of asking every minute */
async function slFill(){
  slLoad();/* first: a loaded store answers at once and may start a round itself */
  if(slErr==="key"&&view==="settings")slNext=Math.min(slNext,slTry+6e4);/* the key is being set up right now */
  if(slFilling||document.hidden||!dsOn()||!dsLoaded||Date.now()<slNext||!slCfg.key||!slCfg.url)return;
  const T=evWd(),none=slNone(),want=[],now=Date.now();
  for(let i=1;i<=SL_DAYS&&want.length<SL_BATCH;i++){const d=evAdd(T,-i);
    if(!slHas(d)&&now-(+none[d]||0)>(i<=3?6:14*24)*SL_HOUR&&now-(slBad[d]||0)>6*SL_HOUR)want.push(d)}
  if(!want.length){slNext=now+SL_HOUR;if(!Object.values(slBad).some(x=>now-x<=6*SL_HOUR)){slErr="";slPaint()}return}
  slFilling=true;slTry=now;const key=slCfg.key;let err="",good=0,bad=0;
  for(const d of want){
    try{const s=slClean(await slFetch(d));good++;bad=0;if(s)slGot.push([d,s]);else none[d]=Date.now()}
    catch(e){
      if(e.message==="forbidden"){err="key";break}
      if(!e.reply){err="net";break}
      slBad[d]=Date.now();if(++bad===3&&!good){err="net";break}}}/* one bad day must not hold back the others; three in a row and nothing good = the script is down */
  if(!err&&!good)err="net";
  const old=evAdd(T,-SL_DAYS);Object.keys(none).forEach(k=>{if(k<old)delete none[k]});slNoneSave();
  try{slFlush()}finally{slFilling=false}
  if(slCfg.key!==key){slAgain();return}
  slErr=err;slNext=Date.now()+(err==="net"?SL_HOUR/2:!err&&want.length===SL_BATCH?6e4:SL_HOUR);slPaint()}
/* a new key (or the first one) starts at once; replacing a key forgets what the old one said */
function slAgain(fresh){slNext=0;slErr="";if(fresh){slNoneMem={};slBad={};slNoneSave()}slPaint();slFill()}
function slState(){
  const T=evWd(),days=Array.from({length:14},(_,i)=>evAdd(T,-1-i)),feel=days.filter(d=>{const x=dsDocs[d]||{};return x.energy>0&&x.mood>0}).length;/* 0 = not recorded */
  return (!slCfg.key?"اعمل مفتاح عشان النوم يتجاب لوحده من الكالندر.":slErr==="key"?"المفتاح مرفوض من السكربت. اتأكد إنه نفس SLEEP_KEY.":slErr?"مقدرتش أوصل لسكربت النوم، هجرّب تاني بعد شوية.":"النوم بيتجاب لوحده من الكالندر، حتى لو ما فتحتش الشيت.")+
    ` متسجل من آخر 14 يوم: المود والطاقة في ${feel}، والنوم في ${days.filter(slHas).length}.`}
function slPaint(){const p=document.getElementById("sl-state");if(p){const t=slState();if(p.textContent!==t)p.textContent=t}}
function slSettingsRow(){
  if(!dsOn())return "";slLoad();if(!slCfg.url)return "";   // no script to ask: nothing to set up yet
  return setRow("النوم من الكالندر","الصق المفتاح في Script Properties باسم SLEEP_KEY في سكربت daftar-sleep. السكربت بيقرأ الكالندر بس."+`<span id="sl-state" role="status" style="display:block;margin-top:4px">${esc(slState())}</span>`,`<input type="text" id="sl-key" aria-label="مفتاح النوم" autocomplete="off" spellcheck="false" dir="ltr" value="${esc(slCfg.key)}" placeholder="مفيش مفتاح لسه">
  <button type="button" class="mini" data-slmk="1">اعمل مفتاح</button><button type="button" class="mini" data-slcp="1">انسخ المفتاح</button>`,"set-wide")}
{const _t=dsTick;dsTick=function(){_t();slFill();slPaint()}}
document.addEventListener("visibilitychange",()=>{if(document.hidden)slFlush()});/* closed in the middle of a round: keep what already came */
{const _o=dsOpen;dsOpen=function(d){_o(d);setTimeout(slGet,50)}}
slLoad();
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-slmk],[data-slcp]");if(!b||!dsOn())return;
  if(b.dataset.slmk){if(slCfg.key&&!confirm("ده هيبدّل المفتاح الحالي، ولازم تحط الجديد في السكربت. تكمّل؟"))return;slCfg.key=slKeyNew();slSave();render();slAgain(true);toast("اتعمل مفتاح جديد، انسخه وحطه في السكربت");return}
  if(b.dataset.slcp){if(!slCfg.key){toast("اعمل مفتاح الأول");return}
    (navigator.clipboard?navigator.clipboard.writeText(slCfg.key):Promise.reject()).then(()=>toast("اتنسخ ✓")).catch(()=>{const i=document.getElementById("sl-key");if(i){i.select();toast("حدّد المفتاح وانسخه بإيدك")}})}});
document.addEventListener("change",e=>{const t=e.target;if(!t||t.id!=="sl-key"||!dsOn())return;const k=t.value.trim();if(k===slCfg.key)return;slCfg.key=k;slSave();slAgain(true);toast("اتحفظ ✓")});
