function section(title,list,opts,emptyMsg){
  return `<section class="section"><h2>${title}<small>${list.length}</small></h2>${list.length?listRows("s:"+title,list,opts):`<div class="empty">${emptyMsg}</div>`}</section>`;
}

function render(){
  const ae=focusEl(),inPk=!!pkI;const keepId=ae&&ae.id&&ae.closest&&ae.closest("#view")&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.tagName==="SELECT")?ae.id:null;const keepVal=keepId?ae.value:"";const kSel=keepId&&ae.tagName!=="SELECT"&&typeof ae.selectionStart==="number"?[ae.selectionStart,ae.selectionEnd,ae.scrollTop]:null;
  const sKey=!keepId&&view==="settings"&&ae&&ae.closest&&ae.closest("#view")?(ae.dataset.lookSet?`[data-look-set="${ae.dataset.lookSet}"]`:ae.dataset.themeSet?`[data-theme-set="${ae.dataset.themeSet}"]`:ae.dataset.setsec?`[data-setsec="${ae.dataset.setsec}"]`:ae.dataset.setgo?`[data-setgo="${ae.dataset.setgo}"]`:""):"";
  renderInner();try{paintShell()}catch(_){}
  if(view!=="settings")setPick="";else if(sKey){const el=document.querySelector(sKey);if(el)el.focus({preventScroll:true})}
  if(keepId){const el=document.getElementById(keepId);if(el){el.value=keepVal;if(inPk)pkSync();else el.focus();if(kSel&&!inPk)try{el.setSelectionRange(kSel[0],kSel[1]);el.scrollTop=kSel[2]}catch(_){}}}
}
function renderInner(){
  $("#today-label").textContent=fmtDay(today());
  const todayList=tasks.filter(inToday);
  const doneToday=tasks.filter(t=>t.status==="done"&&t.doneDate===today());
  {const dn=doneToday.filter(t=>!subsOf(t.id).length).length,tot=dn+todayList.length;
   $("#counts").innerHTML=tot?`<div class="dprog ${!todayList.length?"all":""}" role="img" aria-label="خلص ${dn} من ${tot} النهارده"><span class="dp-t">${!todayList.length?"خلصت يومك كله":`خلصت <b>${dn}</b> من ${tot}`}</span><span class="dp-bar"><i style="transform:scaleX(${Math.round(dn/tot*100)/100})"></i></span></div>`:"";
   if(view==="today"){const pr=notes.filter(n=>n.by==="claude"&&!n.resolved).length;
     $("#counts").innerHTML+=`<div class="ts-act">${pr?`<button type="button" class="hint-chip" data-goto="notes">نوتس (${pr})</button>`:""}<button type="button" class="h-link paper-l" data-paper="1">انسخ للورقة</button></div>`}}
  $("#chips").hidden=view!=="all";const tb=document.querySelector(".wrap>.bar");if(tb)tb.hidden=ghScreen||view!=="all";
  const v=$("#view");
  if(!loaded||ghScreen){return}
  if(view==="today"){
    v.innerHTML=todayView(todayList,doneToday);
  }else if(view==="all"){
    const open=tasks.filter(isOpen);
    const areas=areaFilter?[areaFilter]:AREAS.map(a=>a[0]);
    v.innerHTML=quickAdd2()+wtStrip()+areas.map(a=>{let l=sortTasks(open.filter(t=>t.area===a&&isTop(t)));if(areaFilter&&a==="work")l=wtFilter(l);return areaFilter?section(esc(AREA[a]),l,{noArea:true},"مفيش تسكات مفتوحة هنا."):foldSection(a,esc(AREA[a]),l,{noArea:true},"مفيش تسكات مفتوحة هنا.")}).join("");
  }else if(view==="personal"){
    const open=tasks.filter(t=>isOpen(t)&&isTop(t));
    const since=ymd(new Date(Date.now()-6*864e5));
    const recent=tasks.filter(t=>PERSONAL.has(t.area)&&t.status==="done"&&t.doneDate>=since).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0));
    v.innerHTML=section("شخصي",sortTasks(open.filter(t=>t.area==="personal")),{},"مفيش حاجة مفتوحة. اضغط «+ تاسك جديد» واختار «شخصي».")+
      (recent.length?section("خلص الأسبوع ده",recent,{showPlan:false},""):"");
  }else if(view==="projects"){
    const areaOpts=AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");
    const list=projects.slice().sort((a,b)=>(a.createdAt||0)-(b.createdAt||0));
    v.innerHTML=(list.length?list.map(projCard).join(""):`<div class="empty" style="padding-top:16px">مفيش مشاريع لسه. المشروع هو أي حاجة ليها خطوات ونسبة تقدم، زي الموقع أو دراسة البهارات.</div>`)+
      `<form class="proj" id="new-proj"><div class="proj-head"><h3>مشروع جديد</h3></div>
        <div class="inline"><input id="np-name" placeholder="اسم المشروع" maxlength="60" required><select id="np-area" class="btn" style="padding:7px 8px">${areaOpts}</select></div>
        <div class="inline"><input id="np-goal" placeholder="الهدف في سطر (اختياري)" maxlength="160"><button class="btn primary" type="submit">أضف</button></div></form>`;
  }else if(view==="notes"){v.innerHTML=notesTabs()+(notesMode==="journal"?journalView():notesMode==="files"?filesView():notesView3());if(notesMode==="journal")jAfter();else if(notesMode==="notes")kAfter();
  }else if(view==="notes-old"){
    const areaOpts=`<option value="">بدون قسم</option>`+AREAS.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");
    const rev=notes.filter(n=>n.review&&!n.resolved).sort((a,b)=>(b.createdAt||0)-(a.createdAt||0));
    const rest=notes.filter(n=>!(n.review&&!n.resolved)).sort((a,b)=>(b.createdAt||0)-(a.createdAt||0)).slice(0,80);
    const card=n=>`<article class="note-card ${n.review&&!n.resolved?"review":""}">
      <div class="note-top"><span class="by ${n.by==="claude"?"claude":""}">${n.by==="claude"?"كلود":"أنا"}</span><span>${esc(fmtShort(n.d||""))}</span>${n.area?`<span>${esc(AREA[n.area]||"")}</span>`:""}${n.review&&!n.resolved?`<span style="color:var(--yellow)">محتاج مراجعة</span>`:""}${n.resolved?`<span>${n.taskId?"اتحولت لتاسك":"اتراجع"}</span>`:""}</div>
      <div class="note-text">${esc(n.text)}</div>
      <div class="note-actions">
        ${n.review&&!n.resolved?`<button class="mini" type="button" data-nresolve="${n.id}">راجعته</button><button class="mini" type="button" data-ntoday="${n.id}">مراجعة النهارده</button>`:""}
        ${!n.review&&!n.resolved?`<button class="mini" type="button" data-nflag="${n.id}">محتاج مراجعة</button>`:""}
        ${!n.resolved?`<button class="mini" type="button" data-ntask="${n.id}">حوّلها لتاسك</button>`:""}
        <button class="mini danger" type="button" data-ndel="${n.id}">امسح</button></div></article>`;
    v.innerHTML=`<form class="compose" id="note-form">
        <textarea id="n-text" maxlength="2000" placeholder="مثلاً: ذاكرت الـ subnetting بس مش فاهمه كويس، هراجعه تاني" aria-label="نوت جديدة"></textarea>
        <div class="compose-row"><select id="n-area" aria-label="القسم">${areaOpts}</select>
          <label class="note" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="n-review"> محتاج أراجعه بعدين</label>
          <span style="flex:1"></span><button class="btn primary" type="submit">احفظ النوت</button></div>
        <div class="note">كلود بيقرا النوتس دي، وبيكتب هنا هو كمان.</div></form>`+
      (rev.length?`<section class="section"><h2>محتاج مراجعة<small>${rev.length}</small></h2>${rev.map(card).join("")}</section>`:"")+
      `<section class="section"><h2>كل النوتس<small>${rest.length}</small></h2>${rest.length?rest.map(card).join(""):`<div class="empty">لسه مفيش نوتس.</div>`}</section>`;
  }else if(view==="clients"){
    const names=clientNames();
    v.innerHTML=(team.length?"":`<div class="hint tm-hint"><span>بتقسّم الشغل على ناس معاك؟</span><button type="button" class="mini" data-nav="team">اعمل الفريق</button></div>`)+(names.length?clientsList(names):`<div class="empty" style="padding-top:16px">لسه مفيش عملاء. أي تاسك في «شغل» عليه اسم عميل هيظهر هنا، أو ضيف عميل من تحت.</div>`)+
      `<form class="proj" id="new-client"><div class="proj-head"><h2>عميل جديد</h2></div>
        <div class="cl-form"><label style="flex:1 1 160px">الاسم<input id="nc-name" maxlength="60" required></label>
        <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-ncmode="single" aria-pressed="true">بالقطعة</button><button type="button" class="chip" data-ncmode="package" aria-pressed="false">باكدج</button></div>
        <label id="nc-target-wrap" hidden>عدد الفيديوهات<input id="nc-target" type="number" min="1" max="999"></label>
        <button class="btn primary" type="submit">أضف</button></div></form>`;
  }else if(view==="team"){
    v.innerHTML=teamView();
  }else if(view==="proj"){
    v.innerHTML=projectsView();
  }else if(view==="project"){
    v.innerHTML=projectView();
  }else if(view==="upcoming"){
    v.innerHTML=quickAdd2()+upcomingView();
  }else if(view==="content"){
    v.innerHTML=contentView();ctAfter();
  }else if(view==="focus"){
    v.innerHTML=focusView();
  }else if(view==="settings"){
    v.innerHTML=settingsPage();setHere();
  }else if(view==="calendar"){
    v.innerHTML=calSetupView("");
  }else if(view==="money"){
    v.innerHTML=moneyView();
  }else if(view==="countdown"){
    v.innerHTML=countdownView();
  }else if(view==="habits"){
    v.innerHTML=habitsView();
  }else if(view==="week"){
    const since=ymd(new Date(Date.now()-6*864e5));
    const days=[...Array(7)].map((_,i)=>ymd(new Date(Date.now()-i*864e5)));
    const routineRows=routineItems.map(i=>[i.t,days.filter(d=>((routineDays[d]||{}).done||{})[i.id]).length]);
    const done=tasks.filter(t=>t.status==="done"&&t.doneDate&&t.doneDate>=since&&!subsOf(t.id).length);
    const counts=AREAS.map(([k,n])=>{const ds=done.filter(t=>t.area===k);const by={};
      ds.forEach(t=>{const key=k==="work"?(t.client||"من غير عميل"):(kindName(t)||"بدون نوع");by[key]=(by[key]||0)+1});return [k,n,ds.length,by]});
    const max=Math.max(1,...counts.map(c=>c[2]));
    v.innerHTML=goalsBox("week")+(trendMode==="focus"?focusChart(true):trendChart(true))+`<section class="section"><h2>اللي خلص آخر 7 أيام<small>${done.length} تاسك</small></h2>
      <div class="week">${counts.map(([k,n,c,by])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${esc(n)}</span><div class="track"><div class="fill" style="width:${c/max*100}%"></div></div><span>${c}</span></div>${c?`<div class="wby">${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([x,y])=>`<span>${esc(x)} ${y}</span>`).join("")}</div>`:""}`).join("")}</div>
      ${counts.some(c=>!c[2])?`<div class="empty">${counts.filter(c=>!c[2]).map(c=>esc(c[1])).join(" و")}: مخلصش فيه ولا تاسك آخر 7 أيام.</div>`:""}</section>
      <section class="section"><h2>الروتين الثابت<small>آخر 7 أيام</small></h2>
      <div class="week">${routineRows.map(([n,c])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${esc(n)}</span><div class="track"><div class="fill" style="width:${c/7*100}%;background:var(--done)"></div></div><span>${c}/7</span></div>`).join("")}</div></section>`+doneDayView();
  }else{
    const done=tasks.filter(t=>t.status==="done"&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,60);
    v.innerHTML=section("آخر اللي خلص",done,{showPlan:false},"لسه مفيش حاجة خلصت.");
  }
}

function projCard(p){
  const steps=p.steps||[];
  const done=steps.filter(s=>s.done).length;
  const pct=steps.length?Math.round(done/steps.length*100):0;
  const next=steps.find(s=>!s.done);
  const linked=new Set(tasks.filter(t=>isOpen(t)&&t.projectId===p.id&&t.planDate).map(t=>t.stepId));
  const log=(p.log||[]).slice(-3).reverse();
  const olderLog=(p.log||[]).slice(0,-3).reverse();
  const li=l=>`<li><time>${esc(fmtShort(l.d))}</time><span>${esc(l.t)}</span></li>`;
  return `<article class="proj" data-proj="${p.id}">
    <div class="proj-head"><h3>${esc(p.name)}</h3><span class="tag" style="font-size:13px;color:var(--muted)">${esc(AREA[p.area]||"")}</span></div>
    ${p.goal?`<p class="proj-goal">${esc(p.goal)}</p>`:""}
    <div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${done}/${steps.length} · ${pct}%</span></div>
    ${next?`<div class="next"><b>الخطوة الجاية:</b> ${esc(next.t)}</div>`:(steps.length?`<div class="next"><b>خلص كل الخطوات.</b></div>`:"")}
    <ul class="steps">${steps.map(s=>`<li class="step ${s.done?"on":""}">
      <button class="check" type="button" data-step="${p.id}|${s.id}" aria-label="${s.done?"رجّعها":"خلصت"}">${s.done?"✓":""}</button>
      <span class="st">${esc(s.t)}</span>
      ${s.done?"<span></span>":`<button class="mini ${linked.has(s.id)?"on":""}" type="button" data-steptoday="${p.id}|${s.id}">${linked.has(s.id)?"في خطة النهارده":"للنهارده"}</button>`}
      <button class="x" type="button" data-stepdel="${p.id}|${s.id}" aria-label="امسح الخطوة">×</button></li>`).join("")}</ul>
    <form class="inline" data-addstep="${p.id}"><input placeholder="خطوة جديدة" maxlength="160" aria-label="خطوة جديدة"><button class="btn" type="submit">أضف</button></form>
    <div class="lab">سجل التقدم</div>
    ${log.length?`<ul class="log">${log.map(li).join("")}</ul>`:`<div class="note">اكتب سطر كل ما تشتغل عليه: عملت إيه ووقفت فين.</div>`}
    ${olderLog.length?`<details class="more"><summary>أقدم (${olderLog.length})</summary><ul class="log">${olderLog.map(li).join("")}</ul></details>`:""}
    <form class="inline" data-addlog="${p.id}"><input placeholder="النهارده عملت…" maxlength="240" aria-label="سطر تقدم"><button class="btn" type="submit">سجّل</button></form>
    <div class="proj-foot"><span></span><button class="mini danger" type="button" data-projdel="${p.id}">امسح المشروع</button></div>
  </article>`;
}
function clientCard(name){
  const {c,open,done,pkg}=clientStats(name);
  const pct=pkg?Math.min(100,Math.round(pkg.done/pkg.target*100)):0;
  const pkgHtml=pkg?`<div class="prog"><div class="track"><div class="fill" style="width:${pct}%"></div></div><span>${pkg.done} من ${pkg.target}</span></div>
      <div class="next">${pkg.done>=pkg.target?"<b>الباكدج خلصت.</b>":`<b>فاضل ${pkg.target-pkg.done}</b> من الباكدج`}${pkg.since?` · محسوبة من ${esc(fmtDay(pkg.since))}`:""}${open.length?` · ${open.length} مفتوحين دلوقتي`:""}</div>`
    :`<div class="note">بالقطعة: كل تاسك لوحده، من غير باكدج.</div>`;
  const form=clEdit===name?`<form class="cl-form" data-clsave="${esc(name)}">
      <label>عدد الفيديوهات<input id="cl-target" type="number" min="1" max="999" value="${pkg?pkg.target:""}" required></label>
      <label>محسوبة من يوم<input id="cl-since" type="date" value="${esc(pkg?pkg.since:today().slice(0,8)+"01")}"></label>
      <button class="btn primary" type="submit">احفظ</button><button class="btn" type="button" data-clcancel="1">إلغاء</button></form>`:"";
  return `<article class="proj">
    <div class="proj-head"><h2>${esc(name)}</h2><span class="tag" style="font-size:13px;color:var(--muted)">${open.length} مفتوح · ${done.length} خلص</span></div>
    ${pkgHtml}${form}
    <div class="note-actions">${clEdit===name?"":`<button class="mini" type="button" data-clpkg="${esc(name)}">${pkg?"عدّل الباكدج":"حوّله لباكدج"}</button>${pkg?`<button class="mini" type="button" data-cldel="${esc(name)}">حوّله بالقطعة</button>`:""}`}<button class="mini" type="button" data-cladd="${esc(name)}">+ تاسك للعميل ده</button></div>
    ${open.length?`<div class="cl-tasks">${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true})).join("")}</div>`:""}
  </article>`;
}
function trendChips(){return `<span class="chips" style="padding:0">${[["tasks","التسكات"],["focus","وقت التركيز"]].map(([k,n])=>`<button type="button" class="chip" data-trend="${k}" aria-pressed="${trendMode===k}">${n}</button>`).join("")}</span>`}
function trendChart(toggle){
  // a parent that closed because its subtasks closed is not counted twice
  const counted=tasks.filter(t=>t.status==="done"&&t.doneDate&&!subsOf(t.id).length);
  const days=[...Array(14)].map((_,i)=>ymd(new Date(Date.now()-(13-i)*864e5)));
  const per=days.map(d=>counted.filter(t=>t.doneDate===d).length);
  const max=Math.max(1,...per), top=per.lastIndexOf(Math.max(...per));
  const thisWeek=per.slice(7).reduce((a,b)=>a+b,0), lastWeek=per.slice(0,7).reduce((a,b)=>a+b,0);
  const diff=thisWeek-lastWeek;
  const verdict=!thisWeek&&!lastWeek?"لسه مفيش حاجة خلصت في الأسبوعين دول.":
    diff>0?`أكتر من الأسبوع اللي قبله بـ <b>${diff}</b>.`:diff<0?`أقل من الأسبوع اللي قبله بـ <b>${-diff}</b>.`:"نفس الأسبوع اللي قبله.";
  const wd=d=>new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"});
  return `<section class="section"><h2>التطور${toggle?trendChips():"<small>آخر 14 يوم</small>"}</h2>
    <div class="trend">
      <div class="trend-sum">آخر 7 أيام <b>${thisWeek}</b> تاسك، ${verdict}</div>
      <div class="tb-bars" role="group" aria-label="عدد التسكات اللي خلصت كل يوم آخر 14 يوم">${per.map((c,i)=>{const h=c?Math.max(4,Math.round(c/max*90)):2;return `<div class="tb ${i===13?"now":""} ${(i===13||(i===top&&c))?"show":""}" role="img" tabindex="0" title="${esc(wd(days[i]))}: ${c}" aria-label="${esc(wd(days[i]))}: ${c}"><b style="bottom:${h+4}px">${c}</b><i style="height:${h}px;${c?"":"opacity:.3"}"></i></div>`}).join("")}</div>
      <div class="tb-days" aria-hidden="true">${days.map((d,i)=>`<span class="${i===13?"now":""}">${+d.slice(8)}</span>`).join("")}</div>
    </div></section>`;
}
function quickAdd(){
  let a="work";try{a=localStorage.getItem("qaArea")||"work"}catch(_){}
  if(!AREA[a])a="work";
  return `<section class="section"><form class="quick" id="quick-add" style="padding-top:14px">
    <button type="button" class="qa-pri p-${qaPick}" id="qa-pri" aria-label="اللون: ${({red:"مهم جداً",blue:"أقل أهمية",black:"ممكن يتأجل"})[qaPick]}" title="اللون"><i class="dot"></i></button><input id="qa-title" maxlength="160" placeholder="تاسك جديد، أو «ميتنج مع … بكره 5»" aria-label="تاسك جديد للنهارده" value="${esc(qaState.t)}">
    <select id="qa-area" aria-label="القسم">${AREAS.map(([k,n])=>`<option value="${k}" ${k===a?"selected":""}>${esc(n)}</option>`).join("")}</select>
    <button class="btn primary" type="submit">أضف</button><button class="btn" type="button" data-qamore="1" title="افتح التاسك بكل التفاصيل">تفاصيل</button></form><div class="qa-meet" id="qa-meet" ${parseMeet(qaState.t)?"":"hidden"}>${meetPreview()}</div></section>`;
}
document.addEventListener("change",e=>{if(e.target.id==="qa-area")try{localStorage.setItem("qaArea",e.target.value)}catch(_){}});
document.addEventListener("submit",async e=>{
  if(e.target.id!=="quick-add")return;e.preventDefault();
  const inp=$("#qa-title");let title=inp.value.trim();if(!title)return;inp.value="";
  let qaPri=qaPick;if(qaBang(title)&&!meetFull(title.replace(/[!！]/g,""))){qaPri="red";title=title.replace(/^\s*[!！]+\s*|\s*[!！]+\s*$/g,"").trim();if(!title)return}
  qaPick="blue";justAdded=Date.now();
  let qaDay=qaDaySel;{const [pd,rest]=qaParseDay(title);if(pd&&rest&&!meetFull(title)){qaDay=pd;title=rest}}
  let mt=parseMeet(title);
  if(mt&&mt.partial){const tv=qaState.tm||($("#qm-time")&&$("#qm-time").value),dv=qaState.d||($("#qm-date")&&$("#qm-date").value);
    if(!tv){mt=null;if(qaState.d)qaDay=qaState.d}
    else mt={title:mt.title,date:dv||mt.date,time:pmFix(dv||mt.date,tv)}}
  qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;$("#qa-meet").innerHTML="";
  if(mt){if(!calCfg)window.open(calUrl(mt),"_blank","noopener");askNotify();
    const id="m"+sid();await meetCol.doc(id).set({title:mt.title,date:mt.date,time:mt.time,calId:"",createdAt:Date.now()});
    if(calCfg)calSave(id);else toast(`الميتنج اتسجل: ${dayName(mt.date)} ${fmtTime(mt.time)}`,async()=>{await meetCol.doc(id).delete();toast("الميتنج اتشال من الدفتر. لو حفظته في جوجل كالندر، امسحه من هناك كمان")});return}
  const nid="t"+sid();await write(nid,{title,area:$("#qa-area").value,kind:qaKindEff(),pri:qaPri,client:$("#qa-area").value==="work"?findClient(title):"",stage:"",due:"",notes:"",status:"open",planDate:qaDay||"",createdAt:Date.now(),doneAt:null,doneDate:null},true);
  render();paintQa();if(tasks.some(x=>x.id===nid))toast(qaDay===today()?"اتضاف للنهارده":qaDay?"اتضاف "+lTo(dayLabel(qaDay)==="بكره"?"بكره":"يوم "+dayLabel(qaDay)):"اتضاف لـ«"+(AREA[$("#qa-area").value]||"")+"»",
    async()=>{const t=tasks.find(x=>x.id===nid);if(!t)return;if(editing&&editing.id===nid)closeEditor();
      try{if(evActive())evSave(evBase("deleted",t,{}))}catch(_){}await col.doc(nid).delete();tasks=tasks.filter(x=>x.id!==nid&&x.parentId!==nid);render()},nid);
});
