// the analytics page (#56): charts from what is already in the notebook, worked out here, nothing sent anywhere
// functions only: the first draw can come before this file has run
function anDays(n){return [...Array(n)].map((_,i)=>plusDays(-i))}
function anNum(n){return (Math.round(n*10)/10).toLocaleString("ar-EG-u-nu-latn")}
function anCard(key,title,note,body){
  return `<section class="an-card an-${esc(key)}" data-an="${esc(key)}"><h2>${esc(title)}${note?`<small>${esc(note)}</small>`:""}</h2><div class="an-body">${body}</div></section>`}
// prev: the same count in the 30 days before; said only when there is something to compare with
function anStat(key,label,value,now,prev,spark=""){
  const d=prev?Math.round((now-prev)/prev*100):null;
  const delta=d===null?"":`<small class="an-delta">${d>0?"▲ +":d<0?"▼ ":""}${anNum(d)}% عن الشهر السابق</small>`;
  return `<div class="an-stat" data-an="${esc(key)}"><span>${esc(label)}</span><b>${value}</b>${delta}${spark}</div>`}
// a small line with no axis; the newest day is on the left, as the page reads
function anPoints(list,w,h){
  const max=Math.max(1,...list),n=list.length-1;
  return list.map((v,i)=>`${(w-i*w/n).toFixed(1)},${(h-3-v/max*(h-8)).toFixed(1)}`).reverse().join(" ")}
function anSpark(list){
  return `<svg class="an-spark" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><polyline points="${anPoints(list,100,28)}"/></svg>`}
function anEmpty(text){return `<div class="empty">${esc(text)}</div>`}
// one row of a sideways bar chart: the number is written beside the bar, so the bar is never the only sign
function anBar(name,value,max,fmt=anNum){
  return `<div class="an-row"><span class="an-nm" dir="auto">${esc(name)}</span><span class="an-track"><i style="width:${max?value/max*100:0}%"></i></span><b>${fmt(value)}</b></div>`}

function anStats(days,per){
  const cells=[],before=days.map((_,i)=>plusDays(-(i+30)));
  if(arrived.tasks===true){
    const now=days.reduce((a,d)=>a+(per[d]||0),0);
    cells.push(anStat("done","مهام منجزة، آخر 30 يومًا",anNum(now),now,before.reduce((a,d)=>a+(per[d]||0),0),anSpark(days.map(d=>per[d]||0))));
    if(evOn()&&evCfg.since)cells.push(anStat("late","مؤجلة 3 مرات أو أكثر",anNum(tasks.filter(t=>isOpen(t)&&evCount(t)>=3).length)));
  }
  if(arrived.focus===true){
    const min=list=>sumMin(sessions.filter(s=>list.includes(s.date)));
    cells.push(anStat("focus","ساعات التركيز، آخر 30 يومًا",anNum(min(days)/60),min(days),min(before),anSpark(days.map(d=>min([d])))));
  }
  if(arrived.routine===true&&routineItems.length){
    const two=anDays(14),n=routineItems.reduce((a,it)=>a+two.filter(d=>hbDone(d,it.id)).length,0),p=Math.round(n/(routineItems.length*14)*100);
    cells.push(anStat("adherence","التزام العادات (14 يومًا)",anNum(p)+"%",0,0,`<span class="an-meter"><i style="width:${p}%"></i></span>`));
  }
  return cells.length?`<div class="an-stats">${cells.join("")}</div>`:""}

// done tasks, day by day: the area under the line, the busiest day named, and each day says its number on hover
function anTrend(days,per){
  if(arrived.tasks!==true)return weekWait("tasks");
  const list=days.map(d=>per[d]||0),max=Math.max(...list);
  if(!max)return anEmpty("لا توجد مهام منجزة في آخر 30 يومًا.");
  const pts=anPoints(list,600,160),best=days[list.indexOf(max)];
  return `<p class="an-lead">أفضل يوم: <b>${esc(fmtShort(best))}</b> (${anNum(max)})، والمتوسط ${anNum(list.reduce((a,v)=>a+v,0)/30)} في اليوم.</p>
    <div class="an-plot"><svg viewBox="0 0 600 160" preserveAspectRatio="none" role="img" aria-label="المهام المنجزة يوميًا في آخر 30 يومًا، أعلى يوم ${anNum(max)}">
      <path class="an-grid" d="M0 5H600M0 81H600M0 157H600"/><polygon class="an-area" points="0,160 ${pts} 600,160"/><polyline class="an-line" points="${pts}"/></svg>
    <div class="an-hits">${days.map((d,i)=>`<i class="an-day" title="${esc(fmtShort(d))}: ${anNum(list[i])}"></i>`).join("")}</div></div>
    <div class="an-axis"><span>${esc(fmtShort(days[29]))}</span><span>${esc(fmtShort(days[15]))}</span><span>اليوم</span></div>`}

function anAreas(days){
  if(arrived.focus!==true)return weekWait("focus");
  const list=sessions.filter(s=>days.includes(s.date)),known=new Set(AREAS.map(a=>a[0]));
  const rows=AREAS.map(([k,n],i)=>[n,sumMin(list.filter(s=>s.area===k))/60,`var(--ct-s-${i%5+1})`]);
  // a timer with no task, or a section that was removed: still part of the total above
  rows.push(["بدون قسم",sumMin(list.filter(s=>!known.has(s.area)))/60,"var(--ct-s-0)"]);
  const shown=rows.filter(r=>r[1]>0).sort((a,b)=>b[1]-a[1]),total=shown.reduce((a,r)=>a+r[1],0);
  if(!total)return anEmpty("لا يوجد وقت تركيز مسجل في آخر 30 يومًا.");
  let at=0;
  const arcs=shown.map(r=>{const len=r[1]/total*100,gap=shown.length>1?Math.min(1,len/2):0,off=-at;at+=len;
    return `<circle class="an-arc" r="42" cx="60" cy="60" pathLength="100" style="stroke:${r[2]}" stroke-dasharray="${len-gap} ${100-len+gap}" stroke-dashoffset="${off}"/>`}).join("");
  return `<div class="an-donut"><div class="an-ring"><svg viewBox="0 0 120 120" aria-hidden="true">${arcs}</svg><span><b>${anNum(total)}</b>ساعة</span></div>
    <ul>${shown.map(r=>`<li><i style="background:${r[2]}"></i><span dir="auto">${esc(r[0])}</span><b>${anNum(r[1])}</b></li>`).join("")}</ul></div>`}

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
  const rows=[5,4,3,2,1,0].map(i=>{const m=mnyShift(now,-i);return {m,inc:mnyIncome(m).paid,out:mnyExpense(m).paid}});
  const max=Math.max(...rows.map(r=>Math.max(r.inc,r.out)));
  if(!max)return anEmpty("لا توجد مبالغ مدفوعة في آخر 6 أشهر.");
  const last=rows[5];
  const col=(v,cls,label)=>`<i class="an-col ${cls}" style="height:${v/max*100}%" title="${label}: ${mnyFmt(v)}"></i>`;
  return `<p class="an-lead">هذا الشهر: <i class="an-key"></i>الداخل <b>${mnyFmt(last.inc)}</b> <i class="an-key out"></i>الخارج <b>${mnyFmt(last.out)}</b></p>
    <div class="an-money-cols">${rows.map(r=>`<div><span class="an-pair">${col(r.inc,"","الداخل")}${col(r.out,"out","الخارج")}</span><span>${esc(mnyMName(r.m))}</span></div>`).join("")}</div>
    <table class="sr-only"><caption>المالية بالشهر</caption>${rows.map(r=>`<tr><th>${esc(mnyMName(r.m,"long"))}</th><td>الداخل ${mnyFmt(r.inc)}</td><td>الخارج ${mnyFmt(r.out)}</td></tr>`).join("")}</table>`}

function anHabits(){
  if(arrived.routine!==true)return weekWait("routine");
  if(!routineItems.length)return anEmpty("لا توجد عادات. يمكنك إضافتها من الإعدادات.");
  const two=anDays(14).reverse();
  return routineItems.map(it=>{const n=two.filter(d=>hbDone(d,it.id)).length;
    return `<div class="an-hab"><span class="an-nm" dir="auto">${esc(it.t)}</span><b>${n} من 14</b>
      <span class="an-dots" aria-hidden="true">${two.map(d=>`<i class="${hbDone(d,it.id)?"on":""}" title="${esc(fmtShort(d))}"></i>`).join("")}</span></div>`}).join("")}

function analyticsView(){
  const days=anDays(30),per={};
  doneLeaves().forEach(t=>{per[t.doneDate]=(per[t.doneDate]||0)+1});
  return `<div class="an">${anStats(days,per)}
    ${anCard("days","المهام المنجزة يومًا بيوم","آخر 30 يومًا",anTrend(days,per))}
    ${anCard("areas","ساعات التركيز حسب القسم","آخر 30 يومًا",anAreas(days))}
    ${dsOn()&&(!dsLoaded||Object.keys(dsDocs).some(d=>anSlept(d)>0))?anCard("sleep","النوم والإنجاز","آخر 30 يومًا",anSleep()):""}
    ${mnyOn?anCard("money","المالية","آخر 6 أشهر، بالجنيه",anMoney()):""}
    ${anCard("habits","العادات","آخر 14 يومًا",anHabits())}</div>`}
