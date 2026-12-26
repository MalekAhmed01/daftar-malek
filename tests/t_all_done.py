# 15 Dec (#95): after ticking every task, Today said «يومك فاضي. اكتب أول تاسك فوق ودوس Enter.», as if nothing had been planned.
# Now "all done" and "nothing planned" are two states, and «ودوس Enter» is not shown on touch screens.
from harness import *
with page(1280,900) as pg:
    pg.tab("today"); pg.evaluate("try{dsClose()}catch(e){}")
    n=pg.evaluate("tasks.filter(t=>inToday(t)&&t.status!=='done').length")
    ok(n>0,"fixtures plan some tasks for today (%d)"%n)
    pg.evaluate("Promise.all(tasks.filter(t=>inToday(t)&&t.status!=='done').map(t=>write(t.id,doneFields(true))))")
    ok(until(pg,"!tasks.some(t=>inToday(t)&&t.status!=='done')"),"every task of today is done")
    # routine still open: only the tasks are done
    pg.evaluate("routineDays[today()]={done:{}}"); pg.tab("today")
    ok(until(pg,"document.querySelector('#view').innerText.includes('خلصت كل التسكات النهارده')"),"routine still open: «خلصت كل التسكات النهارده»")
    # routine done too: everything is done
    pg.evaluate("routineDays[today()]={done:Object.fromEntries(routineItems.map(i=>[i.id,1]))}"); pg.tab("today")
    ok(until(pg,"document.querySelector('#view').innerText.includes('خلصت كل حاجة النهارده')"),"all done: «خلصت كل حاجة النهارده»")
    v=pg.inner_text("#view"); ok("يومك فاضي" not in v,"…not «يومك فاضي»")
    ok(pg.get_attribute(".big-empty.all-done","role")=="status","the all-done message is announced (role=status)")
    ok(pg.locator(".big-empty.all-done [aria-hidden='true']").inner_text().strip()=="✓","the ✓ is hidden from screen readers")
    pg.locator(".big-empty [data-nav='upcoming']").click()
    ok(until(pg,"view==='upcoming'"),"«بص على الجاي» opens «الجاي»")
    # nothing planned and nothing done today
    pg.evaluate("Promise.all(tasks.filter(t=>t.doneDate===today()||inToday(t)).map(t=>write(t.id,{status:'open',doneAt:null,doneDate:null,planDate:''})))")
    pg.tab("today")
    # 26 Dec (#77): with tasks waiting for a day the empty page points to them
    ok(pg.evaluate("tasks.some(needsDay)") and until(pg,"document.querySelector('#view').innerText.includes('اختر من «تحتاج إلى موعد»')"),"nothing planned, tasks waiting: the page says to choose from them")
    pg.evaluate("Promise.all(tasks.filter(needsDay).map(t=>writeRaw(t.id,{status:'done',doneDate:'2026-01-01'})))")
    until(pg,"!tasks.some(needsDay)"); pg.tab("today")
    ok(until(pg,"document.querySelector('#view').innerText.includes('يومك فاضي')"),"nothing planned: «يومك فاضي»")
    ok("خلصت كل" not in pg.inner_text("#view"),"…and no all-done message")
    ok(pg.locator(".big-empty .kbd-hint").count()==1,"«ودوس Enter» is marked as a keyboard-only hint (hidden on touch by CSS)")
done()
