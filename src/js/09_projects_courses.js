const lessonTask=(tid,cid,lid)=>{const all=tasks.filter(x=>x.lessonOf===tid&&x.lesson===cid+"|"+lid);return all.find(x=>x.status!=="done")||all[0]||null};
function lesTodayBtn(t,ch,l){const lt=lessonTask(t.id,ch.id,l.id);const on=!!lt&&lt.status!=="done"&&!!lt.planDate&&lt.planDate<=today();
  return `<button type="button" class="c-today ${on?"on":""}" data-lestoday="${t.id}|${ch.id}|${l.id}" aria-pressed="${on}" aria-label="${esc(l.t)}: ${on?"شيله من النهارده":"حطه النهارده"}">${on?"✓ النهارده":"+ النهارده"}</button>`}
async function lessonToToday(tid,cid,lid){const c=tasks.find(x=>x.id===tid);if(!c||!c.course)return;
  const ch=c.course.chapters.find(h=>h.id===cid),l=ch&&ch.lessons.find(y=>y.id===lid);if(!l)return;
  const lt=lessonTask(tid,cid,lid);
  if(lt&&lt.status!=="done"){const on=lt.planDate&&lt.planDate<=today();await write(lt.id,{planDate:on?"":today()});render();toast(on?"اتشال من النهارده":"اتحط في النهارده");return}
  if(lt){await applyDone(lt,false,{closeNote:""});await write(lt.id,{planDate:today()});render();toast("اتحط في النهارده");return}
  await write("t"+sid(),{title:l.t,area:c.area,kind:c.kind||"",pri:c.pri||"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null,lessonOf:tid,lesson:cid+"|"+lid},true);
  render();toast("اتحط في النهارده")}
async function lessonSync(t,done){const c=tasks.find(x=>x.id===t.lessonOf);if(!c||!c.course||!t.lesson)return;const [cid,lid]=t.lesson.split("|");
  const cc=JSON.parse(JSON.stringify(c.course));const l=((cc.chapters.find(h=>h.id===cid)||{}).lessons||[]).find(y=>y.id===lid);if(!l||l.done===done)return;
  l.done=done;l.doneDate=done?today():null;await write(c.id,{course:cc})}
document.addEventListener("click",async e=>{const b=e.target.closest("[data-lestoday]");if(!b)return;e.stopPropagation();const [tid,cid,lid]=b.dataset.lestoday.split("|");await lessonToToday(tid,cid,lid)});

let projId="";
NI.projects='<svg viewBox="0 0 24 24"><rect x="3.5" y="4" width="17" height="6" rx="2"/><rect x="3.5" y="14" width="17" height="6" rx="2"/><path d="M7 7h5M7 17h8"/></svg>';
const projItems=()=>tasks.filter(t=>isOpen(t)&&isLong(t));
function projProg(t){if(t.book){const b=t.book;return {d:Math.min(b.page||0,b.total||0),n:b.total||0,next:"",unit:"صفحة"}}if(t.course){const [d,n]=courseCount(t.course);const nx=courseNext(t.course);return {d,n,next:nx?nx.l.t:"",unit:"درس"}}
  const s=subsOf(t.id);const open=sortTasks(s.filter(x=>x.status!=="done"));return {d:s.length-open.length,n:s.length,next:open[0]?open[0].title:"",unit:""}}
function projectsView(){const all=projItems();const pj=all.filter(t=>!t.course&&!t.book),cs=all.filter(t=>t.course),bk=all.filter(t=>t.book);
  const grp=(title,list,form,ph)=>`<section class="section pj-sec"><h2><span class="h-t">${title}</span><small>${list.length}</small></h2>
    <div class="pj-list">${list.map(projBlock).join("")||`<div class="empty">لسه مفيش.</div>`}</div>
    <form class="inline pj-add" data-pjadd="${form}"><input maxlength="160" placeholder="${ph}" aria-label="${ph}"><button class="btn" type="submit">أضف</button></form></section>`;
  const lrn=folded.has("pjo:learn");
  return grp("مشاريع",pj,"proj","مشروع جديد")+`<section class="section pj-learn ${lrn?"":"folded"}"><h2><button type="button" class="fold" data-fold="pjo:learn" aria-expanded="${lrn}">${ARR}<span class="h-t">كورسات وكتب</span></button><small>${cs.length+bk.length}</small></h2>${lrn?"":`<div class="pj-lhint">الكورسات والكتب بتظهر في قسمها كمان. افتح هنا عشان تضيف كورس أو كتاب.</div>`}</section>`+(lrn?grp("كورسات",cs,"course","كورس جديد")+
    `<section class="section pj-sec"><h2><span class="h-t">كتب</span><small>${bk.length}</small></h2>
    <div class="pj-list">${bk.map(projBlock).join("")||`<div class="empty">لسه مفيش. ضيف الكتاب اللي بتقراه وعدد صفحاته.</div>`}</div>
    <form class="inline pj-add bk-add" data-bkadd="1"><input id="bk-title" maxlength="160" placeholder="كتاب جديد" aria-label="اسم الكتاب"><input id="bk-total" type="number" min="1" max="5000" placeholder="كام صفحة" aria-label="عدد الصفحات"><button class="btn" type="submit">أضف</button></form></section>`:"")}
function projectView(){const t=tasks.find(x=>x.id===projId);if(!t)return `<div class="empty big-empty">المشروع ده مش موجود. <button type="button" class="h-link" data-nav="proj">ارجع للمشاريع</button></div>`;
  const p=projProg(t);const pct=p.n?Math.round(p.d/p.n*100):0;
  let nextBtn="";
  if(t.course){const nx=courseNext(t.course);if(nx){const ch=t.course.chapters.find(h=>h.lessons.includes(nx.l));nextBtn=lesTodayBtn(t,ch,nx.l)}}
  else{const nx=sortTasks(subsOf(t.id).filter(x=>x.status!=="done"))[0];if(nx){const on=nx.planDate&&nx.planDate<=today();nextBtn=`<button type="button" class="c-today ${on?"on":""}" data-plan="${nx.id}" aria-pressed="${!!on}">${on?"✓ النهارده":"+ النهارده"}</button>`}}
  const subs=subsOf(t.id),open=sortTasks(subs.filter(x=>x.status!=="done")),done=subs.filter(x=>x.status==="done");
  return `<button type="button" class="h-link pj-back" data-nav="proj">‹ المشاريع</button>
    <section class="section pj-head"><div class="pj-meta"><span>${esc(AREA[t.area]||"")}${t.client?" · "+esc(t.client):""}</span>${p.n?`<span class="pj-n">${p.d} من ${p.n}${p.unit?" "+p.unit:""}</span>`:""}</div>
      ${p.n?`<span class="pj-bar big"><i style="width:${pct}%"></i></span>`:""}
      ${p.next?`<div class="pj-nx"><span>الجاي: <b>${esc(p.next)}</b></span>${nextBtn}</div>`:""}
      ${pjMetaBlock(t)}
      ${t.notes?`<div class="pj-notes" dir="auto">${esc(t.notes)}</div>`:""}
      <div class="pj-acts"><button type="button" class="h-link" data-edit="${t.id}">${t.notes?"عدّل الهدف والتفاصيل":"اكتب الهدف والتفاصيل"}</button></div></section>
    ${t.book?bookBlock(t):t.course?`<section class="section pj-course">${courseBlock2(t)}</section>`
      :`<section class="section"><h2><span class="h-t">الخطوات</span><small>${open.length}</small></h2>${open.map(s=>row(s,{timer:true,inProj:true})).join("")||`<div class="empty">ضيف أول خطوة تحت.</div>`}
        <form class="inline pj-add" data-addsub="${t.id}"><input id="addsub-${t.id}" maxlength="160" placeholder="خطوة جديدة" aria-label="خطوة جديدة"><button class="btn" type="submit">أضف</button></form></section>
        ${done.length?foldSection("pj:done:"+t.id,`<span class="h-t">خلصوا</span>`,done,{showPlan:false,inProj:true},""):""}`}`}
document.addEventListener("submit",async e=>{const f=e.target.closest("[data-pjadd]");if(!f)return;e.preventDefault();e.stopPropagation();
  const inp=f.querySelector("input"),title=inp.value.trim();if(!title)return;const course=f.dataset.pjadd==="course";const id="t"+sid();
  await write(id,{title,area:course?"study":"side",kind:"",pri:"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,...(course?{course:{chapters:[]}}:{long:true})},true);
  goView("project:"+id)},true);

function paintDoneSum(){pkSync();const v=$("#f-done").value,s=$("#done-sum");if(s)s.textContent=!v?"—":v===today()?"النهارده":fmtDay(v)}
document.addEventListener("input",e=>{if(e.target.id==="f-done")paintDoneSum()});
function pmFix(date,time){if(!date||!time)return time;const [h,mi]=time.split(":").map(Number);
  if(h>=1&&h<12){const at=meetAt({date,time}),now=Date.now();if(at<now&&at+12*3600e3>now)return String(h+12).padStart(2,"0")+":"+String(mi).padStart(2,"0")}
  return time}
NI.search='<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>';
/* chapters and lessons of a course */
const courseCount=c=>{let d=0,n=0;(c&&c.chapters||[]).forEach(ch=>(ch.lessons||[]).forEach(l=>{n++;if(l.done)d++}));return [d,n]};
async function setCourse(id,fn){const t=tasks.find(x=>x.id===id);if(!t||!t.course)return;const c=JSON.parse(JSON.stringify(t.course));fn(c);await write(id,{course:c});render()}
document.addEventListener("click",async e=>{
  const l=e.target.closest("[data-les]");if(l){const [tid,cid,lid]=l.dataset.les.split("|");
    const lt=lessonTask(tid,cid,lid);
    await setCourse(tid,c=>{const x=c.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);x.done=!x.done;x.doneDate=x.done?today():null});
    {const c=tasks.find(x=>x.id===tid);const x=c&&c.course.chapters.find(h=>h.id===cid).lessons.find(y=>y.id===lid);
     if(lt&&x&&x.done&&lt.status!=="done"){await applyDone(lt,true);render()}
     else if(lt&&x&&!x.done&&lt.status==="done"){await applyDone(lt,false,{closeNote:""});render()}}return}
  const a=e.target.closest("[data-lesadd]");if(a){const [tid,cid]=a.dataset.lesadd.split("|");
    await setCourse(tid,c=>{const h=c.chapters.find(x=>x.id===cid);h.lessons.push({id:"l"+sid(),t:"درس "+(h.lessons.length+1),done:false,doneDate:null})});return}
  const dl=e.target.closest("[data-chdel]");if(dl){if(dl.dataset.sure!=="1"){dl.dataset.sure="1";dl.textContent="متأكد؟";setTimeout(()=>{dl.dataset.sure="";dl.textContent="امسح"},2500);return}
    const [tid,cid]=dl.dataset.chdel.split("|");await setCourse(tid,c=>{c.chapters=c.chapters.filter(x=>x.id!==cid)});return}
});
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset||!f.dataset.chadd)return;e.preventDefault();const id=f.dataset.chadd;
  const t=tasks.find(x=>x.id===id);const name=$("#chname-"+id).value.trim()||("الفصل "+(((t.course||{}).chapters||[]).length+1));const n=parseInt($("#chn-"+id).value,10);
  if(!(n>=1&&n<=200)){toast("اكتب عدد الدروس");$("#chn-"+id).focus();return}
  await setCourse(id,c=>{c.chapters.push({id:"ch"+sid(),t:name,lessons:[...Array(n)].map((_,i)=>({id:"l"+sid()+i,t:"درس "+(i+1),done:false,doneDate:null}))})});
  const el=$("#chname-"+id);if(el)el.focus()});
