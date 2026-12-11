# 3 Dec 2026: change the task a pomodoro session was logged on (picked by mistake).
# «غيّر التاسك» sits in the bottom bar and the focus-page cards (finished and running). Finished: the saved session is moved too.
rep('''try{await sesCol.doc("f"+sid()).set(d);return true}catch(e){''','''try{const sx="f"+sid();await sesCol.doc(sx).set(d);window.lastSesId=sx;return true}catch(e){''')
rep('''pomo.doneAt=Date.now();cycle++;savePomo();beep();await addSession(pomo.id,Math.round(pomo.len/60000));''',
    '''pomo.doneAt=Date.now();cycle++;savePomo();beep();window.lastSesId=null;await addSession(pomo.id,Math.round(pomo.len/60000));if(pomo&&pomo.doneAt&&window.lastSesId){pomo.sesId=window.lastSesId;savePomo()}''')
rep('''<button class="btn" type="button" data-pomo-again="1">جلسة كمان</button><button class="btn" type="button" data-pomo-close="1">قفل</button>`;''',
    '''<button class="btn" type="button" data-pomo-again="1">جلسة كمان</button><button class="btn" type="button" data-pomo-retask="1">غيّر التاسك</button><button class="btn" type="button" data-pomo-close="1">قفل</button>`;''')
rep('''<button type="button" data-fsedit="${pomo.id}">افتح التاسك</button><button type="button" data-pomo-close="1">قفل</button>''',
    '''<button type="button" data-fsedit="${pomo.id}">افتح التاسك</button><button type="button" data-pomo-retask="1">غيّر التاسك</button><button type="button" data-pomo-close="1">قفل</button>''')
rep('''<button type="button" data-fsedit="${pomo.id}">افتح التاسك</button>${pomo.over?"":''',
    '''<button type="button" data-fsedit="${pomo.id}">افتح التاسك</button><button type="button" data-pomo-retask="1">غيّر التاسك</button>${pomo.over?"":''')
before_section(r'''document.addEventListener("click",async e=>{
  const rb=e.target.closest("[data-pomo-retask]");
  if(rb&&pomo){e.preventDefault();e.stopPropagation();
    const list=tasks.filter(t=>t.status!=="done").sort((a,b)=>(b.id===pomo.id)-(a.id===pomo.id)||(inToday(b)-inToday(a))||String(a.title).localeCompare(String(b.title),"ar")).slice(0,40);
    openMenu(rb,list.map(t=>{const p=parentOf(t);return mi(`data-retaskto="${t.id}"`,esc(t.title),{checked:t.id===pomo.id,hint:p?esc(p.title):""})}).join("")||`<div class="pop-date">مفيش تسكات</div>`,"غيّر التاسك");return}
  const rt=e.target.closest("[data-retaskto]");
  if(rt&&pomo){e.preventDefault();e.stopPropagation();const t=tasks.find(x=>x.id===rt.dataset.retaskto);if(!t)return;closeMenu(true);
    if(pomo.doneAt&&pomo.sesId&&sesCol){try{await sesCol.doc(pomo.sesId).update({taskId:t.id,title:t.title,area:t.area||"",client:t.client||""})}catch(_){toast("ماتغيّرتش، جرّب تاني");return}}
    pomo.id=t.id;pomo.title=t.title;if(view==="focus")fsTask=t.id;savePomo();paintPomo();render();toast(pomo.doneAt?"الجلسة اتنقلت على «"+t.title+"»":"التاسك اتغيّر");}
},true);''')
# 3 Dec 2026: the fixed bottom bar covered the last sidebar items («ملفات»). The layout is left untouched; the bar just stops at the
# right-hand columns' edge (icon rail 56px, + the lists sidebar 200px when shown). Pure CSS, same pattern as the dock's `left`.
css(r"""@media (min-width:960px){html body.dz.has-pomo .pomo{right:56px}
html body.dz.lists-on.has-pomo .pomo{right:256px}}""")
