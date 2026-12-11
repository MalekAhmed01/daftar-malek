import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# ---- 5 tabs: personal is a filter in التسكات, done lives at the bottom of الأسبوع, projects become big tasks with subtasks
rep('''    <button role="tab" data-view="all" aria-selected="false">كل التسكات</button>
    <button role="tab" data-view="clients" aria-selected="false">العملاء</button>
    <button role="tab" data-view="personal" aria-selected="false">شخصي</button>
    <button role="tab" data-view="projects" aria-selected="false">المشاريع</button>
    <button role="tab" data-view="notes" aria-selected="false">النوتس</button>
    <button role="tab" data-view="week" aria-selected="false">الأسبوع</button>
    <button role="tab" data-view="done" aria-selected="false">خلص</button>''',
'''    <button role="tab" data-view="all" aria-selected="false">التسكات</button>
    <button role="tab" data-view="clients" aria-selected="false">العملاء</button>
    <button role="tab" data-view="notes" aria-selected="false">النوتس</button>
    <button role="tab" data-view="week" aria-selected="false">الأسبوع</button>''')
rep('''["today","all","clients","personal","projects","notes","week","done"]''', '''["today","all","clients","notes","week"]''')

# ---- header: two numbers
rep('''<span><b>${tasks.filter(isOpen).length}</b>مفتوح</span>`;''', '''`;''')

# ---- today: one plan list ordered by colour, personal under it only when there is some
rep('''    const must=sortTasks(todayList.filter(t=>t.pri==="red"));
    const rest=sortTasks(todayList.filter(t=>t.pri!=="red"&&!PERSONAL.has(t.area)));
    const mine=sortTasks(todayList.filter(t=>t.pri!=="red"&&PERSONAL.has(t.area)));''',
'''    const plan=sortTasks(todayList.filter(t=>!PERSONAL.has(t.area)));
    const mine=sortTasks(todayList.filter(t=>PERSONAL.has(t.area)));''')
rep('''      section("لازم يخلص",must,{},"مفيش حاجة حمرا النهارده.")+
      section("الشغل",rest,{},todayList.length?"مفيش شغل تاني في الخطة.":"الخطة فاضية. افتح «كل التسكات» واختار اللي هتعمله النهارده، أو قول لكلود «صحيت» وهو يرتبها.")+
      section("شخصي",mine,{},`مفيش حاجة شخصية في خطة النهارده. <button type="button" class="mini" data-goto="personal">افتح شخصي</button>`)+''',
'''      section("خطة النهارده",plan,{},todayList.length?"مفيش غير الشخصي في الخطة.":"الخطة فاضية. افتح «التسكات» واختار اللي هتعمله النهارده، أو قول لكلود «صحيت» وهو يرتبها.")+
      (mine.length?section("شخصي",mine,{},""):"")+''')

# ---- week: recently done at the bottom (replaces the خلص tab)
rep('''</div></section>`;
  }else{
    const done=''', '''</div></section>`+section("آخر اللي خلص",tasks.filter(t=>t.status==="done"&&isTop(t)).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)).slice(0,30),{showPlan:false},"لسه مفيش حاجة خلصت.");
  }else{
    const done=''')

# ---- editor: drop stage and done-date from view (values kept untouched), notes folded
rep('''    <div class="row2">
      <div class="field" id="stage-wrap"><label for="f-stage">المرحلة</label>
        <select id="f-stage"><option value="">—</option><option value="draft">درافت</option><option value="edits">تعديلات</option><option value="delivery">تسليم</option></select></div>
      <div class="field"><label for="f-due">الديدلاين</label><input id="f-due" type="date"></div>
    </div>
    <div class="row2">
      <label class="note" style="display:flex;gap:8px;align-items:center"><input type="checkbox" id="f-today" style="width:auto"> حطه في خطة النهارده</label>
      <div class="field"><label for="f-done">خلص يوم</label><input id="f-done" type="date" aria-describedby="f-done-hint"><span class="note" id="f-done-hint" style="font-size:12px">سيبه فاضي لو لسه مخلصش</span></div>
    </div>
    <div class="field"><label for="f-notes">ملاحظات</label><textarea id="f-notes" maxlength="1000"></textarea></div>''',
'''    <div class="row2">
      <div class="field"><label for="f-due">الديدلاين</label><input id="f-due" type="date"></div>
      <label class="note" style="display:flex;gap:8px;align-items:center;align-self:end;min-height:42px"><input type="checkbox" id="f-today" style="width:auto"> حطه في خطة النهارده</label>
    </div>
    <div hidden>
      <div id="stage-wrap"><select id="f-stage"><option value="">—</option><option value="draft">درافت</option><option value="edits">تعديلات</option><option value="delivery">تسليم</option></select></div>
      <input id="f-done" type="date">
    </div>
    <details class="field" id="notes-wrap"><summary class="lab" style="cursor:pointer">ملاحظات</summary><textarea id="f-notes" maxlength="1000"></textarea></details>''')
rep('''  $("#f-notes").value=t?.notes||"";''', '''  $("#f-notes").value=t?.notes||"";$("#notes-wrap").open=!!(t&&t.notes);''')
rep('''  if(t.stage)meta.push(`<span class="tag">${esc(STAGE[t.stage])}</span>`);\n''', '')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
