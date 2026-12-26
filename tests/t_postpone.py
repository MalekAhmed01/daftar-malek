# 15 Dec (#91, #94): «أجّل» on a Today row used to take the task off every day (planDate ""), in one click, with no undo; and
# moving a task or adding one (or a meeting) from quick add gave no «رجوع». Now «أجّل» moves the task to tomorrow, each of these
# toasts names where the task went and offers «رجوع», رجوع puts back the day AND the postponement count, and the event-log
# warning joins the toast instead of replacing it.
from harness import *
def mk(pg,id,extra=""):
    pg.evaluate("write('%s',{title:'تاسك %s',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:today(),createdAt:Date.now()-5*864e5,doneAt:null,doneDate:null%s},true)"%(id,id,extra))
    until(pg,"tasks.some(t=>t.id==='%s')"%id)
    pg.evaluate("try{dsClose()}catch(e){}")   # the daily sheet's catch-up overlay is not what this test is about
def f(pg,id,k): return pg.evaluate(f"(tasks.find(t=>t.id==='{id}')||{{}}).{k}")
def cnt(pg,id): return pg.evaluate(f"evCount(tasks.find(t=>t.id==='{id}'))")
def undo(pg):
    if not until(pg,"!!document.querySelector('#toast:not([hidden]) .toast-undo')",3000): return False
    pg.locator("#toast .toast-undo").click(); return True
def menu(pg,id):
    pg.evaluate("document.querySelector('[data-edit=\"%s\"]').closest('.task').dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,clientX:400,clientY:300}))"%id)
    pg.wait_for_selector("[role=menuitem]")
with page(1280,900) as pg:
    pg.wait_for_timeout(400)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-10),reasons:EV_DEF,hardDays:{}})")
    pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{ppFrom:today()})))"); pg.wait_for_timeout(300)
    pg.tab("today")
    # 1) the «أجّل» button on a Today row: to tomorrow, toast says so, undo puts back the day AND the count
    mk(pg,"pp1"); pg.tab("today")
    row=pg.locator('.task:has([data-edit="pp1"])').first; row.hover()
    btn=row.locator('button.mini:has-text("أجّل")')
    ok(btn.count()==1 and btn.get_attribute("aria-label")=="أجّل لبكره","Today row has «أجّل», named «أجّل لبكره» for screen readers")
    c0=cnt(pg,"pp1"); btn.first.click()
    ok(until(pg,"(tasks.find(t=>t.id==='pp1')||{}).planDate===plusDays(1)"),"«أجّل» moves the task to tomorrow (not off every day)")
    ok("بكره" in pg.inner_text("#toast"),"the toast says it went to tomorrow: "+pg.inner_text("#toast"))
    ok(undo(pg),"the «أجّل» toast has «رجوع»")
    ok(until(pg,"(tasks.find(t=>t.id==='pp1')||{}).planDate===today()"),"«رجوع» puts it back on today")
    ok(until(pg,f"evCount(tasks.find(t=>t.id==='pp1'))==={c0}"),"«رجوع» also takes back the postponement count")
    # 1b) keyboard: Ctrl+Z presses the «رجوع» on screen
    row.hover(); btn.first.click(); until(pg,"(tasks.find(t=>t.id==='pp1')||{}).planDate===plusDays(1)")
    pg.mouse.click(5,5); pg.keyboard.press("Control+z")
    ok(until(pg,"(tasks.find(t=>t.id==='pp1')||{}).planDate===today()"),"Ctrl+Z undoes the last move while «رجوع» is on screen")
    # 2) a task postponed once before: no warning (26 Dec, #77), and undo still works
    mk(pg,"pp3",",pp:[plusDays(-1)],ppFrom:plusDays(-5)"); pg.tab("today")
    c3=cnt(pg,"pp3"); r3=pg.locator('.task:has([data-edit="pp3"])').first; r3.hover(); r3.locator('button.mini:has-text("أجّل")').click()
    ok(until(pg,"document.querySelector('#toast').innerText.includes('بكره')"),"2nd postponement: it went to tomorrow: "+pg.inner_text("#toast"))
    ok("قرار" not in pg.inner_text("#toast") and pg.locator("#toast .toast-undo").count()==1,"…with no warning, and «رجوع»")
    ok(undo(pg) and until(pg,f"evCount(tasks.find(t=>t.id==='pp3'))==={c3}"),"رجوع: count back to %d"%c3)
    # 3) the 3rd postponement goes to «تحتاج إلى موعد», says so, and «رجوع» takes it back
    mk(pg,"pp4",",pp:[plusDays(-2),plusDays(-1)],ppFrom:plusDays(-5)"); pg.tab("today")
    r4=pg.locator('.task:has([data-edit="pp4"])').first; r4.hover(); r4.locator('button.mini:has-text("أجّل")').click()
    ok(until(pg,"(tasks.find(t=>t.id==='pp4')||{}).planDate===''"),"3rd postponement: it has no day now")
    ok("تحتاج إلى موعد" in pg.inner_text("#toast") and pg.locator("#ev-sheet").count()==0,"…the message says where it went, no window: "+pg.inner_text("#toast"))
    ok(undo(pg) and until(pg,"(tasks.find(t=>t.id==='pp4')||{}).planDate===today()&&tasks.filter(inToday).some(t=>t.id==='pp4')"),"«رجوع» puts it back in today")
    # 4) row menu «بكره»: undo
    mk(pg,"pp2"); pg.tab("today"); menu(pg,"pp2")
    pg.locator('[role=menuitem][data-tomorrow="pp2"]').click()
    ok(until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===plusDays(1)"),"menu «بكره» moves it to tomorrow")
    ok(undo(pg) and until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===today()"),"menu «بكره» has «رجوع», and it puts it back")
    # 5) row menu «شيله من النهارده (من غير يوم)»: still unschedules, now with undo
    menu(pg,"pp2"); item=pg.locator('[role=menuitem][data-plan="pp2"]')
    ok("من غير يوم" in item.inner_text(),"the menu item says it removes the day: "+item.inner_text())
    item.click()
    ok(until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===''"),"…it takes the day off")
    ok(undo(pg) and until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===today()"),"…and «رجوع» gives the day back")
    # 6) «+ النهارده» on a task with no day, then undo: no postponement is created by the undo
    mk(pg,"pp5",",planDate:''")
    # the «+ النهارده» buttons all share one click handler ([data-plan]); a stand-in button reaches it from any view
    pg.evaluate("(()=>{const b=document.createElement('button');b.dataset.plan='pp5';document.body.append(b);b.click();b.remove()})()")
    ok(until(pg,"(tasks.find(t=>t.id==='pp5')||{}).planDate===today()"),"«+ النهارده» plans it")
    ok(undo(pg) and until(pg,"(tasks.find(t=>t.id==='pp5')||{}).planDate===''"),"…and «رجوع» takes it back")
    ok(cnt(pg,"pp5")==0 and not f(pg,"pp5","pp"),"undoing «+ النهارده» does not count as a postponement")
    # 7) another day («يوم تاني…» → setDay): undo
    pg.tab("today"); pg.evaluate("setDay('pp2',plusDays(4))")
    ok(until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===plusDays(4)"),"another day: moved")
    ok("لـال" not in pg.inner_text("#toast"),"no «لـال» in the toast: "+pg.inner_text("#toast"))
    ok("اتنقل" in pg.inner_text("#toast") and undo(pg) and until(pg,"(tasks.find(t=>t.id==='pp2')||{}).planDate===today()"),"another day: toast says where, and «رجوع» puts it back")
    # 8) a step planned for a later day keeps its old button: «أجّل» must never pull it earlier
    mk(pg,"pp6"); pg.evaluate("write('pp6s',{title:'خطوة بعدين',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:plusDays(5),parentId:'pp6',createdAt:Date.now(),doneAt:null,doneDate:null},true)")
    pg.tab("today"); pg.wait_for_timeout(200)
    ok(pg.locator('[data-tomorrow="pp6s"]').count()==0,"a step planned for a later day gets no «to tomorrow» button")
    # 9) quick add for another day: undo deletes the new task
    pg.fill("#qa-title","حاجة تجربة للتراجع بكره"); pg.press("#qa-title","Enter")
    ok(until(pg,"tasks.some(t=>t.title==='حاجة تجربة للتراجع')"),"quick add «… بكره» adds the task")
    ok("اتضاف لبكره" in pg.inner_text("#toast"),"…the toast says «اتضاف لبكره»: "+pg.inner_text("#toast"))
    ok(undo(pg) and until(pg,"!tasks.some(t=>t.title==='حاجة تجربة للتراجع')"),"…«رجوع» removes the task just added")
    # 10) a meeting from quick add: undo removes it and says to check the calendar
    pg.context.on("page",lambda p:p.close())   # no calendar set: quick add opens a Google Calendar tab
    pg.fill("#qa-title","ميتنج تجربة التراجع بكره 5"); pg.press("#qa-title","Enter")
    ok(until(pg,"meetings.some(m=>m.title.includes('تجربة التراجع'))"),"quick add makes the meeting")
    ok(undo(pg) and until(pg,"!meetings.some(m=>m.title.includes('تجربة التراجع'))"),"…«رجوع» removes the meeting")
    ok("كالندر" in pg.inner_text("#toast"),"…and says to delete it from Google Calendar too")
done()
