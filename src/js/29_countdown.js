/* ===== countdown (#110): cards that count the days to or since a date =====
   Optional, off by default. One document holds everything: config/countdowns {on, items:[{id,t,d,time,rep,unit,look,bg,pin}]}. */
let cdnOn=false,cdnItems=[],cdnReady=false,cdnDraft=null,cdnShare="",cdnSending=false;
const cdnX={}; // what 30_countdown_photo.owner.js adds where it exists: field, send, gone, load
/* share:start */
// everything up to share:end is also put into the shared page (share/countdown.html) by build_share.py: keep it free of the rest of the app
const CDN_REP=[["","مرة واحدة"],["week","كل أسبوع"],["year","كل سنة"]];
const CDN_BG=[["","ورق"],["blue","أزرق"],["red","أحمر"],["black","أسود"],["orange","برتقالي"]];
const CDN_LOOK=[["","رقم كبير"],["clock","ساعة"],["leaf","ورقة نتيجة"],["dots","نقط الأيام"]];
// dates are plain calendar days: the maths runs in UTC, so a daylight-saving change never adds or loses a day
const cdnMs=s=>{const [y,m,d]=s.split("-").map(Number);return Date.UTC(y,m-1,d)};
const cdnDay=ms=>new Date(ms).toISOString().slice(0,10);
const cdnValid=s=>typeof s==="string"&&/^[12]\d{3}-\d\d-\d\d$/.test(s)&&!isNaN(cdnMs(s))&&cdnDay(cdnMs(s))===s;
// a picture of your own: img names its file, mini is a copy 16 dots wide. Both end up in a style, so nothing else gets through
const cdnPhoto=x=>x.bg==="photo"&&/^[a-z0-9]{6,40}$/.test(x.img||"")?{bg:"photo",img:x.img,mini:/^data:image\/(webp|jpeg);base64,[A-Za-z0-9+/]{1,3000}={0,2}$/.test(x.mini||"")?x.mini:"",sha:/^[0-9a-f]{40}$/.test(x.sha||"")?x.sha:""}:{};
const cdnPics={}; // img → the address of the picture itself, once this page has it; until then (or in a link sent to someone) mini stands in
function cdnBack(e,it){if(it.bg!=="photo")return e;const u=cdnPics[it.img]||it.mini;e.dataset.pic=it.img;e.classList.toggle("cdn-mini",!cdnPics[it.img]);if(u)e.style.setProperty("--pic",`url("${u}")`);else e.style.removeProperty("--pic");return e}
const cdnShow=img=>document.querySelectorAll(`[data-pic="${img}"]`).forEach(e=>cdnBack(e,{bg:"photo",img}));
/* the pictures this device has, for the notebook and the big page beside it. Reading never makes the store, so nothing is left on the device of someone who opens a link */
const cdnKeep=(mode,k,v)=>new Promise((res,rej)=>{const r=indexedDB.open("daftar-cdn",1);r.onupgradeneeded=()=>{if(mode==="put")r.result.createObjectStore("p");else r.transaction.abort()};r.onerror=()=>rej(r.error);
  r.onsuccess=()=>{const d=r.result,s=d.transaction("p",mode==="get"?"readonly":"readwrite").objectStore("p"),q=mode==="put"?s.put(v,k):s[mode](k);d.onversionchange=()=>d.close();q.onsuccess=()=>{d.close();res(q.result)};q.onerror=()=>{d.close();rej(q.error)}}});
function cdnClean(list){
  return (Array.isArray(list)?list:[]).filter(x=>x&&typeof x==="object"&&x.id&&String(x.t||"").trim()&&cdnValid(x.d)).map(x=>({id:String(x.id),t:String(x.t).trim().slice(0,80),d:x.d,
    time:/^([01]\d|2[0-3]):[0-5]\d$/.test(x.time||"")?x.time:"",rep:CDN_REP.some(r=>r[0]===x.rep)?x.rep:"",unit:x.unit==="w"?"w":"d",look:CDN_LOOK.some(l=>l[0]===x.look)?x.look:"",bg:CDN_BG.some(b=>b[0]===x.bg)?x.bg:"",pin:!!x.pin,...cdnPhoto(x)}))}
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
// what is left, biggest unit first. A unit that has run out goes away («00 يوم» says nothing); a zero between two others stays, so the numbers do not jump
function cdnUnits(u){const w=(n,one,few)=>n>=3&&n<=10?few:one,a=[[u[0],cdnDayW(u[0])],[u[1],w(u[1],"ساعة","ساعات")],[u[2],w(u[2],"دقيقة","دقايق")],[u[3],w(u[3],"ثانية","ثواني")]];
  while(a.length>1&&!a[0][0])a.shift();return a.map(([v,t],i)=>[i?String(v).padStart(2,"0"):String(v),t])}
// the «ساعة» look: a box for each unit, left to right like a digital clock. k is how many, so what is left gets the space (app.css, countdown.html)
function cdnFour(cls,l,num){const g=cdnEl("div",cls,...l.map(([v,w])=>cdnEl("span","",num(v),cdnEl("small","",w))));g.dataset.k=l.length;g.style.setProperty("--k",l.length);g.style.setProperty("--len",Math.max(2,l[0][0].length));return g}
// «نقط الأيام»: a dot for each day, or for each week when there are too many days to see
const cdnDots=(n,max)=>n<=max?[n,"يوم"]:[Math.min(Math.ceil(n/7),max),"أسبوع"];
const cdnWeekW=n=>n>=3&&n<=10?"أسابيع":"أسبوع";
const cdnDate=(ms,time)=>new Date(ms).toLocaleString("ar-u-nu-latn",{day:"numeric",month:"long",year:"numeric",...(time?{hour:"numeric",minute:"2-digit"}:{})});
const cdnEl=(tag,cls,...kids)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.append(...kids);return e};
/* one countdown as a small poster: the same in the notebook, in the preview and on the page that shows them all.
   Built from text nodes only. Sizes are in cqw, so it looks the same at any width. */
function cdnTile(it,tz,href){
  const now=Date.now(),T=new Date(now).toLocaleDateString("en-CA",tz?{timeZone:tz}:{}),end=cdnEnd(it,cdnNext(it,T),tz),left=cdnLeft(it,T),a=Math.abs(left),el=cdnEl;
  const n=el("div","cdn-n"),size=(e,v)=>{e.style.setProperty("--len",Math.max(2,String(v).length));return e},num=(v,w)=>[size(el("b","",String(v)),v),el("small","",w)];
  if(!left&&!((it.look==="clock"||!it.look)&&end>now))n.append(el("b","cdn-now","النهارده"));
  else if((it.look==="clock"||!it.look&&!left)&&end>now)n.append(cdnFour("cdn-four",cdnUnits(cdnParts(now,end)),v=>el("b","",v)));
  else if(it.look==="leaf")n.append(el("div","cdn-leaf",el("div","cdn-band"),...num(a,cdnDayW(a))));
  else if(it.look==="dots"){const [c]=cdnDots(a,120);let cols=Math.ceil(Math.sqrt(c*1.7));while(cols<c&&(84/cols>9||Math.ceil(c/cols)*84/cols>42))cols++;
    const d=el("div","cdn-dots",...Array.from({length:c},()=>el("i","")));d.setAttribute("aria-hidden","true");d.style.setProperty("--cols",cols);d.style.setProperty("--cell",Math.min(9,84/cols)+"cqw");
    n.append(el("div","cdn-cap",...num(a,cdnDayW(a))),d)}
  else if(it.unit==="w"&&a>=7){const w=Math.floor(a/7),r=a%7;n.append(...num(w,cdnWeekW(w)+(r?" و"+(r===1?"يوم":r===2?"يومين":r+" "+cdnDayW(r)):"")))}
  else n.append(...num(a,cdnDayW(a)));
  const e=el(href?"a":"div","cdn-tile"+(it.look?" cdn-l-"+it.look:"")+(it.bg?" cdn-pic cdn-"+it.bg:""),el("h2","",...(left||end>now?[el("small","",end>now?"باقي على":"عدّى على")," "]:[]),el("span","",it.t)),n,el("p","",cdnDate(end,it.time)));
  if(href)e.href=href;return cdnBack(e,it)}
/* what a link carries: the card's own details, nothing else */
function cdnPack(it,tz){const o={t:it.t,d:it.d};if(it.time){o.time=it.time;if(tz)o.tz=tz}for(const k of ["rep","bg","look","img","mini"])if(it[k])o[k]=it[k];return o}
const cdnHash=o=>"#"+btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o)))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
/* share:end */
function cdnNum(it,n){const a=Math.abs(n);if(!n)return `<b class="cdn-now">النهارده</b>`;
  const part=(v,w)=>`<span class="cdn-u"><b>${v}</b> <small>${w}</small></span>`;
  if(it.unit!=="w"||a<7)return part(a,cdnDayW(a));
  const w=Math.floor(a/7),d=a%7;return part(w,cdnWeekW(w))+(d?" "+part(d,cdnDayW(d)):"")}
function cdnSorted(){const T=today();return cdnItems.map(it=>[it,cdnLeft(it,T)]).sort((a,b)=>(a[1]<0)-(b[1]<0)||Math.abs(a[1])-Math.abs(b[1])).map(x=>x[0])}
const cdnUrl=()=>new URL("c/",location.origin+location.pathname).href;
const cdnLink=it=>cdnUrl()+cdnHash({v:1,...cdnPack(it,devTz())});
const cdnAllLink=()=>cdnUrl()+cdnHash({v:2,l:cdnSorted().slice(0,60).map(it=>cdnPack(it,devTz()))});
/* the poster opens as a full page; what you can do with it sits under it */
function cdnCard(it){const a=cdnTile(it,"",cdnLink(it));a.target="_blank";a.rel="noopener";a.title="افتحه كبير";
  const weeks=!it.look&&Math.abs(cdnLeft(it,today()))>=7,tags=(it.rep?`<span class="cdn-tag">${CDN_REP.find(r=>r[0]===it.rep)[1]}</span>`:"")+(it.pin?`<span class="cdn-tag">في النهارده</span>`:"");
  return `<li class="cdn-card" data-cdn-card="${esc(it.id)}">${a.outerHTML}<div class="cdn-foot"><button type="button" class="cdn-ed" data-cdn-edit="${esc(it.id)}" aria-label="عدّل ${esc(it.t)}">عدّل</button><button type="button" class="cdn-ed" data-cdn-share="${esc(it.id)}" aria-label="ابعت لينك ${esc(it.t)}">ابعت لينك</button>${weeks?`<button type="button" class="cdn-ed" data-cdn-unit="${esc(it.id)}">${it.unit==="w"?"بالأيام":"بالأسابيع"}</button>`:""}${tags}</div></li>`}
const cdnSample=()=>{const x=cdnClean([{...cdnDraft,id:"x",t:cdnDraft.t.trim()||"اسم العد"}])[0];return x?`<div class="cdn-card">${cdnTile(x,"").outerHTML}</div>`:`<p class="cdn-hint">اختار التاريخ، وهتشوف شكله هنا.</p>`}
/* what is wrong is written under its own field (#145), and goes when the field changes */
const cdnErr={};   // kept for the redraws; it belongs to one draft
const cdnWhy=(x,id)=>cdnErr.x===x&&cdnErr[id]||"";
function cdnBad(id,m){if(cdnErr.x!==cdnDraft){cdnErr.x=cdnDraft;cdnErr["cdn-t"]=cdnErr["cdn-d"]=""}cdnErr[id]=m;const i=document.getElementById(id),e=document.getElementById(id+"-err");if(!i||!e)return;if(e.textContent!==m)e.textContent=m;if(m)i.setAttribute("aria-invalid","true");else i.removeAttribute("aria-invalid")}
for(const ev of ["input","change"])document.addEventListener(ev,e=>{if(e.target.id==="cdn-t"||e.target.id==="cdn-d")cdnBad(e.target.id,"")});
function cdnForm(){const x=cdnDraft;
  return `<form id="cdn-form" class="cdn-form" novalidate aria-label="${x.id?"تعديل العد":"عد جديد"}">
    <div class="cdn-f"><label>الاسم<input id="cdn-t" data-cdnf="t" maxlength="80" autocomplete="off" placeholder="مستني إيه؟" aria-describedby="cdn-t-err" ${cdnWhy(x,"cdn-t")?'aria-invalid="true"':""} value="${esc(x.t)}"></label><div class="cdn-err" id="cdn-t-err" role="alert">${cdnWhy(x,"cdn-t")}</div></div>
    <div class="cdn-2"><div class="cdn-f"><label>التاريخ<input id="cdn-d" data-cdnf="d" type="date" min="1000-01-01" max="2999-12-31" aria-describedby="cdn-d-err" ${cdnWhy(x,"cdn-d")?'aria-invalid="true"':""} value="${esc(x.d)}"></label><div class="cdn-err" id="cdn-d-err" role="alert">${cdnWhy(x,"cdn-d")}</div></div>
      <label>الساعة (اختياري)<input id="cdn-h" data-cdnf="time" type="time" value="${esc(x.time)}"></label>
      <label>بيتكرر<select id="cdn-r" data-cdnf="rep">${CDN_REP.map(([k,t])=>`<option value="${esc(k)}" ${x.rep===k?"selected":""}>${t}</option>`).join("")}</select></label></div>
    <fieldset class="cdn-looks"><legend>الشكل</legend>${CDN_LOOK.map(([k,t])=>`<label><input type="radio" name="cdn-look" data-cdnf="look" value="${esc(k)}" ${x.look===k?"checked":""}><span class="cdn-th cdn-th-${k||"big"}" aria-hidden="true">${k==="clock"?"<b>5</b><b>08</b><b>30</b>":k==="dots"?"<i></i>".repeat(12):"<b>5</b>"}</span>${t}</label>`).join("")}</fieldset>
    <fieldset class="cdn-bgs"><legend>اللون</legend>${CDN_BG.map(([k,t])=>`<label><input type="radio" name="cdn-bg" data-cdnf="bg" value="${esc(k)}" ${x.bg===k?"checked":""}><span class="cdn-sw ${k?"cdn-pic cdn-"+k:""}" aria-hidden="true"></span>${t}</label>`).join("")}${cdnX.field?cdnX.field(x):""}</fieldset>
    <label class="sw cdn-pinl"><input type="checkbox" id="cdn-p" data-cdnf="pin" ${x.pin?"checked":""}> اظهره في «اليوم»</label>
    <div id="cdn-prev" role="group" aria-label="شكله هيبقى كده">${cdnSample()}</div>
    <div class="cdn-err" id="cdn-err" role="alert"></div>
    <div class="actions"><div class="grow"><button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-cdn-cancel="1">إلغاء</button></div>${x.id?`<button class="btn danger" type="button" data-cdn-del="${esc(x.id)}">امسح</button>`:""}</div></form>`}
/* the link carries the card itself after «#», which browsers never send to a server; c/ is the small page that reads it */
function cdnShareBox(it){return `<section id="cdn-share" class="cdn-form" aria-label="لينك «${esc(it.t)}»"><b>لينك «${esc(it.t)}»</b>
    <p>أي حد معاه اللينك هيشوف الاسم والتاريخ، ومينفعش تلغيه بعد ما تبعته. ولو عدّلت العد هنا، اللينك القديم مش هيتغير: ابعت واحد جديد.${it.img?" الصورة نفسها مش بتتبعت: هيشوف ألوانها مموّهة بس.":""}</p>
    <label>اللينك<input id="cdn-link" dir="ltr" readonly value="${esc(cdnLink(it))}"></label>
    <div class="actions"><div class="grow"><button class="btn primary" type="button" data-cdn-copy="1">انسخ اللينك</button><button class="btn" type="button" data-cdn-shut="1">اقفل</button></div></div></section>`}
function countdownView(){
  const sh=cdnShare&&!cdnDraft&&cdnItems.find(x=>x.id===cdnShare);
  const head=`<div class="cdn-head"><button type="button" class="btn primary" data-cdn-add="1">+ عد جديد</button>${cdnItems.length>1?`<a class="btn" data-cdn-all="1" href="${esc(cdnAllLink())}" target="_blank" rel="noopener">افتحهم كلهم</a>`:""}</div>`;
  return `<div id="cdn">${cdnDraft?cdnForm():sh?cdnShareBox(sh):head}${cdnItems.length?`<ul class="cdn-grid">${cdnSorted().map(x=>cdnCard(x)).join("")}</ul>`:cdnDraft?"":`<div class="empty">مفيش حاجة هنا لسه. ضيف حاجة مستنيها، أو يوم عايز تعرف عدّى عليه قد إيه.</div>`}</div>`}
/* the one pinned card, in «ملخص النهارده» beside the tasks, or under them when there is no side panel (Malek, 22 Dec: boxes read from the right said «20 hours, 9 days»). One big number beside the name, and
   more detail the closer it gets: a week or more, days; then days and hours; on the last day hours and minutes; in the last hour it runs by the second.
   [the number, its word, the small line under it, what a screen reader hears] */
function cdnNear([d,h,m,s]){
  const few=(n,one,many)=>n>=3&&n<=10?many:one,H=few(h,"ساعة","ساعات"),M=few(m,"دقيقة","دقايق");
  const and=(n,one,two,w)=>!n?"":n===1?"و"+one:n===2?"و"+two:"و"+n+" "+w,ah=and(h,"ساعة","ساعتين",H),am=and(m,"دقيقة","دقيقتين",M);
  const r=(n,w,sub)=>[n,w,sub,n+" "+w+(sub?" "+sub:"")];
  if(d)return r(d,cdnDayW(d),d<7?ah:"");
  if(h)return r(h,H,am);
  return m?[m+":"+String(s).padStart(2,"0"),M,"",m+" "+M]:[s,few(s,"ثانية","ثواني"),"","أقل من دقيقة"]}
function cdnPinIn(it){
  const T=today(),d=cdnNext(it,T),n=cdnLeft(it,T),end=cdnEnd(it,d),now=Date.now(),l=it.time&&end>now?cdnNear(cdnParts(now,end)):null;
  const when=n===0||n===1?(n?"بكره":"النهارده")+(it.time?" "+fmtTime(it.time):""):cdnDate(end,it.time),past=!n&&it.time&&!l;
  const num=l?`<span class="cdn-u"><b>${esc(l[0])}</b> <small>${l[1]}</small></span>`:past?`<b class="cdn-now">جه وقته</b>`:cdnNum(it,n),word=l||n>0?"باقي":n<0?"عدّى":"";
  return {html:`<span class="cdn-pk"><span class="cdn-pw">${word}</span><span class="cdn-n">${num}</span>${l&&l[2]?`<span class="cdn-ps">${l[2]}</span>`:""}</span><span class="cdn-pt"><b>${esc(it.t)}</b>${n||it.time?`<small>${esc(when)}</small>`:""}</span>`,
    say:[it.t,l?word+" "+l[3]:past?"جه وقته":n?word+" "+Math.abs(n)+" "+cdnDayW(Math.abs(n)):"",when].filter(Boolean).join("، ")}}
function cdnPin(){const it=cdnOn&&cdnItems.find(x=>x.pin);if(!it)return "";const p=cdnPinIn(it);
  const b=cdnBack(cdnEl("button","cdn-pin"+(it.bg?" cdn-pic cdn-"+it.bg:"")),it);b.type="button";b.dataset.nav="countdown";b.setAttribute("aria-label",p.say);b.innerHTML=p.html;return b.outerHTML}
function cdnBoot(d){const x=d.exists?d.data():{},on=!!x.on,items=cdnClean(x.items),same=cdnReady&&on===cdnOn&&JSON.stringify(items)===JSON.stringify(cdnItems);
  cdnReady=true;cdnItems=items;cdnOn=on;if(cdnX.load)cdnX.load();if(same)return; // config/ is re-read every minute: repaint only when something changed
  if(!on){cdnDraft=null;if(view==="countdown")view="today"}
  render()}
// a tab left open past midnight counts again when you come back to it
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&cdnOn&&view==="countdown"&&!cdnDraft)render()});
async function cdnSave(){
  if(!cdnReady){toast("لسه بيحمّل، جرّب تاني");return false}
  try{await db.collection("config").doc("countdowns").set({on:cdnOn,items:cdnItems.map(x=>({...x}))});return true}catch(_){toast("ماتحفظش، جرّب تاني");return false}}
const cdnFocus=s=>{const e=document.querySelector(s);if(e)e.focus()};
// the message is fixed near the bottom: a saved card whose buttons are down there moves to the middle
function cdnClear(id){const c=document.querySelector(`[data-cdn-card="${CSS.escape(id)}"]`);if(c&&c.getBoundingClientRect().bottom>innerHeight-180)c.scrollIntoView({block:"center"})}
function cdnShut(){const id=cdnShare;cdnShare="";render();cdnFocus(`[data-cdn-share="${CSS.escape(id)}"]`)}
function cdnClose(id){cdnDraft=null;render();cdnFocus(id?`[data-cdn-edit="${CSS.escape(id)}"]`:"[data-cdn-add]")}
function cdnRead(e){const t=e.target,f=t&&t.dataset&&t.dataset.cdnf;if(!f||!cdnDraft)return;
  if(t.type==="radio"&&!t.checked)return;cdnDraft[f]=t.type==="checkbox"?t.checked:t.value;
  const p=document.getElementById("cdn-prev");if(p)p.innerHTML=cdnSample()}
/* cards with hours on them, and the one in «النهارده», move by themselves; only their numbers are repainted */
function cdnTick(){if(document.hidden||!cdnOn)return;
  const pins=document.querySelectorAll(".cdn-pin"),pin=pins.length&&cdnItems.find(x=>x.pin&&x.time);   // in the side panel, or on the page when there is none
  if(pin){const p=cdnPinIn(pin);pins.forEach(b=>{if(p.html!==b.pinHtml){b.pinHtml=p.html;b.innerHTML=p.html}if(b.getAttribute("aria-label")!==p.say)b.setAttribute("aria-label",p.say)})}
  if(view!=="countdown")return;
  document.querySelectorAll(".cdn-card[data-cdn-card] .cdn-four").forEach(f=>{const c=f.closest(".cdn-card"),it=cdnItems.find(x=>x.id===c.dataset.cdnCard);if(it)c.querySelector(".cdn-n").replaceWith(cdnTile(it,"").querySelector(".cdn-n"))})}
setInterval(cdnTick,1000);
document.addEventListener("input",cdnRead);
document.addEventListener("change",async e=>{cdnRead(e);
  if(!e.target||e.target.id!=="cdn-on")return;
  if(!cdnReady){e.target.checked=cdnOn;toast("لسه بيحمّل، جرّب تاني");return}
  cdnOn=e.target.checked;await cdnSave();render()});
document.addEventListener("submit",async e=>{
  if(!e.target||e.target.id!=="cdn-form")return;e.preventDefault();const x=cdnDraft;if(!x)return;
  const bad=(m,id)=>{cdnBad(id,m);cdnFocus("#"+id)};
  if(!x.t.trim())return bad("اكتب اسم الحاجة اللي مستنيها.","cdn-t");
  if(!cdnValid(x.d))return bad("اختار تاريخ صح.","cdn-d");
  if(cdnSending)return;
  if(cdnX.send){cdnSending=true;const sent=await cdnX.send(x).finally(()=>{cdnSending=false});if(!sent||cdnDraft!==x)return}
  // the background was not touched here: what is stored now stands (another device may have changed it meanwhile)
  const cur=cdnItems.find(y=>y.id===x.id);if(cur&&x.img===x.was){if(x.bg===x.wasBg)x.bg=cur.bg;for(const k of ["img","mini","sha"])x[k]=cur[k]}
  const id=x.id,it=cdnClean([{...x,id:id||"c"+sid()}])[0];
  if(it.pin)cdnItems.forEach(y=>{y.pin=false});
  const at=cdnItems.findIndex(y=>y.id===it.id),old=cdnItems[at];if(at<0)cdnItems.push(it);else cdnItems[at]=it;
  cdnDraft=null;const saved=await cdnSave();cdnClose(id);if(saved){cdnClear(id||it.id);toast("اتحفظ ✓");if(cdnX.gone&&old&&old.img!==it.img)cdnX.gone(old)}});
document.addEventListener("click",async e=>{
  if(view!=="countdown"||!e.target.closest)return;let b;
  if((b=e.target.closest("[data-cdn-share]"))){cdnShare=b.dataset.cdnShare;cdnDraft=null;render();scrollTo(0,0);cdnFocus("[data-cdn-copy]");return}
  if(e.target.closest("[data-cdn-shut]")){cdnShut();return}
  if(e.target.closest("[data-cdn-copy]")){const i=document.getElementById("cdn-link");try{await navigator.clipboard.writeText(i.value);toast("اللينك اتنسخ ✓")}catch(_){i.focus();i.select();toast("اتعلّم عليه، اعمل نسخ")}return}
  if(e.target.closest("[data-cdn-add]")){cdnShare="";cdnDraft={id:"",t:"",d:"",time:"",rep:"",unit:"d",look:"",bg:"",pin:false};render();cdnFocus("#cdn-t");return}
  if((b=e.target.closest("[data-cdn-edit]"))){const it=cdnItems.find(x=>x.id===b.dataset.cdnEdit);if(!it)return;cdnShare="";cdnDraft={...it,was:it.img,wasBg:it.bg};render();scrollTo(0,0);cdnFocus("#cdn-t");return}
  if(e.target.closest("[data-cdn-cancel]")){cdnClose(cdnDraft&&cdnDraft.id);return}
  if((b=e.target.closest("[data-cdn-unit]"))){const id=b.dataset.cdnUnit,it=cdnItems.find(x=>x.id===id);if(!it)return;it.unit=it.unit==="w"?"d":"w";await cdnSave();render();cdnFocus(`[data-cdn-unit="${CSS.escape(id)}"]`);return}
  if((b=e.target.closest("[data-cdn-del]"))){const at=cdnItems.findIndex(x=>x.id===b.dataset.cdnDel);if(at<0)return;const [it]=cdnItems.splice(at,1);
    cdnDraft=null;const saved=await cdnSave();cdnClose("");if(saved&&cdnX.gone)cdnX.gone(it);
    toast("اتمسح",async()=>{if(cdnItems.some(x=>x.id===it.id))return;if(it.pin&&cdnItems.some(x=>x.pin))it.pin=false;cdnItems.splice(at,0,it);await cdnSave();render()})}});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&cdnShare&&view==="countdown"&&e.target.closest&&e.target.closest("#cdn-share")){e.preventDefault();cdnShut();return}if(e.key==="Escape"&&cdnDraft&&view==="countdown"&&e.target.closest&&e.target.closest("#cdn-form")){e.preventDefault();cdnClose(cdnDraft.id)}});
