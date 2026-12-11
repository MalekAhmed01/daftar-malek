# ROUND 5b (22 Oct): «the hard equation» on Today — every feature stays, each detail shows only when the moment needs it.
# 1. Color labels only when a group mixes colors (and blue, the default, is never labeled).
# 2. The routine folds to one small «الروتين ✓» once it is all done; a tap opens it again.
# 3. Today's row meta: the client (or the section when there is no client), no kind.
# 4. «من الأيام اللي فاتت» is one folded line when today has other tasks (open when everything is late), remembered for the day, with «كلهم للنهارده»; «النهارده» per row shows on hover like the other tools.
# 5. «المساعد» is a small icon like the gear.

# ---------------- 1
rep('''if(k!=="blue"||lv.size>1)out+=''', '''if(k!=="blue"&&lv.size>1)out+=''')

# ---------------- 2
before_section(r"""let rtOpen=false;
const rtFold=()=>{if(rtOpen||!routineItems.length)return false;const rd=(routineDays[today()]||{}).done||{};return routineItems.every(i=>rd[i.id])};
document.addEventListener("click",e=>{if(!e.target.closest("[data-rtopen]"))return;rtOpen=true;render();const f=document.querySelector("[data-rt]");if(f)f.focus()});
""")
rep('''`<div class="today-strip"><div class="rt-strip" role="group" aria-label="الروتين">''',
    '''`<div class="today-strip">${rtFold()?`<button type="button" class="rt-done" data-rtopen="1" aria-expanded="false" aria-label="الروتين خلص كله، افتحه">الروتين <span aria-hidden="true">✓</span></button>`:""}<div class="rt-strip ${rtFold()?"rt-hide":""}" role="group" aria-label="الروتين">''')

# ---------------- 3
rep('''  if(!noArea)meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);''',
    '''  if(!noArea&&!(view==="today"&&t.client&&!parent))meta.push(`<span class="tag">${esc(AREA[t.area]||"")}</span>`);''')
rep('''  if(kindName(t)&&!parent)meta.push(''', '''  if(kindName(t)&&!parent&&view!=="today")meta.push(''')

# ---------------- 4
before_section(r"""let lateFoldable=false,lateSet=null;try{const v=localStorage.getItem("lateFold")||"";if(v.startsWith(today()+":"))lateSet=v.split(":")[1]}catch(_){}
const lateShut=()=>lateSet?lateSet==="shut":lateFoldable;
document.addEventListener("click",e=>{const b=e.target.closest('[data-fold="t:late"]');if(!b)return;e.stopImmediatePropagation();
  lateSet=lateShut()?"open":"shut";try{localStorage.setItem("lateFold",today()+":"+lateSet)}catch(_){}render();const nb=document.querySelector('[data-fold="t:late"]');if(nb)nb.focus()},true);
""")
# folded only when today has other tasks to show; when everything is late the group stays open
rep('''  const now=todayList.filter(t=>!lateIds.has(t.id));''', '''  const now=todayList.filter(t=>!lateIds.has(t.id));lateFoldable=now.length>0;''')
rep('''function foldSectionP(key,title,list,opts,act=""){const shut=folded.has(key);''',
    '''function foldSectionP(key,title,list,opts,act=""){const shut=key==="t:late"?lateShut():folded.has(key);''')
rep('''body .task>.tools .mini.keep-today{opacity:1!important;display:inline-flex!important;color:var(--accent)}''',
    '''body .task>.tools .mini.keep-today{color:var(--accent)}''')

css(r"""/* round 5b */
.rt-strip.rt-hide{display:none!important}
.rt-done{all:unset;cursor:pointer;font-size:13.5px;color:var(--done);padding:4px 12px;border-radius:99px;border:1px solid var(--line);background:var(--sheet)}
.rt-done:hover{background:var(--paper)}.rt-done:focus-visible{box-shadow:0 0 0 2px var(--accent)}
body header .ai-fab{all:unset;order:2;box-sizing:border-box;cursor:pointer;width:36px;height:36px;display:grid;place-items:center;border-radius:999px;border:1px solid var(--line);color:var(--accent);background:var(--sheet);font-size:16px}
body header .ai-fab .lbl{display:none}
body header .ai-fab:hover{background:var(--paper)}body header .ai-fab:focus-visible{box-shadow:0 0 0 2px var(--accent)}""")
