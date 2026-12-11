# ROUND 5 (22 Oct, design review 1-3): the color is never the only signal; less above the first task; late tasks ask for a decision.
# 1. Priority: the box shape differs (red: filled tint, blue: plain, black: dashed) and Today's groups get a small label per color run.
# 2. Header: the progress sits on the date line, with «كلود كاتبلك نوت» and «انسخ للورقة» next to it; the routine is the only strip left.
# 3. «من الأيام اللي فاتت»: one button moves them all to today, and each row has «النهارده» so they can be decided one by one.

# ---------------- 1. priority runs inside Today's groups
before_section(r"""const PRI_KEY=t=>t.pri==="red"?"red":t.pri==="black"||!t.pri?"black":"blue";
function priRuns(list,opts){const lv=new Set(list.map(PRI_KEY));let prev=null,out="";
  list.forEach(t=>{const k=PRI_KEY(t);if(k!==prev){prev=k;if(k!=="blue"||lv.size>1)out+=`<div class="pri-run p-${k}"><i class="pdot p-${k}" aria-hidden="true"></i>${PRI_N[k]}</div>`}out+=row(t,opts)});return out}
function foldSectionP(key,title,list,opts,act=""){const shut=folded.has(key);
  return `<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="${key}" aria-expanded="${!shut}">${ARR}${title}</button>${act}<small>${list.length}</small></h2>${shut?"":priRuns(list,opts)}</section>`}
""")
rep('''  const grp=(key,title,list,opts,extra="")=>list.length?foldSection(key,`<span class="h-t">${title}${extra}</span>`,list,opts,""):"";''',
    '''  const grp=(key,title,list,opts,extra="",act="")=>list.length?foldSectionP(key,`<span class="h-t">${title}${extra}</span>`,list,opts,act):"";''')
# the box says the color too, for screen readers
rep('''    <button class="check" data-toggle="${t.id}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}">${done?"✓":""}</button>
    <div class="body" data-edit="${t.id}">''', '''    <button class="check" data-toggle="${t.id}" type="button" aria-label="${done?"رجّعه مفتوح":"خلص"}، ${PRI_N[PRI_KEY(t)]}">${done?"✓":""}</button>
    <div class="body" data-edit="${t.id}">''')

# ---------------- 2. header: date · progress · actions on one line; routine alone under the quick box
rep('''      <div class="date" id="today-label"></div>
    </div>''', '''      <div class="h-sub"><div class="date" id="today-label"></div></div>
    </div>''')
# the counts box keeps its place in the markup (patch_github anchors on it) and moves next to the date on load
before_section(r"""{const hs=document.querySelector("header .h-sub"),c=document.getElementById("counts");if(hs&&c)hs.append(c)}
""")
rep('''<span class="dp-bar"><i style="transform:scaleX(${Math.round(dn/tot*100)/100})"></i></span></div>`:"";}''',
    '''<span class="dp-bar"><i style="transform:scaleX(${Math.round(dn/tot*100)/100})"></i></span></div>`:"";
   if(view==="today"){const pr=notes.filter(n=>n.by==="claude"&&!n.resolved).length;
     $("#counts").innerHTML+=`<div class="ts-act">${pr?`<button type="button" class="hint-chip" data-goto="notes">كلود كاتبلك ${pr===1?"نوت":pr+" نوتس"}</button>`:""}<button type="button" class="h-link paper-l" data-paper="1">انسخ للورقة</button></div>`}}''')
rep('''      <div class="ts-act">${pendingReview?`<button type="button" class="hint-chip" data-goto="notes">كلود كاتبلك ${pendingReview===1?"نوت":pendingReview+" نوتس"}</button>`:""}<button type="button" class="h-link paper-l" data-paper="1">انسخ للورقة</button></div></div>`+''',
    '''      </div>`+''')
rep('''<span class="rt-l">الروتين <small>''', '''<span class="rt-l"><span class="rt-w">الروتين </span><small>''')

# ---------------- 3. late tasks: decide, all at once or one by one
rep('''    grp("t:late","من الأيام اللي فاتت",sortTasks(late),{timer:true},`<small class="h-note">ماخلصوش، فاترحّلوا للنهارده</small>`)+''',
    '''    grp("t:late","من الأيام اللي فاتت",sortTasks(late),{timer:true,lateRow:true},"",`<button type="button" class="late-all" data-lateall="1">كلهم للنهارده</button>`)+''')
rep('''function row(t,{showPlan=true,noArea=false,noClient=false,timer=false,noDone=false}={}){''',
    '''function row(t,{showPlan=true,noArea=false,noClient=false,timer=false,noDone=false,lateRow=false}={}){''')
rep('''<div class="tools">${timer||pomo&&pomo.id===t.id?''', '''<div class="tools">${lateRow?`<button class="mini keep-today" type="button" data-keeptoday="${t.id}" aria-label="${esc(t.title)}: النهارده">النهارده</button>`:""}${timer||pomo&&pomo.id===t.id?''')
before_section(r"""document.addEventListener("click",async e=>{
  const k=e.target.closest("[data-keeptoday]");if(k){const t=tasks.find(x=>x.id===k.dataset.keeptoday);if(!t)return;const was=t.planDate;
    await write(t.id,{planDate:today()});render();toast("اتحط في النهارده",async()=>{await write(t.id,{planDate:was});render()});return}
  if(!e.target.closest("[data-lateall]"))return;
  const late=tasks.filter(t=>inToday(t)&&!t.repeat&&!isLong(t)&&t.planDate&&t.planDate<today());if(!late.length)return;
  const was=late.map(t=>[t.id,t.planDate]);
  for(const t of late)await write(t.id,{planDate:today()});
  render();toast(late.length===1?"اتحط في النهارده":`اتحطوا في النهارده (${late.length})`,async()=>{for(const [id,d] of was)await write(id,{planDate:d});render()})});
""")
# the row menu also offers «النهارده» for a late task
rep('''      ${t.repeat?"":`<button type="button" role="menuitem" data-tomorrow="${t.id}"><span>بكره</span></button>`}''',
    '''      ${!t.repeat&&t.planDate&&t.planDate<today()&&!isLong(t)?`<button type="button" role="menuitem" data-keeptoday="${t.id}"><span>النهارده</span></button>`:""}
      ${t.repeat?"":`<button type="button" role="menuitem" data-tomorrow="${t.id}"><span>بكره</span></button>`}''')

css(r"""/* round 5: priority shape, run labels, header line, late decisions */
body .task.p-red .check,body .sub.p-red .check{border-width:2.5px;background:color-mix(in srgb,var(--red) 16%,transparent)}
body .task.p-black .check,body .sub.p-black .check{border-style:dashed}
body .task.is-done .check{border-style:solid}
.pri-run{display:flex;align-items:center;gap:6px;padding:8px 16px 0;line-height:16px;font-size:12.5px;font-weight:600;color:var(--muted);border-top:1px solid var(--line)}
body .pri-run+.task{border-top:0;padding-top:6px}
.pri-run.p-red{color:var(--red)}
.pri-run .pdot{width:8px;height:8px}
.section h2 .late-all{all:unset;cursor:pointer;margin-inline-start:auto;font-size:13.5px;font-weight:500;color:var(--accent);padding:3px 12px;border-radius:99px;background:var(--accent-soft);white-space:nowrap}
.section h2 .late-all:hover{filter:brightness(.97)}.section h2 .late-all:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.section h2 .late-all+small{margin-inline-start:8px}
body .task>.tools .mini.keep-today{opacity:1!important;display:inline-flex!important;color:var(--accent)}
header .h-sub{display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;margin-top:2px}
header .h-sub #counts{order:0!important;flex-basis:auto!important;display:flex;align-items:center;gap:14px;flex-wrap:wrap}
header .h-sub #counts .dp-bar{width:72px!important}
header .h-sub .ts-act{display:flex;align-items:center;gap:8px;margin:0}
header .h-sub .ts-act .hint-chip{padding:3px 10px;font-size:13px}
header .h-sub .ts-act button{white-space:nowrap}
@media (max-width:640px){
  body .rt-w{display:none}body .today-strip{gap:0!important}
  body header{display:grid!important;grid-template-columns:1fr auto auto auto;align-items:center;gap:2px 8px}
  body header .h-title{display:contents}
  body header #view-title{grid-column:1;grid-row:1}
  body header .h-sub{grid-column:1/-1;grid-row:2;gap:4px 12px}
  body header #sync,body header #ai-fab,body header #open-settings{grid-row:1}
  header .h-sub #counts .dp-bar{display:none!important}
  header .h-sub #counts{gap:4px 12px}
  body .task>.tools .mini.keep-today{display:none!important}}""")
