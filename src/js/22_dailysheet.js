/* ===== daily sheet: a few questions at the end of the day (on and off with the event log, 20_eventlog.js) ===== */
const DS_DAYR=[{k:"ext",t:"ظرف خارج إرادتي (كهرباء/نت)",type:"external"},{k:"tired",t:"تعب أو عين",type:"internal"},{k:"sleep",t:"نوم",type:"internal"},{k:"otherwork",t:"شغل تاني أخد اليوم",type:"internal"},{k:"unsure",t:"مش عارف",type:"unknown"}];
const DS_PRAY=[{id:"p_fajr",t:"الفجر"},{id:"p_dhuhr",t:"الظهر"},{id:"p_asr",t:"العصر"},{id:"p_maghrib",t:"المغرب"},{id:"p_isha",t:"العشاء"}];
const DS_SUM=[["good","جيد"],["ok","عادي"],["heavy","ثقيل"]];
const DS_HIST=400;/* days of sheets kept in the page, for the analytics (the file is read whole anyway) */
let dsDocs={},dsLoaded=false,dsListening=false,dsDraft=null,dsSig="",dsRoutOpen=false,dsBase={},dsTouched=new Set(),dsBusy=false;
const dsOn=()=>evActive()&&!!db;
const dsMin=ts=>{const d=new Date(ts||Date.now());return d.getHours()*60+d.getMinutes()};
const dsSheetMin=()=>{const m=String(evCfg.sheetTime||"21:00").match(/^(\d\d):(\d\d)$/);return m?+m[1]*60+ +m[2]:1260};
const dsHd=()=>({min:Math.max(1,+((evCfg.hd||{}).min)||3),pct:Math.min(100,Math.max(1,+((evCfg.hd||{}).pct)||25))});
const dsBlank=d=>({d,status:"open",energy:0,mood:0,eyes:0,sleep:{from:"",to:"",cuts:0},sum:{k:"",why:""},note:"",dayReason:null,reasons:{},skip:{},feel:{},why:{},unplanned:{}});
const dsDoc=d=>{const x=dsDocs[d]||{};return {...dsBlank(d),...x,sleep:{...dsBlank(d).sleep,...(x.sleep||{})},sum:{...dsBlank(d).sum,...(x.sum||{})},reasons:{...(x.reasons||{})},skip:{...(x.skip||{})},feel:{...(x.feel||{})},why:{...(x.why||{})},unplanned:{...(x.unplanned||{})}}};
const dsDue=ts=>{const m=dsMin(ts);return (m>=dsSheetMin()||m<300)&&evWd(ts)>=evCfg.since};
const dsSnz=d=>{try{const x=JSON.parse(localStorage.getItem("ds-snooze")||"null");return x&&x.d===d?x:{d,until:0,n:0}}catch(_){return {d,until:0,n:0}}};
const dsClosed=dr=>dr.status==="done"||dr.status==="closed"||dr.status==="partial";
/* 22 Dec: the work day a task was finished in. It starts at 06:00 like the sheet's day, so a task finished at 2 am belongs to the
   evening before. A done date the user chose (another day than doneAt, or the night button: dayAt) is kept as it is. */
const dsDoneDay=t=>t.doneAt&&t.dayAt!==t.doneAt&&t.doneDate===ymd(new Date(t.doneAt))?evWd(t.doneAt):t.doneDate||"";
/* left from an earlier day: «اليوم» had it on d among its five as well (63_five_a_day.js). Only for the two days a sheet is asked about.
   As it was on d, not as it is now: missed for less than ND_DAYS until then, and finished after d does not matter */
function dsCarried(t,d){
  if(!t.planDate||t.planDate>=d||d<evAdd(evWd(),-1)||isLong(t)||inReview(t)||(t.status==="done"&&!(dsDoneDay(t)>d)))return false;
  return !!t.due||ndCount({...t,status:"open"})-evDays(d,evAdd(today(),-1)).length<ND_DAYS}
function dsStats(d){
  const ids=new Set(),done=new Set();
  tasks.forEach(t=>{if(t.repeat||!isTop(t)||t.park||(t.dropped&&t.status==="done"))return;
    const dd=dsDoneDay(t);if(t.status==="done"&&dd&&dd<d)return;/* planned for d after midnight and finished before d began */
    if(t.planDate===d||(t.pp||[]).includes(d)||dd===d||dsCarried(t,d))ids.add(t.id);
    if(t.status==="done"&&dd===d)done.add(t.id)});
  /* «اليوم» shows five (63_five_a_day.js): what waited under them does not make a day low */
  const planned=ids.size,dn=[...ids].filter(i=>done.has(i)).length,h=dsHd();
  return {planned,done:dn,low:planned>=h.min&&dn/Math.min(planned,FD_MAX)*100<h.pct,titles:[...done].map(i=>(tasks.find(t=>t.id===i)||{}).title).filter(Boolean)}}
/* 24 Dec: a sheet is never written whole. It is made if this device has none for that day (dropped if GitHub has one), then only
   what differs from the sheet as it was opened is changed, so answers from another device stay. */
const DS_MAPS=["sum","skip","reasons","feel","why","unplanned"];/* groups of answers: each answer in them is tracked and written on its own */
function dsMark(dr){for(const k in dr){
  if(k==="openedFrom"||k==="upd")continue;
  const now=dr[k],was=dsBase[k];
  if(DS_MAPS.includes(k)){for(const i in {...was,...now})if((now||{})[i]!==(was||{})[i])dsTouched.add(k+"."+i)}
  else if(JSON.stringify(now)!==JSON.stringify(was))dsTouched.add(k)}}
/* puts what was touched in dr onto «to»; an answer rubbed out is written as "" */
function dsCopy(dr,to){dsTouched.forEach(p=>{const i=p.indexOf("."),k=p.slice(0,i);
  if(i<0)to[p]=dr[p];else to[k]={...to[k],[p.slice(i+1)]:(dr[k]||{})[p.slice(i+1)]??""}});return to}
function dsPut(dr){
  const {openedFrom,...rest}=dr,x=JSON.parse(JSON.stringify(rest)),had=dsDocs[x.d],r=db.collection("daysheet").doc(x.d),patch=dsCopy(x,{});
  delete patch.status;
  if(!had)(r.create||r.set)(x);
  /* status apart: «done» always counts, «closed» never goes over «done», anything else only fills a day that has no status (sleep alone) */
  if(!had||had.status!==x.status)r.update({status:x.status},x.status==="done"?undefined:x.status==="closed"?["done"]:["open","done","closed","partial"]);
  return r.update({...patch,d:x.d,upd:x.upd},undefined,DS_MAPS)}
function dsSave(dr,now){dsMark(dr);dr.upd=Date.now();clearTimeout(dsSave.t);const go=()=>{dsSave.t=0;try{return dsPut(dr)}catch(_){}};
  if(now)return go();dsSave.t=setTimeout(go,500)}
function dsEmit(dr){
  if(dr.emitted)return;dr.emitted=true;
  if(dr.dayReason)evSave(evBase("day_reason_set",null,{reason:dr.dayReason.k,rtype:dr.dayReason.type,text:dr.dayReason.text||"",day:dr.d,src:"sheet"}))}
function dsHard(d){const st=dsStats(d);if(st.low&&!evCfg.hardDays[d]){evCfg.hardDays={...evCfg.hardDays,[d]:true};try{db.collection("config").doc("eventlog").update({hardDays:evCfg.hardDays})}catch(_){}}}
function dsListen(){
  if(dsListening||!dsOn())return;dsListening=true;
  db.collection("tasks").onSnapshot(()=>dsTick());/* the tasks may be the last file GitHub answers for */
  db.collection("daysheet").where("d",">=",evAdd(today(),-DS_HIST)).onSnapshot(s=>{dsDocs={};s.docs.forEach(x=>{dsDocs[x.id]=x.data()});weekCame("daysheet");dsLoaded=true;dsRefresh();dsTick();if(view==="analytics")render()},()=>weekFail("daysheet"));
  setInterval(dsTick,60000);document.addEventListener("visibilitychange",()=>{if(!document.hidden)dsTick()})}
function dsPending(){const T=evWd(),y=evAdd(T,-1),o=[];
  if(y>=evCfg.since&&!evOff(y)&&!dsClosed(dsDoc(y)))o.push(y);
  if(dsDue()&&!evOff(T)&&!dsClosed(dsDoc(T)))o.push(T);return o}
const dsTarget=()=>dsPending()[0]||"";
/* 24 Dec: writes made by the page itself never rest on the copy this device kept: GitHub is asked first, a missing day is
   made with create() (dropped if another device made it meanwhile), and only the status is changed, unless it is closed by then. */
function dsUnclosed(){
  if(!Object.values(dsDocs).some(x=>x.status&&x.d>=evAdd(today(),-14)))return [];/* only for someone who uses the sheet: a day can hold sleep alone */
  return [2,3].map(i=>evAdd(evWd(),-i)).filter(d=>d>=evCfg.since&&!evOff(d)&&!(dsDocs[d]&&dsClosed(dsDocs[d]))&&!(dsDraft&&dsDraft.d===d))}
function dsAutoClose(){
  dsUnclosed().forEach(d=>{const had=dsDocs[d],x=had?dsDoc(d):dsBlank(d);x.status="partial";x.finAt=x.upd=Date.now();dsEmit(x);dsHard(d);
    const r=db.collection("daysheet").doc(d);
    if(!had)(r.create||r.set)(x);
    r.update({status:x.status,finAt:x.finAt,upd:x.upd,emitted:true},["done","closed","partial"])})}
function dsShowBar(){
  if(!dsOn()||!dsLoaded||movedOn())return false;const d=dsTarget();if(!d)return false;
  const s=dsSnz(d);return s.n>=2||Date.now()>=s.until}
/* the day to open by itself now, or "" */
function dsDueOpen(){
  const d=dsTarget(),s=dsSnz(d);
  if(!d||s.n>=2||Date.now()<s.until||document.getElementById("dsheet")||document.querySelector(".welcome"))return "";
  if(focusEl()&&/^(INPUT|TEXTAREA)$/.test(focusEl().tagName))return "";/* not on top of something being typed */
  let seen="";try{seen=localStorage.getItem("ds-opened")||""}catch(_){}
  return seen===d+":"+s.n?"":d}
/* closing old days and opening by itself wait for GitHub; offline the bar is the reminder */
async function dsByItself(){
  if(dsBusy||!(dsUnclosed().length||dsDueOpen()))return;dsBusy=true;
  try{if(!await db.current(["daysheet","tasks","config"])||!dsOn())return;   // that answer may be the one that says it was turned off
    dsAutoClose();
    const d=dsDueOpen();if(d){try{localStorage.setItem("ds-opened",d+":"+dsSnz(d).n)}catch(_){}dsOpen(d)}
  }finally{dsBusy=false}}
function dsTick(){
  if(!dsOn()||!dsLoaded)return;dsByItself();
  const sig=[dsShowBar(),Object.values(dsDocs).filter(x=>x.status).length,(dsDocs[evAdd(evWd(),-1)]||{}).upd,evWd()].join("|");
  if(sig!==dsSig){dsSig=sig;if(view==="today"||view==="analytics"&&anTab==="report")render();else paintDock()}}
const dsBar=()=>dsShowBar()&&!document.getElementById("dsheet")?`<div class="ds-bar" role="region" aria-label="الشيت اليومي"><span>${dsTarget()===evWd()?"الشيت اليومي لسه ما اتملاش":"شيت امبارح لسه ما اتملاش"}</span><button type="button" class="btn" data-dsopen="1">املاه</button></div>`:"";
function dsCards(){
  if(!dsOn()||!dsLoaded)return "";const p=evAdd(evWd(),-1),dr=dsDoc(p);let h="";
  if(dr.note&&!dr.noteSeen)h+=`<div class="ds-card" role="region" aria-label="نوتس امبارح"><b>نوتس من امبارح</b><span dir="auto">${esc(dr.note)}</span><button type="button" class="btn" data-dsnote="${p}">تمام</button></div>`;
  const st=dsStats(p);
  if(dsClosed(dr)&&st.low&&!dr.dayReason&&!Object.values(dr.why).some(Boolean)&&!dr.dayAsked&&!(dr.skip||{}).why&&p>=evCfg.since)
    h+=`<div class="ds-card" role="region" aria-label="سبب امبارح"><b>امبارح الإنجاز كان ${st.done} من ${Math.max(st.done,Math.min(st.planned,FD_MAX))}. في سبب معيّن؟</b><div class="ds-chips">${DS_DAYR.map(x=>`<button type="button" class="ds-c" data-dsmorn="${p}|${esc(x.k)}">${esc(x.t)}</button>`).join("")}<button type="button" class="ds-c" data-dsmorn="${p}|skip">تخطي</button></div></div>`;
  return h}
function dsSettingsRow(){
  const sw=evAcc()?setSwitch("تشغيل الشيت اليومي","أسئلة قصيرة آخر اليوم: كيف كان يومك وما الذي أثّر عليه، والمشتريات غير المخططة إذا كانت «الفلوس» مفتوحة، وعدد مرات تأجيل كل مهمة. لو أوقفته يبقى كل ما سجلته محفوظًا.",'id="ds-on"'+(evSeen?"":" disabled"),evOn()):"";
  if(!dsOn())return sw;const h=dsHd();
  return sw+`<label class="set-row">${setText("يظهر الساعة","")}<input type="time" id="ds-time" value="${esc(evCfg.sheetTime||"21:00")}"></label>`
  +setNum("أقل عدد تسكات متخططة","اليوم اللي فيه أقل من كده مش بيتحسب إنجازه منخفض.",`id="ds-min" min="1" max="50" value="${esc(h.min)}"`,"تاسك")
  +setNum("الإنجاز المنخفض","لو اللي خلص أقل من النسبة دي، الدفتر بيسألك عن السبب.",`id="ds-pct" min="1" max="100" value="${esc(h.pct)}"`,"%")}
function dsOpen(d){
  if(!dsOn()||!dsLoaded||document.getElementById("dsheet"))return;
  d=d||dsTarget()||evWd();const from=document.activeElement;dsStart(d);dsDraft.openedFrom=from;
  const el=document.createElement("div");el.id="dsheet";el.className="ev-back ds-back";document.body.appendChild(el);dsPaint(true);if(view==="today")render()}
function dsStart(d){dsOwn="";dsRoutOpen=false;dsDraft=dsDoc(d);dsBase=clone(dsDraft);dsTouched=new Set()}
function dsClose(){const el=document.getElementById("dsheet");if(el)el.remove();let o=dsDraft&&dsDraft.openedFrom;dsDraft=null;if(o&&o.hasAttribute&&o.hasAttribute("data-dsopen")&&!document.contains(o))o=document.querySelector('#view [data-dsopen="'+o.dataset.dsopen+'"]');/* the page was redrawn under the sheet */if(o&&o.focus&&document.contains(o))try{o.focus()}catch(_){}if(view==="today")render()}
/* leaving the sheet keeps what was typed; with nothing typed, nothing is written */
function dsLeave(){dsOwnKeep();if(dsTouched.size)dsSave(dsDraft,true)}
/* newer answers arrived while the sheet is open: take them for everything not touched here (not under a box being typed in) */
function dsRefresh(){
  if(!dsDraft||(document.activeElement&&document.activeElement.matches("#dsheet input,#dsheet textarea")))return;
  const stored=dsDoc(dsDraft.d),n=dsCopy(dsDraft,clone(stored));let changed=false;
  for(const k in n)if(k!=="upd"){dsBase[k]=clone(stored[k]??null);if(JSON.stringify(n[k])!==JSON.stringify(dsDraft[k])){dsDraft[k]=n[k];changed=true}}
  if(changed)dsPaint()}
/* a typed amount (the money page reads it too): Arabic digits count; a comma before exactly three digits separates thousands («1,000»), unless the number
   starts with 0; any other single comma is the decimal mark, before three digits at most («15,0000» is a slip, not 15). The marks that copied Arabic
   text carries for its direction are skipped. null: nothing readable, never 0. */
const dsNum=s=>{const v=String(s).replace(/[\u200e\u200f\u061c\u202a-\u202e\u2066-\u2069]/g,"").trim().replace(/[٠-٩]/g,c=>c.charCodeAt(0)-1632).replace(/[۰-۹]/g,c=>c.charCodeAt(0)-1776).replace(/٫/g,".").replace(/[٬،]/g,",")
    .replace(/^[1-9]\d{0,2}(,\d{3})+(?=\.|$)/,m=>m.replace(/,/g,"")).replace(/^(\d*),(\d{0,3})$/,"$1.$2");
  if(!/^(\d{1,9}(\.\d*)?|\.\d+)$/.test(v))return null;
  const n=Math.round(+v*1000)/1000;return n||!/[1-9]/.test(v)?n:null};
/* today or yesterday: the days a reminder, tomorrow morning's note and the counting of hard days are still about */
const dsFresh=d=>d>=evAdd(evWd(),-1);
function dsHtml(){
  const dr=dsDraft,st=dsStats(dr.d),rd=(routineDays[dr.d]||{}).done||{},slept=+dr.sleep.min||slSpan(dr.sleep.from,dr.sleep.to);
  const auto=[slept?"النوم "+Math.floor(slept/60)+":"+String(slept%60).padStart(2,"0"):"",st.planned||st.titles.length?"المهام المنجزة "+st.titles.length:""].filter(Boolean).join("، ");
  return `<div class="ds-sheet ev-sheet" role="dialog" aria-modal="true" aria-labelledby="ds-h">
    <div class="ds-top"><h2 id="ds-h">شيت اليوم: ${esc(fmtDay(dr.d))}</h2><div class="ds-nav">${dsNavHtml(dr.d)}<button type="button" class="ds-x" data-dsx="1" data-k="x" aria-label="اقفل الشيت، هكمله بعدين">×</button></div></div>
    ${auto?`<p class="ds-dim">مسجل تلقائياً: ${auto}</p>`:""}
    <section class="ds-sec"><h3>كيف كان يومك؟</h3><div class="ds-three" role="group" aria-label="كيف كان يومك؟">${DS_SUM.map(([k,t])=>`<button type="button" class="ds-c" data-dssum="${esc(k)}" data-k="m-${esc(k)}" aria-pressed="${dr.sum.k===k}">${t}</button>`).join("")}</div></section>
    ${dsAnswerHtml(dr)}
    ${dsBuyHtml(dr)}
    ${(()=>{if(!routineItems.length)return "";const chip=i=>`<button type="button" class="ds-c" data-dsr="${esc(i.id)}" data-k="r-${esc(i.id)}" aria-pressed="${!!rd[i.id]}">${esc(i.t)}</button>`,pr=routineItems.filter(i=>/^p_/.test(i.id)),rest=routineItems.filter(i=>!/^p_/.test(i.id));
      /* 12 Dec: routine + prayers are READ from the Daftar (routineDays, ticked on Today); the sheet only shows them and lets Malek correct today, it never asks */
      const sm=(arr,n)=>{const dn=arr.filter(i=>rd[i.id]),left=arr.filter(i=>!rd[i.id]);return arr.length?`${n}: اتعمل ${dn.length} من ${arr.length}${left.length&&left.length<=4?" (لسه: "+left.map(i=>esc(i.t)).join("، ")+")":""}`:""};
      const line=[sm(pr,"الصلاة"),sm(rest,"العادات")].filter(Boolean).join(" · ");
      return `<section class="ds-sec"><div class="ds-sh"><h3>العادات</h3><button type="button" class="ds-skip" data-dsrout="1" data-k="rout" aria-expanded="${dsRoutOpen}">${dsRoutOpen?"اقفل":"راجع / عدّل"}</button></div><p class="ds-dim">${line} · من الدفتر</p>${dsRoutOpen?(pr.length?`<div class="ds-chips" role="group" aria-label="الصلوات">${pr.map(chip).join("")}</div>`:"")+(rest.length?`<div class="ds-chips" role="group" aria-label="الروتين">${rest.map(chip).join("")}</div>`:""):""}</section>`})()}
    <section class="ds-sec"><h3><label for="ds-why">سطر عن يومك</label></h3><textarea class="ds-in" id="ds-why" rows="1" dir="auto" placeholder="اختياري">${esc(dr.sum.why)}</textarea></section>
    ${dsFresh(dr.d)||dr.note?`<section class="ds-sec"><h3>ملاحظة للغد</h3><textarea class="ds-in" id="ds-note" rows="1" dir="auto" placeholder="${dr.d===evWd()?"تظهر أول صفحة «اليوم» غداً":"تظهر أول صفحة «اليوم»"}" aria-label="ملاحظة للغد">${esc(dr.note)}</textarea></section>`:""}
    <div class="ds-foot"><button type="button" class="btn primary" data-dsfin="1" data-k="fin">${dr.sum.k?"تم":"إغلاق بدون تقييم"}</button>
      ${dr.d===dsTarget()&&!dsClosed(dsBase)?`<div class="ds-snz" role="group" aria-label="أجّل الشيت"><span>أجّل:</span><button type="button" class="ds-c" data-dssnz="60" data-k="z-60">بعد ساعة</button><button type="button" class="ds-c" data-dssnz="120" data-k="z-120">بعد ساعتين</button><button type="button" class="ds-c" data-dssnz="night" data-k="z-night">${dr.d===evWd()?"الليلة بس":"لحد بالليل"}</button></div>`:""}</div></div>`}
function dsPaint(first){
  const el=document.getElementById("dsheet");if(!el||!dsDraft)return;
  const old=el.querySelector(".ds-sheet"),sc=old?old.scrollTop:0,now=document.activeElement,ak=now&&now.dataset?now.dataset.k:"",onHead=!!now&&now.id==="ds-h";
  el.innerHTML=dsHtml();const sh=el.querySelector(".ds-sheet");el.querySelectorAll(DS_BOXES).forEach(dsGrow);sh.scrollTop=sc;
  const h=el.querySelector("h2");h.setAttribute("tabindex","-1");
  if(first||onHead)h.focus();
  else if(ak){let n=el.querySelector('[data-k="'+CSS.escape(ak)+'"]');
    if(n&&n.disabled)n=el.querySelector("[data-dsgo]:not([disabled])")||h;/* an arrow on the first or last day */
    if(n)n.focus()}}
async function dsFinish(){
  const dr=dsDraft;if(!dr)return;
  dsOwnKeep();const again=dsClosed(dsBase);dr.status=dr.sum.k?"done":"closed";dr.finAt=Date.now();
  if(dr.dayReason&&!dr.dayReason.type)dr.dayReason.type="unknown";
  dsEmit(dr);const over=dr.d!==evWd()||dsDue()||dsMin()<360;/* filled before its time, the day cannot be a hard one yet: finishing it again in the evening counts it. The day runs to 06:00 */
  if(over&&dsFresh(dr.d)&&(!again||dr.d===evWd()))dsHard(dr.d);await dsSave(dr,true);
  dsClose();toast(dr.status==="done"?"الشيت اتحفظ ✓":"اتقفل، اللي اتملى اتحفظ")}
function dsSnooze(kind){
  const d=dsDraft.d,s=dsSnz(d);let until;
  if(kind==="night"){const t=new Date();if(d!==evWd()){const m=dsSheetMin();t.setHours(Math.floor(m/60),m%60,0,0)}else{t.setHours(5,0,0,0);if(t<=new Date())t.setDate(t.getDate()+1)}until=t.getTime()}else until=Date.now()+(+kind)*60000;
  try{localStorage.setItem("ds-snooze",JSON.stringify({d,until,n:s.n+1}))}catch(_){}
  dsLeave();dsClose();toast(s.n+1>=2?"هيفضل شريط فوق «اليوم» لحد ما تملاه":"تمام، هفكّرك بعدين")}
document.addEventListener("click",async e=>{
  const g=s=>e.target.closest(s);
  let b;
  if((b=g("[data-dsopen]"))){dsOpen(b.dataset.dsopen.length>1?b.dataset.dsopen:undefined);return}
  /* the morning cards write only their own mark, so the rest of the sheet stays as GitHub has it */
  if((b=g("[data-dsnote]"))){const d=b.dataset.dsnote;db.collection("daysheet").doc(d).update({noteSeen:true});render();return}
  if((b=g("[data-dsmorn]"))){const [d,k]=b.dataset.dsmorn.split("|"),x=dsDoc(d);x.dayAsked=true;
    const mark={dayAsked:true};
    if(k!=="skip"){const r=DS_DAYR.find(y=>y.k===k);x.dayReason={k,type:r.type,text:""};dsEmit(x);Object.assign(mark,{dayReason:x.dayReason,emitted:true})}
    await db.collection("daysheet").doc(d).update(mark);render();return}
  const sh=g("#dsheet");if(!sh||!dsDraft)return;
  if(e.target===sh){return}
  const dr=dsDraft;
  if((b=g("[data-dsx]"))){dsLeave();dsClose();return}
  if((b=g("[data-dsrout]"))){dsRoutOpen=!dsRoutOpen;dsPaint();return}
  if((b=g("[data-dsr]"))){if(!routCol)return;const saving=rtToggle(dr.d,b.dataset.dsr);dsPaint();try{await saving}catch(_){toast("ماتحفظش، جرّب تاني")}return}
  if((b=g("[data-dssum]"))){const k=b.dataset.dssum;dr.sum.k=dr.sum.k===k?"":k;dsSave(dr);dsPaint();return}
  if((b=g("[data-dsfin]"))){await dsFinish();return}
  if((b=g("[data-dssnz]"))){dsSnooze(b.dataset.dssnz);return}});
document.addEventListener("input",e=>{
  const dr=dsDraft,t=e.target;if(!dr||!t.closest||!t.closest("#dsheet"))return;
  if(t.id==="ds-why")dr.sum.why=t.value;else if(t.id==="ds-note"){dr.note=t.value;if(dr.noteSeen)dr.noteSeen=false}else return;
  dsSave(dr)});
document.addEventListener("change",e=>{
  const t=e.target;if(!t||!["ds-time","ds-min","ds-pct"].includes(t.id)||!dsOn())return;
  if(t.id==="ds-time"&&/^\d\d:\d\d$/.test(t.value))evCfg.sheetTime=t.value;
  else if(t.id==="ds-min")evCfg.hd={...evCfg.hd,min:Math.max(1,Math.min(50,+t.value||3))};
  else if(t.id==="ds-pct")evCfg.hd={...evCfg.hd,pct:Math.max(1,Math.min(100,+t.value||25))};
  try{db.collection("config").doc("eventlog").update({sheetTime:evCfg.sheetTime||"21:00",hd:evCfg.hd||{min:3,pct:25}})}catch(_){}toast("اتحفظ ✓");dsTick()});
document.addEventListener("keydown",e=>{
  const el=document.getElementById("dsheet");if(!el||!dsDraft)return;
  if(e.key==="Escape"){e.preventDefault();e.stopPropagation();dsLeave();dsClose();return}
  if(e.key==="Tab"){const f=[...el.querySelectorAll("button,input,select")].filter(x=>!x.disabled&&x.offsetParent);if(!f.length)return;const a=f[0],z=f[f.length-1];
    if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus()}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus()}}},true);
{const _eb=evBoot;evBoot=function(d){_eb(d);if(evReady){dsListen();setTimeout(dsTick,400)}}}
