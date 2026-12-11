# 3 Dec 2026, tasks tmx5uzqdykwxg + tmx4emi4y0g8p (focus page):
#  1) the task picker lists main tasks only; when the chosen one has open steps, a second picker appears to choose the step
#     being focused on (default: the step planned for today, else «التاسك كله»). fsTask is still the id that gets the session.
#  2) «افتح التاسك» in the idle, running and finished cards opens the task editor, so the work can be edited right after a session.
rep('''function taskOptions(sel){''','''function taskOptions(sel,rootsOnly){
  const cur=tasks.find(x=>x.id===sel),selRoot=rootsOnly&&cur?(parentOf(cur)||cur).id:sel;''')
rep('''const opt=t=>`<option value="${t.id}" ${t.id===sel?"selected":""}>${label(t)}</option>`;''',
    '''const opt=t=>`<option value="${t.id}" ${t.id===selRoot?"selected":""}>${label(t)}</option>`;''')
rep('''  return out.map(opt).join("");''','''  return (rootsOnly?out.filter(t=>!parentOf(t)):out).map(opt).join("");''')
rep('''<select id="fs-task" aria-label="التاسك">${taskOptions(fsTask)}</select></div>''',
    '''<select id="fs-task" aria-label="التاسك">${taskOptions(fsTask,true)}</select>${subPick(fsTask)}<button type="button" class="mini" data-fsedit="1">افتح التاسك</button></div>''')
rep('''if(!fsTask||!tasks.some(t=>t.id===fsTask&&t.status!=="done"&&inPick(t)))fsTask=''','''if(!fsTask||!tasks.some(t=>t.id===fsTask&&t.status!=="done"&&(inPick(t)||(parentOf(t)&&inPick(parentOf(t))))))fsTask=''')
rep('''<div class="flinks"><button type="button" data-pomo-close="1">قفل</button></div>''',
    '''<div class="flinks"><button type="button" data-fsedit="${pomo.id}">افتح التاسك</button><button type="button" data-pomo-close="1">قفل</button></div>''')
rep('''<div class="flinks">${pomo.over?"":`<button type="button" data-pomo-plus="1">+5 دقايق</button>`}''',
    '''<div class="flinks"><button type="button" data-fsedit="${pomo.id}">افتح التاسك</button>${pomo.over?"":`<button type="button" data-pomo-plus="1">+5 دقايق</button>`}''')
rep('''<div class="flinks"><button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`''',
    '''<div class="flinks"><button type="button" data-fsedit="${pomo.id}">افتح التاسك</button><button type="button" data-pomo-cancel="1">ألغي من غير تسجيل</button></div>`''')
rep('''  if(id==="fs-task"){fsTask=e.target.value;return}''','''  if(id==="fs-task"){const r=e.target.value,s=subsOf(r).filter(x=>x.status!=="done");fsTask=(s.find(x=>inToday(x))||{id:r}).id;render();return}
  if(id==="fs-sub"){fsTask=e.target.value;return}''')
before_section(r'''function subPick(sel){const cur=tasks.find(x=>x.id===sel);if(!cur)return"";const root=parentOf(cur)||cur;
  const subs=subsOf(root.id).filter(x=>x.status!=="done");if(!subs.length)return"";
  return `<select id="fs-sub" aria-label="الخطوة اللي هتركز عليها"><option value="${root.id}" ${sel===root.id?"selected":""}>التاسك كله</option>`+
    subs.map(s=>`<option value="${s.id}" ${sel===s.id?"selected":""}>${esc(s.title)}</option>`).join("")+`</select>`}
document.addEventListener("click",e=>{const b=e.target.closest("[data-fsedit]");if(!b)return;e.preventDefault();e.stopPropagation();
  const id=b.dataset.fsedit==="1"?fsTask:b.dataset.fsedit,t=tasks.find(x=>x.id===id);if(t)openEditor(t)},true);''')
