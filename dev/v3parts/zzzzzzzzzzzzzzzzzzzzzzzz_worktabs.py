# 3 Dec 2026: tabs inside «شغل». A tab is a `kind` of the work area (same thing the other areas already have, same settings chips),
# so nothing new is stored: tasks keep `kind`, `config/areas.kinds.work` holds the tab list. The user adds/renames/hides tabs
# (e.g. «شغل الشركة» and «شغل خاص») from the Work page itself or from Settings. Work has no tabs until the user adds one.

# settings: «شغل» can have types now
rep('''const kinds=k==="work"?`<span class="ar-note">${FIXED.work}</span>`:`''', '''const kinds=`''')
rep('''work:"«شغل» بيتقسم بالعميل، ومن غير أنواع."''', '''work:"كل نوع هنا بيبقى تاب جوه «شغل»."''')

before_section(r"""const WT_AREAS=new Set(["work"]);
let wtKind="",wtAdding=false;try{wtKind=localStorage.getItem("wtKind")||""}catch(_){}
const wtList=()=>(KINDS.work||[]).filter(k=>!KHIDE.has("work:"+k[0]));
const wtActive=()=>wtKind==="__none"||wtList().some(k=>k[0]===wtKind)?wtKind:"";
function wtFilter(l){const a=wtActive();return !a?l:a==="__none"?l.filter(t=>!t.kind):l.filter(t=>t.kind===a)}
const wtKindFor=area=>area==="work"&&view==="all"&&areaFilter==="work"&&wtActive()&&wtActive()!=="__none"?wtActive():"";
function wtStrip(){if(areaFilter!=="work")return "";
  const ks=wtList(),open=tasks.filter(t=>isOpen(t)&&isTop(t)&&t.area==="work");
  const cnt=k=>open.filter(t=>t.kind===k).length,none=open.filter(t=>!t.kind||!ks.some(k=>k[0]===t.kind)).length,a=wtActive();
  const tab=(key,label,n)=>`<button type="button" class="wt-tab" data-wtk="${key}" aria-pressed="${a===key}">${esc(label)}${n!=null?`<small>${n}</small>`:""}</button>`;
  const form=wtAdding?`<form class="wt-form" id="wt-form"><input id="wt-name" maxlength="24" placeholder="اسم التاب" aria-label="اسم التاب"><button class="btn" type="submit">أضف</button><button type="button" class="h-link" data-wtadd="0">إلغاء</button></form>`
    :`<button type="button" class="wt-tab wt-add" data-wtadd="1">+ تاب</button>`;
  const presets=!ks.length&&!wtAdding?`<div class="wt-hint">قسّم الشغل لتابات: <button type="button" class="h-link" data-wtpre="شغل الشركة">+ شغل الشركة</button> <button type="button" class="h-link" data-wtpre="شغل خاص">+ شغل خاص</button> أو اكتب اسم تاني.</div>`:"";
  return `<div class="wt-tabs" role="group" aria-label="تابات الشغل">${ks.length?tab("","الكل",open.length)+ks.map(k=>tab(k[0],k[1],cnt(k[0]))).join("")+(none?tab("__none","من غير تاب",none):""):""}${form}${ks.length?`<button type="button" class="h-link wt-edit" data-nav="settings">تعديل التابات</button>`:""}</div>${presets}`}
async function kindAdd(area,name){name=String(name||"").trim().slice(0,24);if(!name||!KINDS[area])return null;
  const ex=KINDS[area].find(k=>k[1]===name);if(ex){toast("النوع ده موجود");return ex[0]}
  const key="k"+sid().slice(-5);KINDS[area].push([key,name]);
  try{const list=AREAS.map(a=>[a[0],a[1]]),names=Object.fromEntries(list),kinds={};Object.keys(KINDS).forEach(k=>{kinds[k]=KINDS[k].map(x=>[x[0],x[1]])});
    await db.collection("config").doc("areas").set({list,names,kinds,hidden:[...KHIDE]});areaCfg={list,names,kinds,hidden:[...KHIDE]};applyAreaCfg()}
  catch(_){KINDS[area].pop();toast("ماتحفظش، جرّب تاني");return null}
  toast("اتضاف «"+name+"»");return key}
async function wtAddTab(name){const key=await kindAdd("work",name);if(!key)return;
  wtKind=key;try{localStorage.setItem("wtKind",wtKind)}catch(_){}wtAdding=false;render()}
document.addEventListener("click",e=>{
  const t=e.target.closest("[data-wtk]");if(t){e.stopPropagation();wtKind=t.dataset.wtk;try{localStorage.setItem("wtKind",wtKind)}catch(_){}render();return}
  const a=e.target.closest("[data-wtadd]");if(a){e.stopPropagation();wtAdding=a.dataset.wtadd==="1";render();if(wtAdding){const i=$("#wt-name");if(i)i.focus()}return}
  const p=e.target.closest("[data-wtpre]");if(p){e.stopPropagation();wtAddTab(p.dataset.wtpre)}},true);
document.addEventListener("submit",e=>{const f=e.target.closest("#wt-form");if(!f)return;e.preventDefault();e.stopPropagation();wtAddTab($("#wt-name").value)},true);
""")

# the Work page: strip under the quick-add box, list filtered by the active tab
rep('''    v.innerHTML=quickAdd2()+areas.map(a=>{const l=sortTasks(open.filter(t=>t.area===a&&isTop(t)));return areaFilter?section(''',
    '''    v.innerHTML=quickAdd2()+wtStrip()+areas.map(a=>{let l=sortTasks(open.filter(t=>t.area===a&&isTop(t)));if(areaFilter&&a==="work")l=wtFilter(l);return areaFilter?section(''')
# a task added from a tab lands in that tab
rep('''{title,area:$("#qa-area").value,kind:"",pri:qaPri,''', '''{title,area:$("#qa-area").value,kind:qaKindEff(),pri:qaPri,''')

css(r"""/* 3 Dec: tabs inside Work */
.wt-tabs{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;padding:6px 0 10px}
body .wt-tab{all:unset;box-sizing:border-box;cursor:pointer;display:inline-flex;align-items:center;gap:6px;min-height:34px;padding:0 14px;border-radius:99px;border:1px solid var(--line);font-size:14px;color:var(--ink)}
body .wt-tab small{color:var(--muted);font-size:12px;font-variant-numeric:tabular-nums}
body .wt-tab:hover{background:var(--accent-soft)}
body .wt-tab:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body .wt-tab[aria-pressed="true"]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent);font-weight:600}
body .wt-add{border-style:dashed;color:var(--muted)}
.wt-form{display:flex;gap:8px;align-items:center}
.wt-form input{font:inherit;padding:6px 12px;border:1px solid var(--line);border-radius:99px;background:var(--paper);color:inherit;min-height:34px;width:150px}
.wt-edit{margin-inline-start:auto;font-size:13px}
.wt-hint{font-size:13.5px;color:var(--muted);padding:0 0 10px}
@media (pointer:coarse){body .wt-tab,.wt-form input{min-height:44px}}""")

# ---- the same «area, then its type» picker in the task editor and in the quick-add box ----
# editor: the type field is always there, with «+ نوع جديد» (saved straight to that area)
rep("""<div class="field" id="kind-field"><label for="f-kind">النوع</label><select id="f-kind"></select></div>""",
    """<div class="field" id="kind-field"><label for="f-kind">النوع</label><select id="f-kind"></select><input id="f-kindnew" hidden maxlength="24" placeholder="اسم النوع الجديد، واضغط Enter" aria-label="اسم النوع الجديد"></div>""")
rep("""+ks.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("");""",
    """+ks.map(([k,n])=>`<option value="${k}">${esc(n)}</option>`).join("")+`<option value="__new">+ نوع جديد…</option>`;{const n=$("#f-kindnew");if(n){n.hidden=true;n.value=""}}""")
rep("""$("#kind-field").hidden=!ks.length;syncStage()}""", """$("#kind-field").hidden=false;syncStage()}""")
rep("""kind:par?(par.kind||""):(area==="work"?"":$("#f-kind").value)""", """kind:par?(par.kind||""):($("#f-kind").value==="__new"?"":$("#f-kind").value)""")
before_section(r"""document.addEventListener("change",e=>{if(e.target.id!=="f-kind"||e.target.value!=="__new")return;const n=$("#f-kindnew");n.hidden=false;n.focus()},true);
document.addEventListener("keydown",async e=>{if(e.target.id!=="f-kindnew"||e.key!=="Enter")return;e.preventDefault();e.stopPropagation();
  const key=await kindAdd($("#f-area").value,e.target.value);if(key){fillKinds(key);syncStage()}else{fillKinds("")}},true);
document.addEventListener("blur",e=>{if(e.target.id==="f-kindnew"&&!e.target.value.trim()){fillKinds("")}},true);
""")
# quick add: «# القسم» then a type button for that area
rep("""<span id="qa-arealbl">${esc(AREA[qaAreaSel]||"")}</span></button>""",
    """<span id="qa-arealbl">${esc(AREA[qaAreaSel]||"")}</span></button>${qaKindAdding?`<input id="qa-kindnew" class="qa-kindnew" maxlength="24" placeholder="اسم النوع" aria-label="اسم النوع الجديد">`:`<button type="button" class="qa-t" id="qa-kindbtn" aria-haspopup="menu" aria-expanded="false" title="النوع"><span id="qa-kindlbl">${esc(qaKindName()||"النوع")}</span></button>`}""")
rep("""const a=e.target.closest("[data-qaarea]");if(a){qaAreaSel=a.dataset.qaarea;""", """const a=e.target.closest("[data-qaarea]");if(a){qaAreaSel=a.dataset.qaarea;qaKindSel="";""")
rep("""const al=$("#qa-arealbl");if(al)al.textContent=AREA[qaAreaSel]||"";""", """const al=$("#qa-arealbl");if(al)al.textContent=AREA[qaAreaSel]||"";const kl=$("#qa-kindlbl");if(kl)kl.textContent=qaKindName()||"النوع";""")
rep("""$("#f-area").value=a;fillKinds("");if(a==="work")""", """$("#f-area").value=a;fillKinds(qaKindEff());if(a==="work")""")
before_section(r"""let qaKindSel="",qaKindAdding=false;
const qaKindEff=()=>{const a=qaAreaSel||"work";const ok=k=>k&&(KINDS[a]||[]).some(x=>x[0]===k);return ok(qaKindSel)?qaKindSel:(ok(wtKindFor(a))?wtKindFor(a):"")};
const qaKindName=()=>{const k=qaKindEff();return k?(((KINDS[qaAreaSel]||[]).find(x=>x[0]===k))||[])[1]||"":""};
document.addEventListener("click",e=>{
  const b=e.target.closest("#qa-kindbtn");if(b){e.stopPropagation();const a=qaAreaSel||"work";
    openMenu(b,mi('data-qakind=""',"من غير نوع",{checked:!qaKindEff()})+(KINDS[a]||[]).filter(k=>!KHIDE.has(a+":"+k[0])).map(([k,n])=>mi(`data-qakind="${k}"`,esc(n),{checked:qaKindEff()===k})).join("")+mi('data-qakind="__new"',"+ نوع جديد"),"النوع");return}
  const m=e.target.closest("[data-qakind]");if(m){e.stopPropagation();const v=m.dataset.qakind;closeMenu(true);
    if(v==="__new"){qaKindAdding=true;render();setTimeout(()=>{const i=$("#qa-kindnew");if(i)i.focus()},0);return}
    qaKindSel=v;paintQa();setTimeout(()=>{const i=$("#qa-title");if(i)i.focus()},0)}},true);
document.addEventListener("keydown",async e=>{if(e.target.id!=="qa-kindnew")return;
  if(e.key==="Escape"){qaKindAdding=false;render();return}
  if(e.key!=="Enter")return;e.preventDefault();e.stopPropagation();const key=await kindAdd(qaAreaSel||"work",e.target.value);qaKindAdding=false;if(key)qaKindSel=key;render()},true);
""")
css(r"""body .qa-kindnew{font:inherit;font-size:13.5px;padding:0 10px;min-height:32px;border:1px solid var(--line);border-radius:10px;background:var(--paper);color:inherit;width:120px}""")
