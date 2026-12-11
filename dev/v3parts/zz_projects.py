# 25 Oct: Malek: «المشاريع بقت سيئه جدا… بقيت محتاج اضغط عشان افتح التسكات و اشوف اللي جوه المشروع نفسه».
# The projects page now shows what is inside each one right there, no need to open it:
# - a project: its open steps as normal rows (tick, timer, «النهارده»), up to 6 (plus any added in the last 2 minutes), and a line to add a step;
# - a course: the next lessons (tick, «+ النهارده»);
# - a book: «وصلت لصفحة … سجّل».
# Each block folds with its arrow (remembered), and «افتح ›» still opens the project's own page with everything.
before_section(r"""function projBlock(t){const p=projProg(t),pct=p.n?Math.round(p.d/p.n*100):0,shut=folded.has("pj:"+t.id);let inner="";
  if(!shut){
    if(t.book){const b=t.book,on=t.planDate===today();
      inner=`<form class="bk-log pj-in" data-bklog="${t.id}"><label for="bk-page-${t.id}">وصلت لصفحة</label><input id="bk-page-${t.id}" type="number" min="0" max="${b.total||5000}" value="${b.page||""}" placeholder="${b.page||0}" inputmode="numeric"><span class="bk-of">من ${b.total||0}</span><button class="btn" type="submit">سجّل</button><button type="button" class="c-today ${on?"on":""}" data-plan="${t.id}" aria-pressed="${on}">${on?"✓ النهارده":"+ النهارده"}</button></form>`}
    else if(t.course){const all=[];(t.course.chapters||[]).forEach(ch=>(ch.lessons||[]).forEach(l=>{if(!l.done)all.push([ch,l])}));
      inner=all.length?`<div class="pj-les">${all.slice(0,4).map(([ch,l],i)=>`<div class="c-lw"><button type="button" class="c-l ${i===0?"nx":""}" data-les="${t.id}|${ch.id}|${l.id}" aria-pressed="false"><span class="c-box"></span><span class="c-t">${esc(l.t)}</span></button>${lesTodayBtn(t,ch,l)}</div>`).join("")}</div>${all.length>4?`<button type="button" class="h-link pj-more" data-nav="project:${t.id}">كمان ${all.length-4} ›</button>`:""}`
        :`<div class="empty">${p.n?"كل الدروس خلصت.":"لسه مفيش دروس."} <button type="button" class="h-link" data-nav="project:${t.id}">افتح الكورس</button></div>`}
    else{const open=sortTasks(subsOf(t.id).filter(x=>x.status!=="done"));
      const fresh=Date.now()-120000,shown=open.filter((x,i)=>i<6||(x.createdAt||0)>fresh);
      inner=shown.map(s=>row(s,{timer:true,inProj:true,noArea:true})).join("")+(open.length>shown.length?`<button type="button" class="h-link pj-more" data-nav="project:${t.id}">كمان ${open.length-shown.length} ›</button>`:"")+
        `<form class="inline pj-add pj-in" data-addsub="${t.id}"><input maxlength="160" placeholder="خطوة جديدة في «${esc(clip(t.title,30))}»" aria-label="خطوة جديدة"><button class="btn" type="submit">أضف</button></form>`}}
  return `<div class="pj-blk ${shut?"shut":""}"><div class="pj-bh"><button type="button" class="fold" data-fold="pj:${t.id}" aria-expanded="${!shut}">${ARR}<span class="pj-t">${esc(t.title)}</span></button>
      <span class="pj-n">${p.n?`${p.d} من ${p.n}${p.unit?" "+p.unit:""}`:""}</span><button type="button" class="h-link pj-go" data-nav="project:${t.id}" aria-label="افتح ${esc(t.title)}">افتح ›</button></div>
    ${p.n?`<span class="pj-bar"><i style="width:${pct}%"></i></span>`:""}${inner}</div>`}""")
rep('''    <div class="pj-list">${list.map(longCard).join("")||`<div class="empty">لسه مفيش.</div>`}</div>''', '''    <div class="pj-list">${list.map(projBlock).join("")||`<div class="empty">لسه مفيش.</div>`}</div>''')
rep('''    <div class="pj-list">${bk.map(longCard).join("")||''', '''    <div class="pj-list">${bk.map(projBlock).join("")||''')
css(r"""/* projects page: what's inside each one, right there */
body .pj-blk{border-top:1px solid var(--line);padding:10px 0 4px}
body .pj-blk.shut{padding-bottom:10px}
body .pj-bh{display:flex;align-items:center;gap:10px;padding:0 16px}
body .pj-bh .fold{flex:1;min-width:0;display:flex;align-items:center;gap:6px;font-size:15.5px;font-weight:600}
body .pj-bh .pj-t{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
body .pj-go{flex:none;font-size:13.5px}
body .pj-blk>.pj-bar{margin:8px 16px 4px}
body .pj-blk .task{border-top:0}
body .pj-blk .pj-add{border-top:0;padding:4px 16px 8px}
body .pj-blk .pj-add input{font-size:14px}
body .pj-in.bk-log{padding:6px 16px 10px}
body .pj-in.bk-log input{font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:7px 10px}
body .pj-les{padding:2px 16px 4px}
body .pj-more{display:inline-block;margin:0 16px 6px;font-size:13.5px}
body .pj-blk>.empty{padding:6px 16px 8px}""")
