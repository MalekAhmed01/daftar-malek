/* ===== countdown (#110): cards that count the days to or since a date =====
   Optional, off by default. One document holds everything: config/countdowns {on, items:[{id,t,d,time,rep,unit,look,bg,pin}]}. */
let cdnOn=false,cdnItems=[],cdnReady=false,cdnDraft=null,cdnShare="";
/* share:start */
// everything up to share:end is also put into the shared page (share/countdown.html) by build_share.py: keep it free of the rest of the app
const CDN_REP=[["","مرة واحدة"],["week","كل أسبوع"],["year","كل سنة"]];
const CDN_BG=[["","ورق"],["blue","أزرق"],["red","أحمر"],["black","أسود"],["orange","برتقالي"]];
const CDN_LOOK=[["","رقم كبير"],["clock","ساعة"],["leaf","ورقة نتيجة"],["dots","نقط الأيام"]];
// dates are plain calendar days: the maths runs in UTC, so a daylight-saving change never adds or loses a day
const cdnMs=s=>{const [y,m,d]=s.split("-").map(Number);return Date.UTC(y,m-1,d)};
const cdnDay=ms=>new Date(ms).toISOString().slice(0,10);
const cdnValid=s=>typeof s==="string"&&/^[12]\d{3}-\d\d-\d\d$/.test(s)&&!isNaN(cdnMs(s))&&cdnDay(cdnMs(s))===s;
function cdnClean(list){
  return (Array.isArray(list)?list:[]).filter(x=>x&&typeof x==="object"&&x.id&&String(x.t||"").trim()&&cdnValid(x.d)).map(x=>({id:String(x.id),t:String(x.t).trim().slice(0,80),d:x.d,
    time:/^([01]\d|2[0-3]):[0-5]\d$/.test(x.time||"")?x.time:"",rep:CDN_REP.some(r=>r[0]===x.rep)?x.rep:"",unit:x.unit==="w"?"w":"d",look:CDN_LOOK.some(l=>l[0]===x.look)?x.look:"",bg:CDN_BG.some(b=>b[0]===x.bg)?x.bg:"",pin:!!x.pin}))}
/* the date the card counts to: a repeating one that has passed moves to its next turn (29 February falls on the 28th in a short year) */
function cdnNext(it,T){
  if(!it.rep||it.d>=T)return it.d;
  if(it.rep==="week"){const gap=Math.round((cdnMs(T)-cdnMs(it.d))/864e5)%7;return cdnDay(cdnMs(T)+(gap?7-gap:0)*864e5)}
  const on=y=>{const s=y+it.d.slice(4);return cdnValid(s)?s:y+"-02-28"},y=+T.slice(0,4);
  return on(y)>=T?on(y):on(y+1)}
const cdnLeft=(it,T)=>Math.round((cdnMs(cdnNext(it,T))-cdnMs(T))/864e5);
const cdnDayW=n=>n>=3&&n<=10?"أيام":"يوم";
// how far a zone is from UTC at a moment, in ms
function cdnZone(ms,tz){const p={};new Intl.DateTimeFormat("en-US",{timeZone:tz,hourCycle:"h23",year:"numeric",month:"numeric",day:"numeric",hour:"numeric",minute:"numeric",second:"numeric"}).formatToParts(ms).forEach(x=>{p[x.type]=+x.value});
  return Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute,p.second)-Math.floor(ms/1000)*1000}
// the moment a card counts to: with a zone it is the same moment everywhere, without one it is on this device's own clock
function cdnEnd(it,d,tz){const [y,m,dd]=d.split("-").map(Number),[h,mi]=(it.time||"0:0").split(":").map(Number);
  if(!tz)return new Date(y,m-1,dd,h,mi).getTime();
  const g=Date.UTC(y,m-1,dd,h,mi);return g-cdnZone(g-cdnZone(g,tz),tz)}
// whole days on the calendar, then hours, minutes and seconds
function cdnParts(now,end){const step=n=>{const d=new Date(now);d.setDate(d.getDate()+n);return d.getTime()};
  let n=Math.floor((end-now)/864e5)+1;while(n>0&&step(n)>end)n--;const s=Math.floor((end-step(n))/1000);
  return [n,Math.floor(s/3600),Math.floor(s/60)%60,s%60]}
// «نقط الأيام»: a dot for each day, or for each week when there are too many days to see
const cdnDots=(n,max)=>n<=max?[n,"يوم"]:[Math.min(Math.ceil(n/7),max),"أسبوع"];
/* share:end */
const cdnWeekW=n=>n>=3&&n<=10?"أسابيع":"أسبوع";
const cdnDate=s=>{try{return new Date(s+"T12:00").toLocaleDateString("ar-u-nu-latn",{day:"numeric",month:"long",year:"numeric"})}catch(_){return s}};
function cdnNum(it,n){const a=Math.abs(n);if(!n)return `<b class="cdn-now">النهارده</b>`;
  const part=(v,w)=>`<span class="cdn-u"><b>${v}</b> <small>${w}</small></span>`;
  if(it.look==="clock"&&n>0){const [d,h,m]=cdnParts(Date.now(),cdnEnd(it,cdnNext(it,today()),""));return part(d,cdnDayW(d))+part(h,"ساعة")+part(m,"دقيقة")}
  if(it.unit!=="w"||a<7)return part(a,cdnDayW(a));
  const w=Math.floor(a/7),d=a%7;return part(w,cdnWeekW(w))+(d?" "+part(d,cdnDayW(d)):"")}
function cdnWhen(it,n){const at=cdnDate(cdnNext(it,today()))+(it.time?" · "+fmtTime(it.time):"");return n>0?"باقي لحد "+at:n<0?"عدّى من "+at:at}
function cdnSorted(){const T=today();return cdnItems.map(it=>[it,cdnLeft(it,T)]).sort((a,b)=>(a[1]<0)-(b[1]<0)||Math.abs(a[1])-Math.abs(b[1])).map(x=>x[0])}
function cdnCard(it,sample){const n=cdnLeft(it,today()),can=!sample&&Math.abs(n)>=7&&!(it.look==="clock"&&n>0),num=cdnNum(it,n);
  const rep=it.rep?`<span class="cdn-tag">${CDN_REP.find(r=>r[0]===it.rep)[1]}</span>`:"",pin=it.pin?`<span class="cdn-tag">في النهارده</span>`:"";
  return `<li class="cdn-card ${it.look?"cdn-l-"+it.look:""} ${it.bg?"cdn-pic cdn-"+it.bg:""}" ${sample?"":`data-cdn-card="${esc(it.id)}"`}><h2>${esc(it.t)}</h2>
    ${can?`<button type="button" class="cdn-n" data-cdn-unit="${esc(it.id)}" title="${it.unit==="w"?"اعرض بالأيام":"اعرض بالأسابيع"}">${num}</button>`:`<div class="cdn-n">${num}</div>`}
    ${it.look==="dots"&&n?`<div class="cdn-dots" aria-hidden="true">${"<i></i>".repeat(cdnDots(Math.abs(n),120)[0])}</div>`:""}<p>${esc(cdnWhen(it,n))}</p>${rep||pin?`<div class="cdn-tags">${rep}${pin}</div>`:""}<div class="cdn-foot">${sample?"</div></li>":`<a class="cdn-ed" href="${esc(cdnLink(it))}" target="_blank" rel="noopener" aria-label="افتح ${esc(it.t)} بحجم الشاشة">افتحه كبير</a><button type="button" class="cdn-ed" data-cdn-share="${esc(it.id)}" aria-label="ابعت لينك ${esc(it.t)}">ابعت لينك</button><button type="button" class="cdn-ed" data-cdn-edit="${esc(it.id)}" aria-label="عدّل ${esc(it.t)}">عدّل</button></div></li>`}`}
const cdnSample=()=>{const x=cdnClean([{...cdnDraft,id:"x",t:cdnDraft.t.trim()||"اسم العد"}])[0];return x?`<ul class="cdn-grid">${cdnCard(x,true)}</ul>`:`<p class="cdn-hint">اختار التاريخ، وهتشوف شكله هنا.</p>`}
function cdnForm(){const x=cdnDraft;
  return `<form id="cdn-form" class="cdn-form" novalidate aria-label="${x.id?"تعديل العد":"عد جديد"}">
    <label>الاسم<input id="cdn-t" data-cdnf="t" maxlength="80" autocomplete="off" placeholder="مستني إيه؟" value="${esc(x.t)}"></label>
    <div class="cdn-2"><label>التاريخ<input id="cdn-d" data-cdnf="d" type="date" min="1000-01-01" max="2999-12-31" value="${esc(x.d)}"></label>
      <label>الساعة (اختياري)<input id="cdn-h" data-cdnf="time" type="time" value="${esc(x.time)}"></label>
      <label>بيتكرر<select id="cdn-r" data-cdnf="rep">${CDN_REP.map(([k,t])=>`<option value="${k}" ${x.rep===k?"selected":""}>${t}</option>`).join("")}</select></label></div>
    <fieldset class="cdn-looks"><legend>الشكل</legend>${CDN_LOOK.map(([k,t])=>`<label><input type="radio" name="cdn-look" data-cdnf="look" value="${k}" ${x.look===k?"checked":""}><span class="cdn-th cdn-th-${k||"big"}" aria-hidden="true">${k==="clock"?"<b>5</b><b>08</b><b>30</b>":k==="dots"?"<i></i>".repeat(12):"<b>5</b>"}</span>${t}</label>`).join("")}</fieldset>
    <fieldset class="cdn-bgs"><legend>اللون</legend>${CDN_BG.map(([k,t])=>`<label><input type="radio" name="cdn-bg" data-cdnf="bg" value="${k}" ${x.bg===k?"checked":""}><span class="cdn-sw ${k?"cdn-pic cdn-"+k:""}" aria-hidden="true"></span>${t}</label>`).join("")}</fieldset>
    <label class="sw cdn-pinl"><input type="checkbox" id="cdn-p" data-cdnf="pin" ${x.pin?"checked":""}> اظهره في «النهارده»</label>
    <div id="cdn-prev" role="group" aria-label="شكله هيبقى كده">${cdnSample()}</div>
    <div class="cdn-err" id="cdn-err" role="alert"></div>
    <div class="actions"><div class="grow"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-cdn-cancel="1">إلغاء</button></div>${x.id?`<button class="btn danger" type="button" data-cdn-del="${esc(x.id)}">امسح</button>`:""}</div></form>`}
/* the link carries the card itself after «#», which browsers never send to a server; c/ is the small page that reads it */
function cdnLink(it){const o={v:1,t:it.t,d:it.d};if(it.time){o.time=it.time;try{o.tz=Intl.DateTimeFormat().resolvedOptions().timeZone||""}catch(_){}}if(it.rep)o.rep=it.rep;if(it.bg)o.bg=it.bg;if(it.look)o.look=it.look;
  return new URL("c/",location.origin+location.pathname).href+"#"+b64enc(JSON.stringify(o)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"")}
function cdnShareBox(it){return `<section id="cdn-share" class="cdn-form" aria-label="لينك «${esc(it.t)}»"><b>لينك «${esc(it.t)}»</b>
    <p>أي حد معاه اللينك هيشوف الاسم والتاريخ، ومينفعش تلغيه بعد ما تبعته. ولو عدّلت العد هنا، اللينك القديم مش هيتغير: ابعت واحد جديد.</p>
    <label>اللينك<input id="cdn-link" dir="ltr" readonly value="${esc(cdnLink(it))}"></label>
    <div class="actions"><div class="grow"><button class="btn primary" type="button" data-cdn-copy="1">انسخ اللينك</button><button class="btn" type="button" data-cdn-shut="1">اقفل</button></div></div></section>`}
function countdownView(){
  const sh=cdnShare&&!cdnDraft&&cdnItems.find(x=>x.id===cdnShare);
  const head=`<div class="cdn-head"><button type="button" class="btn" data-cdn-add="1">+ عد جديد</button></div>`;
  return `<div id="cdn">${cdnDraft?cdnForm():sh?cdnShareBox(sh):head}${cdnItems.length?`<ul class="cdn-grid">${cdnSorted().map(x=>cdnCard(x)).join("")}</ul>`:cdnDraft?"":`<div class="empty">مفيش حاجة هنا لسه. ضيف حاجة مستنيها، أو يوم عايز تعرف عدّى عليه قد إيه.</div>`}</div>`}
/* the one pinned card, on top of «النهارده» */
function cdnPin(){const it=cdnOn&&cdnItems.find(x=>x.pin);if(!it)return "";const n=cdnLeft(it,today());
  return `<button type="button" class="cdn-pin ${it.bg?"cdn-pic cdn-"+it.bg:""}" data-nav="countdown"><span class="cdn-pt">${esc(it.t)}</span><span class="cdn-pw">${n>0?"باقي":n<0?"عدّى":""}</span><span class="cdn-n">${cdnNum(it,n)}</span></button>`}
function cdnBoot(d){const x=d.exists?d.data():{},on=!!x.on,items=cdnClean(x.items),same=cdnReady&&on===cdnOn&&JSON.stringify(items)===JSON.stringify(cdnItems);
  cdnReady=true;cdnItems=items;cdnOn=on;if(same)return; // config/ is re-read every minute: repaint only when something changed
  if(!on){cdnDraft=null;if(view==="countdown")view="today"}
  render()}
// a tab left open past midnight counts again when you come back to it
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&cdnOn&&view==="countdown"&&!cdnDraft)render()});
async function cdnSave(){
  if(!cdnReady){toast("لسه بيحمّل، جرّب تاني");return false}
  try{await db.collection("config").doc("countdowns").set({on:cdnOn,items:cdnItems.map(x=>({...x}))});return true}catch(_){toast("ماتحفظش، جرّب تاني");return false}}
const cdnFocus=s=>{const e=document.querySelector(s);if(e)e.focus()};
function cdnShut(){const id=cdnShare;cdnShare="";render();cdnFocus(`[data-cdn-share="${CSS.escape(id)}"]`)}
function cdnClose(id){cdnDraft=null;render();cdnFocus(id?`[data-cdn-edit="${CSS.escape(id)}"]`:"[data-cdn-add]")}
function cdnRead(e){const t=e.target,f=t&&t.dataset&&t.dataset.cdnf;if(!f||!cdnDraft)return;
  if(t.type==="radio"&&!t.checked)return;cdnDraft[f]=t.type==="checkbox"?t.checked:t.value;
  const p=document.getElementById("cdn-prev");if(p)p.innerHTML=cdnSample()}
/* «ساعة» cards move by themselves; only their numbers are repainted */
function cdnTick(){if(document.hidden||!cdnOn||view!=="countdown")return;
  document.querySelectorAll(".cdn-l-clock[data-cdn-card]").forEach(c=>{const it=cdnItems.find(x=>x.id===c.dataset.cdnCard),n=c.querySelector(".cdn-n");if(it&&n)n.innerHTML=cdnNum(it,cdnLeft(it,today()))})}
setInterval(cdnTick,10000);
document.addEventListener("input",cdnRead);
document.addEventListener("change",async e=>{cdnRead(e);
  if(!e.target||e.target.id!=="cdn-on")return;
  if(!cdnReady){e.target.checked=cdnOn;toast("لسه بيحمّل، جرّب تاني");return}
  cdnOn=e.target.checked;await cdnSave();render()});
document.addEventListener("submit",async e=>{
  if(!e.target||e.target.id!=="cdn-form")return;e.preventDefault();const x=cdnDraft;if(!x)return;
  const bad=(m,id)=>{document.getElementById("cdn-err").textContent=m;cdnFocus(id)};
  if(!x.t.trim())return bad("اكتب اسم الحاجة اللي مستنيها.","#cdn-t");
  if(!cdnValid(x.d))return bad("اختار تاريخ صح.","#cdn-d");
  const id=x.id,it=cdnClean([{...x,id:id||"c"+sid()}])[0];
  if(it.pin)cdnItems.forEach(y=>{y.pin=false});
  const at=cdnItems.findIndex(y=>y.id===it.id);if(at<0)cdnItems.push(it);else cdnItems[at]=it;
  cdnDraft=null;const saved=await cdnSave();cdnClose(id);if(saved)toast("اتحفظ ✓")});
document.addEventListener("click",async e=>{
  if(view!=="countdown"||!e.target.closest)return;let b;
  if((b=e.target.closest("[data-cdn-share]"))){cdnShare=b.dataset.cdnShare;cdnDraft=null;render();scrollTo(0,0);cdnFocus("[data-cdn-copy]");return}
  if(e.target.closest("[data-cdn-shut]")){cdnShut();return}
  if(e.target.closest("[data-cdn-copy]")){const i=document.getElementById("cdn-link");try{await navigator.clipboard.writeText(i.value);toast("اللينك اتنسخ ✓")}catch(_){i.focus();i.select();toast("اتعلّم عليه، اعمل نسخ")}return}
  if(e.target.closest("[data-cdn-add]")){cdnShare="";cdnDraft={id:"",t:"",d:"",time:"",rep:"",unit:"d",look:"",bg:"",pin:false};render();cdnFocus("#cdn-t");return}
  if((b=e.target.closest("[data-cdn-edit]"))){const it=cdnItems.find(x=>x.id===b.dataset.cdnEdit);if(!it)return;cdnShare="";cdnDraft={...it};render();scrollTo(0,0);cdnFocus("#cdn-t");return}
  if(e.target.closest("[data-cdn-cancel]")){cdnClose(cdnDraft&&cdnDraft.id);return}
  if((b=e.target.closest("[data-cdn-unit]"))){const id=b.dataset.cdnUnit,it=cdnItems.find(x=>x.id===id);if(!it)return;it.unit=it.unit==="w"?"d":"w";await cdnSave();render();cdnFocus(`[data-cdn-unit="${CSS.escape(id)}"]`);return}
  if((b=e.target.closest("[data-cdn-del]"))){const at=cdnItems.findIndex(x=>x.id===b.dataset.cdnDel);if(at<0)return;const [it]=cdnItems.splice(at,1);
    cdnDraft=null;await cdnSave();cdnClose("");
    toast("اتمسح",async()=>{if(cdnItems.some(x=>x.id===it.id))return;if(it.pin&&cdnItems.some(x=>x.pin))it.pin=false;cdnItems.splice(at,0,it);await cdnSave();render()})}});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&cdnShare&&view==="countdown"&&e.target.closest&&e.target.closest("#cdn-share")){e.preventDefault();cdnShut();return}if(e.key==="Escape"&&cdnDraft&&view==="countdown"&&e.target.closest&&e.target.closest("#cdn-form")){e.preventDefault();cdnClose(cdnDraft.id)}});
