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
  return Object.keys(s.why||{}).filter(k=>s.why[k]&&(k.startsWith(pre)||list.some(x=>x[0]===k))).map(k=>k.startsWith(pre)?k.slice(2):list.find(x=>x[0]===k)[1])}
function mrCount(days){
  const n={};days.forEach(d=>mrCauses(dsDocs[d]).forEach(t=>{n[t]=(n[t]||0)+1}));
  return Object.entries(n).sort((a,b)=>b[1]-a[1])}
function mrBought(d){return Object.keys((dsDocs[d]||{}).unplanned||{}).filter(k=>dsDocs[d].unplanned[k])}
function mrClock(min){return Math.floor(min/60)+":"+String(Math.round(min%60)%60).padStart(2,"0")}
function mrSide(title,days,done){
  const slept=days.map(anSlept).filter(m=>m>0),past=days.filter(d=>d<evWd());
  const rows=[["متوسط النوم",slept.length?mrClock(Math.round(slept.reduce((a,b)=>a+b,0)/slept.length)):"غير مسجل"],
    ["المهام المنجزة في اليوم",past.length?anNum(past.reduce((a,d)=>a+(done[d]||0),0)/past.length):"لا يوجد"],
    ["أيام فيها شراء بدون تخطيط",String(days.filter(d=>mrBought(d).length).length)]];
  return `<div class="mr-side"><h3>${title} <small>(${days.length})</small></h3><dl>${rows.map(([a,b])=>`<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join("")}</dl></div>`}
function mrBars(list,empty){
  if(!list.length)return anEmpty(empty);
  return list.slice(0,8).map(([t,n])=>anBar(t,n,list[0][1])).join("")}
function mrBuys(rec,heavy){
  const days=rec.filter(d=>mrBought(d).length);
  if(!days.length)return `<p class="ds-dim">لا توجد مشتريات مسجلة بدون تخطيط.</p>`;
  let count=0,onHeavy=0;const sums={};
  if(mnyOn){const wait=ldWait();if(wait)return wait}
  days.forEach(d=>{const rows=((ldM[d.slice(0,7)]||{}).tx||[]).filter(r=>r.d===d&&r.k==="exp"&&!DS_PLANNED.includes(r.cat)&&mrBought(d).includes(r.id));
    const n=mnyOn?rows.length:mrBought(d).length;count+=n;if(heavy.includes(d))onHeavy+=n;
    if(mnyOn)rows.forEach(r=>{const c=ldCur(r.w);sums[c]=(sums[c]||0)+(+r.a||0)})});
  const money=Object.entries(sums).map(([c,v])=>ldNum(v,c)+" "+(LD_CUR[c]||"")).join("، ");
  return `<p>عدد المشتريات بدون تخطيط: <b>${count}</b>${money?`، بمبلغ <b>${esc(money)}</b>`:""}. منها في أيام ثقيلة: <b>${onHeavy}</b>.</p>`}
function mrCal(m,days){
  const lead=(new Date(days[0]+"T12:00").getDay()+1)%7;
  return `<div class="mr-cal">${MR_WD.map(w=>`<span>${w}</span>`).join("")}${"<i></i>".repeat(lead)}${days.map(d=>{
    const k=((dsDocs[d]||{}).sum||{}).k||"",n=+d.slice(8);
    return `<button type="button" class="${k?"mr-"+esc(k):""}" data-mrday="${d}" data-k="mr-${d}" aria-pressed="${mrPick===d}" aria-label="${esc(fmtDay(d))}: ${mrKind(k)||"غير مسجل"}"${d>evWd()?" disabled":""}>${n}<em>${mrKind(k)||"—"}</em></button>`}).join("")}</div>`}
function mrPicked(d){
  if(!d)return `<p class="ds-dim">اضغط على أي يوم لقراءته.</p>`;
  const s=dsDocs[d]||{},k=(s.sum||{}).k||"",feel=DS_FEEL.filter(x=>(s.feel||{})[x[0]]&&k!=="good").map(x=>x[1]),slept=anSlept(d);
  const facts=[feel.join("، "),mrCauses(s).join("، "),slept>0?"النوم "+mrClock(slept):""].filter(Boolean).join(" · ");
  const open=d<=evWd()&&d>=evAdd(evWd(),1-DS_BACK)&&d>=evCfg.since&&!evOff(d);
  return `<div class="mr-pick"><b>${esc(fmtDay(d))}: ${mrKind(k)||"غير مسجل"}</b>${facts?`<p class="ds-dim">${esc(facts)}</p>`:""}
    ${(s.sum||{}).why?`<p dir="auto">${esc(s.sum.why)}</p>`:""}${s.note?`<p dir="auto">${esc(s.note)}</p>`:""}
    ${open?`<button type="button" class="btn" data-dsopen="${d}" data-k="mr-edit">${k?"تعديل اليوم":"تسجيل اليوم"}</button>`:""}</div>`}
function mrNav(m,cur){
  const first=(evCfg.since||evWd()).slice(0,7),b=(step,n,label,off)=>`<button type="button" class="ds-x ds-go" data-mr="${step}" data-k="mr${step}" aria-label="${label}"${off?" disabled":""}>${pkArr(n)}</button>`;
  return `<div class="mr-nav">${b(-1,-1,"الشهر السابق",m<=first)}<h2>${esc(mnyMName(m,"long"))} ${m.slice(0,4)}</h2>${b(1,1,"الشهر التالي",m>=cur)}</div>`}
function monthReport(){
  if(!dsLoaded)return weekWait("daysheet");
  if(arrived.tasks!==true)return weekWait("tasks");
  const cur=evWd().slice(0,7),m=mrMonth||cur,days=mrDays(m),rec=days.filter(d=>d<=evWd()&&((dsDocs[d]||{}).sum||{}).k);
  const of=k=>rec.filter(d=>dsDocs[d].sum.k===k),heavy=of("heavy"),good=of("good"),why=mrCount(heavy),top=why[0]&&why[0][1]>=MR_AGAIN?why[0]:null;
  const card=(key,title,body,note="")=>anCard(key,title,note,body),cal=card("mr-days","أيام الشهر",mrCal(m,days)+mrPicked(days.includes(mrPick)?mrPick:""));
  const head=mrNav(m,cur);
  if(rec.length<MR_MIN)return `<div class="an mr">${head}${card("mr-main","ما زالت البيانات قليلة",`<p>الأيام المسجلة: <b>${rec.length}</b> من ${MR_MIN} على الأقل. لا يُستنتج شيء من أيام قليلة.</p>`)}${cal}</div>`;
  const done={};doneLeaves().forEach(t=>{const d=dsDoneDay(t);done[d]=(done[d]||0)+1});
  const main=card("mr-main",top?"أكثر ما تكرر في أيامك الثقيلة: "+top[0]:"لم يتكرر سبب واحد في أيامك الثقيلة",
    `<p>${top?`اخترته في <b>${top[1]}</b> من أصل <b>${heavy.length}</b> من أيامك الثقيلة.`:`أيامك الثقيلة المسجلة: <b>${heavy.length}</b>.`}</p>`+
    (heavy.length&&good.length?`<div class="mr-pair">${mrSide("الأيام الثقيلة",heavy,done)}${mrSide("الأيام الجيدة",good,done)}</div><p class="ds-dim">هذه أشياء تحدث معاً، وليس معناها أن أحدها سبب الآخر.</p>`:""),
    "الأيام المسجلة: "+rec.length);
  const said=heavy.filter(d=>dsDocs[d].sum.why&&(!top||mrCauses(dsDocs[d]).includes(top[0])));
  return `<div class="an mr">${head}${main}${cal}
    ${card("mr-why","ما أثقل أيامك",mrBars(why,"لا توجد أسباب مسجلة في الأيام الثقيلة."))}
    ${card("mr-help","ما ساعد في الأيام الجيدة",mrBars(mrCount(good),"لم يُسجل ما ساعدك بعد."))}
    ${card("mr-buys","المشتريات",mrBuys(rec,heavy))}
    ${said.length?card("mr-words","بكلماتك",said.map(d=>`<blockquote><small>${esc(fmtDay(d))}</small><p dir="auto">${esc(dsDocs[d].sum.why)}</p></blockquote>`).join("")):""}</div>`}
document.addEventListener("click",e=>{
  const b=e.target.closest&&e.target.closest("[data-mr],[data-mrday]");if(!b||b.disabled)return;
  if(b.dataset.mr){mrMonth=mnyShift(mrMonth||evWd().slice(0,7),+b.dataset.mr);mrPick=""}else mrPick=b.dataset.mrday;
  render();
  const again=document.querySelector('#view [data-k="'+b.dataset.k+'"]');
  const to=again&&!again.disabled?again:document.querySelector("#view [data-mr]:not([disabled])");if(to)to.focus({preventScroll:true})});
