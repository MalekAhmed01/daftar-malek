# #263: client work goes working → review → (edits → review)* → delivered, set by a small word on the task. «أكمل غداً» counts no postponement. Both stores.
from harness import *

def put(pg, i, **x):
    base = {"title": "مهمة " + i, "area": "work", "kind": "", "pri": "blue", "client": "عميل تجريبي", "stage": "", "due": "", "notes": "", "status": "open",
            "planDate": "@today", "doneAt": None, "doneDate": None}
    pg.evaluate("([i,d])=>{for(const k in d)if(d[k]==='@today')d[k]=today();else if(d[k]==='@ago')d[k]=plusDays(-2);d.createdAt=Date.now()-5*864e5;return db.collection('tasks').doc(i).set(d)}", [i, {**base, **x}])
    until(pg, "tasks.some(x=>x.id==='%s')" % i)
def get(pg, i): return pg.evaluate("i=>({...tasks.find(t=>t.id===i)})", i)
def listed(pg, i): return pg.evaluate("i=>inToday(tasks.find(t=>t.id===i))", i)
T = lambda pg, n=0: pg.evaluate("n=>plusDays(n)", n)
def word(pg, i): return pg.locator(f'#view [data-st="{i}"]').first
def choose(pg, i, to):
    pg.evaluate("()=>{toastUndo=null;document.querySelector('#toast').hidden=true}")
    word(pg, i).click(); pg.click(f'.pop [data-stset="{to}"]')
def undo(pg): pg.click("#toast .toast-undo"); pg.evaluate("new Promise(r=>setTimeout(r,80))")

def states(pg):
    put(pg, "c1"); put(pg, "me", client="", title="شخصية"); pg.tab("today")
    ok(word(pg, "c1").inner_text().strip() == "قيد العمل", "a client task says it is in progress")
    ok(pg.locator('#view [data-st="me"]').count() == 0, "a task with no client has no status")
    word(pg, "c1").click()
    ok(pg.locator(".pop [role=menuitemradio]").count() == 4 and not pg.is_visible("#overlay"), "the word opens the four states, not the task window")
    pg.keyboard.press("Escape")

    choose(pg, "c1", "review"); until(pg, "tasks.find(t=>t.id==='c1').stage==='review'")
    t = get(pg, "c1")
    ok(t["stage"] == "review" and t["sentOn"] == T(pg) and not listed(pg, "c1"), "in review it leaves today and keeps the day it was sent: %s" % t)
    ok(pg.locator('#view [data-st="c1"]').count() == 0, "…and is not drawn on the today page")
    undo(pg); t = get(pg, "c1")
    ok(not t["stage"] and t["planDate"] == T(pg) and listed(pg, "c1"), "«رجوع» brings it back: %s" % t)

    # days with the client are not postponements
    put(pg, "c2", stage="review", planDate="", due="@ago");
    ok(not listed(pg, "c2") and pg.evaluate("i=>{const t=tasks.find(x=>x.id===i);return !needsDay(t)&&ndCount(t)===0&&evCountFrom(t)===0}", "c2"),
       "a task in review is not in today, not waiting for a day, and counts no postponement, even past its deadline")
    pg.tab("all")
    ok(word(pg, "c2").inner_text().strip() == "مراجعة", "it says it is in review")
    ok(pg.locator('#view [data-plan="c2"], #view [data-tomorrow="c2"]').count() == 0, "…with no day button")
    choose(pg, "c2", "edits"); until(pg, "tasks.find(t=>t.id==='c2').stage==='edits'")
    t = get(pg, "c2")
    ok(t["planDate"] == T(pg) and t["ppFrom"] == T(pg) and listed(pg, "c2"), "edits bring the same task back to today: %s" % t)

    # given a day by hand, it is being worked on again
    put(pg, "c3", stage="review", planDate="")
    pg.evaluate("async()=>{await write('c3',{planDate:today()})}")
    ok(not get(pg, "c3")["stage"] and listed(pg, "c3"), "a task in review that is given a day is in progress again")

def delivered(pg):
    put(pg, "d1"); pg.tab("today")
    pg.click('#view [data-toggle="d1"]'); until(pg, "tasks.find(t=>t.id==='d1').status==='done'")
    ok(get(pg, "d1").get("deliveredOn") == T(pg), "ticking a client task delivers it that day")
    undo(pg); until(pg, "tasks.find(t=>t.id==='d1').status!=='done'")
    ok(not get(pg, "d1").get("deliveredOn"), "…and «رجوع» takes both back")
    put(pg, "d2", stage="review", planDate="", pri="red"); pg.tab("all")
    choose(pg, "d2", "done"); until(pg, "tasks.find(t=>t.id==='d2').status==='done'")
    ok(get(pg, "d2").get("deliveredOn") == T(pg), "«تم التسليم» in the menu ticks it and delivers it")
    undo(pg); until(pg, "tasks.find(t=>t.id==='d2').status!=='done'")
    t = get(pg, "d2"); ok(t["stage"] == "review" and not t.get("deliveredOn"), "…and «رجوع» puts it back in review: %s" % t)
    put(pg, "d3", client=""); pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='d3'),true)}")
    ok(not get(pg, "d3").get("deliveredOn"), "a task with no client is only done")
    put(pg, "d4"); pg.evaluate("async()=>{await write('d4',{status:'done',dropped:true,closeNote:'أُلغي',doneDate:today(),doneAt:Date.now()})}")
    ok(not get(pg, "d4").get("deliveredOn"), "a task closed with a note is not a delivery")

def tomorrow(pg):
    put(pg, "m1", planDate="@ago", pp=[], pri="red"); pg.tab("today")
    if pg.evaluate("lateShut()"): pg.click('#view [data-fold="t:late"]')
    was = pg.evaluate("ndCount(tasks.find(t=>t.id==='m1'))")
    choose(pg, "m1", "tomorrow"); until(pg, "tasks.find(t=>t.id==='m1').planDate===plusDays(1)")
    now = pg.evaluate("ndCount(tasks.find(t=>t.id==='m1'))")
    ok(now == was == 2 and T(pg) not in get(pg, "m1").get("pp", []), "«أكمل غداً» keeps the two days missed before and adds none: %s %s" % (was, now))
    undo(pg); ok(get(pg, "m1")["planDate"] == T(pg, -2), "…and «رجوع» gives it its day back")

def editor(pg):
    put(pg, "e1", stage="review", planDate="", sentOn="2026-01-01")
    pg.evaluate("openEditor(tasks.find(t=>t.id==='e1'))"); pg.wait_for_timeout(80); pg.fill("#f-title", "اسم جديد")
    pg.evaluate("document.querySelector('#editor').requestSubmit()"); until(pg, "tasks.find(t=>t.id==='e1').title==='اسم جديد'")
    ok(get(pg, "e1")["stage"] == "review", "saving the task window keeps the status")

for build in ("stage_full.html", SB_BUILD):
    print("==", build)
    with page(1200, 900, build=build) as pg:
        states(pg); delivered(pg); tomorrow(pg); editor(pg)
with page(390, 844) as pg:
    put(pg, "p1"); pg.tab("today")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll on a phone")
done()
