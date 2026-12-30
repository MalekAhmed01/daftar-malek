/* ===== daily sheet: a few questions at the end of the day (on and off with the event log, 20_eventlog.js) ===== */
const DS_DAYR=[{k:"ext",t:"ظرف خارج إرادتي (كهرباء/نت)",type:"external"},{k:"tired",t:"تعب أو عين",type:"internal"},{k:"sleep",t:"نوم",type:"internal"},{k:"otherwork",t:"شغل تاني أخد اليوم",type:"internal"},{k:"unsure",t:"مش عارف",type:"unknown"}];
const DS_PRAY=[{id:"p_fajr",t:"الفجر"},{id:"p_dhuhr",t:"الظهر"},{id:"p_asr",t:"العصر"},{id:"p_maghrib",t:"المغرب"},{id:"p_isha",t:"العشاء"}];
const DS_SUM=[["good","كويس"],["ok","عادي"],["heavy","تقيل"]];
const DS_HIST=400;/* days of sheets kept in the page, for the analytics (the file is read whole anyway) */
let dsDocs={},dsLoaded=false,dsListening=false,dsDraft=null,dsSig="",dsWhyOpen=false,dsRoutOpen=false,dsBase={},dsTouched=new Set(),dsBusy=false;
const dsOn=()=>evActive()&&!!db;
const dsMin=ts=>{const d=new Date(ts||Date.now());return d.getHours()*60+d.getMinutes()};
const dsSheetMin=()=>{const m=String(evCfg.sheetTime||"21:00").match(/^(\d\d):(\d\d)$/);return m?+m[1]*60+ +m[2]:1260};
const dsHd=()=>({min:Math.max(1,+((evCfg.hd||{}).min)||3),pct:Math.min(100,Math.max(1,+((evCfg.hd||{}).pct)||25))});
const dsBlank=d=>({d,status:"open",energy:0,mood:0,eyes:0,sleep:{from:"",to:"",cuts:0},sum:{k:"",why:""},note:"",dayReason:null,reasons:{},skip:{}});
const dsDoc=d=>{const x=dsDocs[d]||{};return {...dsBlank(d),...x,sleep:{...dsBlank(d).sleep,...(x.sleep||{})},sum:{...dsBlank(d).sum,...(x.sum||{})},reasons:{...(x.reasons||{})},skip:{...(x.skip||{})}}};
const dsDue=ts=>{const m=dsMin(ts);return (m>=dsSheetMin()||m<300)&&evWd(ts)>=evCfg.since};
const dsSnz=d=>{try{const x=JSON.parse(localStorage.getItem("ds-snooze")||"null");return x&&x.d===d?x:{d,until:0,n:0}}catch(_){return {d,until:0,n:0}}};
const dsClosed=dr=>dr.status==="done"||dr.status==="closed"||dr.status==="partial";
/* 22 Dec: the work day a task was finished in. It starts at 06:00 like the sheet's day, so a task finished at 2 am belongs to the
   evening before. A done date the user chose (another day than doneAt, or the night button: dayAt) is kept as it is. */
const dsDoneDay=t=>t.doneAt&&t.dayAt!==t.doneAt&&t.doneDate===ymd(new Date(t.doneAt))?evWd(t.doneAt):t.doneDate||"";
function dsStats(d){
  const ids=new Set(),done=new Set();
  tasks.forEach(t=>{if(t.repeat||!isTop(t)||t.park||(t.dropped&&t.status==="done"))return;
    const dd=dsDoneDay(t);if(t.status==="done"&&dd&&dd<d)return;/* planned for d after midnight and finished before d began */
    if(t.planDate===d||(t.pp||[]).includes(d)||dd===d)ids.add(t.id);
    if(t.status==="done"&&dd===d)done.add(t.id)});
  /* «اليوم» shows five (63_five_a_day.js): what waited under them does not make a day low */
  const planned=ids.size,dn=[...ids].filter(i=>done.has(i)).length,h=dsHd();
  return {planned,done:dn,low:planned>=h.min&&dn/Math.min(planned,FD_MAX)*100<h.pct,titles:[...done].map(i=>(tasks.find(t=>t.id===i)||{}).title).filter(Boolean)}}
function dsMissed(d){return tasks.filter(t=>t.status!=="done"&&!t.repeat&&isTop(t)&&!t.park&&((t.pp||[]).includes(d)||t.planDate===d)).slice(0,8)}
function dsAnswers(dr){
  const st=dsStats(dr.d),sk=dr.skip||{},miss=dsMissed(dr.d),ext=dr.dayReason&&dr.dayReason.type==="external";
  const rd=(routineDays[dr.d]||{}).done||{};
  return {feel:!!sk.feel||!!(dr.energy&&dr.mood),sleep:true,
    why:!!sk.why||ext||!st.low||!!dr.dayReason,sum:!!sk.sum||!!dr.sum.k}}
/* 24 Dec: a sheet is never written whole. It is made if this device has none for that day (dropped if GitHub has one), then only
   what differs from the sheet as it was opened is changed, so answers from another device stay. */
const DS_MAPS=["sum","skip","reasons"];/* groups of answers: each answer in them is tracked and written on its own */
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
  Object.entries(dr.reasons||{}).forEach(([id,k])=>{const t=tasks.find(x=>x.id===id);if(t&&String(k).trim())evSave(evBase("reason_set",t,{reason:"free",reasonText:String(k).trim(),day:dr.d,src:"sheet"}))});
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
  if(sig!==dsSig){dsSig=sig;if(view==="today")render();else paintDock()}}
const dsBar=()=>dsShowBar()&&!document.getElementById("dsheet")?`<div class="ds-bar" role="region" aria-label="الشيت اليومي"><span>${dsTarget()===evWd()?"الشيت اليومي لسه ما اتملاش":"شيت امبارح لسه ما اتملاش"}</span><button type="button" class="btn" data-dsopen="1">املاه</button></div>`:"";
function dsCards(){
  if(!dsOn()||!dsLoaded)return "";const p=evAdd(evWd(),-1),dr=dsDoc(p);let h="";
  if(dr.note&&!dr.noteSeen)h+=`<div class="ds-card" role="region" aria-label="نوتس امبارح"><b>نوتس من امبارح</b><span>${esc(dr.note)}</span><button type="button" class="btn" data-dsnote="${p}">تمام</button></div>`;
  const st=dsStats(p);
  if(dsClosed(dr)&&st.low&&!dr.dayReason&&!dr.dayAsked&&!(dr.skip||{}).why&&p>=evCfg.since)
    h+=`<div class="ds-card" role="region" aria-label="سبب امبارح"><b>امبارح الإنجاز كان ${st.done} من ${st.planned}. في سبب معيّن؟</b><div class="ds-chips">${DS_DAYR.map(x=>`<button type="button" class="ds-c" data-dsmorn="${p}|${esc(x.k)}">${esc(x.t)}</button>`).join("")}<button type="button" class="ds-c" data-dsmorn="${p}|skip">تخطي</button></div></div>`;
  return h}
function dsSettingsRow(){
  const sw=evAcc()?setSwitch("تشغيل الشيت اليومي","أسئلة قصيرة آخر اليوم عن المزاج والطاقة والعصبية، وعن مصروف اليوم إذا كانت «الفلوس» مفتوحة، وعدد مرات تأجيل كل مهمة. لو أوقفته يبقى كل ما سجلته محفوظًا.",'id="ds-on"'+(evSeen?"":" disabled"),evOn()):"";
  if(!dsOn())return sw;const h=dsHd();
  return sw+`<label class="set-row">${setText("يظهر الساعة","")}<input type="time" id="ds-time" value="${esc(evCfg.sheetTime||"21:00")}"></label>`
  +setNum("أقل عدد تسكات متخططة","اليوم اللي فيه أقل من كده مش بيتحسب إنجازه منخفض.",`id="ds-min" min="1" max="50" value="${esc(h.min)}"`,"تاسك")
  +setNum("الإنجاز المنخفض","لو اللي خلص أقل من النسبة دي، الدفتر بيسألك عن السبب.",`id="ds-pct" min="1" max="100" value="${esc(h.pct)}"`,"%")}
function dsOpen(d){
  if(!dsOn()||document.getElementById("dsheet"))return;
  d=d||dsTarget()||evWd();dsSpentBad=null;dsWhyOpen=false;dsRoutOpen=false;dsDraft=dsDoc(d);dsBase=clone(dsDraft);dsTouched=new Set();dsDraft.openedFrom=document.activeElement;
  const el=document.createElement("div");el.id="dsheet";el.className="ev-back ds-back";document.body.appendChild(el);dsPaint(true);if(view==="today")render()}
function dsClose(){const el=document.getElementById("dsheet");if(el)el.remove();const o=dsDraft&&dsDraft.openedFrom;dsDraft=null;if(o&&o.focus&&document.contains(o))try{o.focus()}catch(_){}if(view==="today")render()}
/* leaving the sheet keeps what was typed; with nothing typed, nothing is written */
function dsLeave(){if(dsTouched.size)dsSave(dsDraft,true);if(dsSpentBad!==null&&mnyOn)setTimeout(m=>toast(m),0,"المبلغ «"+clip(dsSpentBad,20)+"» لم يُحفظ، لأنه ليس مبلغاً صحيحاً.")}
/* newer answers arrived while the sheet is open: take them for everything not touched here (not under a box being typed in) */
function dsRefresh(){
  if(!dsDraft||(document.activeElement&&document.activeElement.matches("#dsheet input")))return;
  const stored=dsDoc(dsDraft.d),n=dsCopy(dsDraft,clone(stored));let changed=false;
  for(const k in n)if(k!=="upd"){dsBase[k]=clone(stored[k]??null);if(JSON.stringify(n[k])!==JSON.stringify(dsDraft[k])){dsDraft[k]=n[k];changed=true}}
  if(changed)dsPaint()}
const dsScale=(k,v,max=10)=>`<div class="ds-scale" role="group" aria-label="${k==="energy"?"الطاقة":k==="mood"?"المود":"راحة العين"}">${Array.from({length:max},(_,i)=>`<button type="button" class="ds-c ds-n" data-dsset="${esc(k)}|${i+1}" data-k="s-${esc(k)}-${i+1}" aria-pressed="${dsDraft[k]===i+1}">${i+1}</button>`).join("")}</div>`;
/* the day's spending as typed: Arabic digits count; a comma before exactly three digits separates thousands («1,000»), unless the number
   starts with 0; any other single comma is the decimal mark, before three digits at most («15,0000» is a slip, not 15). The marks that copied Arabic
   text carries for its direction are skipped. null: nothing readable, never 0. */
let dsSpentBad=null;/* text in the box that is not a number: kept on screen with a message, and the number from before the typing stays the stored one */
let dsSpentWas=null;/* that number: every key is read as it is typed, so «1 500» was a 1 first */
document.addEventListener("focusin",e=>{if(e.target.id==="ds-spent"&&dsDraft)dsSpentWas=dsDraft.spent??null});
const dsNum=s=>{const v=String(s).replace(/[\u200e\u200f\u061c\u202a-\u202e\u2066-\u2069]/g,"").trim().replace(/[٠-٩]/g,c=>c.charCodeAt(0)-1632).replace(/[۰-۹]/g,c=>c.charCodeAt(0)-1776).replace(/٫/g,".").replace(/[٬،]/g,",")
    .replace(/^[1-9]\d{0,2}(,\d{3})+(?=\.|$)/,m=>m.replace(/,/g,"")).replace(/^(\d*),(\d{0,3})$/,"$1.$2");
  if(!/^(\d{1,9}(\.\d*)?|\.\d+)$/.test(v))return null;
  const n=Math.round(+v*1000)/1000;return n||!/[1-9]/.test(v)?n:null};
/* shown only with «الفلوس» on. The Money page does not add it up, so nothing is counted twice */
function dsSpend(){
  if(!mnyOn)return "";const v=dsDraft.spent,n=typeof v==="number";
  return `<section class="ds-sec"><h3><label for="ds-spent">كم صرفت؟</label></h3><div class="ds-spend"><input class="ds-in" id="ds-spent" data-k="spent" inputmode="decimal" autocomplete="off" maxlength="12" aria-describedby="ds-spent-h${dsSpentBad===null?"":" ds-spent-err"}" aria-invalid="${dsSpentBad!==null}" value="${esc(dsSpentBad??(n?v:""))}"><button type="button" class="ds-c" data-dsnospend="1" data-k="nospend" aria-pressed="${v===0&&dsSpentBad===null}">لم أصرف شيئاً</button></div><p class="ds-err" id="ds-spent-err"${dsSpentBad===null?" hidden":""}>اكتب مبلغاً صحيحاً بالأرقام، مثل 150.</p><p class="ds-dim" id="ds-spent-h">الصرف اليومي فقط، بدون الإيجار والأقساط. لا يُضاف إلى صفحة «المالية».</p></section>`}
function dsSec(k,title,body){const sk=!!dsDraft.skip[k];
  return `<section class="ds-sec"><div class="ds-sh"><h3>${title}</h3><button type="button" class="ds-skip" data-dsskip="${esc(k)}" data-k="sk-${esc(k)}" aria-pressed="${sk}">${sk?"رجّعه":"تخطي"}</button></div>${sk?`<p class="ds-dim">اتخطّى</p>`:body}</section>`}
function dsHtml(){
  const dr=dsDraft,st=dsStats(dr.d),miss=dsMissed(dr.d),a=dsAnswers(dr),rd=(routineDays[dr.d]||{}).done||{},ext=dr.dayReason&&dr.dayReason.type==="external";
  const full=Object.values(a).every(Boolean);
  const reasons=st.low?`<p class="ds-q">اليوم ده الإنجاز فيه كان ${st.done} من ${st.planned}. في سبب معيّن؟</p><div class="ds-chips" role="group" aria-label="سبب اليوم">${DS_DAYR.map(x=>`<button type="button" class="ds-c" data-dsday="${esc(x.k)}" data-k="d-${esc(x.k)}" aria-pressed="${!!dr.dayReason&&dr.dayReason.k===x.k}">${esc(x.t)}</button>`).join("")}</div>
    ${dr.dayReason?`<input class="ds-in" id="ds-dtext" maxlength="140" placeholder="تفصيل (اختياري)" value="${esc(dr.dayReason.text||"")}" aria-label="تفصيل سبب اليوم">`:""}`:"";
  const rows=ext?"":miss.map(t=>`<div class="ds-trow"><label for="dsrt-${esc(t.id)}">${esc(clip(t.title,50))}</label><input class="ds-in" id="dsrt-${esc(t.id)}" data-dsrt="${esc(t.id)}" maxlength="240" autocomplete="off" placeholder="اكتب ليه اتأجل بكلامك" value="${esc(dr.reasons[t.id]||"")}"></div>`).join("");
  const nset=miss.filter(t=>dr.reasons[t.id]).length;
  const why=reasons+(rows?`<button type="button" class="ds-skip ds-whyb" data-dswhy="1" data-k="whyb" aria-expanded="${dsWhyOpen}">${dsWhyOpen?"اقفل أسباب التأجيل":nset?"أسباب تأجيل التسكات ("+nset+" من "+miss.length+")":"ضيف أسباب تأجيل التسكات (اختياري)"}</button>${dsWhyOpen?rows:""}`:(!st.low?`<p class="ds-dim">مفيش تسكات اتأجلت النهارده.</p>`:""));
  return `<div class="ds-sheet ev-sheet" role="dialog" aria-modal="true" aria-labelledby="ds-h">
    <div class="ds-top"><h2 id="ds-h">شيت اليوم: ${esc(fmtDay(dr.d))}</h2><button type="button" class="ds-x" data-dsx="1" data-k="x" aria-label="اقفل الشيت، هكمله بعدين">×</button></div>
    ${(()=>{if(!routineItems.length)return "";const chip=i=>`<button type="button" class="ds-c" data-dsr="${esc(i.id)}" data-k="r-${esc(i.id)}" aria-pressed="${!!rd[i.id]}">${esc(i.t)}</button>`,pr=routineItems.filter(i=>/^p_/.test(i.id)),rest=routineItems.filter(i=>!/^p_/.test(i.id));
      /* 12 Dec: routine + prayers are READ from the Daftar (routineDays, ticked on Today); the sheet only shows them and lets Malek correct today, it never asks */
      const sm=(arr,n)=>{const dn=arr.filter(i=>rd[i.id]),left=arr.filter(i=>!rd[i.id]);return arr.length?`${n}: اتعمل ${dn.length} من ${arr.length}${left.length&&left.length<=4?" (لسه: "+left.map(i=>esc(i.t)).join("، ")+")":""}`:""};
      const line=[sm(pr,"الصلاة"),sm(rest,"الروتين")].filter(Boolean).join(" · ");
      return `<section class="ds-sec"><div class="ds-sh"><h3>الورد والروتين</h3><button type="button" class="ds-skip" data-dsrout="1" data-k="rout" aria-expanded="${dsRoutOpen}">${dsRoutOpen?"اقفل":"راجع / عدّل"}</button></div><p class="ds-dim">${line} · من الدفتر</p>${dsRoutOpen?(pr.length?`<div class="ds-chips" role="group" aria-label="الصلوات">${pr.map(chip).join("")}</div>`:"")+(rest.length?`<div class="ds-chips" role="group" aria-label="الروتين">${rest.map(chip).join("")}</div>`:""):""}</section>`})()}
    ${dsSec("feel","الشعور",`<p class="ds-q">الطاقة</p>${dsScale("energy")}<p class="ds-q">المود</p>${dsScale("mood")}<div class="ds-chips"><button type="button" class="ds-c" data-dsangry="1" data-k="angry" aria-pressed="${dr.angry===true}">شعرت بعصبية</button></div>`)}
    ${dsSpend()}
    ${dsSec("why","السبب",why)}
    ${dsSec("sum","ملخص اليوم",`<div class="ds-chips" role="group" aria-label="تقييم اليوم">${DS_SUM.map(([k,t])=>`<button type="button" class="ds-c" data-dssum="${esc(k)}" data-k="m-${esc(k)}" aria-pressed="${dr.sum.k===k}">${t}</button>`).join("")}</div><input class="ds-in" id="ds-why" maxlength="160" placeholder="سبب في سطر (اختياري)" value="${esc(dr.sum.why)}" aria-label="سبب التقييم">`)}
    <section class="ds-sec"><h3>نوتس بكرة</h3><input class="ds-in" id="ds-note" maxlength="200" placeholder="سطر يظهر أول النهارده بكرة" value="${esc(dr.note)}" aria-label="نوتس بكرة"></section>
    <div class="ds-foot"><button type="button" class="btn primary" data-dsfin="1" data-k="fin">${full?"خلّصت":"خلصت، مش هملى أكتر"}</button>
      <div class="ds-snz" role="group" aria-label="أجّل الشيت"><span>أجّل:</span><button type="button" class="ds-c" data-dssnz="60" data-k="z-60">بعد ساعة</button><button type="button" class="ds-c" data-dssnz="120" data-k="z-120">بعد ساعتين</button><button type="button" class="ds-c" data-dssnz="night" data-k="z-night">${dr.d===evWd()?"الليلة بس":"لحد بالليل"}</button></div></div></div>`}
function dsPaint(first){
  const el=document.getElementById("dsheet");if(!el||!dsDraft)return;
  const old=el.querySelector(".ds-sheet"),sc=old?old.scrollTop:0,ak=document.activeElement&&document.activeElement.dataset?document.activeElement.dataset.k:"";
  el.innerHTML=dsHtml();const sh=el.querySelector(".ds-sheet");sh.scrollTop=sc;
  if(first){const f=el.querySelector("h2");if(f){f.setAttribute("tabindex","-1");f.focus()}}
  else if(ak){const n=el.querySelector('[data-k="'+CSS.escape(ak)+'"]');if(n)n.focus()}}
async function dsFinish(){
  const dr=dsDraft;if(!dr)return;
  /* a finished day is not opened again, so an amount that cannot be read is corrected first */
  if(dsSpentBad!==null&&mnyOn){const x=document.getElementById("ds-spent");if(x){x.focus();return}}
  const a=dsAnswers(dr);dr.status=Object.values(a).every(Boolean)?"done":"closed";dr.finAt=Date.now();
  if(dr.dayReason&&!dr.dayReason.type)dr.dayReason.type="unknown";
  dsEmit(dr);dsHard(dr.d);await dsSave(dr,true);
  dsClose();toast(dr.status==="done"?"الشيت اتحفظ ✓":"اتقفل، اللي اتملى اتحفظ")}
function dsSnooze(kind){
  const d=dsDraft.d,s=dsSnz(d);let until;
  if(kind==="night"){const t=new Date();if(d!==evWd()){const m=dsSheetMin();t.setHours(Math.floor(m/60),m%60,0,0)}else{t.setHours(5,0,0,0);if(t<=new Date())t.setDate(t.getDate()+1)}until=t.getTime()}else until=Date.now()+(+kind)*60000;
  try{localStorage.setItem("ds-snooze",JSON.stringify({d,until,n:s.n+1}))}catch(_){}
  dsLeave();dsClose();toast(s.n+1>=2?"هيفضل شريط فوق «اليوم» لحد ما تملاه":"تمام، هفكّرك بعدين")}
document.addEventListener("click",async e=>{
  const g=s=>e.target.closest(s);
  let b;
  if((b=g("[data-dsopen]"))){dsOpen();return}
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
  if((b=g("[data-dsset]"))){const [k,v]=b.dataset.dsset.split("|");dr[k]=dr[k]===+v?0:+v;if(k==="mood"&&dr[k])dr.av=1;dsSave(dr);dsPaint();return}
  /* av: this sheet had the nerves button, so a mood without «angry» means «not angry»; older days are «not recorded» */
  if((b=g("[data-dsangry]"))){dr.angry=dr.angry!==true;dr.av=1;dsSave(dr);dsPaint();return}
  if((b=g("[data-dsnospend]"))){dr.spent=dr.spent===0&&dsSpentBad===null?null:0;dsSpentBad=null;dsSave(dr);dsPaint();return}
  if((b=g("[data-dsskip]"))){const k=b.dataset.dsskip;dr.skip[k]=!dr.skip[k];dsSave(dr);dsPaint();return}
  if((b=g("[data-dsrout]"))){dsRoutOpen=!dsRoutOpen;dsPaint();return}
  if((b=g("[data-dsr]"))){if(!routCol)return;const saving=rtToggle(dr.d,b.dataset.dsr);dsPaint();try{await saving}catch(_){toast("ماتحفظش، جرّب تاني")}return}
  if((b=g("[data-dsday]"))){const k=b.dataset.dsday,r=DS_DAYR.find(x=>x.k===k);dr.dayReason=dr.dayReason&&dr.dayReason.k===k?null:{k,type:r.type,text:(dr.dayReason||{}).text||""};dsSave(dr);dsPaint();return}
  if((b=g("[data-dswhy]"))){dsWhyOpen=!dsWhyOpen;dsPaint();return}
  if((b=g("[data-dssum]"))){const k=b.dataset.dssum;dr.sum.k=dr.sum.k===k?"":k;dsSave(dr);dsPaint();return}
  if((b=g("[data-dsfin]"))){await dsFinish();return}
  if((b=g("[data-dssnz]"))){dsSnooze(b.dataset.dssnz);return}});
document.addEventListener("input",e=>{
  const dr=dsDraft,t=e.target;if(!dr||!t.closest||!t.closest("#dsheet"))return;
  if(t.dataset&&t.dataset.dsrt){const v=t.value.trim();if(v)dr.reasons[t.dataset.dsrt]=v;else delete dr.reasons[t.dataset.dsrt]}else if(t.id==="ds-why")dr.sum.why=t.value;else if(t.id==="ds-note")dr.note=t.value;else if(t.id==="ds-spent"){const n=dsNum(t.value),bad=n===null&&!!t.value.trim(),was=dsSpentBad!==null;dsSpentBad=bad?t.value:null;
    const z=document.querySelector("#dsheet [data-dsnospend]");if(z)z.setAttribute("aria-pressed",!bad&&n===0);
    const err=document.getElementById("ds-spent-err");t.setAttribute("aria-invalid",bad);t.setAttribute("aria-describedby","ds-spent-h"+(bad?" ds-spent-err":""));
    if(bad&&!was)err.setAttribute("role","alert");err.hidden=!bad;   // read out once, not on every repaint
    if(bad){if(was||(dr.spent??null)===dsSpentWas)return;dr.spent=dsSpentWas}
    /* unreadable text rubbed out: the stored amount is shown again, selected, so the next key replaces it and one more Backspace empties it */
    else if(was&&n===null&&typeof dr.spent==="number"){dsPaint();document.getElementById("ds-spent").select();return}
    else dr.spent=n}else if(t.id==="ds-dtext"&&dr.dayReason)dr.dayReason.text=t.value;else return;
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
