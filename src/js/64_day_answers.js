/* ===== the daily sheet's questions (#280): how the day was is in 22_dailysheet.js; here, what was felt, what weighed on it or
   helped, unplanned purchases, and going to another day. What is chosen is kept as maps (feel, why, unplanned), so two devices
   do not write over each other. A cause the user typed is kept as «b:text» (a hard or normal day) or «g:text» (a good one).
   var and function only: the sheet may be asked for before this file has run. ===== */
var DS_FEEL=[["upset","ضيق"],["angry","عصبية"],["worry","قلق"],["tired","تعب"],["bored","ملل"]];
var DS_WHY=[["sleep","قلة النوم"],["client","ضغط العملاء"],["money","المال"],["family","الأهل"],["health","الصحة"],["delay","تأجيل العمل"],["ext","ظرف خارجي"]];
var DS_HELP=[["hsleep","نوم كافٍ"],["hard","إنجاز مهمة صعبة"],["sport","رياضة"],["out","وقت مع الأهل أو الأصدقاء"],["pray","الورد والصلاة"],["calm","يوم هادئ"]];
// money that was decided before the day, so it says nothing about the day
var DS_PLANNED=["اشتراكات","فواتير","صدقة"];
var DS_BACK=30,dsOwn="";

const dsChip=(attr,key,text,on)=>`<button type="button" class="ds-c" data-${attr}="${esc(key)}" data-k="${attr}-${esc(key)}" aria-pressed="${!!on}">${esc(text)}</button>`;
function dsCauses(dr){
  const good=dr.sum.k==="good",pre=good?"g:":"b:",own=new Set();
  [...Object.values(dsDocs).filter(x=>x.d>=evAdd(evWd(),-DS_BACK)),dr].forEach(x=>Object.keys(x.why||{}).forEach(k=>{if(k.startsWith(pre)&&(x.why[k]||x===dr))own.add(k)}));
  return (good?DS_HELP:DS_WHY).concat([...own].map(k=>[k,k.slice(2)]))}
function dsAnswerHtml(dr){
  if(!dr.sum.k)return "";
  const good=dr.sum.k==="good",q=good?"ما الذي ساعد؟":"ما الذي أثّر على يومك؟";
  const feel=good?"":`<section class="ds-sec"><h3>بماذا شعرت؟</h3><div class="ds-chips" role="group" aria-label="المشاعر">${DS_FEEL.map(([k,t])=>dsChip("dsfeel",k,t,dr.feel[k])).join("")}</div></section>`;
  return feel+`<section class="ds-sec"><h3>${q}</h3><div class="ds-chips" role="group" aria-label="${q}">${dsCauses(dr).map(([k,t])=>dsChip("dscause",k,t,dr.why[k])).join("")}</div>
    <div class="ds-add"><textarea class="ds-in" id="ds-own" rows="1" dir="auto" autocomplete="off" placeholder="سبب آخر" aria-label="سبب آخر">${esc(dsOwn)}</textarea><button type="button" class="ds-c" data-dsown="1" data-k="own">إضافة</button></div></section>`}

function dsBuyHtml(dr){
  if(!mnyOn)return "";
  const head=`<section class="ds-sec"><h3>هل اشتريت شيئاً بدون تخطيط؟</h3>`,wait=ldWait();
  if(wait)return head+wait+`</section>`;
  const rows=((ldM[dr.d.slice(0,7)]||{}).tx||[]).filter(r=>r.d===dr.d&&r.k==="exp");
  const list=rows.map(r=>{
    const cur=ldCur(r.w),name=`<span class="ds-nm" dir="auto">${esc(r.note||r.cat||"مصروف")}</span>`,sum=`<b>${ldNum(r.a,cur)} ${esc(LD_CUR[cur]||"")}</b>`;
    if(DS_PLANNED.includes(r.cat))return `<div class="ds-buy ds-fixed">${name}<small>${esc(r.cat)}: خارج الحساب</small>${sum}</div>`;
    const on=!!dr.unplanned[r.id];
    return `<button type="button" class="ds-buy" data-dsbuy="${esc(r.id)}" data-k="buy-${esc(r.id)}" aria-pressed="${on}">${name}<small>${on?"بدون تخطيط":"اضغط إن كان بدون تخطيط"}</small>${sum}</button>`}).join("");
  return head+(list||`<p class="ds-dim">لا توجد مصروفات مسجلة في «المالية» لهذا اليوم.</p>`)+`</section>`}

// the ledger came or changed while the sheet is open: draw its rows, but not under a box being typed in
function dsMoneyCame(){if(typeof dsDraft!=="undefined"&&dsDraft&&mnyOn&&!(document.activeElement&&document.activeElement.matches("#dsheet input,#dsheet textarea")))dsPaint()}

/* ---- another day ---- */
// the nearest day that can be opened in that direction (-1 older, 1 newer), or ""
function dsNear(d,step){
  const last=evWd(),first=evAdd(last,1-DS_BACK);
  for(let x=evAdd(d,step);x>=first&&x>=evCfg.since&&x<=last;x=evAdd(x,step))if(!evOff(x))return x;
  return ""}
function dsNavHtml(d){
  const b=(step,n,label)=>`<button type="button" class="ds-x ds-go" data-dsgo="${step}" data-k="go${step}" aria-label="${label}"${dsNear(d,step)?"":" disabled"}>${pkArr(n)}</button>`;
  return b(-1,-1,"اليوم السابق")+b(1,1,"اليوم التالي")}
// leaves the day as closing would, then shows the other one in the same window
function dsGo(d){
  if(!dsDraft||!d)return;
  dsLeave();
  const from=dsDraft.openedFrom;
  dsStart(d);dsDraft.openedFrom=from;dsPaint();slGet()}

// what is typed in «سبب آخر» counts even if «إضافة» was not pressed: finishing and leaving call this too
function dsOwnKeep(){
  const v=dsOwn.trim();if(!v||!dsDraft||!dsDraft.sum.k)return false;
  const good=dsDraft.sum.k==="good",listed=(good?DS_HELP:DS_WHY).find(x=>x[1]===v);
  dsDraft.why[listed?listed[0]:(good?"g:":"b:")+v]=true;dsOwn="";dsSave(dsDraft);return true}
// the page goes away, signs out or moves: what is typed, and what waits for a pause, is saved now
function dsFlush(){
  if(!dsDraft)return;
  const at=document.activeElement;
  if(dsOwnKeep()){dsPaint();const n=at&&at.id&&document.getElementById(at.id);if(n&&document.activeElement!==n)n.focus({preventScroll:true})}
  if(dsSave.t)return dsSave(dsDraft,true)}
function dsOwnAdd(){
  if(!dsOwnKeep())return;
  dsPaint();const n=document.getElementById("ds-own");if(n)n.focus()}
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("#dsheet [data-dsfeel],#dsheet [data-dscause],#dsheet [data-dsbuy],#dsheet [data-dsown],#dsheet [data-dsgo]");
  if(!b||!dsDraft)return;
  const x=b.dataset,flip=(map,k)=>{map[k]=!map[k];dsSave(dsDraft);dsPaint()};
  if(x.dsgo)dsGo(dsNear(dsDraft.d,+x.dsgo));
  else if(x.dsown)dsOwnAdd();
  else if(x.dsfeel)flip(dsDraft.feel,x.dsfeel);
  else if(x.dscause)flip(dsDraft.why,x.dscause);
  else flip(dsDraft.unplanned,x.dsbuy)});
/* the three boxes wrap and grow with what is written; each stays one line of text, so Enter adds no line */
var DS_BOXES="#ds-own,#ds-why,#ds-note";
function dsGrow(t){t.style.height="auto";t.style.height=t.scrollHeight+t.offsetHeight-t.clientHeight+"px"}
document.addEventListener("input",e=>{const t=e.target;if(!t.matches||!t.matches(DS_BOXES))return;dsGrow(t);if(t.id==="ds-own")dsOwn=t.value});
document.addEventListener("keydown",e=>{const t=e.target;if(e.key!=="Enter"||e.isComposing||!t.matches||!t.matches(DS_BOXES))return;e.preventDefault();if(t.id==="ds-own")dsOwnAdd()});
