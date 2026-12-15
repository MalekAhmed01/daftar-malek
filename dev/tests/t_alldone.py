# 15 Dec (#95): after ticking every task, Today said «يومك فاضي. اكتب أول تاسك فوق ودوس Enter.», as if nothing had been planned.
# Now "all done" and "nothing planned" are two states, and «ودوس Enter» is not shown on touch screens.
from harness import *
with page(1280,900) as pg:
    pg.tab("today"); pg.evaluate("try{dsClose()}catch(e){}")
    n=pg.evaluate("tasks.filter(t=>inToday(t)&&t.status!=='done').length")
    ok(n>0,"fixtures plan some tasks for today (%d)"%n)
    pg.evaluate("Promise.all(tasks.filter(t=>inToday(t)&&t.status!=='done').map(t=>write(t.id,doneFields(true))))")
    ok(until(pg,"!tasks.some(t=>inToday(t)&&t.status!=='done')"),"every task of today is done")
    pg.tab("today"); pg.wait_for_timeout(200)
    v=pg.inner_text("#view")
    ok("خلّصت كل حاجة النهارده" in v and "يومك فاضي" not in v,"all done: «خلّصت كل حاجة النهارده», not «يومك فاضي»")
    ok(pg.locator(".big-empty [data-nav='upcoming']").count()==1,"all done: a link to see tomorrow")
    pg.locator(".big-empty [data-nav='upcoming']").click(); pg.wait_for_timeout(200)
    ok(pg.evaluate("view")=="upcoming","…which opens «الجاي»")
    # nothing planned and nothing done today
    pg.evaluate("Promise.all(tasks.filter(t=>t.doneDate===today()||inToday(t)).map(t=>write(t.id,{status:'open',doneAt:null,doneDate:null,planDate:''})))")
    pg.tab("today"); pg.wait_for_timeout(300)
    v=pg.inner_text("#view")
    ok("يومك فاضي" in v and "خلّصت" not in v,"nothing planned: «يومك فاضي»")
    ok(pg.locator(".big-empty .kbd-hint").count()==1,"«ودوس Enter» is marked as a keyboard-only hint")
done()
