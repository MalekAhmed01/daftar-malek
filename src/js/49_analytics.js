// the analytics page (#56): charts from what is already in the notebook, worked out here, nothing sent anywhere
// functions only: the first draw can come before this file has run
function anDays(n){return [...Array(n)].map((_,i)=>plusDays(-i))}
function anNum(n){return (Math.round(n*10)/10).toLocaleString("ar-EG-u-nu-latn")}
function anCard(key,title,note,body){
  return `<section class="an-card an-${esc(key)}" data-an="${esc(key)}"><h2>${esc(title)}${note?`<small>${esc(note)}</small>`:""}</h2><div class="an-body">${body}</div></section>`}
// prev: the same count in the 30 days before. Said only when the records go back over all of those days
function anStat(key,label,value,now,prev,since,spark=""){
  const d=prev&&since&&since<=plusDays(-59)?Math.round((now-prev)/prev*100)||0:null;
  const delta=d===null?"":`<small class="an-delta">${d?(d>0?"أكثر":"أقل")+" بنسبة "+anNum(Math.abs(d))+"% من":"مثل"} الـ30 يومًا السابقة</small>`;
  return `<div class="an-stat" data-an="${esc(key)}"><span>${esc(label)}</span><b>${value}</b>${delta}${spark}</div>`}
function anFirst(dates){return dates.filter(Boolean).sort()[0]||""}
// how many of the last n days the records cover: an average of a new notebook is over the days it has
function anSpan(dates,n){const first=anFirst(dates);let k=1;while(k<n&&first&&plusDays(-k)>=first)k++;return first?k:n}
function anHabitDays(){return anSpan(Object.keys(routineDays).filter(d=>d<=today()&&routineItems.some(it=>hbDone(d,it.id))),14)}
// a small line with no axis. list[0] is today and is drawn on the left, as the page reads: SVG does not turn by itself
function anPoints(list,w,h){
  const max=Math.max(1,...list),n=list.length-1;
  return list.map((v,i)=>`${(i*w/n).toFixed(1)},${(h-3-v/max*(h-8)).toFixed(1)}`).reverse().join(" ")}
function anSpark(list){
  return `<svg class="an-spark" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><polyline points="${anPoints(list,100,28)}"/></svg>`}
function anEmpty(text){return `<div class="empty">${esc(text)}</div>`}
// one row of a sideways bar chart: the number is written beside the bar, so the bar is never the only sign
function anBar(name,value,max,fmt=anNum){
  return `<div class="an-row"><span class="an-nm" dir="auto">${esc(name)}</span><span class="an-track"><i style="width:${max?value/max*100:0}%"></i></span><b>${fmt(value)}</b></div>`}

function anStats(days,per){
  const cells=[],before=days.map((_,i)=>plusDays(-(i+30))),sum=(list,map)=>list.reduce((a,d)=>a+(map[d]||0),0);
  if(arrived.tasks===true){
    const now=sum(days,per);
    cells.push(anStat("done","مهام منجزة، آخر 30 يومًا",anNum(now),now,sum(before,per),anFirst(Object.keys(per)),anSpark(days.map(d=>per[d]||0))));
    if(evOn()&&evCfg.since)cells.push(anStat("late","مؤجلة 3 مرات أو أكثر",anNum(tasks.filter(t=>isOpen(t)&&evCount(t)>=3).length)));
  }
  if(arrived.focus===true){
    const min={};sessions.forEach(s=>{min[s.date]=(min[s.date]||0)+(s.min||0)});
    const now=sum(days,min);
    cells.push(anStat("focus","ساعات التركيز، آخر 30 يومًا",anNum(now/60),now,sum(before,min),anFirst(Object.keys(min)),anSpark(days.map(d=>min[d]||0))));
  }
  if(arrived.routine===true&&routineItems.length){
    const long=anHabitDays(),two=anDays(long),n=routineItems.reduce((a,it)=>a+two.filter(d=>hbDone(d,it.id)).length,0),p=Math.round(n/(routineItems.length*long)*100);
    cells.push(anStat("adherence",long<14?`التزام العادات (عدد الأيام: ${long})`:"التزام العادات (14 يومًا)",anNum(p)+"%",0,0,"",`<span class="an-meter"><i style="width:${p}%"></i></span>`));
  }
  return cells.length?`<div class="an-stats">${cells.join("")}</div>`:""}

// the day and the month that were pressed: a phone has no hover, so their numbers are written above the chart
var anPick={};
function anChoose(el){
  const key=el.dataset.anpick,[kind,value]=key.split(":");
  /* pressed again: back to the average, or to this month */
  if(anPick[kind]===value&&document.activeElement===el)delete anPick[kind];else anPick[kind]=value;render();
  const again=[...document.querySelectorAll("#view [data-anpick]")].find(b=>b.dataset.anpick===key);if(again)again.focus({preventScroll:true})}
var anSlid=0,anDown=null;   // anDown: where the finger came down, what was chosen then, and whether it slides
document.addEventListener("pointerdown",e=>{const box=e.pointerType!=="mouse"&&e.target.closest&&e.target.closest(".an-hits");anDown=box?{x:e.clientX,y:e.clientY,was:anPick.day,on:false}:null});
/* the page took the finger over to scroll */
document.addEventListener("pointercancel",()=>{const d=anDown;anDown=null;if(!d||!d.on)return;if(d.was===undefined)delete anPick.day;else anPick.day=d.was;render()});
document.addEventListener("click",e=>{const el=e.target.closest("[data-anpick]");if(el&&e.timeStamp-anSlid>400)anChoose(el)});
// a day is a narrow strip: a finger slides over the line, and its day is written while it moves. Nothing is drawn again under the finger
document.addEventListener("pointermove",e=>{
  const box=e.pointerType!=="mouse"&&e.target.closest&&e.target.closest(".an-hits"),d=anDown;if(!box||!d)return;
  /* sideways is a slide, up and down is the page */
  if(!d.on){const x=Math.abs(e.clientX-d.x),y=Math.abs(e.clientY-d.y);if(x<8||x<=y)return;d.on=true}
  const r=box.getBoundingClientRect(),all=[...box.children],b=all[Math.max(0,Math.min(all.length-1,Math.floor((r.right-e.clientX)/r.width*all.length)))],day=b.dataset.anpick.slice(4);
  anSlid=e.timeStamp;if(anPick.day===day)return;anPick.day=day;
  all.forEach(x=>{x.setAttribute("aria-pressed",String(x===b));x.tabIndex=x===b?0:-1});
  const lead=box.closest(".an-body").querySelector(".an-lead");if(lead)lead.innerHTML=anDayLead(day,b.dataset.n)});
// one Tab stop in each chart; the arrows walk it, the newer one is to the left
document.addEventListener("keydown",e=>{
  const el=e.target.closest&&e.target.closest("[data-anpick]");if(!el||(e.key!=="ArrowLeft"&&e.key!=="ArrowRight"))return;
  const next=e.key==="ArrowLeft"?el.nextElementSibling||null:el.previousElementSibling||null;
  e.preventDefault();if(next)anChoose(next.closest("[data-anpick]"))});

function anDayLead(day,n){return `<b>${esc(fmtShort(day))}</b>: المهام المنجزة <b>${esc(n)}</b>`}
// done tasks, day by day: the area under the line, the busiest day named, and each day says its number on hover
function anTrend(days,per){
  if(arrived.tasks!==true)return weekWait("tasks");
  const list=days.map(d=>per[d]||0),max=Math.max(...list);
  if(!max)return anEmpty("لا توجد مهام منجزة في آخر 30 يومًا.");
  const pts=anPoints(list,600,160),best=days[list.indexOf(max)],at=days.indexOf(anPick.day),pick=at<0?0:at,span=anSpan(Object.keys(per),30);
  const lead=at<0?`أفضل يوم: <b>${esc(fmtShort(best))}</b> (${anNum(max)})، والمتوسط ${anNum(list.reduce((a,v)=>a+v,0)/span)} في اليوم${span<30?` (عدد الأيام: ${span})`:""}.`
    :anDayLead(days[at],anNum(list[at]));
  // oldest first: the page reads from the right, so the last button, today, is on the left
  const hits=days.map((d,i)=>`<button type="button" class="an-day" data-n="${anNum(list[i])}" data-anpick="day:${esc(d)}" tabindex="${i===pick?0:-1}" aria-pressed="${i===at}"
    title="${esc(fmtShort(d))}: ${anNum(list[i])}" aria-label="${esc(fmtShort(d))}: ${anNum(list[i])}"></button>`).reverse().join("");
  return `<p class="an-lead" aria-live="polite">${lead}</p>
    <div class="an-plot"><svg viewBox="0 0 600 160" preserveAspectRatio="none" aria-hidden="true">
      <path class="an-grid" d="M0 5H600M0 81H600M0 157H600"/><polygon class="an-area" points="600,160 ${pts} 0,160"/><polyline class="an-line" points="${pts}"/></svg>
    <div class="an-hits">${hits}</div></div>
    <div class="an-axis"><span>${esc(fmtShort(days[29]))}</span><span>${esc(fmtShort(days[15]))}</span><span>اليوم</span></div>`}

function anAreas(days){
  if(arrived.focus!==true)return weekWait("focus");
  const list=sessions.filter(s=>days.includes(s.date));
  const main=AREAS.slice(0,5),known=new Set(main.map(a=>a[0]));
  const rows=main.map(([k,n],i)=>[n,sumMin(list.filter(s=>s.area===k))/60,`var(--ct-s-${i+1})`]);
  // a timer with no task, a removed section, or a sixth one and later: still part of the total above
  rows.push([AREAS.length>5?"أقسام أخرى":"بدون قسم",sumMin(list.filter(s=>!known.has(s.area)))/60,"var(--ct-s-0)"]);
  const shown=rows.filter(r=>r[1]>0).sort((a,b)=>b[1]-a[1]),total=shown.reduce((a,r)=>a+r[1],0);
  if(!total)return anEmpty("لا يوجد وقت تركيز مسجل في آخر 30 يومًا.");
  let at=0;
  const arcs=shown.map(r=>{const len=r[1]/total*100,gap=shown.length>1?Math.min(1,len/2):0,off=-at;at+=len;
    return `<circle class="an-arc" r="42" cx="60" cy="60" pathLength="100" style="stroke:${r[2]}" stroke-dasharray="${len-gap} ${100-len+gap}" stroke-dashoffset="${off}"/>`}).join("");
  return `<div class="an-donut"><div class="an-ring"><svg viewBox="0 0 120 120" aria-hidden="true">${arcs}</svg><span><b>${anNum(total)}</b>ساعة</span></div>
    <ul>${shown.map(r=>`<li><i style="background:${r[2]}"></i><span dir="auto">${esc(r[0])}</span><b>${r[1]<0.05?"أقل من 0.1":anNum(r[1])}</b></li>`).join("")}</ul></div>`}

// minutes slept: the calendar's own count (broken nights), else from bed to waking
function anSlept(d){const s=(dsDocs[d]||{}).sleep||{};return +s.min||slSpan(s.from,s.to)}
// done tasks on days of short, middle and long sleep; a group is shown only from 3 days up.
// A sheet's day starts at 06:00, so tasks are counted by dsDoneDay, and the day still running is left out
function anSleep(){
  if(!dsLoaded)return weekWait("daysheet");
  if(arrived.tasks!==true)return weekWait("tasks");
  const per={};doneLeaves().forEach(t=>{const d=dsDoneDay(t);per[d]=(per[d]||0)+1});
  // a day before the first finished task was not a day with nothing done: the notebook was not in use
  const now=evWd(),first=anFirst(Object.keys(per)),days=[...Array(30)].map((_,i)=>evAdd(now,-i-1)).filter(d=>first&&d>=first);
  const groups=[["أقل من 6 ساعات",0,360],["من 6 إلى 7 ساعات",360,420],["7 ساعات أو أكثر",420,1441]];
  const rows=groups.map(([n,a,b])=>{const ds=days.filter(d=>{const m=anSlept(d);return m>0&&m>=a&&m<b});
    return [n,ds.length,ds.reduce((x,d)=>x+(per[d]||0),0)/(ds.length||1)]}).filter(r=>r[1]>=3);
  if(rows.length<2)return anEmpty("تظهر المقارنة بعد تسجيل النوم لأيام أكثر.");
  const max=Math.max(...rows.map(r=>r[2]));
  return rows.map(r=>anBar(`${r[0]} (عدد الأيام: ${r[1]})`,r[2],max)).join("")+`<small class="an-note">متوسط المهام المنجزة في اليوم. هذا ارتباط فقط، وليس سببًا.</small>`}

function anMoney(){
  if(arrived.moneymonths!==true)return weekWait("moneymonths");
  if(arrived.ledger!==true||arrived.config!==true)return ldWait();
  const now=today().slice(0,7);
  const rows=[5,4,3,2,1,0].map(i=>{const m=mnyShift(now,-i);// a month with daily transactions is counted from them alone: adding the sheets would count the same money twice
    const l=ldSum(m),d=l.inc||l.out?l:{inc:mnyIncome(m).paid,out:mnyExpense(m).paid};
    return {m,inc:Math.max(0,d.inc),out:Math.max(0,d.out)}});
  const max=Math.max(...rows.map(r=>Math.max(r.inc,r.out)));
  if(!max)return anEmpty("لا توجد مبالغ مدفوعة في آخر 6 أشهر.");
  const at=rows.findIndex(r=>r.m===anPick.month),r=rows[at<0?5:at];
  const col=(v,cls)=>`<i class="an-col ${cls}" style="height:${v/max*100}%;min-height:${v?2:0}px"></i>`;
  const said=x=>`${mnyMName(x.m,"long")}: الداخل ${mnyFmt(x.inc)}، الخارج ${mnyFmt(x.out)}`;
  const cols=rows.map((x,i)=>`<button type="button" data-anpick="month:${esc(x.m)}" tabindex="${x===r?0:-1}" aria-pressed="${i===at}" title="${esc(said(x))}" aria-label="${esc(said(x))}">
    <span class="an-pair">${col(x.inc,"")}${col(x.out,"out")}</span><span>${esc(mnyMName(x.m))}</span></button>`).join("");
  return `<p class="an-lead" aria-live="polite">${at<0?"هذا الشهر":esc(mnyMName(r.m,"long"))}: <i class="an-key"></i>الداخل <b>${mnyFmt(r.inc)}</b>
    <i class="an-key out"></i>الخارج <b>${mnyFmt(r.out)}</b></p><div class="an-money-cols">${cols}</div>`}

function anHabits(){
  if(arrived.routine!==true)return weekWait("routine");
  if(!routineItems.length)return anEmpty("لا توجد عادات. يمكنك إضافتها من الإعدادات.");
  const long=anHabitDays(),two=anDays(long).reverse();
  return routineItems.map(it=>{const n=two.filter(d=>hbDone(d,it.id)).length;
    return `<div class="an-hab"><span class="an-nm" dir="auto">${esc(it.t)}</span><b>${n} من ${long}</b>
      <span class="an-dots" aria-hidden="true">${two.map(d=>`<i class="${hbDone(d,it.id)?"on":""}" title="${esc(fmtShort(d))}: ${hbDone(d,it.id)?"تم":"لم يتم"}"></i>`).join("")}</span></div>`}).join("")+
    `<div class="an-axis"><span>${esc(fmtShort(two[0]))}</span><span>اليوم</span></div>`}

// one page, two tabs: the week (28_render.js) and the last 30 days
function analyticsPage(){
  const tab=(k,n)=>`<button type="button" class="chip" data-antab="${esc(k)}" aria-pressed="${anTab===k}">${n}</button>`;
  if(anTab==="report"&&!dsOn())anTab="month";/* the sheet was switched off under it */
  return `<div class="an-top"><div class="chips an-tabs" role="group" aria-label="المدة">${tab("week","الأسبوع")}${tab("month","30 يومًا")}${dsOn()?tab("report","تقرير الشهر"):""}</div>${dsOn()&&dsLoaded?`<button type="button" class="btn an-day-sheet" data-dsopen="1">فتح الشيت اليومي</button>`:""}</div>`+(anTab==="week"?weekView():anTab==="report"?monthReport():analyticsView())}
document.addEventListener("click",e=>{const el=e.target.closest("[data-antab]");if(!el)return;anTab=el.dataset.antab;render();
  const again=document.querySelector(`#view [data-antab="${anTab}"]`);if(again)again.focus({preventScroll:true})});
function analyticsView(){
  const days=anDays(30),per={};
  doneLeaves().forEach(t=>{per[t.doneDate]=(per[t.doneDate]||0)+1});
  return `<div class="an">${anStats(days,per)}
    ${arrived.tasks===true?anCard("insights","نظرة أوسع","آخر 30 يومًا",insightsList()):""}
    ${anCard("days","المهام المنجزة يومًا بيوم","آخر 30 يومًا",anTrend(days,per))}
    ${anCard("areas","ساعات التركيز حسب القسم","آخر 30 يومًا",anAreas(days))}
    ${dsOn()&&(!dsLoaded||Object.keys(dsDocs).some(d=>anSlept(d)>0))?anCard("sleep","النوم والإنجاز","آخر 30 يومًا",anSleep()):""}
    ${mnyOn?anCard("money","المالية","آخر 6 أشهر، بالجنيه",anMoney()):""}
    ${anCard("habits","العادات",anHabitDays()<14?`عدد الأيام: ${anHabitDays()}`:"آخر 14 يومًا",anHabits())}</div>`}
