/* ===== the month report (#280): what the daily sheets of one month add up to. A tab of «التحليلات», worked out here from the sheets,
   the finished tasks and the ledger; nothing is written and nothing is sent. Nothing is concluded from fewer than MR_MIN rated days,
   and a cause is named only when it came back on MR_AGAIN heavy days. var and function only: the page may be drawn before this file has run. ===== */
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
function monthReport(){
  if(!dsLoaded)return weekWait("daysheet");
  if(arrived.tasks!==true)return weekWait("tasks");
  const cur=evWd().slice(0,7),m=mrNow(),days=mrDays(m),past=days.filter(d=>d<=evWd()),rec=past.filter(d=>((dsDocs[d]||{}).sum||{}).k);
  const of=k=>rec.filter(d=>dsDocs[d].sum.k===k),heavy=of("heavy"),good=of("good"),why=mrCount(heavy);
  /* every cause that shares the first place is named */
  const top=why[0]&&why[0][1]>=MR_AGAIN?why.filter(x=>x[1]===why[0][1]).map(x=>x[0]):[];
  const card=(key,title,body,note="")=>anCard(key,title,note,body),cal=card("mr-days","أيام الشهر",mrCal(m,days)+mrPicked(days.includes(mrPick)?mrPick:"",days));
  const head=mrNav(m,cur);
  if(rec.length<MR_MIN)return `<div class="an mr">${head}${card("mr-main","ما زالت البيانات قليلة",`<p>الأيام المسجلة: <b>${rec.length}</b> من ${MR_MIN} على الأقل. لا يُستنتج شيء من أيام قليلة.</p>`)}${cal}</div>`;
  const done={};doneLeaves().forEach(t=>{const d=dsDoneDay(t);done[d]=(done[d]||0)+1});
  const first=anFirst(Object.keys(done)),asked=mnyOn||past.some(d=>mrBought(d).length),known=asked&&!(mnyOn&&ldWait());
  const title=top.length?"أكثر ما تكرر في أيامك الثقيلة: "+top.join("، "):heavy.length&&!why.length?"لا توجد أسباب مسجلة لأيامك الثقيلة":heavy.length?`لا يوجد سبب تكرر ${MR_AGAIN} أيام في أيامك الثقيلة`:"لا توجد أيام ثقيلة مسجلة";
  const said1=top.length>1?"تكرر كل منها":"تكرر";
  const main=card("mr-main",title,
    `<p>${top.length?`${said1} في <b>${why[0][1]}</b> من أصل <b>${heavy.length}</b> من أيامك الثقيلة.`:`أيامك الثقيلة المسجلة: <b>${heavy.length}</b>.`}</p>`+
    (heavy.length>=MR_AGAIN&&good.length>=MR_AGAIN?`<div class="mr-pair">${mrSide("الأيام الثقيلة",heavy,done,first,known)}${mrSide("الأيام الجيدة",good,done,first,known)}</div><p class="ds-dim">هذه أشياء تحدث معاً، وليس معناها أن أحدها سبب الآخر.</p>`:""),
    "الأيام المسجلة: "+rec.length);
  const said=heavy.filter(d=>dsDocs[d].sum.why&&(!top.length||mrCauses(dsDocs[d]).some(t=>top.includes(t))));
  return `<div class="an mr">${head}${main}${cal}
    ${card("mr-why","ما أثقل أيامك",mrBars(why,"لا توجد أسباب مسجلة في الأيام الثقيلة.",heavy.length),heavy.length?"عدد الأيام الثقيلة: "+heavy.length:"")}
    ${card("mr-help","ما ساعد في الأيام الجيدة",mrBars(mrCount(good),"لا يوجد شيء مسجل بعد.",good.length),good.length?"عدد الأيام الجيدة: "+good.length:"")}
    ${asked?card("mr-buys","المشتريات",mrBuys(past,heavy)):""}
    ${said.length?card("mr-words",top.length?"بكلماتك عن: "+top.join("، "):"بكلماتك",said.map(d=>`<blockquote><small>${esc(fmtDay(d))}</small><p dir="auto">${esc(dsDocs[d].sum.why)}</p></blockquote>`).join("")):""}</div>`}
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
