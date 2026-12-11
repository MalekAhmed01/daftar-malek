import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---- "تسكات اليوم" instead of "خطة النهارده" for the list heading
rep('''section("خطة النهارده",plan,{timer:true},''', '''section("تسكات اليوم",plan,{timer:true},''')
rep('''"مفيش غير الشخصي في الخطة.":"الخطة فاضية. افتح «التسكات» واختار اللي هتعمله النهارده، أو قول لكلود «صحيت» وهو يرتبها."''',
    '''"مفيش غير الشخصي النهارده.":"مفيش تسكات لليوم. اكتب تاسك فوق، أو افتح «التسكات» ودوس «+ النهارده» على اللي هتعمله."''')

# ---- pomodoro pickers list only today's tasks
rep('''  return (planned.length?`<optgroup label="خطة النهارده">${planned.map(opt).join("")}</optgroup>`:"")+
    AREAS.map(([k,n])=>{const g=sortTasks(open.filter(t=>t.area===k&&!inToday(t)));return g.length?`<optgroup label="${n}">${g.map(opt).join("")}</optgroup>`:""}).join("");''',
'''  return planned.map(opt).join("");''')
rep('''    const first=tasks.find(t=>t.status!=="done"&&inToday(t))||tasks.find(t=>t.status!=="done");
    if(!fsTask||!tasks.some(t=>t.id===fsTask&&t.status!=="done"))fsTask=first?first.id:"";''',
'''    const first=sortTasks(tasks.filter(t=>t.status!=="done"&&inToday(t)))[0];
    if(!fsTask||!tasks.some(t=>t.id===fsTask&&t.status!=="done"&&inToday(t)))fsTask=first?first.id:"";''')
rep('''      :`<div class="fsub">مفيش تسكات مفتوحة. ضيف تاسك الأول.</div>`}`;''',
    '''      :`<div class="fsub">مفيش تسكات لليوم. ضيفها من «النهارده» الأول.</div>`}`;''')
rep('''  if(!maTask||!tasks.some(t=>t.id===maTask))maTask=fsTask||(pomo&&pomo.id)||"";''',
    '''  if(!maTask||!tasks.some(t=>t.id===maTask&&t.status!=="done"&&inToday(t)))maTask=fsTask||"";''')
rep('''    <form class="fman" id="f-manual"><span class="note">سجّل وقت بإيدك:</span><select id="ma-task" aria-label="التاسك">${taskOptions(maTask)}</select>''',
    '''    ${maTask?`<form class="fman" id="f-manual"><span class="note">سجّل وقت بإيدك:</span><select id="ma-task" aria-label="التاسك">${taskOptions(maTask)}</select>''')
rep('''<input id="ma-min" type="number" min="1" max="600" placeholder="دقايق" aria-label="الدقايق"><button class="btn" type="submit">سجّل</button></form></section>`;''',
    '''<input id="ma-min" type="number" min="1" max="600" placeholder="دقايق" aria-label="الدقايق"><button class="btn" type="submit">سجّل</button></form>`:""}</section>`;''')

# ---- selects: one chevron, on the left (the end side in RTL), same look everywhere
rep('''@media (prefers-reduced-motion:reduce){.task{transition:none}}''', '''@media (prefers-reduced-motion:reduce){.task{transition:none}}
select{-webkit-appearance:none;appearance:none;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='8' viewBox='0 0 12 8'%3E%3Cpath d='M1 1.5l5 5 5-5' fill='none' stroke='%238a93a2' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E")!important;
  background-repeat:no-repeat!important;background-position:left 12px center!important;background-size:12px 8px!important;padding-left:34px!important;padding-right:12px!important}''')

# ---- week "done by section": a parent closed by its subtasks is not counted twice
rep('''    const done=tasks.filter(t=>t.status==="done"&&t.doneDate&&t.doneDate>=since);''',
    '''    const done=tasks.filter(t=>t.status==="done"&&t.doneDate&&t.doneDate>=since&&!subsOf(t.id).length);''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
