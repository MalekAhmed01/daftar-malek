/* ===== the month report (#280): what the daily sheets of one month add up to. A tab of «التحليلات», worked out here from the sheets,
   the finished tasks and the ledger; the only thing written is the one step chosen for the next month (config/monthstep),
   and nothing is sent. Nothing is concluded from fewer than MR_MIN rated days, and a cause is named only when it came back on MR_AGAIN heavy days.
   var and function only: the page may be drawn before this file has run. ===== */
var MR_MIN=14,MR_AGAIN=3,mrMonth="",mrPick="";
var MR_WD=["سبت","أحد","اثنين","ثلاثاء","أربعاء","خميس","جمعة"];
function mrKind(k){return (DS_SUM.find(x=>x[0]===k)||[0,""])[1]}
function mrDays(m){const [y,mo]=m.split("-").map(Number);return [...Array(new Date(y,mo,0).getDate())].map((_,i)=>m+"-"+String(i+1).padStart(2,"0"))}
// the causes that belong to the day's rating: what helped on a good day, what weighed on the others
function mrCauses(s){
  const good=(s.sum||{}).k==="good",list=good?DS_HELP:DS_WHY,pre=good?"g:":"b:";
  return Object.keys(s.why||{}).filter(k=>s.why[k]&&(k.startsWith(pre)||list.some(x=>x[0]===k))).map(k=>k.startsWith(pre)?k.slice(2).replace(/\s+/g," ").trim():list.find(x=>x[0]===k)[1])}
function mrCount(days){
  const n=Object.create(null);days.forEach(d=>new Set(mrCauses(dsDocs[d])).forEach(t=>{n[t]=(n[t]||0)+1}));
  return Object.entries(n).sort((a,b)=>b[1]-a[1])}
// what was marked unplanned on a day. With money on it must still be a row of that day in the ledger, outside the planned categories
function mrBought(d){
  const marks=(dsDocs[d]||{}).unplanned||{},ids=Object.keys(marks).filter(k=>marks[k]);
  if(!mnyOn||!ids.length)return ids.map(id=>({id}));
  return ((ldM[d.slice(0,7)]||{}).tx||[]).filter(r=>r.d===d&&r.k==="exp"&&!DS_PLANNED.includes(r.cat)&&ids.includes(r.id))}
function mrClock(min){return Math.floor(min/60)+":"+String(Math.round(min%60)%60).padStart(2,"0")}
// an average is of MR_AGAIN days at least: one recorded night says nothing about the others
function mrMean(list,none,show){return list.length>=MR_AGAIN?show(list.reduce((a,b)=>a+b,0)/list.length):list.length?"بيانات قليلة":none}
// asked: was the purchases question ever answered or can it be (money is on), and is the ledger here
function mrSide(title,days,done,first,asked){
  const slept=days.map(anSlept).filter(m=>m>0),past=days.filter(d=>d<evWd()&&first&&d>=first);/* before the first finished task the notebook was not in use */
  const rows=[["متوسط النوم",mrMean(slept,"غير مسجل",v=>mrClock(Math.round(v)))],
    ["المهام المنجزة في اليوم",mrMean(past.map(d=>done[d]||0),"لا يوجد",anNum)]];
  if(asked)rows.push(["أيام فيها شراء بدون تخطيط",days.filter(d=>mrBought(d).length).length+" من "+days.length]);
  return `<div class="mr-side"><h3>${title} <small>(${days.length})</small></h3><dl>${rows.map(([a,b])=>`<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl></div>`}
// of: how many days there were, so a full bar is every one of them
function mrBars(list,empty,of){
  if(!list.length)return anEmpty(empty);
  return list.slice(0,8).map(([t,n])=>anBar(t,n,of)).join("")}
// every day of the month up to today, rated or not
function mrBuys(days,heavy){
  if(mnyOn){const wait=ldWait();if(wait)return wait}
  let count=0,onHeavy=0;const sums={};
  days.forEach(d=>{const rows=mrBought(d);count+=rows.length;if(heavy.includes(d))onHeavy+=rows.length;
    if(mnyOn)rows.forEach(r=>{const c=ldCur(r.w);sums[c]=(sums[c]||0)+(+r.a||0)})});
  if(!count)return `<p class="ds-dim">لا توجد مشتريات مسجلة بدون تخطيط.</p>`;
  const money=Object.entries(sums).map(([c,v])=>ldNum(v,c)+" "+(LD_CUR[c]||c||"(محفظة محذوفة)")).join("، ");
  return `<p>عدد المشتريات بدون تخطيط: <b>${count}</b>${money?`، بمبلغ <b>${esc(money)}</b>`:""}. منها في أيام ثقيلة: <b>${onHeavy}</b>.</p>`}
function mrCal(m,days){
  const T=evWd(),stop=days.includes(mrPick)?mrPick:days.includes(T)?T:days[0];   // one stop of Tab, and the arrows move inside
  const lead=(new Date(days[0]+"T12:00").getDay()+1)%7;
  return `<div class="mr-cal">${MR_WD.map(w=>`<span>${w}</span>`).join("")}${"<i></i>".repeat(lead)}${days.map(d=>{
    const k=((dsDocs[d]||{}).sum||{}).k||"",n=+d.slice(8);
    return `<button type="button" class="${k?"mr-"+esc(k):"mr-none"}${d===T?" mr-now":""}" tabindex="${d===stop?0:-1}"${d===T?` aria-current="date"`:""} data-mrday="${d}" data-k="mr-${d}" aria-pressed="${mrPick===d}" aria-label="${esc(fmtDay(d))}: ${mrKind(k)||"غير مسجل"}"${d>T?" disabled":""}>${n}<em>${mrKind(k)||"—"}</em></button>`}).join("")}</div>`}
// can the sheet of that day still be opened
function mrOpen(d){return d<=evWd()&&d>=evAdd(evWd(),1-DS_BACK)&&d>=evCfg.since&&!evOff(d)}
function mrPicked(d,days){
  if(!d)return `<p class="ds-dim">اضغط على أي يوم لقراءته.${days.some(x=>mrOpen(x)&&!((dsDocs[x]||{}).sum||{}).k)?" ويمكنك تسجيل الأيام غير المسجلة من آخر 30 يومًا.":""}</p>`;
  const s=dsDocs[d]||{},k=(s.sum||{}).k||"",feel=DS_FEEL.filter(x=>(s.feel||{})[x[0]]&&k!=="good").map(x=>x[1]),slept=anSlept(d);
  const facts=[feel.join("، "),mrCauses(s).join("، "),slept>0?"ساعات النوم "+mrClock(slept):""].filter(Boolean).join(" · ");
  const open=mrOpen(d);
  return `<div class="mr-pick"><b>${esc(fmtDay(d))}: ${mrKind(k)||"غير مسجل"}</b>${facts?`<p class="ds-dim">${esc(facts)}</p>`:""}
    ${(s.sum||{}).why?`<p dir="auto">${esc(s.sum.why)}</p>`:""}${s.note?`<p><span class="ds-dim">ملاحظة للغد:</span> <span dir="auto">${esc(s.note)}</span></p>`:""}
    ${open?`<button type="button" class="btn" data-dsopen="${d}" data-k="mr-edit">${k?"تعديل هذا اليوم":"تسجيل هذا اليوم"}</button>`:""}</div>`}
// the first month whose sheets are all in the page
function mrFirst(){
  const since=evCfg.since||evWd(),held=evAdd(today(),-DS_HIST),whole=mnyShift(held.slice(0,7),1);
  return since>held?since.slice(0,7):whole}
// the month asked for; until one is, this month, or the last one while this one is too young to say anything and that one is not
function mrNow(){
  const cur=evWd().slice(0,7);if(mrMonth)return mrMonth==="cur"?cur:mrMonth;
  const prev=mnyShift(cur,-1),rated=m=>mrDays(m).filter(d=>((dsDocs[d]||{}).sum||{}).k).length;
  return rated(cur)<MR_MIN&&rated(prev)>=MR_MIN?prev:cur}
function mrNav(m,cur){
  const first=mrFirst(),b=(step,n,label,off)=>`<button type="button" class="ds-x ds-go" data-mr="${step}" data-k="mr${step}" aria-label="${label}"${off?" disabled":""}>${pkArr(n)}</button>`;
  return `<div class="mr-nav">${b(-1,-1,"الشهر السابق",m<=first)}<h2>${esc(mnyMName(m,"long"))} ${m.slice(0,4)}</h2>${b(1,1,"الشهر التالي",m>=cur)}</div>`}
/* ---- the monthly step: one thing chosen from a month's report for the month after it, and looked at in that month's report.
   config/monthstep = {steps:{"YYYY-MM":{t: the step, c: the causes it was chosen for, d: the day it was chosen}}}, null once removed.
   Only the month's own entry is ever written. mrSteps stays null until the answer came: «not loaded» is not «no step» ---- */
var mrSteps=mrSteps||null,mrDraft=mrDraft||{},mrBad="",mrTap={at:-1e9};
var MR_IDEAS={sleep:["لا عمل بعد الساعة 1 ليلاً","بعد ليلة قصيرة: مهمة واحدة سهلة فقط"],client:["الرد على العملاء في وقتين محددين","جمع التعديلات في رسالة واحدة"],
  money:["طلب نصف المبلغ قبل البدء","يوم ثابت لمتابعة الدفعات"],family:["وقت ثابت للأهل كل أسبوع"],health:["استراحة للعين كل ساعة"],
  delay:["البدء بعشر دقائق من المهمة المؤجلة"],ext:["تجهيز مهمة بديلة لأيام انقطاع الكهرباء"]};
// a cause is stored by its key, so a later change of its words does not lose it
function mrKey(t){const x=DS_WHY.find(y=>y[1]===t);return x?x[0]:"b:"+t}
function mrLabel(k){const x=DS_WHY.find(y=>y[0]===k);return x?x[1]:k.replace(/^b:/,"")}
function mrStepOf(m){
  const s=(mrSteps||{})[m];
  return s&&typeof s.t==="string"&&s.t?{t:s.t,c:Array.isArray(s.c)?s.c.filter(x=>typeof x==="string"):[],d:typeof s.d==="string"?s.d:""}:null}
function mrStepCame(d){
  weekCame("config");const x=d.exists&&(d.data()||{}).steps,next=x&&typeof x==="object"?x:{},same=JSON.stringify(next)===JSON.stringify(mrSteps);
  mrSteps=next;if(!same&&view==="analytics"&&anTab==="report")render()}
function mrRated(m){return mrDays(m).filter(d=>d<=evWd()&&((dsDocs[d]||{}).sum||{}).k)}
// every cause that shares the first place on the heavy days, when it came back often enough to be named
function mrTop(why){return why[0]&&why[0][1]>=MR_AGAIN?why.filter(x=>x[1]===why[0][1]).map(x=>x[0]):[]}
function mrTopOf(m){return mrTop(mrCount(mrRated(m).filter(d=>dsDocs[d].sum.k==="heavy")))}
function mrMName(m){return mnyMName(m,"long")}
// what the step of month m was chosen for, before it and in it
function mrAfter(m){
  const s=mrStepOf(m);if(!s)return "";
  const prev=mnyShift(m,-1),was=mrRated(prev),now=mrRated(m),running=m>=evWd().slice(0,7),whole=prev>=mrFirst();
  const enough=was.length>=MR_MIN&&now.length>=MR_MIN&&whole&&!running;
  const rows=(s.c.length?s.c:[""]).map(k=>{
    const has=d=>dsDocs[d].sum.k==="heavy"&&(!k||mrCauses(dsDocs[d]).includes(mrLabel(k)));
    const a=was.filter(has).length,b=now.filter(has).length;
    /* the shares are compared, as the months are rarely rated as often; under two days of this month is no difference.
       Whole numbers only: with shares, a difference of exactly two days fell on either side */
    const off=b*was.length-a*now.length;
    const said=!enough?"":Math.abs(off)<2*was.length?"لا يوجد فرق واضح بين الشهرين."
      :`نسبتها في ${mrMName(m)} ${off<0?"أقل":"أكثر"} مما كانت في ${mrMName(prev)}.`;
    return `<div class="mr-side"><h3 dir="auto">${esc(k?"أيام ثقيلة فيها «"+mrLabel(k)+"»":"الأيام الثقيلة")}</h3>
      <dl><div><dt>${esc(mrMName(prev))}</dt><dd>${a} من ${was.length}</dd></div><div><dt>${esc(mrMName(m))}</dt><dd>${b} من ${now.length}</dd></div></dl>
      ${said?`<p>${esc(said)}</p>`:""}</div>`}).join("");
  /* no rated day: there are no numbers to say anything about */
  if(!now.length)return anCard("mr-after","خطوتك لشهر "+mrMName(m),"",`<p class="mr-said" dir="auto">${esc(s.t)}</p>
    <p class="ds-dim">${esc(running?`لا توجد أيام مسجلة في ${mrMName(m)} بعد. والمقارنة بعد انتهاء الشهر.`:`لا توجد أيام مسجلة في ${mrMName(m)}، فلا تصح المقارنة.`)}</p>`);
  const why=running?"الشهر لم ينته بعد: الأرقام حتى اليوم، والمقارنة بعد انتهائه."
    :!whole?`أيام ${mrMName(prev)} ليست كلها محمّلة هنا، فلا تصح المقارنة.`
    :!enough?`لا تكفي الأيام المسجلة للمقارنة: المطلوب ${MR_MIN} يومًا على الأقل في كل شهر.`
    :"هذه مقارنة فقط، ولا تعني أن الخطوة هي السبب.";
  return anCard("mr-after","خطوتك لشهر "+mrMName(m),"",`<p class="mr-said" dir="auto">${esc(s.t)}</p><p class="ds-dim">من الأيام المسجلة:</p>${rows}
    <p class="ds-dim">${esc(why)}${s.d>m+"-01"?" "+esc("اخترت الخطوة يوم "+fmtDay(s.d)+"، والأرقام تشمل أيامًا قبلها."):""}</p>`)}
// the choice, at the end of the report of month m. top: the causes that month names
function mrChoose(m,top){
  const to=mnyShift(m,1),s=mrStepOf(to),keys=top.map(mrKey);
  /* one cause: its ideas. Causes that tie: the first idea of each */
  const ideas=keys.length>1?keys.map(k=>(MR_IDEAS[k]||[])[0]).filter(Boolean).slice(0,4):MR_IDEAS[keys[0]]||[];
  /* the saved step is always read as text, and the box holds what is being written: the two can not be taken for each other */
  const bad=mrBad===to,saved=s?`<p class="ds-dim">الخطوة المحفوظة:</p><p class="mr-said" dir="auto">${esc(s.t)}</p>
    <div class="mr-acts"><button type="button" class="btn" data-mredit="${esc(to)}" data-k="mr-change">تعديل الخطوة</button><button type="button" class="btn" data-mrdrop="${esc(to)}" data-k="mr-drop">حذف الخطوة</button></div>`:"";
  const chips=ideas.map((t,i)=>`<button type="button" class="ds-c" data-mridea="${esc(t)}" data-k="mri-${i}" aria-pressed="${!!s&&s.t===t}">${esc(t)}</button>`).join("");
  const about=s&&s.c.length?" التي فيها «"+s.c.map(mrLabel).join("» أو «")+"»":"";
  const hint=s?`في تقرير ${mrMName(to)} ترى عدد الأيام الثقيلة${about} قبل الخطوة وبعدها.`:`يعرض تقرير ${mrMName(to)} هل تغيّر عدد ${top.length?"الأيام الثقيلة التي فيها «"+top.join("» أو «")+"»":"أيامك الثقيلة"}.`;
  return anCard("mr-step","خطوة واحدة لشهر "+mrMName(to),"",`${saved}<p class="ds-dim">${s?"لتغييرها: ":""}${chips?"اضغط على فكرة لحفظها، أو اكتب خطوتك.":"اكتب خطوتك ثم اضغط «حفظ»."}</p>
    ${chips?`<div class="ds-chips" role="group" aria-label="أفكار للخطوة">${chips}</div>`:""}
    <div class="ds-add mr-add"><input class="ds-in" id="mr-step" data-v="${esc(to)}" maxlength="80" dir="auto" autocomplete="off" aria-label="خطوتك"${bad?` aria-invalid="true" aria-describedby="mr-step-err"`:""}
      placeholder="${ideas.length?"أو اكتب خطوتك":"اكتب خطوتك"}" value="${esc(mrDraft[to]||"")}"><button type="button" class="ds-c" data-mrsave="${esc(to)}" data-k="mr-save">حفظ</button></div>
    ${bad?`<p class="mr-bad" id="mr-step-err" role="alert">اكتب خطوتك أولاً.</p>`:""}
    <p class="ds-dim">${esc(hint)}</p>`)}
/* what is typed and not saved (undefined: nothing). A redraw keeps what is in the box while the cursor is there, so the box is changed with it */
function mrType(to,v){
  if(v===undefined)delete mrDraft[to];else mrDraft[to]=v;
  const x=document.getElementById("mr-step");if(x&&x.dataset.v===to)x.value=v||""}
async function mrStepPut(to,v){
  const was=mrSteps[to]||null;mrSteps={...mrSteps,[to]:v};
  try{await db.collection("config").doc("monthstep").patch({steps:{[to]:v}},{steps:"map"},{steps:{}});return true}
  catch(_){mrSteps={...mrSteps,[to]:was};return false}}
// typed: it came from the box, which is cleared once what it held is saved
async function mrStepSet(to,text,typed){
  const was=mrStepOf(to),old=(mrSteps||{})[to],from=mnyShift(to,-1),t=String(text).replace(/\s+/g," ").trim(),raw=mrDraft[to];
  if(!t){mrBad=to;render();return}
  /* an idea leaves typed words in the box, unless they are only the step it replaces */
  const kept=()=>{if(mrDraft[to]===raw&&(typed||was&&raw!==undefined&&raw.trim()===was.t))mrType(to)};
  if(was&&was.t===t){kept();render();return}
  /* from too few rated days no cause is concluded: an edit then keeps the causes the step already has */
  const top=mrRated(from).length>=MR_MIN?mrTopOf(from).map(mrKey):was?was.c:[];
  /* causes that tie: an idea is for one of them, and is looked at for that one only */
  const own=top.filter(k=>(MR_IDEAS[k]||[]).includes(t)),c=own.length?own:top;
  const saved=await mrStepPut(to,{t,c,d:evWd()});
  if(saved)kept();
  render();
  if(!saved){toast("تعذّر الحفظ، أعد المحاولة");return}
  toast("تم حفظ الخطوة"+capHeld(),was?async()=>{undone(await mrStepPut(to,old));render()}:undefined)}
async function mrStepDrop(to){
  const was=(mrSteps||{})[to];if(!was)return;
  const saved=await mrStepPut(to,null);
  /* what was typed and not saved stays; a box that only repeats the removed step is emptied with it */
  if(saved&&mrDraft[to]!==undefined&&mrDraft[to].trim()===was.t)mrType(to);
  render();
  if(!saved){toast("تعذّر الحفظ، أعد المحاولة");return}
  toast("تم حذف الخطوة"+capHeld(),async()=>{undone(await mrStepPut(to,was));render()})}
function monthReport(){
  if(!dsLoaded)return weekWait("daysheet");
  if(arrived.tasks!==true)return weekWait("tasks");
  const cur=evWd().slice(0,7),m=mrNow(),days=mrDays(m),past=days.filter(d=>d<=evWd()),rec=past.filter(d=>((dsDocs[d]||{}).sum||{}).k);
  const of=k=>rec.filter(d=>dsDocs[d].sum.k===k),heavy=of("heavy"),good=of("good"),why=mrCount(heavy);
  /* every cause that shares the first place is named */
  const top=mrTop(why);
  const card=(key,title,body,note="")=>anCard(key,title,note,body),cal=card("mr-days","أيام الشهر",mrCal(m,days)+mrPicked(days.includes(mrPick)?mrPick:"",days));
  const head=mrNav(m,cur);
  /* a step is asked for from the newest month and the one before it: any older one is for a month that is over */
  const came=arrived.config===true&&!!mrSteps,open=m>=mnyShift(cur,-1);
  const after=came?mrAfter(m):"";
  const choose=()=>came&&open&&(rec.length>=MR_MIN||mrStepOf(mnyShift(m,1)))?mrChoose(m,rec.length>=MR_MIN?top:[]):"";
  const wait=came?"":card("mr-step","خطوة الشهر",weekWait("config","خطوة الشهر")||`<div class="empty">جارٍ التحميل…</div>`);
  if(rec.length<MR_MIN)return `<div class="an mr">${head}${card("mr-main","ما زالت البيانات قليلة",`<p>الأيام المسجلة: <b>${rec.length}</b> من ${MR_MIN} على الأقل. لا يُستنتج شيء من أيام قليلة.</p>`)}${wait}${after}${cal}${choose()}</div>`;
  const done={};doneLeaves().forEach(t=>{const d=dsDoneDay(t);done[d]=(done[d]||0)+1});
  const first=anFirst(Object.keys(done)),asked=mnyOn||past.some(d=>mrBought(d).length),known=asked&&!(mnyOn&&ldWait());
  const title=top.length?"أكثر ما تكرر في أيامك الثقيلة: "+top.join("، "):heavy.length&&!why.length?"لا توجد أسباب مسجلة لأيامك الثقيلة":heavy.length?`لا يوجد سبب تكرر ${MR_AGAIN} أيام في أيامك الثقيلة`:"لا توجد أيام ثقيلة مسجلة";
  const said1=top.length>1?"تكرر كل منها":"تكرر";
  const main=card("mr-main",title,
    `<p>${top.length?`${said1} في <b>${why[0][1]}</b> من أصل <b>${heavy.length}</b> من أيامك الثقيلة.`:`أيامك الثقيلة المسجلة: <b>${heavy.length}</b>.`}</p>`+
    (heavy.length>=MR_AGAIN&&good.length>=MR_AGAIN?`<div class="mr-pair">${mrSide("الأيام الثقيلة",heavy,done,first,known)}${mrSide("الأيام الجيدة",good,done,first,known)}</div><p class="ds-dim">هذه أشياء تحدث معاً، وليس معناها أن أحدها سبب الآخر.</p>`:""),
    "الأيام المسجلة: "+rec.length);
  const said=heavy.filter(d=>dsDocs[d].sum.why&&(!top.length||mrCauses(dsDocs[d]).some(t=>top.includes(t))));
  return `<div class="an mr">${head}${main}${wait}${after}${cal}
    ${card("mr-why","ما أثقل أيامك",mrBars(why,"لا توجد أسباب مسجلة في الأيام الثقيلة.",heavy.length),heavy.length?"عدد الأيام الثقيلة: "+heavy.length:"")}
    ${card("mr-help","ما ساعد في الأيام الجيدة",mrBars(mrCount(good),"لا يوجد شيء مسجل بعد.",good.length),good.length?"عدد الأيام الجيدة: "+good.length:"")}
    ${asked?card("mr-buys","المشتريات",mrBuys(past,heavy)):""}
    ${said.length?card("mr-words",top.length?"بكلماتك عن: "+top.join("، "):"بكلماتك",said.map(d=>`<blockquote><small>${esc(fmtDay(d))}</small><p dir="auto">${esc(dsDocs[d].sum.why)}</p></blockquote>`).join("")):""}${choose()}</div>`}
document.addEventListener("click",async e=>{
  const b=e.target.closest&&e.target.closest("#view [data-mridea],#view [data-mrsave],#view [data-mrdrop],#view [data-mredit]");if(!b||!mrSteps)return;
  const d=b.dataset,box=document.getElementById("mr-step"),to=box.dataset.v,key=d.k;mrBad="";
  /* a double tap on an idea, or Enter held on it, is one press. The first one draws the saved step above the ideas, so the second,
     at the same place of the screen, may land on another button, «حذف الخطوة» too */
  const twice=e.timeStamp-mrTap.at<400&&(e.detail?Math.hypot(e.clientX-mrTap.x,e.clientY-mrTap.y)<24:key===mrTap.k);
  if(twice||d.mridea)mrTap={at:e.timeStamp,x:e.clientX,y:e.clientY,k:key};if(twice)return;
  if(d.mredit){
    const old=mrDraft[to],t=mrStepOf(to).t;mrType(to,t);render();
    /* words were replaced: no cursor in the box, or a phone's keyboard would cover the undo */
    if(old&&old.trim()&&old.trim()!==t){toast("حلّت الخطوة المحفوظة محل ما كتبته",()=>{mrType(to,old);render()});document.querySelector('#view [data-k="mr-change"]').focus({preventScroll:true});return}
    const x=document.getElementById("mr-step");x.focus();x.setSelectionRange(x.value.length,x.value.length);return}
  if(d.mrdrop)await mrStepDrop(d.mrdrop);
  else if(d.mrsave)await mrStepSet(d.mrsave,box.value,true);
  else if((mrStepOf(to)||{}).t===d.mridea)await mrStepDrop(to);
  else await mrStepSet(to,d.mridea);
  if(mrBad){document.getElementById("mr-step").focus();return}   // something has to be written there
  /* the page was redrawn: the focus goes back to what was pressed, or to the save button when that one is gone (the box would open a phone's keyboard) */
  const again=document.querySelector('#view [data-k="'+key+'"]')||document.querySelector('#view [data-k="mr-save"]');if(again)again.focus({preventScroll:true})});
document.addEventListener("input",e=>{
  if(e.target.id!=="mr-step")return;mrDraft[e.target.dataset.v]=e.target.value;
  if(mrBad){mrBad="";e.target.removeAttribute("aria-invalid");e.target.removeAttribute("aria-describedby");const x=document.querySelector("#view .mr-bad");if(x)x.remove()}});
document.addEventListener("keydown",e=>{
  if(e.target.id!=="mr-step"||e.key!=="Enter"||e.isComposing||!mrSteps)return;e.preventDefault();mrStepSet(e.target.dataset.v,e.target.value,true)});
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-mr],[data-mrday]");if(!b||b.disabled)return;
  if(b.dataset.mr){const to=mnyShift(mrNow(),+b.dataset.mr);mrMonth=to===evWd().slice(0,7)?"cur":to;mrPick=""}else mrPick=b.dataset.mrday;
  render();
  /* what changed is far from the cursor: it is said aloud */
  const now=document.querySelector(b.dataset.mr?"#view .mr-nav h2":"#view .mr-pick");if(now)toastSay(now.innerText.replace(/\s+/g," ").trim());
  const again=document.querySelector('#view [data-k="'+b.dataset.k+'"]');
  const to=again&&!again.disabled?again:document.querySelector("#view [data-mr]:not([disabled])");if(to)to.focus({preventScroll:true});
  const read=b.dataset.mrday&&document.querySelector("#view .mr-pick");if(read)read.scrollIntoView({block:"nearest"})});/* on a phone it is under the calendar */
/* the arrows inside the calendar, as they look: left is the next day */
document.addEventListener("keydown",e=>{
  const b=e.target.closest&&e.target.closest("#view [data-mrday]"),step={ArrowLeft:1,ArrowRight:-1,ArrowDown:7,ArrowUp:-7}[e.key];
  if(!b||!step||e.ctrlKey||e.metaKey||e.altKey)return;
  const to=document.querySelector(`#view [data-mrday="${evAdd(b.dataset.mrday,step)}"]:not([disabled])`);e.preventDefault();if(!to)return;
  b.tabIndex=-1;to.tabIndex=0;to.focus()});
