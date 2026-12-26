// the analytics page (#56): charts from what is already in the notebook, worked out here, nothing sent anywhere
// functions only: the first draw can come before this file has run
function anDays(n){return [...Array(n)].map((_,i)=>plusDays(-i))}
function anNum(n){return (Math.round(n*10)/10).toLocaleString("ar-EG-u-nu-latn")}
function anCard(key,title,note,body){
  return `<section class="section an-card" data-an="${esc(key)}"><h2>${esc(title)}${note?`<small>${esc(note)}</small>`:""}</h2><div class="an-body">${body}</div></section>`}
function anStat(key,label,value){return `<div class="an-stat" data-an="${esc(key)}"><b>${value}</b><span>${esc(label)}</span></div>`}
function anEmpty(text){return `<div class="empty">${esc(text)}</div>`}
// one row of a sideways bar chart: the number is written beside the bar, so the bar is never the only sign
function anBar(name,value,max,fmt=anNum){
  return `<div class="an-row"><span class="an-nm" dir="auto">${esc(name)}</span><span class="an-track"><i style="width:${max?value/max*100:0}%"></i></span><b>${fmt(value)}</b></div>`}

function anStats(days,per){
  const cells=[];
  if(arrived.tasks===true){
    cells.push(anStat("done","مهام منجزة، آخر 30 يومًا",anNum(days.reduce((a,d)=>a+(per[d]||0),0))));
    if(evOn()&&evCfg.since)cells.push(anStat("late","مؤجلة 3 مرات أو أكثر",anNum(tasks.filter(t=>isOpen(t)&&evCount(t)>=3).length)));
  }
  if(arrived.focus===true)cells.push(anStat("focus","ساعات التركيز، آخر 30 يومًا",anNum(sumMin(sessions.filter(s=>days.includes(s.date)))/60)));
  if(arrived.routine===true&&routineItems.length){
    const two=anDays(14),n=routineItems.reduce((a,it)=>a+two.filter(d=>hbDone(d,it.id)).length,0);
    cells.push(anStat("adherence","التزام العادات (14 يومًا)",anNum(Math.round(n/(routineItems.length*14)*100))+"%"));
  }
  return cells.length?`<div class="an-stats">${cells.join("")}</div>`:""}

function anWeeks(per){
  if(arrived.tasks!==true)return weekWait("tasks");
  // four weeks of seven days, the oldest first; the last one ends today
  const weeks=[3,2,1,0].map(w=>({w,n:[...Array(7)].reduce((a,_,i)=>a+(per[plusDays(-(w*7+i))]||0),0)}));
  const max=Math.max(...weeks.map(x=>x.n));
  if(!max)return anEmpty("لا توجد مهام منجزة في آخر 4 أسابيع.");
  return `<div class="an-cols">${weeks.map(x=>`<div class="an-week"><b>${anNum(x.n)}</b><i style="height:${x.n/max*90}px"></i>
    <span>${x.w?"قبل "+(x.w===1?"أسبوع":x.w===2?"أسبوعين":x.w+" أسابيع"):"هذا الأسبوع"}</span></div>`).join("")}</div>`}

function anAreas(days){
  if(arrived.focus!==true)return weekWait("focus");
  const list=sessions.filter(s=>days.includes(s.date)),known=new Set(AREAS.map(a=>a[0]));
  const rows=AREAS.map(([k,n])=>[n,sumMin(list.filter(s=>s.area===k))/60]);
  // a timer with no task, or a section that was removed: still part of the total above
  rows.push(["بدون قسم",sumMin(list.filter(s=>!known.has(s.area)))/60]);
  const shown=rows.filter(r=>r[1]>0).sort((a,b)=>b[1]-a[1]);
  if(!shown.length)return anEmpty("لا يوجد وقت تركيز مسجل في آخر 30 يومًا.");
  return shown.map(r=>anBar(r[0],r[1],shown[0][1])).join("")}

// minutes slept: the calendar's own count (broken nights), else from bed to waking
function anSlept(d){const s=(dsDocs[d]||{}).sleep||{};return +s.min||slSpan(s.from,s.to)}
// done tasks on days of short, middle and long sleep; a group is shown only from 3 days up.
// A sheet's day starts at 06:00, so tasks are counted by dsDoneDay, and the day still running is left out
function anSleep(){
  if(!dsLoaded)return weekWait("daysheet");
  if(arrived.tasks!==true)return weekWait("tasks");
  const per={};doneLeaves().forEach(t=>{const d=dsDoneDay(t);per[d]=(per[d]||0)+1});
  const now=evWd(),days=[...Array(30)].map((_,i)=>evAdd(now,-i-1));
  const groups=[["أقل من 6 ساعات",0,360],["من 6 إلى 7 ساعات",360,420],["7 ساعات أو أكثر",420,1441]];
  const rows=groups.map(([n,a,b])=>{const ds=days.filter(d=>{const m=anSlept(d);return m>0&&m>=a&&m<b});
    return [n,ds.length,ds.reduce((x,d)=>x+(per[d]||0),0)/(ds.length||1)]}).filter(r=>r[1]>=3);
  if(rows.length<2)return anEmpty("تظهر المقارنة بعد تسجيل النوم لأيام أكثر.");
  const max=Math.max(...rows.map(r=>r[2]));
  return rows.map(r=>anBar(r[0],r[2],max)).join("")+`<small class="an-note">متوسط المهام المنجزة في اليوم. هذا ارتباط فقط، وليس سببًا.</small>`}

function anMoney(){
  if(arrived.moneymonths!==true&&!Object.keys(mnyM).length)return weekWait("moneymonths");
  const now=today().slice(0,7);
  const rows=[2,1,0].map(i=>{const m=mnyShift(now,-i);return {m,inc:mnyIncome(m).paid,out:mnyExpense(m).paid}});
  const max=Math.max(...rows.map(r=>Math.max(r.inc,r.out)));
  if(!max)return anEmpty("لا توجد مبالغ مدفوعة في آخر 3 أشهر.");
  return rows.map(r=>`<h3 class="an-m">${esc(mnyMName(r.m,"long"))}</h3>${anBar("الداخل",r.inc,max,mnyFmt)}<div class="an-out">${anBar("الخارج",r.out,max,mnyFmt)}</div>`).join("")}

function anHabits(){
  if(arrived.routine!==true)return weekWait("routine");
  if(!routineItems.length)return anEmpty("لا توجد عادات. يمكنك إضافتها من الإعدادات.");
  const two=anDays(14).reverse();
  return routineItems.map(it=>{const n=two.filter(d=>hbDone(d,it.id)).length;
    return `<div class="an-hab"><span class="an-nm" dir="auto">${esc(it.t)}</span>
      <span class="an-dots" aria-hidden="true">${two.map(d=>`<i class="${hbDone(d,it.id)?"on":""}"></i>`).join("")}</span><b>${n} من 14</b></div>`}).join("")}

function analyticsView(){
  const days=anDays(30),per={};
  doneLeaves().forEach(t=>{per[t.doneDate]=(per[t.doneDate]||0)+1});
  return `<div class="an">${anStats(days,per)}
    ${anCard("weeks","المهام المنجزة كل أسبوع","",anWeeks(per))}
    ${anCard("areas","ساعات التركيز حسب القسم","آخر 30 يومًا",anAreas(days))}
    ${dsOn()&&(!dsLoaded||Object.keys(dsDocs).some(d=>anSlept(d)>0))?anCard("sleep","النوم والإنجاز","آخر 30 يومًا",anSleep()):""}
    ${mnyOn?anCard("money","المالية","المدفوع، بالجنيه",anMoney()):""}
    ${anCard("habits","العادات","آخر 14 يومًا",anHabits())}</div>`}
