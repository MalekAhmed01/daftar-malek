import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---- one family, Readex Pro, hierarchy by weight and size (Lalezar was too heavy for small text)
rep('''family=IBM+Plex+Sans+Arabic:wght@400;500;600&family=Reem+Kufi:wght@500;700&display=swap''',
    '''family=Readex+Pro:wght@400;500;600;700&display=swap''')
rep('''--f-display:"Reem Kufi","IBM Plex Sans Arabic",system-ui,sans-serif;''',
    '''--f-display:"Readex Pro","IBM Plex Sans Arabic",system-ui,sans-serif;''')
rep('''--f-body:"IBM Plex Sans Arabic",system-ui,"Segoe UI",Tahoma,sans-serif;''',
    '''--f-body:"Readex Pro","IBM Plex Sans Arabic",system-ui,"Segoe UI",Tahoma,sans-serif;''')

# ---- UI refinements, layered after the base styles
rep('''</style>
''', '''</style>
<style>
/* refinement pass: plain sheets instead of graph paper, one type family with a weight scale */
h1{font-weight:700;font-size:32px;letter-spacing:0}
.counts{gap:8px}
.counts span{background:var(--sheet);border:1px solid var(--line);border-radius:999px;padding:3px 12px;display:inline-flex;align-items:baseline;gap:6px}
.counts b{font-weight:600;font-size:17px;margin:0}
.tabs{padding:5px;border-radius:12px}
.tabs button{font-weight:500;font-size:15px;padding:8px 14px;border-radius:8px}
.tabs button[aria-selected="true"]{background:var(--accent);color:var(--sheet)}
.bar{justify-content:flex-start}
.bar .legend{margin-inline-start:auto}
.btn{font-weight:500;font-size:14.5px;padding:8px 16px;border-radius:9px}
.sheet{background-image:none;background:transparent;border:0;display:flex;flex-direction:column;gap:14px}
.sheet>.section,.sheet>.proj,.sheet>form.proj,.sheet>.compose,.sheet>.empty{background:var(--sheet);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.sheet>.proj:first-child{border-radius:14px}
.section{padding:0}
.section h2{font-weight:600;font-size:18px;padding:14px 16px 8px;align-items:center}
.section h2 small{background:var(--paper);border-radius:999px;padding:1px 9px;font-size:12px}
.task{padding:12px 16px;transition:background .12s}
.task:hover{background:color-mix(in srgb,var(--sheet) 94%,var(--ink))}
.task>.body .title{font-weight:500;font-size:15.5px;line-height:1.55}
.task.is-done>.body .title{font-weight:400}
.check{width:24px;height:24px;border-radius:7px;margin-top:3px}
.meta{gap:4px 12px}
.tools{display:flex;gap:6px;align-items:flex-start}
.mini{border-radius:999px;padding:3px 11px}
.mini.on{background:var(--accent-soft)}
.proj-head :is(h2,h3){font-weight:600;font-size:19px}
.editor h3{font-weight:600;font-size:20px}
.routine{padding:2px 16px 16px}
.empty{padding:6px 16px 16px}
.legend .dot{display:inline-block}
.quick{display:flex;gap:6px;padding:0 16px 12px;flex-wrap:wrap}
.quick input{flex:1 1 120px;min-width:0;font:inherit;font-size:15px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:8px 11px}
.quick select{font:inherit;font-size:14px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:6px 8px}
.quick input:focus-visible,.quick select:focus-visible,.inline input:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
@media (prefers-reduced-motion:reduce){.task{transition:none}}
</style>
''', 1)

# ---- rows: no repeated section/client tags where the heading already says it; shorter plan button
rep('''function row(t,{showPlan=true}={}){''', '''function row(t,{showPlan=true,noArea=false,noClient=false}={}){''')
rep('''  meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);
  if(t.client&&!parent)meta.push(''', '''  if(!noArea)meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);
  if(t.client&&!parent&&!noClient)meta.push(''')
rep('''${planned||late?"شيل من النهارده":"للنهارده"}</button>`:"";''',
    '''${planned||late?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`:"";''')
rep('''${planned||late?"شيل من النهارده":"للنهارده"}</button>`}</div>`;''',
    '''${planned||late?(view==="today"?"أجّل":"✓ النهارده"):"+ النهارده"}</button>`}</div>`;''')
rep('''sortTasks(open.filter(t=>t.area===a&&isTop(t))),{},''', '''sortTasks(open.filter(t=>t.area===a&&isTop(t))),{noArea:true},''')
rep('''${sortTasks(open).map(t=>row(t)).join("")}''', '''${sortTasks(open).map(t=>row(t,{noArea:true,noClient:true})).join("")}''')

# ---- toolbar (new task, paper copy, colour legend) only where tasks are listed
rep('''  $("#chips").hidden=view!=="all";''', '''  $("#chips").hidden=view!=="all";const tb=document.querySelector(".wrap>.bar");if(tb)tb.hidden=!(view==="today"||view==="all");''')

# ---- notes: hide the review section when empty
rep('''`<section class="section"><h2>محتاج مراجعة<small>${rev.length}</small></h2>${rev.length?rev.map(card).join(""):`<div class="empty">مفيش حاجة مستنية مراجعة.</div>`}</section>`+''',
    '''(rev.length?`<section class="section"><h2>محتاج مراجعة<small>${rev.length}</small></h2>${rev.map(card).join("")}</section>`:"")+''')

# ---- week: shorter done list
rep('''.slice(0,30),{showPlan:false},"لسه مفيش حاجة خلصت.");''', '''.slice(0,15),{showPlan:false},"لسه مفيش حاجة خلصت.");''')

# ---- today: quick add at the top of the plan (type, Enter, it lands in today's plan)
rep('''      section("خطة النهارده",plan,{},''', '''      quickAdd()+section("خطة النهارده",plan,{},''')
rep('''const fmtShort=s=>''', '''function quickAdd(){
  let a="work";try{a=localStorage.getItem("qaArea")||"work"}catch(_){}
  if(!AREA[a])a="work";
  return `<section class="section"><form class="quick" id="quick-add" style="padding-top:14px">
    <input id="qa-title" maxlength="160" placeholder="تاسك جديد للنهارده… اكتب واضغط Enter" aria-label="تاسك جديد للنهارده">
    <select id="qa-area" aria-label="القسم">${AREAS.map(([k,n])=>`<option value="${k}" ${k===a?"selected":""}>${n}</option>`).join("")}</select>
    <button class="btn primary" type="submit">أضف</button></form></section>`;
}
document.addEventListener("change",e=>{if(e.target.id==="qa-area")try{localStorage.setItem("qaArea",e.target.value)}catch(_){}});
document.addEventListener("submit",async e=>{
  if(e.target.id!=="quick-add")return;e.preventDefault();
  const inp=$("#qa-title");const title=inp.value.trim();if(!title)return;inp.value="";
  await write("t"+sid(),{title,area:$("#qa-area").value,kind:"",pri:"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:today(),createdAt:Date.now(),doneAt:null,doneDate:null},true);
  render();toast("اتضاف لخطة النهارده");
});
const fmtShort=s=>''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
