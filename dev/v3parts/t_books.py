# 25 Oct: books (Malek's subtask «محتاج اضيف فيتشر للكتب و تراكر لأي كتاب»).
# A book is a long-term task like a course, counted in pages: `book:{total, page, author, log:[{d, from, to}]}`.
# - «المشاريع» has a «كتب» group: name + number of pages adds one.
# - A book's page: where you are, a bar, «وصلت لصفحة …» to log reading, pace and how long is left, the reading days (folded),
#   «+ النهارده» to put it in today's plan, and «خلصته» once you reach the last page.
# - In any list the book row says «ص 45 من 300».

rep('''const isLong=t=>!!t&&!t.parentId&&(!!t.long||!!t.course||''', '''const isLong=t=>!!t&&!t.parentId&&(!!t.long||!!t.course||!!t.book||''')
rep('''function projProg(t){if(t.course){''', '''function projProg(t){if(t.book){const b=t.book;return {d:Math.min(b.page||0,b.total||0),n:b.total||0,next:"",unit:"صفحة"}}if(t.course){''')
rep('''function projectsView(){const all=projItems();const pj=all.filter(t=>!t.course),cs=all.filter(t=>t.course);''',
    '''function projectsView(){const all=projItems();const pj=all.filter(t=>!t.course&&!t.book),cs=all.filter(t=>t.course),bk=all.filter(t=>t.book);''')
rep('''  return grp("مشاريع",pj,"proj","مشروع جديد")+grp("كورسات",cs,"course","كورس جديد")}''',
    '''  return grp("مشاريع",pj,"proj","مشروع جديد")+grp("كورسات",cs,"course","كورس جديد")+
    `<section class="section pj-sec"><h2><span class="h-t">كتب</span><small>${bk.length}</small></h2>
    <div class="pj-list">${bk.map(longCard).join("")||`<div class="empty">لسه مفيش. ضيف الكتاب اللي بتقراه وعدد صفحاته.</div>`}</div>
    <form class="inline pj-add bk-add" data-bkadd="1"><input id="bk-title" maxlength="160" placeholder="كتاب جديد" aria-label="اسم الكتاب"><input id="bk-total" type="number" min="1" max="5000" placeholder="كام صفحة" aria-label="عدد الصفحات"><button class="btn" type="submit">أضف</button></form></section>`}''')
rep('''    ${t.course?`<section class="section pj-course">${courseBlock2(t)}</section>`''', '''    ${t.book?bookBlock(t):t.course?`<section class="section pj-course">${courseBlock2(t)}</section>`''')
rep('''    {const nx=courseNext(t.course);if(nx&&t.status!=="done")meta.push(`<span class="tag next-les">الجاي: ${esc(clip(nx.l.t,34))}</span>`)}}''',
    '''    {const nx=courseNext(t.course);if(nx&&t.status!=="done")meta.push(`<span class="tag next-les">الجاي: ${esc(clip(nx.l.t,34))}</span>`)}}
  if(t.book&&t.status!=="done"&&t.book.total)meta.push(`<span class="tag next-les">ص ${Math.min(t.book.page||0,t.book.total)} من ${t.book.total}</span>`);''')

before_section(r"""function bookPace(b){const since=daysAgo(13);const log=(b.log||[]).filter(x=>x.d>=since);
  const pages=log.reduce((a,x)=>a+Math.max(0,(x.to||0)-(x.from||0)),0);const days=new Set(log.map(x=>x.d)).size;
  return {pages,days,perDay:days?pages/14:0}}
function bookBlock(t){const b=t.book||{},total=b.total||0,page=Math.min(b.page||0,total),left=Math.max(0,total-page);
  const pc=bookPace(b),eta=pc.perDay>0&&left?Math.ceil(left/pc.perDay):0;
  const on=t.planDate===today();
  const byDay={};(b.log||[]).forEach(x=>{const r=byDay[x.d]||(byDay[x.d]={from:x.from,to:x.to});r.from=Math.min(r.from,x.from);r.to=Math.max(r.to,x.to)});
  const days=Object.keys(byDay).sort().reverse();const shut=!folded.has("bk-log:"+t.id);
  return `<section class="section bk"><div class="bk-now">
      ${b.author?`<div class="bk-author">${esc(b.author)}</div>`:""}
      <form class="bk-log" data-bklog="${t.id}"><label for="bk-page-${t.id}">وصلت لصفحة</label><input id="bk-page-${t.id}" type="number" min="0" max="${total||5000}" value="${page||""}" placeholder="${page}" inputmode="numeric"><span class="bk-of">من ${total}</span><button class="btn primary" type="submit">سجّل</button>
        <button type="button" class="c-today ${on?"on":""}" data-plan="${t.id}" aria-pressed="${on}">${on?"✓ النهارده":"+ النهارده"}</button></form>
      <div class="bk-stats">${left?`<span>فاضل <b>${left}</b> صفحة</span>`:`<span><b>وصلت لآخر الكتاب.</b></span>`}
        ${pc.pages?`<span>آخر أسبوعين: ${pc.pages} صفحة في ${pc.days===1?"يوم واحد":pc.days===2?"يومين":pc.days+(pc.days<=10?" أيام":" يوم")}</span>`:""}
        ${eta?`<span>بالمعدل ده هتخلصه في حوالي ${eta} ${eta===1?"يوم":eta===2?"يومين":eta<=10?"أيام":"يوم"}</span>`:""}</div>
      ${!left&&total&&t.status!=="done"?`<div class="next"><button class="mini" type="button" data-toggle="${t.id}">علّم الكتاب خلص</button></div>`:""}
      <div class="bk-set"><label>عدد الصفحات<input type="number" min="1" max="5000" value="${total}" data-bktotal="${t.id}"></label><label>الكاتب<input maxlength="60" value="${esc(b.author||"")}" data-bkauthor="${t.id}" placeholder="اختياري"></label></div></div></section>
    ${days.length?`<section class="section ${shut?"folded":""}"><h2><button type="button" class="fold" data-fold="bk-log:${t.id}" aria-expanded="${!shut}">${ARR}أيام القراية</button><small>${days.length}</small></h2>
      ${shut?"":`<div class="bk-days">${days.map(d=>`<div class="bk-day"><span>${esc(dayName(d))} ${esc(fmtShort(d))}</span><span>ص ${byDay[d].from} ← ${byDay[d].to} · <b>${byDay[d].to-byDay[d].from}</b> صفحة</span></div>`).join("")}</div>`}</section>`:""}`}
async function setBook(id,fn){const t=tasks.find(x=>x.id===id);if(!t||!t.book)return;const b=JSON.parse(JSON.stringify(t.book));fn(b);await write(id,{book:b})}
document.addEventListener("submit",async e=>{const f=e.target;if(!f.dataset)return;
  if(f.dataset.bkadd){e.preventDefault();e.stopPropagation();const title=$("#bk-title").value.trim(),total=Math.min(5000,Math.max(0,parseInt($("#bk-total").value)||0));
    if(!title){$("#bk-title").focus();return}if(!total){toast("اكتب عدد صفحات الكتاب");$("#bk-total").focus();return}
    const id="t"+sid();await write(id,{title,area:"study",kind:"",pri:"blue",client:"",stage:"",due:"",notes:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,book:{total,page:0,author:"",log:[]}},true);
    goView("project:"+id);return}
  if(f.dataset.bklog){e.preventDefault();const id=f.dataset.bklog,t=tasks.find(x=>x.id===id);if(!t)return;const inp=f.querySelector("input");
    const total=t.book.total||5000,to=Math.min(total,Math.max(0,parseInt(inp.value)||0)),from=t.book.page||0;
    if(to===from){toast("ده نفس المكان اللي كنت فيه");return}
    await setBook(id,b=>{b.page=to;if(to>from)(b.log=b.log||[]).push({d:today(),from,to})});
    toast(to>from?`اتسجل: ${to-from} صفحة`+(to>=total?" · وصلت لآخر الكتاب":""):"رجعت لصفحة "+to)}},true);
document.addEventListener("change",async e=>{const el=e.target;if(!el.dataset)return;
  if(el.dataset.bktotal){const v=Math.min(5000,Math.max(1,parseInt(el.value)||0));if(v)await setBook(el.dataset.bktotal,b=>{b.total=v})}
  if(el.dataset.bkauthor!==undefined){const v=el.value.trim().slice(0,60);await setBook(el.dataset.bkauthor,b=>{b.author=v})}});""")

css(r"""/* books */
body .bk-add input[type=number]{flex:0 0 7em;width:7em}
body .bk input{font:inherit;font-size:14.5px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:9px;padding:8px 10px}
body .bk input:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
body .bk-now{display:flex;flex-direction:column;gap:12px;padding:14px 16px}
body .bk-author{color:var(--muted);font-size:14px}
body .bk-log{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:0}
body .bk-log label{font-size:15px;font-weight:600}
body .bk-log input{width:6.5em;flex:none;text-align:center;font-variant-numeric:tabular-nums}
body .bk-of{color:var(--muted);font-variant-numeric:tabular-nums}
body .bk-log .c-today{margin-inline-start:auto;opacity:1!important}
body .bk-stats{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:14px;color:var(--muted)}
body .bk-stats b{color:var(--ink)}
body .bk-set{display:flex;flex-wrap:wrap;gap:10px;padding-top:12px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
body .bk-set label{display:flex;align-items:center;gap:8px}
body .bk-set input{width:8em}
body .bk-days{display:flex;flex-direction:column}
body .bk-day{display:flex;justify-content:space-between;gap:12px;padding:9px 16px;border-top:1px solid var(--line);font-size:14px;font-variant-numeric:tabular-nums}
body .bk-day span:last-child{color:var(--muted)}""")
