function todayView(todayList,doneToday){
  const late=todayList.filter(t=>!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());
  const lateIds=new Set(late.map(t=>t.id));
  const now=todayList.filter(t=>!lateIds.has(t.id));lateFoldable=now.length>0;
  const plan=sortTasks(now), mine=[];
  const doneShown=doneToday.filter(t=>isTop(t)||!doneToday.some(p=>p.id===t.parentId));
  const rd=(routineDays[today()]||{}).done||{};const rdn=routineItems.filter(i=>rd[i.id]).length;
  const grp=(key,title,list,opts,extra="",act="")=>list.length?foldSectionP(key,`<span class="h-t">${title}${extra}</span>`,list,opts,act):"";
  return dsBar()+dsCards()+meetStrip()+quickAdd2()+
    `<div class="today-strip">${rtFold()?`<button type="button" class="rt-done" data-rtopen="1" aria-expanded="false" aria-label="الروتين خلص كله، افتحه">الروتين <span aria-hidden="true">✓</span></button>`:""}<div class="rt-strip ${rtFold()?"rt-hide":""}" role="group" aria-label="الروتين"><span class="rt-l"><span class="rt-w">الروتين </span><small>${rdn}/${routineItems.length}</small></span>${routineItems.map(i=>`<button type="button" class="rt ${rd[i.id]?"on":""}" data-rt="${esc(i.id)}" aria-pressed="${!!rd[i.id]}"><span class="box">${rd[i.id]?"✓":""}</span><span>${esc(i.t)}</span></button>`).join("")}</div>
      </div>`+
    goalsBox("today")+ndBox()+
    (todayList.length?"":doneShown.length?`<div class="empty big-empty all-done" role="status">${rdn<routineItems.length?"خلصت كل التسكات النهارده":"خلصت كل حاجة النهارده"} <span aria-hidden="true">✓</span> <button type="button" class="h-link" data-nav="upcoming">عرض القادم</button></div>`
      :tasks.some(needsDay)?`<div class="empty big-empty">لا مهام لليوم. اختر من «تحتاج إلى موعد»، أو اكتب مهمة جديدة.</div>`
      :`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق<span class="kbd-hint"> ودوس Enter</span>.</div>`)+
    grp("t:late","متأخر",sortTasks(late),{timer:true,lateRow:true},"",`<button type="button" class="late-all" data-lateall="1">كلهم للنهارده</button>`)+
    grp("t:plan","النهارده",plan,{timer:true})+
    grp("t:mine","شخصي",mine,{timer:true})+
    (doneShown.length?foldSection("t:done",`<span class="h-t">خلص النهارده</span>`,doneShown,{showPlan:false},""):"")+
    (()=>{const T=today(),dl=tasks.filter(t=>t.status==="done"&&t.dropped&&!t.doneDate&&t.droppedDate===T&&!tasks.some(p=>p.id===t.parentId&&p.dropped&&p.droppedDate===T));
      return dl.length?foldSection("t:drop",`<span class="h-t">اتشالت النهارده</span>`,dl,{showPlan:false},""):""})()+cdnPin()}   // the sheet's reminder and the countdown show here only without the side panel (app.css); with it they are in dockSummary

document.addEventListener("click",async e=>{
  const rm=e.target.closest("[data-rowmenu]");if(rm){const t=tasks.find(x=>x.id===rm.dataset.rowmenu);if(!t)return;const onT=planOn(t);
    /* no «remove from today» for a task its deadline holds there */
    const stuck=view==="today"&&onT&&dueHolds(t)&&!(t.planDate>today());
    openMenu(rm,`<button type="button" role="menuitem" data-pomo="${esc(t.id)}">${IC.play}<span>ابدأ التايمر</span></button>
      ${stuck?"":`<button type="button" role="menuitem" data-plan="${esc(t.id)}"><span>${onT?(view==="today"?"شيله من النهارده (من غير يوم)":"شيله من يومه"):"حطه النهارده"}</span></button>`}
      ${!t.repeat&&t.planDate&&t.planDate<today()&&!isLong(t)?`<button type="button" role="menuitem" data-keeptoday="${esc(t.id)}"><span>النهارده</span></button>`:""}
      ${t.repeat?"":`<button type="button" role="menuitem" data-tomorrow="${esc(t.id)}"><span>بكره</span></button>`}
      ${t.repeat?"":`<button type="button" role="menuitem" data-dayother="${esc(t.id)}"><span>يوم تاني…</span></button>`}
      <button type="button" role="menuitem" data-edit="${esc(t.id)}"><span>افتح التفاصيل</span></button>
      <button type="button" role="menuitem" class="pop-del" data-rowdel="${esc(t.id)}"><span>امسح</span></button>`,"حاجات تانية");return}
  const tm=e.target.closest("[data-tomorrow]");if(tm){const t=tasks.find(x=>x.id===tm.dataset.tomorrow);if(!t)return;if((t.planDate||"")===plusDays(1)){toast("هو أصلاً بكره");return}const was=needsDay(t)?"":t.planDate||(dueSoon(t)?today():"");
    toast(dueStays(t)?"نُقلت إلى الغد، وتبقى ظاهرة لأن موعدها النهائي حلّ":was&&was<=today()?"اتأجل لبكره":"اتنقل لبكره",undoMove(t),t.id);if(!await write(t.id,{planDate:plusDays(1)}))return;render()}});

document.addEventListener("change",e=>{if(e.target.id==="snd-on"){tickOn=e.target.checked;try{localStorage.setItem("tickSound",tickOn?"1":"0")}catch(_){}if(tickOn)sndDone()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-sndtest]")){const o=tickOn;tickOn=true;sndDone();setTimeout(sndUndo,700);tickOn=o}});

const PRI_KEY=t=>t.pri==="red"?"red":t.pri==="black"||!t.pri?"black":"blue";
function priRuns(list,opts){const lv=new Set(list.map(PRI_KEY));let prev=null,out="";
  list.forEach(t=>{const k=PRI_KEY(t);if(k!==prev){prev=k;if(k!=="blue"&&lv.size>1)out+=`<div class="pri-run p-${esc(k)}"><i class="pdot p-${esc(k)}" aria-hidden="true"></i>${PRI_N[k]}</div>`}out+=row(t,opts)});return out}
function foldSectionP(key,title,list,opts,act=""){const shut=key==="t:late"?lateShut():folded.has(key);
  return `<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="${esc(key)}" aria-expanded="${!shut}">${ARR}${title}</button>${act}<small>${list.length}</small></h2>${shut?"":priRuns(list,opts)}</section>`}

{const hs=document.querySelector("header .h-sub"),c=document.getElementById("counts");if(hs&&c)hs.append(c)}

document.addEventListener("click",async e=>{
  const k=e.target.closest("[data-keeptoday]");if(k){const t=tasks.find(x=>x.id===k.dataset.keeptoday);if(!t)return;const undo=undoMove(t);
    await write(t.id,{planDate:today()});render();toast("اتحط في النهارده",undo);return}
  if(!e.target.closest("[data-lateall]"))return;
  const late=tasks.filter(t=>inToday(t)&&!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());if(!late.length)return;
  const was=late.map(undoMove);
  window.evSrc="bulk";try{for(const t of late)await write(t.id,{planDate:today()})}finally{window.evSrc=null}
  render();toast(late.length===1?"اتحط في النهارده":`اتحطوا في النهارده (${late.length})`,async()=>{for(const undo of was)await undo()})});

let rtOpen=false;
const rtFold=()=>{if(rtOpen||!routineItems.length)return false;const rd=(routineDays[today()]||{}).done||{};return routineItems.every(i=>rd[i.id])};
document.addEventListener("click",e=>{if(!e.target.closest("[data-rtopen]"))return;rtOpen=true;render();const f=document.querySelector("[data-rt]");if(f)f.focus()});

let lateFoldable=false,lateSet=null;try{const v=localStorage.getItem("lateFold")||"";if(v.startsWith(today()+":"))lateSet=v.split(":")[1]}catch(_){}
const lateShut=()=>lateSet?lateSet==="shut":lateFoldable;
document.addEventListener("click",e=>{const b=e.target.closest('[data-fold="t:late"]');if(!b)return;e.stopImmediatePropagation();
  lateSet=lateShut()?"open":"shut";try{localStorage.setItem("lateFold",today()+":"+lateSet)}catch(_){}render();const nb=document.querySelector('[data-fold="t:late"]');if(nb)nb.focus()},true);

const isDesk=()=>matchMedia("(min-width:960px)").matches;
addEventListener("resize",()=>{try{paintShell()}catch(_){}});

