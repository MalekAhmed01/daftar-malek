function section(title,list,opts,emptyMsg){
  return `<section class="section"><h2>${title}<small>${list.length}</small></h2>${list.length?listRows("s:"+title,list,opts):`<div class="empty">${emptyMsg}</div>`}</section>`;
}

/* midnight with the page open: it moves to the new day by itself, or when you come back to it. A redraw would take away what is being typed or
   dragged, so it waits for a minute without a press or a key, and for no box being written in */
let drawnDay="",lastAct=0;["pointerdown","pointermove","keydown"].forEach(n=>document.addEventListener(n,()=>{lastAct=Date.now()},{capture:true,passive:true}));
function dayTurn(back){if(!drawnDay||drawnDay===today()||document.hidden)return;const a=focusEl();
  if(a&&(a.isContentEditable||/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))||(back!==true&&Date.now()-lastAct<60000))return;render()}
setInterval(dayTurn,30000);document.addEventListener("visibilitychange",()=>dayTurn(true));
function render(){
  if(arriving){if(!drawWait)drawWait=setTimeout(()=>{drawWait=0;render()},16);return}   // see onArrival
  if(drawWait){clearTimeout(drawWait);drawWait=0}   // drawn now for another reason: that has everything in it
  drawnDay=today();
  if(view==="notes"&&notesMode==="journal")jSync();   // before the box's value and cursor are kept below
  const ae=focusEl(),inPk=!!pkI;const keepId=ae&&ae.id&&ae.closest&&ae.closest("#view")&&(ae.tagName==="INPUT"||ae.tagName==="TEXTAREA"||ae.tagName==="SELECT")?ae.id:null;const keepVal=keepId?ae.value:"",keepDay=keepId?ae.dataset.day:undefined;const kSel=keepId&&ae.tagName!=="SELECT"&&typeof ae.selectionStart==="number"?[ae.selectionStart,ae.selectionEnd,ae.scrollTop]:null;
  const sKey=!keepId&&view==="settings"&&ae&&ae.closest&&ae.closest("#view")?(ae.dataset.lookSet?`[data-look-set="${ae.dataset.lookSet}"]`:ae.dataset.themeSet?`[data-theme-set="${ae.dataset.themeSet}"]`:ae.dataset.darkSet?`[data-dark-set="${ae.dataset.darkSet}"]`:ae.dataset.setsec?`[data-setsec="${ae.dataset.setsec}"]`:ae.dataset.setgo?`[data-setgo="${ae.dataset.setgo}"]`:""):"";
  renderInner();mdMount();kFollow();try{paintShell()}catch(_){}
  if(view!=="settings")setPick="";else if(sKey){const el=document.querySelector(sKey);if(el)el.focus({preventScroll:true})}
  if(keepId){const el=document.getElementById(keepId);if(el){const same=el.dataset.day===keepDay;if(same)el.value=keepVal;/* the journal box of another day keeps its own text */if(inPk)pkSync();else el.focus();if(kSel&&!inPk)try{if(same){el.setSelectionRange(kSel[0],kSel[1]);el.scrollTop=kSel[2]}else el.setSelectionRange(el.value.length,el.value.length)}catch(_){}}}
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
  if(view==="shared"&&(shAlone||!ghScreen)){shPaint(v);return}   // needs no notebook
  if(!loaded||ghScreen){return}
  if(view==="today"){
    v.innerHTML=todayView(todayList,doneToday);
  }else if(view==="all"){
    const open=tasks.filter(t=>isOpen(t)&&(!ndNoDay||(!t.planDate&&!t.due&&!t.repeat)));
    const areas=areaFilter?[areaFilter]:AREAS.map(a=>a[0]);
    v.innerHTML=quickAdd2()+wtStrip()+areas.map(a=>{/* «بدون يوم» lists sub-tasks and lessons too: «لاحقاً» can be put on them */
      let l=sortTasks(open.filter(t=>t.area===a&&(ndNoDay||isTop(t))));if(areaFilter&&a==="work")l=wtFilter(l);const none=ndNoDay?"لا مهام بدون يوم هنا.":"مفيش تسكات مفتوحة هنا.";
      return areaFilter?section(esc(AREA[a]),l,{noArea:true},none):foldSection(a,esc(AREA[a]),l,{noArea:true},none)}).join("");
  }else if(view==="notes"){v.innerHTML=(notesMode==="journal"?journalView():notesMode==="files"?filesView():notesView3());if(notesMode==="journal")jAfter();else if(notesMode==="notes")kAfter();else fGrow(true);
  }else if(view==="clients"){
    const names=clientNames();
    v.innerHTML=shSwitch("clients")+(team.length?"":`<div class="hint tm-hint"><span>بتقسّم الشغل على ناس معاك؟</span><button type="button" class="mini" data-nav="team">اعمل الفريق</button></div>`)+(names.length?clientsList(names):`<div class="empty" style="padding-top:16px">لسه مفيش عملاء. أي تاسك في «شغل» عليه اسم عميل هيظهر هنا، أو ضيف عميل من تحت.</div>`)+
      `<form class="proj" id="new-client"><div class="proj-head"><h2>عميل جديد</h2></div>
        <div class="cl-form"><label style="flex:1 1 160px">الاسم<input id="nc-name" maxlength="60" required></label>
        <div class="chips" role="group" aria-label="نوع الشغل"><button type="button" class="chip" data-ncmode="single" aria-pressed="true">بالقطعة</button><button type="button" class="chip" data-ncmode="package" aria-pressed="false">باكدج</button></div>
        <label id="nc-target-wrap" hidden>عدد الفيديوهات<input id="nc-target" type="number" min="1" max="999"></label>
        <button class="btn${clEdit||dlForm||dlPay?"":" primary"}" type="submit">أضف</button></div></form>`;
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
  }else if(view==="watch"){
    watchDraw(v);
  }else if(view==="analytics"){
    v.innerHTML=analyticsView();
  }else if(view==="money"){
    v.innerHTML=moneyView();
  }else if(view==="countdown"){
    v.innerHTML=countdownView();
  }else if(view==="habits"){
    hbDraw(v);
  }else if(view==="week"){
    const since=plusDays(-6);
    const days=[...Array(7)].map((_,i)=>plusDays(-i));
    const routineRows=routineItems.map(i=>[i.t,days.filter(d=>((routineDays[d]||{}).done||{})[i.id]).length]);
    const done=tasks.filter(t=>t.status==="done"&&t.doneDate&&t.doneDate>=since&&!subsOf(t.id).length);
    const counts=AREAS.map(([k,n])=>{const ds=done.filter(t=>t.area===k);const by={};
      ds.forEach(t=>{const key=k==="work"?(t.client||"من غير عميل"):(kindName(t)||"بدون نوع");by[key]=(by[key]||0)+1});return [k,n,ds.length,by]});
    const max=Math.max(1,...counts.map(c=>c[2]));
    const marked=Object.values(routineDays).some(x=>Object.values((x||{}).done||{}).some(Boolean));
    // one button to the Today page is enough: the empty tasks chart has its own
    const chartToday=trendMode!=="focus"&&arrived.tasks===true&&!anyDone();
    // the goals are counted from the focus time: without it they would all say 0
    const goalsTop=!goals.length||arrived.focus===true?goalsBox("week"):trendMode==="focus"?"":weekMiss("أهداف الأسبوع","focus");
    const doneTop=arrived.tasks===true?insightsBox()+doneDayView():trendMode==="focus"?weekMiss("اللي خلص","tasks"):"";
    v.innerHTML=goalsTop+(trendMode==="focus"?focusChart(true):trendChart(true))+(arrived.tasks!==true||!anyDone()?"":`<section class="section"><h2>اللي خلص آخر 7 أيام<small>${done.length} تاسك</small></h2>
      <div class="week">${counts.map(([k,n,c,by])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${esc(n)}</span><div class="track"><div class="fill" style="width:${c/max*100}%"></div></div><span>${c}</span></div>${c?`<div class="wby">${Object.entries(by).sort((a,b)=>b[1]-a[1]).map(([x,y])=>`<span>${esc(x)} ${y}</span>`).join("")}</div>`:""}`).join("")}</div>
      ${counts.some(c=>!c[2])?`<div class="empty">${counts.filter(c=>!c[2]).map(c=>esc(c[1])).join(" و")}: مخلصش فيه ولا تاسك آخر 7 أيام.</div>`:""}</section>`)+`
      ${routineItems.length?`<section class="section"><h2>الروتين الثابت<small>آخر 7 أيام</small></h2>
      ${weekWait("routine")||(!marked?weekStart("لم يتم تعليم أي عنصر بعد. يمكنك التعليم من صفحة اليوم.",chartToday?"":"today","فتح صفحة اليوم"):`<div class="week">${routineRows.map(([n,c])=>`<div class="wrow ${c?"":"zero"}"><span class="name">${esc(n)}</span><div class="track"><div class="fill" style="width:${c/7*100}%;background:var(--done)"></div></div><span>${c}/7</span></div>`).join("")}</div>`)}</section>`:""}`+doneTop;
  }else{
    const done=tasks.filter(t=>t.status==="done"&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,60);
    v.innerHTML=section("آخر اللي خلص",done,{showPlan:false},"لسه مفيش حاجة خلصت.");
  }
}

function trendChips(){return `<span class="chips" style="padding:0">${[["tasks","التسكات"],["focus","وقت التركيز"]].map(([k,n])=>`<button type="button" class="chip" data-trend="${esc(k)}" aria-pressed="${trendMode===k}">${n}</button>`).join("")}</span>`}
// a parent that closed because its subtasks closed is not counted twice
function doneLeaves(){return tasks.filter(t=>t.status==="done"&&t.doneDate&&!subsOf(t.id).length)}
function anyDone(){return doneLeaves().length>0}
// the first step of an empty part of the week page; no nav, no button
function weekStart(text,nav,label){return `<div class="empty">${text}${nav?` <button type="button" class="btn" data-nav="${nav}">${label}</button>`:""}</div>`}
// a part of the week page whose data is not here: still loading, or failed with a way to try again. "" when it has arrived
const WEEK_NAME={tasks:"المهام",focus:"وقت التركيز",routine:"الروتين",moneymonths:"المالية",daysheet:"الشيت اليومي",watch:"قائمة المشاهدة",notes:"الملاحظات"};
function weekWait(col){
  if(arrived[col]===true)return "";
  if(arrived[col]!=="bad")return `<div class="empty">جارٍ التحميل…</div>`;
  return `<div class="empty" role="alert">تعذّر تحميل ${WEEK_NAME[col]}. <button type="button" class="btn" data-weekretry="${col}">إعادة المحاولة</button></div>`}
const weekMiss=(title,col,extra="")=>`<section class="section"><h2>${title}${extra}</h2>${weekWait(col)}</section>`;
// an edit made here before the data came is sent to the page too: it is not the data
function weekCame(col){const f=db.files&&db.files[col];if(!f||f.loaded)arrived[col]=true}
// called at every failed try: only the first one draws, so a button in use stays where it is, and data that is here is never called missing
function weekFail(col){if(arrived[col])return;arrived[col]="bad";if(view==="week"||view==="analytics")render()}
document.addEventListener("click",e=>{const b=e.target.closest("[data-weekretry]"),col=b&&b.dataset.weekretry;if(!b||arrived[col]!=="bad")return;
  if((db.until||0)>Date.now()){toast("الخادم مشغول الآن. ستتكرر المحاولة تلقائيًا بعد قليل.");return}
  arrived[col]=false;render();
  $("#view-title").focus({preventScroll:true});
  if(db.load)db.load(col);else location.reload()});
function trendChart(toggle){
  if(arrived.tasks!==true)return weekMiss("التطور","tasks",toggle?trendChips():"");
  const counted=doneLeaves();
  if(!counted.length)return `<section class="section"><h2>التطور${toggle?trendChips():""}</h2>${weekStart("لا توجد مهام منجزة بعد. أنجز أول مهمة، ويظهر تقدمك هنا.","today","فتح صفحة اليوم")}</section>`;
  const days=[...Array(14)].map((_,i)=>plusDays(i-13));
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
document.addEventListener("change",e=>{if(e.target.id==="qa-area")try{localStorage.setItem("qaArea",e.target.value)}catch(_){}});
/* One save path for today's box and the «+» sheet (#121). qaRead takes what was typed: «!», a day word, a meeting.
   For a meeting with no time: date is the day the user picked in its date field, shown is what that field shows. With no time
   it is a task, and only a picked date moves it: the pre-filled one must not replace the chosen day. */
function qaRead(title,{day,pri,date,shown,time}){
  if(qaBang(title)&&!meetFull(title.replace(/[!！]/g,""))){pri="red";title=title.replace(/^\s*[!！]+\s*|\s*[!！]+\s*$/g,"").trim();if(!title)return null}
  {const [pd,rest]=qaParseDay(title);if(pd&&rest&&!meetFull(title)){day=pd;title=rest}}
  let meet=parseMeet(title);
  if(meet&&meet.partial){
    if(!time){meet=null;if(date)day=date}
    else{const d=date||shown||meet.date;meet={title:meet.title,date:d,time:pmFix(d,time)}}}
  return {title,day,pri,meet}}
/* null = not saved. Nothing may be awaited before window.open: the calendar page opens only inside the tap. */
async function qaStore(r,{area,kind,client,extra}){
  const mt=r.meet;
  if(mt){if(!calCfg)window.open(calUrl(mt),"_blank","noopener");askNotify();
    const id="m"+sid();try{await meetCol.doc(id).set({title:mt.title,date:mt.date,time:mt.time,calId:"",createdAt:Date.now()})}catch(_){return null}
    if(calCfg){calSave(id,true);return {meet:mt,undo:null}}
    return {meet:mt,undo:async()=>{await meetCol.doc(id).delete();toast("الميتنج اتشال من الدفتر. لو حفظته في جوجل كالندر، امسحه من هناك كمان")}}}
  const nid="t"+sid();if(!await write(nid,{title:r.title,area,kind,pri:r.pri,client,stage:"",due:"",notes:"",status:"open",planDate:r.day||"",createdAt:Date.now(),doneAt:null,doneDate:null,...extra},true))return null;
  return {id:nid,undo:async()=>{const t=tasks.find(x=>x.id===nid);if(!t)return;if(editing&&editing.id===nid)closeEditor();
    try{if(evActive())evSave(evBase("deleted",t,{}))}catch(_){}await col.doc(nid).delete();tasks=tasks.filter(x=>x.id!==nid&&x.parentId!==nid);render()}}}
document.addEventListener("submit",async e=>{
  if(e.target.id!=="quick-add")return;e.preventDefault();
  const inp=$("#qa-title"),typed=inp.value.trim();if(!typed)return;
  const read=qaRead(typed,{day:qaDaySel,pri:qaPick,date:qaState.d,shown:$("#qm-date")&&$("#qm-date").value,time:qaState.tm||($("#qm-time")&&$("#qm-time").value)});
  inp.value="";if(!read)return;
  qaPick="blue";justAdded=Date.now();
  qaState={t:"",d:"",tm:""};$("#qa-meet").hidden=true;$("#qa-meet").innerHTML="";
  const area=$("#qa-area").value,saved=await qaStore(read,{area,kind:qaKindEff(),client:area==="work"?findClient(read.title):""});
  if(!saved){if(!inp.value)inp.value=qaState.t=typed;if(read.meet)toast("تعذّر الحفظ. أعد المحاولة.");return}
  if(saved.meet){if(saved.undo)toast(`الميتنج اتسجل: ${dayName(saved.meet.date)} ${fmtTime(saved.meet.time)}`,saved.undo);return}
  render();paintQa();const nid=saved.id,qaDay=read.day;
  if(tasks.some(x=>x.id===nid))toast(qaDay===today()?"اتضاف للنهارده":qaDay?"اتضاف "+lTo(dayLabel(qaDay)==="بكره"?"بكره":"يوم "+dayLabel(qaDay)):"اتضاف لـ«"+(AREA[area]||"")+"»",saved.undo,nid);
});
