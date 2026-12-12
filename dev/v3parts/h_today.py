# ROUND 4 — phases 2+3: Today page, task row, quick add, finishing a task.
# Today: quick add first; routine as one slim line; late tasks grouped once («من الأيام اللي فاتت») instead of a red tag on every row.
# Row: check + title + one quiet meta line; buttons only on hover (computer) or one «⋯» (phone).
# Quick add: one field with three small menus (color, section, day); «بكره» / «!» / a weekday / a client name are read from the text.
# Tick: instant, short, with a new sound (and a softer one when you untick); a setting turns sound off.
import re as _re

# ---------------- popover menus (shared)
before_section(r"""let menuEl=null,menuAnchor=null;
function openMenu(anchor,html,label){closeMenu(true);menuEl=document.createElement("div");menuEl.className="pop";menuEl.dir="rtl";menuEl.setAttribute("role","menu");if(label)menuEl.setAttribute("aria-label",label);
  menuEl.innerHTML=html;document.body.appendChild(menuEl);menuAnchor=anchor;anchor.setAttribute("aria-expanded","true");
  const r=anchor.getBoundingClientRect(),w=menuEl.offsetWidth,h=menuEl.offsetHeight;
  let left=r.right-w;left=Math.max(8,Math.min(left,innerWidth-8-w));let top=r.bottom+6;if(top+h>innerHeight-8)top=Math.max(8,r.top-6-h);
  menuEl.style.left=left+"px";menuEl.style.top=top+"px";const f=menuEl.querySelector('[aria-checked="true"]')||menuEl.querySelector("button,input");if(f)f.focus()}
function closeMenu(silent){if(!menuEl)return;menuEl.remove();menuEl=null;if(menuAnchor){menuAnchor.setAttribute("aria-expanded","false");if(!silent&&document.contains(menuAnchor))menuAnchor.focus({preventScroll:true})}menuAnchor=null}
document.addEventListener("click",e=>{if(!menuEl)return;if(menuEl.contains(e.target)){if(e.target.closest("button")){const m=menuEl;setTimeout(()=>{if(menuEl===m)closeMenu()},0)}return}
  if(menuAnchor&&menuAnchor.contains(e.target))return;closeMenu(true)},true);
document.addEventListener("keydown",e=>{if(!menuEl)return;if(e.key==="Escape"){e.preventDefault();e.stopPropagation();closeMenu();return}
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();const b=[...menuEl.querySelectorAll("button")];const i=b.indexOf(document.activeElement);b[(i+(e.key==="ArrowDown"?1:-1)+b.length)%b.length].focus()}},true);
addEventListener("resize",()=>closeMenu(true));addEventListener("scroll",()=>{if(menuEl&&!menuEl.contains(document.activeElement))closeMenu(true)},true);
const mi=(attrs,label,{checked,dot,hint}={})=>`<button type="button" role="menuitemradio" aria-checked="${!!checked}" ${attrs}>${dot?`<i class="pdot ${dot}"></i>`:""}<span>${label}</span>${hint?`<small>${hint}</small>`:""}${checked?'<b class="ck" aria-hidden="true">✓</b>':""}</button>`;
""")

# ---------------- quick add 2
before_section(r"""const PRI_N={red:"مهم جداً",blue:"أقل أهمية",black:"ممكن يتأجل"};
let qaAreaSel="", qaDaySel=null, qaCtx="";
const DAYW=[["الحد","الأحد"],["الاتنين","الإثنين","الاثنين"],["التلات","الثلاثاء","التلاتاء"],["الأربع","الأربعاء","الاربع","الاربعاء"],["الخميس"],["الجمعة","الجمعه"],["السبت"]];
const plusDays=n=>ymd(new Date(Date.now()+n*864e5));
function qaParseDay(s){const W="(^|\\s)(%s)(?=\\s|$)";let m;
  const tryW=(re,day)=>{const r=new RegExp(W.replace("%s",re));if(r.test(s)){return [day,s.replace(r," ").replace(/\s+/g," ").trim()]}return null};
  return tryW("بعد بكره|بعد بكرة",plusDays(2))||tryW("بكره|بكرة|بكرا",plusDays(1))||tryW("النهارده|النهاردة",today())||
    DAYW.reduce((acc,names,dow)=>acc||tryW("(?:يوم )?(?:"+names.join("|")+")",(()=>{for(let i=1;i<=7;i++){const d=plusDays(i);if(new Date(d+"T12:00").getDay()===dow)return d}})()),null)||[null,s]}
function dayLabel(d){if(!d)return "من غير يوم";if(d===today())return "النهارده";if(d===plusDays(1))return "بكره";if(d===plusDays(2))return "بعد بكره";
  const diff=Math.round((new Date(d+"T12:00")-new Date(today()+"T12:00"))/864e5);return diff>0&&diff<7?fmtDay(d).split("،")[0]:fmtShort(d)}
function qaDefaults(){const k=navKey();if(qaCtx===k)return;qaCtx=k;
  qaDaySel=view==="today"?today():view==="upcoming"?plusDays(1):"";
  let a="work";try{a=localStorage.getItem("qaArea")||"work"}catch(_){}
  qaAreaSel=view==="all"&&areaFilter?areaFilter:(AREA[a]?a:"work")}
function quickAdd2(){qaDefaults();const [pd]=qaParseDay(qaState.t||"");const day=pd||qaDaySel;const bang=qaBang(qaState.t||"");const pri=bang?"red":qaPick;
  return `<form class="qa2" id="quick-add" autocomplete="off">
    <span class="qa-plus" aria-hidden="true">+</span>
    <input id="qa-title" maxlength="160" placeholder="ضيف تاسك… مثلاً: تسليم فيديو فيا بكره !" aria-label="تاسك جديد" value="${esc(qaState.t)}">
    <select id="qa-area" hidden aria-hidden="true" tabindex="-1">${AREAS.map(([k,n])=>`<option value="${k}" ${k===qaAreaSel?"selected":""}>${esc(n)}</option>`).join("")}</select>
    <div class="qa-tools">
      <button type="button" class="qa-t qa-pri p-${pri}" id="qa-pri" aria-haspopup="menu" aria-expanded="false" aria-label="اللون: ${PRI_N[pri]}" title="اللون: ${PRI_N[pri]}"><i class="pdot p-${pri}"></i></button>
      <button type="button" class="qa-t" id="qa-areabtn" aria-haspopup="menu" aria-expanded="false" title="القسم"><span class="qa-hash">#</span><span id="qa-arealbl">${esc(AREA[qaAreaSel]||"")}</span></button>
      <button type="button" class="qa-t ${day?"on":""}" id="qa-daybtn" aria-haspopup="menu" aria-expanded="false" title="اليوم"><span id="qa-daylbl">${esc(dayLabel(day))}</span></button>
      <button type="button" class="qa-t qa-more" data-qamore="1" aria-label="افتحه بكل التفاصيل" title="بكل التفاصيل"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M14 4h6v6M20 4l-8 8M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg></button>
      <button class="btn primary qa-go" type="submit">أضف</button></div>
  </form><div class="qa-meet" id="qa-meet" ${parseMeet(qaState.t)?"":"hidden"}>${meetPreview()}</div>`}
function paintQa(){const inp=$("#qa-title");if(!inp)return;const s=inp.value;const [pd]=qaParseDay(s);const day=pd||qaDaySel;const pri=qaBang(s)?"red":qaPick;
  const pb=$("#qa-pri");if(pb){pb.className="qa-t qa-pri p-"+pri;pb.innerHTML=`<i class="pdot p-${pri}"></i>`;pb.setAttribute("aria-label","اللون: "+PRI_N[pri]);pb.title="اللون: "+PRI_N[pri]}
  const dl=$("#qa-daylbl");if(dl){dl.textContent=dayLabel(day);dl.parentElement.classList.toggle("on",!!day);dl.parentElement.classList.toggle("auto",!!pd)}
  const al=$("#qa-arealbl");if(al)al.textContent=AREA[qaAreaSel]||"";const sel=$("#qa-area");if(sel)sel.value=qaAreaSel;
  const f=$("#quick-add");if(f)f.classList.toggle("has-text",!!s.trim())}
document.addEventListener("input",e=>{if(e.target.id==="qa-title")paintQa()});
document.addEventListener("click",e=>{
  const pb=e.target.closest("#qa-pri");if(pb){e.stopImmediatePropagation();openMenu(pb,["red","blue","black"].map(p=>mi(`data-qapri="${p}"`,PRI_N[p],{checked:qaPick===p,dot:"p-"+p})).join(""),"اللون");return}
  const ab=e.target.closest("#qa-areabtn");if(ab){openMenu(ab,AREAS.map(([k,n])=>mi(`data-qaarea="${k}"`,esc(n),{checked:qaAreaSel===k})).join(""),"القسم");return}
  const db=e.target.closest("#qa-daybtn");if(db){const opts=[[today(),"النهارده"]];
    for(let i=3;i<=7;i++){const d=plusDays(i);if(new Date(d+"T12:00").getDay()===6){opts.push([d,"السبت الجاي"]);break}}
    openMenu(db,opts.map(([d,n])=>mi(`data-qaday="${d}"`,n,{checked:qaDaySel===d,hint:esc(fmtShort(d))})).join("")+mi('data-qaday=""',"من غير يوم",{checked:!qaDaySel})+
      `<label class="pop-date">يوم تاني<input type="date" id="qa-date-in" min="${today()}" value="${qaDaySel&&qaDaySel>today()?qaDaySel:""}"></label>`,"اليوم");return}
  const p=e.target.closest("[data-qapri]");if(p){qaPick=p.dataset.qapri;paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}
  const a=e.target.closest("[data-qaarea]");if(a){qaAreaSel=a.dataset.qaarea;try{localStorage.setItem("qaArea",qaAreaSel)}catch(_){}paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}
  const d=e.target.closest("[data-qaday]");if(d){qaDaySel=d.dataset.qaday;paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0);return}},true);
document.addEventListener("change",e=>{if(e.target.id==="qa-date-in"&&e.target.value){qaDaySel=e.target.value;paintQa();closeMenu(true);const i=$("#qa-title");if(i)i.focus()}});
""")
# the old cycling dot goes away (the menu replaces it)
rep('''document.addEventListener("click",e=>{if(!e.target.closest("#qa-pri"))return;qaPick={blue:"red",red:"black",black:"blue"}[qaPick];paintQaPri();$("#qa-title").focus()});''', '')
rep('''document.addEventListener("input",e=>{if(e.target.id==="qa-title")paintQaPri()});''', '')
# submit: the day from the text or the menu
rep('''  qaPick="blue";justAdded=Date.now();''', '''  qaPick="blue";justAdded=Date.now();
  let qaDay=qaDaySel;{const [pd,rest]=qaParseDay(title);if(pd&&rest&&!parseMeet(title)){qaDay=pd;title=rest}}''')
rep('''planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null},true);
  render();toast("اتضاف لخطة النهارده");''', '''planDate:qaDay||"",createdAt:Date.now(),doneAt:null,doneDate:null},true);
  render();paintQa();toast(qaDay===today()?"اتضاف للنهارده":qaDay?`اتضاف لـ${dayLabel(qaDay)==="بكره"?"بكره":"يوم "+dayLabel(qaDay)}`:"اتضاف لـ«"+(AREA[$("#qa-area").value]||"")+"»");''')

# ---------------- Today page
_m = _re.search(r'  if\(view==="today"\)\{\n    const plan=.*?\n  \}else if\(view==="all"\)\{', src, _re.S); assert _m
src = src[:_m.start()] + '''  if(view==="today"){
    v.innerHTML=todayView(todayList,doneToday);
  }else if(view==="all"){''' + src[_m.end():]
before_section(r"""function todayView(todayList,doneToday){
  const late=todayList.filter(t=>!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());
  const lateIds=new Set(late.map(t=>t.id));
  const now=todayList.filter(t=>!lateIds.has(t.id));
  const plan=sortTasks(now.filter(t=>!PERSONAL.has(t.area))), mine=sortTasks(now.filter(t=>PERSONAL.has(t.area)));
  const doneShown=doneToday.filter(isTop);
  const rd=(routineDays[today()]||{}).done||{};const rdn=routineItems.filter(i=>rd[i.id]).length;
  const pendingReview=notes.filter(n=>n.by==="claude"&&!n.resolved).length;
  const grp=(key,title,list,opts,extra="")=>list.length?foldSection(key,`<span class="h-t">${title}${extra}</span>`,list,opts,""):"";
  return meetStrip()+quickAdd2()+
    `<div class="today-strip"><div class="rt-strip" role="group" aria-label="الروتين"><span class="rt-l">الروتين <small>${rdn}/${routineItems.length}</small></span>${routineItems.map(i=>`<button type="button" class="rt ${rd[i.id]?"on":""}" data-rt="${i.id}" aria-pressed="${!!rd[i.id]}"><span class="box">${rd[i.id]?"✓":""}</span><span>${esc(i.t)}</span></button>`).join("")}</div>
      <div class="ts-act">${pendingReview?`<button type="button" class="hint-chip" data-goto="notes">كلود كاتبلك ${pendingReview===1?"نوت":pendingReview+" نوتس"}</button>`:""}<button type="button" class="h-link paper-l" data-paper="1">انسخ للورقة</button></div></div>`+
    goalsBox("today")+
    (todayList.length?"":`<div class="empty big-empty">يومك فاضي. اكتب أول تاسك فوق ودوس Enter.</div>`)+
    grp("t:late","من الأيام اللي فاتت",sortTasks(late),{timer:true},`<small class="h-note">ماخلصوش، فاترحّلوا للنهارده</small>`)+
    grp("t:plan","النهارده",plan,{timer:true})+
    grp("t:mine","شخصي",mine,{timer:true})+
    (doneShown.length?foldSection("t:done",`<span class="h-t">خلص النهارده</span>`,doneShown,{showPlan:false},""):"")}
""")
# done group starts folded the first time
rep('''let folded=new Set();try{folded=new Set(JSON.parse(localStorage.getItem("folded")||"[]"))}catch(_){}''',
    '''let folded=new Set();try{folded=new Set(JSON.parse(localStorage.getItem("folded")||"[]"))}catch(_){}
try{if(!localStorage.getItem("folded2")){folded.add("t:done");localStorage.setItem("folded2","1");localStorage.setItem("folded",JSON.stringify([...folded]))}}catch(_){}''')
# quick add on lists and «الجاي»
rep('''    v.innerHTML=areas.map(a=>{''', '''    v.innerHTML=quickAdd2()+areas.map(a=>{''')
rep('''    v.innerHTML=upcomingView();''', '''    v.innerHTML=quickAdd2()+upcomingView();''')

# ---------------- the row: quiet meta, tools on hover, one «⋯» on the phone; «متأجل» only outside Today
rep('''  if(late&&!t.repeat)meta.push(`<span class="tag late">متأجل من ${esc(fmtDay(t.planDate))}</span>`);''',
    '''  if(late&&!t.repeat&&view!=="today")meta.push(`<span class="tag">من ${esc(fmtDay(t.planDate).split("،")[0])}</span>`);
  if(!done&&view!=="today"&&!late&&t.planDate&&t.planDate>today())meta.push(`<span class="tag day">${esc(dayLabel(t.planDate))}</span>`);''')
rep('''    ${timer&&!done?`<div class="tools"><button class="mini pomo-go" type="button" data-pomo="${t.id}" aria-label="ابدأ التايمر على ${esc(t.title)}">${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play+`<span class="pn">${pset.focus}</span>`}</button>${planBtn}</div>`:(planBtn||nightFix(t)||"<span></span>")}''',
    '''    ${done?(nightFix(t)||"<span></span>"):`<div class="tools">${timer||pomo&&pomo.id===t.id?`<button class="mini pomo-go ${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?"live":""}" type="button" data-pomo="${t.id}" aria-label="ابدأ التايمر على ${esc(t.title)}" title="ابدأ التايمر">${pomo&&pomo.id===t.id&&pomo.kind==="focus"&&!pomo.doneAt?(pomo.pausedAt?"واقف":"● شغال"):IC.play}</button>`:""}${planBtn}<button class="mini row-more" type="button" data-rowmenu="${t.id}" aria-haspopup="menu" aria-expanded="false" aria-label="حاجات تانية لـ ${esc(t.title)}"><svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><circle cx="5.5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="18.5" cy="12" r="1.7"/></svg></button></div>`}''')
before_section(r"""document.addEventListener("click",async e=>{
  const rm=e.target.closest("[data-rowmenu]");if(rm){const t=tasks.find(x=>x.id===rm.dataset.rowmenu);if(!t)return;const onT=inToday(t)||(t.planDate&&t.planDate>today());
    openMenu(rm,`<button type="button" role="menuitem" data-pomo="${t.id}">${IC.play}<span>ابدأ التايمر</span></button>
      <button type="button" role="menuitem" data-plan="${t.id}"><span>${onT?(view==="today"?"أجّل (شيله من النهارده)":"شيله من يومه"):"حطه النهارده"}</span></button>
      ${t.repeat?"":`<button type="button" role="menuitem" data-tomorrow="${t.id}"><span>بكره</span></button>`}
      <button type="button" role="menuitem" data-edit="${t.id}"><span>افتح التفاصيل</span></button>`,"حاجات تانية");return}
  const tm=e.target.closest("[data-tomorrow]");if(tm){const t=tasks.find(x=>x.id===tm.dataset.tomorrow);if(!t)return;await write(t.id,{planDate:plusDays(1)});toast("اتنقل لبكره");render()}});
""")

# ---------------- header progress: a number and a thin bar, no box
rep('''   $("#counts").innerHTML=`<span class="today-ring" title="خلص ${dn} من ${tot}">${ringSvg(dn,tot)}<b>${dn}<small> من ${tot}</small></b>${tot&&!todayList.length?"خلصت يومك ✓":"خلص النهارده"}</span>`;}''',
    '''   $("#counts").innerHTML=tot?`<div class="dprog ${!todayList.length?"all":""}" role="img" aria-label="خلص ${dn} من ${tot} النهارده"><span class="dp-t">${!todayList.length?"خلصت يومك كله":`خلصت <b>${dn}</b> من ${tot}`}</span><span class="dp-bar"><i style="transform:scaleX(${Math.round(dn/tot*100)/100})"></i></span></div>`:"";}''')

# ---------------- tick: instant, short; sound on tick and a softer one on untick; setting
rep('''let tickOn=true;try{tickOn=LS0("tickSound")!=="0"}catch(_){}''', '''let tickOn=true;try{tickOn=LS0("tickSound")!=="0"}catch(_){}

function tone(seq){try{audioCtx=audioCtx||new (window.AudioContext||window.webkitAudioContext)();if(audioCtx.state==="suspended")audioCtx.resume();const t0=audioCtx.currentTime+.005,v=(pset.vol??80)/100;
  const out=audioCtx.createGain();out.gain.value=v;const lp=audioCtx.createBiquadFilter();lp.type="lowpass";lp.frequency.value=5200;out.connect(lp);lp.connect(audioCtx.destination);
  seq.forEach(([f,d,len,g,f2])=>{[1,2.01].forEach((h,hi)=>{const o=audioCtx.createOscillator(),gg=audioCtx.createGain();o.type="sine";o.frequency.setValueAtTime(f*h,t0+d);if(f2)o.frequency.exponentialRampToValueAtTime(f2*h,t0+d+len);
    const a=g*(hi?.18:1);gg.gain.setValueAtTime(0,t0+d);gg.gain.linearRampToValueAtTime(a,t0+d+.006);gg.gain.exponentialRampToValueAtTime(.0001,t0+d+len);o.connect(gg);gg.connect(out);o.start(t0+d);o.stop(t0+d+len+.02)})})}catch(_){}}
const sndDone=()=>{if(tickOn)tone([[1046.5,0,.22,.16],[1568,.075,.42,.13]])};
const sndUndo=()=>{if(tickOn)tone([[784,0,.16,.09,587]])};''')
rep('''function tick(){if(!tickOn)return;''', '''function tick(){sndDone();return;''')
rep('''      if(wasOpen&&!blocked){tick();if(rowEl&&!calm()){rowEl.classList.add("inking");await sleep(430)}}''',
    '''      if(wasOpen&&!blocked){sndDone();if(rowEl&&!calm()){rowEl.classList.add("ticking");await sleep(260)}}else if(!wasOpen)sndUndo();''')
# setting (in «الدفتر»)
rep('''<div class="note">بيظهر فوق وفي اسم التاب.</div></div></section>`}''', '''<div class="note">بيظهر فوق وفي اسم التاب.</div>
  <div class="srow"><label class="sw"><input type="checkbox" id="snd-on" ${tickOn?"checked":""}> صوت لما أعلّم على تاسك</label><button type="button" class="mini" data-sndtest="1">اسمعه</button></div></div></section>`}''')
before_section(r"""document.addEventListener("change",e=>{if(e.target.id==="snd-on"){tickOn=e.target.checked;try{localStorage.setItem("tickSound",tickOn?"1":"0")}catch(_){}if(tickOn)sndDone()}});
document.addEventListener("click",e=>{if(e.target.closest("[data-sndtest]")){const o=tickOn;tickOn=true;sndDone();setTimeout(sndUndo,700);tickOn=o}});
""")

css(r""".pop{position:fixed;z-index:80;min-width:200px;max-width:min(320px,calc(100vw - 16px));background:var(--sheet);color:var(--ink);border:1px solid var(--line);border-radius:12px;padding:6px;box-shadow:0 12px 32px rgba(0,0,0,.16);display:flex;flex-direction:column;font-family:var(--f-body);animation:popin .12s ease-out}
@keyframes popin{from{opacity:0;transform:translateY(-4px)}to{opacity:1;transform:none}}
.pop button{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:10px;min-height:40px;padding:8px 10px;border-radius:8px;font-size:15px}
.pop button:hover,.pop button:focus-visible{background:var(--accent-soft)}
.pop button small{margin-inline-start:auto;color:var(--muted);font-size:13px}
.pop button .ck{margin-inline-start:auto;color:var(--accent);font-weight:600}.pop button small+.ck{margin-inline-start:8px}
.pop button svg{width:16px;height:16px;fill:currentColor}
.pop-date{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:8px 10px;border-top:1px solid var(--line);margin-top:4px;font-size:14px;color:var(--muted)}
.pop-date input{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:5px 8px}
.pdot{width:12px;height:12px;border-radius:50%;flex:none;display:inline-block}
.pdot.p-red{background:var(--red)}.pdot.p-blue{background:var(--blue)}.pdot.p-black{background:var(--black)}
/* quick add */
.qa2{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;background:var(--sheet);border:1px solid var(--line);border-radius:14px;padding:6px 8px 6px 6px;transition:border-color .15s,box-shadow .15s}
.qa2:focus-within{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.qa-plus{width:28px;text-align:center;color:var(--accent);font-size:22px;line-height:1;flex:none}
.qa2 #qa-title{flex:1 1 220px;min-width:0;border:0;background:transparent;font:inherit;font-size:16px;color:var(--ink);padding:10px 2px;outline:none}
.qa2 #qa-title::placeholder{color:var(--muted)}
.qa-tools{display:flex;align-items:center;gap:4px;flex:none}
.qa-t{all:unset;box-sizing:border-box;cursor:pointer;height:34px;min-width:34px;padding:0 10px;border-radius:9px;display:inline-flex;align-items:center;justify-content:center;gap:4px;font-size:13.5px;color:var(--muted);white-space:nowrap}
.qa-t:hover{background:var(--paper);color:var(--ink)}.qa-t:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.qa-t[aria-expanded="true"]{background:var(--accent-soft);color:var(--accent)}
.qa-t.on{color:var(--accent)}.qa-t.auto{background:var(--accent-soft)}
.qa-hash{opacity:.6}
.qa-pri{padding:0}.qa-pri .pdot{width:14px;height:14px}
.qa-go{height:34px;padding:0 16px;display:none}.qa2.has-text .qa-go{display:inline-flex}
@media (hover:none){.qa-go{display:inline-flex}}
@media (max-width:640px){.qa-tools{width:100%;justify-content:flex-start;border-top:1px solid var(--line);padding-top:4px}.qa-go{margin-inline-start:auto}}
/* today */
.today-strip{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;padding:2px 2px}
.rt-strip{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.rt-l{font-size:14px;color:var(--muted);margin-inline-end:4px}.rt-l small{font-size:13px}
.rt-strip .rt{padding:5px 12px 5px 10px!important;font-size:14px!important;min-height:34px}
.hint-chip{all:unset;cursor:pointer;font-size:14px;color:var(--accent);padding:6px 12px;border-radius:99px;background:var(--accent-soft)}
.hint-chip:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.h-note{font-size:13px;font-weight:400;color:var(--muted);margin-inline-start:8px}
.dprog{display:flex;align-items:center;gap:10px;font-size:14px;color:var(--muted)}
.dprog b{color:var(--ink);font-weight:600}
.dp-bar{width:120px;height:6px;border-radius:99px;background:var(--line);overflow:hidden}
.dp-bar i{display:block;width:100%;height:100%;background:var(--done);border-radius:99px;transform-origin:right center;transition:transform .4s cubic-bezier(.2,.8,.2,1)}
.dprog.all .dp-t{color:var(--done);font-weight:600}
#counts{order:5;flex-basis:100%;background:none!important;border:0!important;padding:0!important}
#counts:empty{display:none}
/* the row */
.task .check{border-width:2px;border-color:var(--pc,var(--muted))}
.task.p-red .check{background:color-mix(in srgb,var(--red) 10%,transparent)}
.task .meta .tag{background:none!important;border:0!important;padding:0!important;font-size:13px;color:var(--muted)}
.task .meta{gap:4px 12px}
.task .meta .tag.late{color:var(--red)}
.task .meta .tag.day{color:var(--accent)}
.task>.tools{flex-direction:row!important;align-items:center!important;gap:2px!important}
.task>.tools .mini{border:0!important;background:none!important;color:var(--muted);height:32px;min-width:32px;padding:0 8px!important;border-radius:8px!important;font-size:13px}
.task>.tools .mini:hover{background:var(--paper)!important;color:var(--ink)}
.task>.tools .mini.on{color:var(--accent)}
.task>.tools .pomo-go.live{color:var(--red);font-weight:600}
.row-more svg{display:block}
@media (hover:hover){.task>.tools .mini{opacity:0;transition:opacity .12s}.task:hover>.tools .mini,.task:focus-within>.tools .mini,.task>.tools .mini[aria-expanded="true"],.task>.tools .pomo-go.live{opacity:1}}
@media (hover:none){.task>.tools .mini:not(.row-more):not(.live){display:none}}
@media (max-width:480px){.task>.tools{grid-column:auto!important}}
/* tick */
.task.ticking .check,.sub.ticking .check{background:var(--done)!important;border-color:var(--done)!important;animation:tpop .26s cubic-bezier(.3,1.5,.5,1)}
.task.ticking .check::after,.sub.ticking .check::after{content:"";width:5px;height:10px;border:solid #fff;border-width:0 2.5px 2.5px 0;transform:translateY(-1px) rotate(45deg);animation:tmark .18s .04s both}
.task.ticking .title,.sub.ticking .title{color:var(--muted);text-decoration:line-through;text-decoration-color:var(--muted);transition:color .2s}
.task.ticking{animation:tfade .26s .08s ease-in both}
@keyframes tpop{0%{transform:scale(.8)}60%{transform:scale(1.12)}100%{transform:scale(1)}}
@keyframes tmark{from{opacity:0;transform:translateY(-1px) rotate(45deg) scale(.3)}to{opacity:1}}
@keyframes tfade{to{opacity:.35}}
/* header */
header{flex-wrap:wrap!important}
.sync{border:0!important;background:none!important;padding:0 4px!important}
@media (max-width:959px){header #view-title{font-size:24px}}
/* the editor stays the centered window it was (Malek, 22 Oct: the side panel was rejected) */
@media (prefers-reduced-motion:reduce){.pop,.overlay .editor,.task.ticking,.task.ticking .check,.task.ticking .check::after{animation:none!important}}
.sw{display:flex;align-items:center;gap:8px;font-size:14.5px;flex:1}.sw input{width:18px;height:18px;accent-color:var(--accent)}
.maincol>.bar{display:none!important}
.ts-act{display:flex;align-items:center;gap:10px;margin-inline-start:auto}
@media (max-width:959px){#pomo.pomo{bottom:calc(65px + env(safe-area-inset-bottom))!important;z-index:39}}""")
