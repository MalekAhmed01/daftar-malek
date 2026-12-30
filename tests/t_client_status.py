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

def found(pg):
    # found by the full review
    put(pg, "r1", stage="review", planDate="", sentOn="2026-01-01", pri="red"); pg.tab("all")
    pg.evaluate("()=>{toastUndo=null}"); pg.evaluate("async()=>{await setDay('r1',today())}"); undo(pg)
    t = get(pg, "r1"); ok(t["stage"] == "review" and not t["planDate"], "«رجوع» after giving a task in review a day brings the review back: %s" % t)

    put(pg, "r2", planDate="@ago", pri="red", park={"at": 1, "why": ""})
    pg.evaluate("async()=>{await stSet('r2','tomorrow')}")
    ok(not get(pg, "r2").get("park"), "«أكمل غداً» takes «لاحقاً» off")

    put(pg, "r3", planDate="@ago", pp=["x"], pri="red")
    pg.evaluate("async()=>{await db.collection('tasks').doc('r3').update({planDate:plusDays(-4),createdAt:Date.now()-9*864e5,pp:[]})}")
    until(pg, "needsDay(tasks.find(t=>t.id==='r3'))")
    pg.evaluate("async()=>{await stSet('r3','tomorrow')}")
    t = get(pg, "r3"); ok(t["planDate"] == T(pg, 1) and len(t.get("pp", [])) == 3, "…and a task waiting for a day really gets tomorrow, with only its three real misses kept: %s" % t)

    put(pg, "r4", planDate="@ago", pri="red"); pg.evaluate("async()=>{await stSet('r4','review')}")
    t = get(pg, "r4"); ok(t.get("pp") == [T(pg, -2), T(pg, -1)], "sent to review late: the days before today stay in the past sheets: %s" % t.get("pp"))

    put(pg, "r5", stage="review", planDate="", status="done", deliveredOn="2026-01-01", doneDate="2026-01-01", doneAt=1)
    pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='r5'),false)}")
    ok(not get(pg, "r5")["stage"] and listed(pg, "r5"), "reopened on a later day, it is today's work, not back in review and not lost")
    pg.evaluate("async()=>{await db.collection('tasks').doc('r5').update({stage:'review',planDate:today()})}"); ok(until(pg, "inToday(tasks.find(t=>t.id==='r5'))"), "a day given by a page of the older version, which leaves the status: it is in today")
    put(pg, "n1"); pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='n1'),true)}"); pg.evaluate("async()=>{await write('n1',{doneDate:plusDays(-1)})}")
    ok(get(pg, "n1").get("deliveredOn") == T(pg, -1), "counted on yesterday: the delivery moves with it")
    put(pg, "n2", planDate="@ago", pp=[]); pg.evaluate("async()=>{await db.collection('tasks').doc('n2').update({planDate:plusDays(-4),createdAt:Date.now()-9*864e5})}"); until(pg, "needsDay(tasks.find(t=>t.id==='n2'))"); pg.evaluate("async()=>{await stSet('n2','edits')}"); ok(len(get(pg, "n2").get("pp") or []) >= 3 and T(pg, -4) in get(pg, "n2")["pp"], "edits on a late task keep it in the sheets of its days: %s" % get(pg, "n2").get("pp"))

    put(pg, "r6", stage="review", planDate=""); pg.evaluate("async()=>{await write('r6',{client:''})}")
    t = get(pg, "r6"); ok(not t["stage"] and t["planDate"] == T(pg), "a task in review that loses its client comes back to today: %s" % t)

    put(pg, "r7", planDate="@ago")
    pg.evaluate("async()=>{await db.collection('clients').doc('cl1').set({name:'عميل تجريبي'});await db.collection('deals').doc('dl1').set({clientId:'cl1',count:4,start:plusDays(-10),end:plusDays(20),price:null,cur:'EGP',bdone:0,bpaid:0,createdAt:1})}")
    until(pg, "dealsOf('عميل تجريبي').length===1")
    n = "dealNums(dealsOf('عميل تجريبي')[0],dealsOf('عميل تجريبي'),'عميل تجريبي').done"; was = pg.evaluate(n)
    pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='r7'),true)}")
    ok(pg.evaluate(n) == was + 1, "finishing it counts in the agreement")
    put(pg, "r8"); pg.evaluate("async()=>{await write('r8',{status:'done',doneDate:plusDays(-30),doneAt:Date.now()-30*864e5})}")
    ok(not get(pg, "r8").get("deliveredOn"), "finished on a day before the first agreement: left to be delivered by hand")

    # first agreement: the delivery does not move to a day that is in none
    pg.evaluate("async()=>{await db.collection('clients').doc('cl3').set({name:'عميل اليوم'});await db.collection('deals').doc('dl3').set({clientId:'cl3',count:4,start:today(),end:plusDays(30),price:null,cur:'EGP',bdone:0,bpaid:0,createdAt:1})}"); until(pg, "dealsOf('عميل اليوم').length===1")
    put(pg, "n4", client="عميل اليوم"); pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='n4'),true);await write('n4',{doneDate:plusDays(-1)})}"); ok(get(pg, "n4").get("deliveredOn") == T(pg), "counted on the day before the first agreement: the delivery stays in the agreement")
    # typing while something else finishes it
    put(pg, "n5"); pg.evaluate("openEditor(tasks.find(t=>t.id==='n5'))"); pg.click("#f-notes"); pg.keyboard.type("كلام"); pg.evaluate("async()=>{await stSet('n5','done')}"); pg.wait_for_timeout(1200); t = get(pg, "n5")
    ok(t["status"] == "done" and t.get("deliveredOn") == T(pg) and t["notes"] == "كلام", "delivered while its window was being typed in: it stays delivered, words saved: %s" % {k: t.get(k) for k in ("status", "deliveredOn", "notes")}); pg.evaluate("closeEditor(true)")
    # the client's name being changed
    put(pg, "n6", stage="review", planDate=""); pg.evaluate("openEditor(tasks.find(t=>t.id==='n6'))"); pg.wait_for_timeout(80); pg.fill("#f-client", ""); pg.wait_for_timeout(900); pg.keyboard.type("عميل آخر"); pg.wait_for_timeout(900); t = get(pg, "n6")
    ok(t["client"] == "عميل آخر" and t["stage"] == "review", "another client, with a pause between the names: still in review: %s %s" % (t["client"], t["stage"])); pg.evaluate("closeEditor(true)")
    # undo of the window after the status was changed again
    put(pg, "n7", stage="review", planDate="", pri="red"); pg.evaluate("async()=>{const u=undoOf('n7');await write('n7',{planDate:today()});window._u=u();await stSet('n7','edits');await _u()}"); ok(listed(pg, "n7"), "an undo that came late does not leave it in no list: %s" % get(pg, "n7"))
    pg.evaluate("async()=>{await db.collection('tasks').doc('n7').update({stage:'review',planDate:today()});await write('n7',{planDate:''})}"); ok(not get(pg, "n7")["stage"], "its day taken off: not back with the client")
    put(pg, "n3", client="عميل قادم"); pg.evaluate("async()=>{await db.collection('clients').doc('cl2').set({name:'عميل قادم'});await db.collection('deals').doc('dl2').set({clientId:'cl2',count:4,start:plusDays(7),end:plusDays(30),price:null,cur:'EGP',bdone:0,bpaid:0,createdAt:1})}"); until(pg, "dealsOf('عميل قادم').length===1")
    pg.evaluate("async()=>{await applyDone(tasks.find(t=>t.id==='n3'),true)}"); ok(not get(pg, "n3").get("deliveredOn"), "finished before a first agreement that starts next week: left to be delivered by hand")
    pg.evaluate("async()=>{for(const t of tasks.filter(x=>/^[cdmern][0-9]$/.test(x.id)))await db.collection('tasks').doc(t.id).delete()}")
    put(pg, "r9", planDate=T(pg, 1), pri="red"); pg.tab("all"); word(pg, "r9").click()
    ok(pg.locator('.pop [data-stset="tomorrow"]').count() == 0, "a task already on tomorrow is not offered «أكمل غداً»")
    word(pg, "r9").click(); ok(pg.locator(".pop").count() == 0, "a second press on the word closes the menu")

def phone(pg):
    put(pg, "p1", pri="red"); put(pg, "p2", client="", pri="red"); pg.tab("today")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll on a phone")
    h = "i=>document.querySelector('#view [data-toggle=\"'+i+'\"]').closest('.task').getBoundingClientRect().height"
    a, b = pg.evaluate(h, "p1"), pg.evaluate(h, "p2")
    ok(a - b < 8, "the word does not make the row taller: %s %s" % (a, b))
    r = pg.evaluate("()=>{const w=document.querySelector('#view [data-st=\"p1\"]'),r=w.getBoundingClientRect(),x=r.x+r.width/2,y=r.y;return [-1,40].map(d=>document.elementFromPoint(x,y+d)===w)}")
    ok(all(r), "…and a finger has 43px to press it, from the end of the title to the end of the row: %s" % r)

for build in ("stage_full.html", SB_BUILD):
    print("==", build)
    with page(1200, 900, build=build) as pg:
        pg.evaluate("fdOpen=true")   # only five show on «اليوم» (63_five_a_day.js); this test is about the status, so the line with the others is open
        states(pg); delivered(pg); tomorrow(pg); editor(pg); found(pg)
from playwright.sync_api import Browser
_new = Browser.new_context
Browser.new_context = lambda self, **k: _new(self, **{**k, "has_touch": True, "is_mobile": True})
with page(390, 844) as pg: pg.evaluate("fdOpen=true"); phone(pg)
done()
