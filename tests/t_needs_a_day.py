# 26 Dec (#77): «تحتاج إلى موعد». A task put off 3 days, with no deadline, leaves «اليوم» for this line by itself; so does a new task
# with no day. It is worked out when the page is drawn: the page writes nothing by itself. It replaces the forced decision window.
import re, json
from harness import *
NEW = "Date.now()"; OLD = "Date.parse('2026-01-05')"
def put(pg, id, **k):
    d = {"title": "تاسك " + id, "area": "work", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open",
         "planDate": "", "doneAt": None, "doneDate": None}
    created = k.pop("createdAt", OLD)
    js = json.dumps({**d, **k}, ensure_ascii=False)
    # days are written as JS calls: "@-3" is three days ago
    js = re.sub(r'"@(-?\d+)"', lambda m: "plusDays(%s)" % m.group(1), js)
    pg.evaluate("writeRaw(%s,{...%s,createdAt:%s},true)" % (json.dumps(id), js, created))
def t(pg, id): return pg.evaluate("tasks.find(x=>x.id===%s)" % json.dumps(id))
def today_has(pg, id): return pg.evaluate("tasks.filter(inToday).some(x=>x.id===%s)" % json.dumps(id))
def boxed(pg): return pg.evaluate("[...document.querySelectorAll('#view .nd [data-ndrow]')].map(e=>e.dataset.ndrow).sort()")
def day(pg, n): return pg.evaluate("plusDays(%d)" % n)
def open_box(pg):
    if pg.locator('#view .nd [data-ndfold]').get_attribute("aria-expanded") == "false": pg.click('#view .nd [data-ndfold]')
def clean(pg):
    """the fixtures' own tasks are out of the way"""
    pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{planDate:'',due:'',status:'done',doneDate:'2026-01-01'})))")
    until(pg, "tasks.every(t=>t.status==='done')&&!db.busy()", 20000)
def stored(pg, id): return pg.gh.load_json("tasks").get(id)

def box_and_today(build, w=1280):
    kw = {} if build is None else {"build": build}
    with page(w, 900, **kw) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "late3", planDate="@-3"); put(pg, "late2", planDate="@-2"); put(pg, "dueLate", planDate="@-9", due="@10")
        put(pg, "dueToday", due="@0"); put(pg, "dueTom", due="@1"); put(pg, "dueFar", due="@3"); put(pg, "dueTomPlanned", due="@1", planDate="@1")
        put(pg, "fresh", createdAt=NEW); put(pg, "oldNoDay"); put(pg, "freshSub", createdAt=NEW, parentId="late2x"); put(pg, "late2x")
        put(pg, "freshRep", createdAt=NEW, repeat={"days": []}); put(pg, "parked", createdAt=NEW, park={"at": 1, "why": ""})
        put(pg, "project", planDate="@-1"); put(pg, "projStep", parentId="project")
        until(pg, "tasks.some(x=>x.id==='projStep')"); pg.tab("today"); pg.evaluate("render()")
        ok(until(pg, "!db.busy()"), "setup saved")
        before = {i: stored(pg, i) for i in ("late3", "fresh", "project")}
        ok(boxed(pg) == [] and pg.locator("#view .nd [data-ndfold]").get_attribute("aria-expanded") == "false", "the line starts closed")
        ok("تحتاج إلى موعد: 3" in pg.inner_text("#view .nd"), "the line counts 3: " + pg.inner_text("#view .nd"))
        open_box(pg)
        ok(boxed(pg) == ["fresh", "late3", "project"], "in the box: put off 3 days, new with no day, a project whose day passed: %s" % boxed(pg))
        ok(not today_has(pg, "late3") and pg.locator('#view .task [data-edit="late3"]').count() == 0, "3 days: it left «اليوم»")
        ok(today_has(pg, "late2"), "2 days: still in «اليوم»")
        ok("اتأجل" not in pg.inner_text("#view"), "no counter on the card")
        ok(today_has(pg, "dueLate"), "with a deadline it never leaves")
        ok(today_has(pg, "dueToday") and today_has(pg, "dueTom"), "a deadline today or tomorrow shows with no day")
        ok(not today_has(pg, "dueFar"), "a deadline in 3 days does not")
        ok(not today_has(pg, "dueTomPlanned"), "given tomorrow, with its deadline tomorrow: it waits for tomorrow")
        ok(pg.locator("#ev-sheet").count() == 0, "no decision window")
        ok({i: stored(pg, i) for i in before} == before, "nothing was written: the box is worked out, the stored tasks are as they were")
        return pg.evaluate("navCounts().today")

def actions(build):
    kw = {} if build is None else {"build": build}
    with page(1280, 900, **kw) as pg:
        pg.wait_for_timeout(500); clean(pg)
        for i in ("a", "b", "c", "d"): put(pg, i, planDate="@-4", pp=["@-6"])
        until(pg, "tasks.some(x=>x.id==='d')"); pg.tab("today"); pg.evaluate("render()"); open_box(pg)
        undo = lambda: pg.locator("#toast .toast-undo").click()
        was = t(pg, "a")
        pg.click('[data-ndrow="a"] [data-nd="today"]')
        ok(until(pg, "tasks.find(x=>x.id==='a').planDate===today()&&tasks.filter(inToday).some(x=>x.id==='a')"), "«اليوم» brings it back to today")
        ok(t(pg, "a").get("ppFrom") == day(pg, -1), "a new start: the count begins again from today")
        undo(); ok(until(pg, "tasks.find(x=>x.id==='a').planDate===%s" % json.dumps(was["planDate"])), "undo: the old day is back")
        ok(t(pg, "a").get("pp") == was["pp"] and not t(pg, "a").get("ppFrom") and not today_has(pg, "a"), "undo: the old count too, it is in the box again")
        pg.click('[data-ndrow="b"] [data-nd="tomorrow"]')
        ok(until(pg, "tasks.find(x=>x.id==='b').planDate===plusDays(1)"), "«غداً» gives it tomorrow")
        ok(until(pg, "!document.querySelector('[data-ndrow=b]')") and pg.evaluate("evCount(tasks.find(x=>x.id==='b'))") == 0, "and it is out of the box, count zero")
        pg.click('[data-ndrow="c"] [data-nd="later"]')
        ok(until(pg, "!!tasks.find(x=>x.id==='c').park&&tasks.find(x=>x.id==='c').planDate===''"), "«لاحقاً» marks it")
        ok(until(pg, "!document.querySelector('[data-ndrow=c]')") and not today_has(pg, "c"), "and it left the box")
        ok("الكل" in pg.inner_text("#toast"), "the message says where to find it: " + pg.inner_text("#toast"))
        undo(); ok(until(pg, "!tasks.find(x=>x.id==='c').park&&!!document.querySelector('[data-ndrow=c]')"), "undo: back in the box")
        pg.click('[data-ndrow="c"] [data-nd="later"]'); until(pg, "!!tasks.find(x=>x.id==='c').park")
        pg.tab("all"); ok("لاحقاً" in pg.locator('#view .task:has([data-edit="c"])').inner_text(), "in «الكل» it says «لاحقاً»")
        pg.tab("today"); open_box(pg)
        pg.click('[data-ndrow="d"] [data-toggle="d"]')
        ok(until(pg, "tasks.find(x=>x.id==='d').status==='done'"), "it can be ticked done from the box")

def by_hand(build):
    """«أجّل», removing a day, and choosing a day"""
    kw = {} if build is None else {"build": build}
    with page(1280, 900, **kw) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "third", planDate="@0", pp=["@-2", "@-1"]); put(pg, "withDue", planDate="@0", pp=["@-2", "@-1"], due="@10")
        put(pg, "newDay", createdAt=NEW, planDate="@0")
        until(pg, "tasks.some(x=>x.id==='newDay')"); pg.tab("today"); pg.evaluate("render()")
        ok(today_has(pg, "third"), "setup: put off twice, in today")
        pg.click('[data-tomorrow="third"]')
        ok(until(pg, "tasks.find(x=>x.id==='third').planDate===''&&!!document.querySelector('#view .nd')"), "the 3rd «أجّل» sends it to the box, not to tomorrow")
        ok(until(pg, "document.querySelector('#toast').innerText.includes('تحتاج إلى موعد')"), "and says so: " + pg.inner_text("#toast"))
        pg.locator("#toast .toast-undo").click()
        ok(until(pg, "tasks.find(x=>x.id==='third').planDate===today()&&tasks.filter(inToday).some(x=>x.id==='third')"), "undo: back in today")
        pg.click('[data-tomorrow="withDue"]')
        ok(until(pg, "tasks.find(x=>x.id==='withDue').planDate===plusDays(1)"), "with a deadline the 3rd «أجّل» is an ordinary one")
        put(pg, "dueNow", planDate="@0", due="@0"); until(pg, "tasks.some(x=>x.id==='dueNow')"); pg.evaluate("render()")
        pg.click('[data-tomorrow="dueNow"]')
        ok(until(pg, "tasks.find(x=>x.id==='dueNow').planDate===plusDays(1)") and today_has(pg, "dueNow"), "due today and put off: it stays in «اليوم»")
        ok(until(pg, "document.querySelector('#toast').innerText.includes('موعدها النهائي')"), "and the message says why: " + pg.inner_text("#toast"))
        pg.evaluate("setDay('newDay','')")
        ok(until(pg, "tasks.find(x=>x.id==='newDay').planDate===''"), "a new task's day is removed by hand")
        pg.evaluate("render()"); pg.wait_for_timeout(200)
        ok(pg.locator("#view .nd").count() == 0, "it does not come back as a question: no box")
        put(pg, "picked", planDate="@0", pp=["@-2", "@-1"]); until(pg, "tasks.some(x=>x.id==='picked')")
        pg.evaluate("setDay('picked',plusDays(5),true)")
        ok(until(pg, "tasks.find(x=>x.id==='picked').planDate===plusDays(5)") and pg.evaluate("evCount(tasks.find(x=>x.id==='picked'))") == 0, "a day chosen from the calendar starts the count again")

def menu(pg, id):
    pg.evaluate("document.querySelector('#view [data-edit=\"%s\"]').closest('.task').dispatchEvent(new MouseEvent('contextmenu',{bubbles:true,clientX:400,clientY:300}))" % id)
    pg.wait_for_selector("[role=menuitem]")

def review_fixes():
    """found by the full review"""
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "dueNow", due="@0"); put(pg, "dueNext", due="@1"); put(pg, "held", due="@0", planDate="@1"); put(pg, "realDay", planDate="@0", pp=["@-3", "@-2", "@-1"])
        put(pg, "twoDays", planDate="@-2", title="يومان"); put(pg, "noonTask", planDate="@0")
        until(pg, "tasks.some(x=>x.id==='noonTask')"); pg.tab("today"); pg.evaluate("render()")
        ok(today_has(pg, "realDay"), "given today on purpose: in today, whatever was missed before")
        menu(pg, "dueNow")
        ok(pg.locator('[role=menuitem][data-plan="dueNow"]').count() == 0, "held by its deadline: the menu has no «remove from today»")
        pg.keyboard.press("Escape")
        row = lambda i: pg.locator('#view .task:has([data-edit="%s"])' % i).first
        ok(row("held").locator("[data-plan],[data-tomorrow]").count() == 0, "a later day and a deadline today: the row has no button that would do nothing")
        ok(row("dueNext").locator('[data-tomorrow="dueNext"]').count() == 1, "due tomorrow with no day: its button is «أجّل»")
        row("dueNext").hover(); pg.click('[data-tomorrow="dueNext"]')
        ok(until(pg, "tasks.find(x=>x.id==='dueNext').planDate===plusDays(1)") and not today_has(pg, "dueNext"), "and it moves it to tomorrow")
        # a deadline is an appointment: it takes «لاحقاً» off
        put(pg, "parkedDue", park={"at": 1, "why": ""}); until(pg, "tasks.some(x=>x.id==='parkedDue')")
        pg.evaluate("write('parkedDue',{due:plusDays(4)})")
        ok(until(pg, "tasks.find(x=>x.id==='parkedDue').due===plusDays(4)") and not t(pg, "parkedDue").get("park"), "a deadline takes «لاحقاً» off")
        # «بدون يوم» lists sub-tasks and lessons too
        put(pg, "parent", planDate="@5"); put(pg, "stepLater", parentId="parent", park={"at": 1, "why": ""}); put(pg, "lesson", lessonOf="parent", park={"at": 1, "why": ""})
        until(pg, "tasks.some(x=>x.id==='lesson')"); pg.tab("all"); pg.click("#chips [data-noday]")
        ok(pg.locator('#view [data-edit="stepLater"]').count() == 1 and pg.locator('#view [data-edit="lesson"]').count() == 1, "«بدون يوم»: a sub-task and a lesson marked «لاحقاً» are there")
        pg.click("#chips [data-noday]"); pg.tab("today")
        # a removed future day is a decision too
        put(pg, "ahead", createdAt=NEW, planDate="@3"); until(pg, "tasks.some(x=>x.id==='ahead')"); pg.evaluate("setDay('ahead','')")
        ok(until(pg, "tasks.find(x=>x.id==='ahead').planDate===''") and not pg.evaluate("needsDay(tasks.find(x=>x.id==='ahead'))"), "a new task whose later day was removed by hand does not come to the box")
        # the box: sub rows, the day menu, priority, focus
        put(pg, "bigOne", planDate="@0"); put(pg, "oldStep", parentId="bigOne", planDate="@-5"); put(pg, "red", planDate="@-4", pri="red"); put(pg, "red2", planDate="@-4")
        until(pg, "tasks.some(x=>x.id==='red2')"); pg.evaluate("expanded.add('bigOne');render()")
        sb = pg.locator('#view .sub:has([data-edit="oldStep"])')
        ok(sb.locator("[data-tomorrow]").count() == 0 and "النهارده" in sb.locator("[data-plan]").inner_text(), "a boxed step offers «+ النهارده», not «أجّل»: " + sb.inner_text())
        ok(pg.evaluate("(()=>{const d=document.createElement('div');d.innerHTML=dayMenuHtml('red');return d.querySelector('[data-setday$=\"|'+today()+'\"]').getAttribute('aria-checked')})()") == "false", "the day menu does not tick «النهارده» for a boxed task")
        open_box(pg)
        ok("مهم جداً" in pg.locator('[data-ndrow="red"] .check').get_attribute("aria-label"), "the priority is in the words, not only the colour")
        first = pg.evaluate("document.querySelector('#view .nd [data-ndrow]').dataset.ndrow")
        pg.focus('[data-ndrow="%s"] [data-nd="later"]' % first); pg.keyboard.press("Enter")
        ok(until(pg, "!!(document.activeElement&&document.activeElement.closest('#view .nd'))"), "after a choice the keyboard stays in the box")

def only_the_box():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{doneDate:'2026-01-01'})))")
        put(pg, "waiting", planDate="@-4"); until(pg, "tasks.some(x=>x.id==='waiting')"); pg.tab("today"); pg.evaluate("render()")
        v = pg.inner_text("#view"); ok("أول تاسك" not in v and "تحتاج إلى موعد" in v, "with tasks waiting, the empty day does not say to write the first task")

def midnight_in_the_editor():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "two", planDate="@-2"); until(pg, "tasks.some(x=>x.id==='two')"); pg.tab("today"); pg.evaluate("render()")
        was = t(pg, "two")["planDate"]; pg.evaluate("openEditor(tasks.find(x=>x.id==='two'))"); pg.wait_for_timeout(300)
        pg.context.clock.set_system_time(testclock.noon() + __import__("datetime").timedelta(days=1))
        pg.fill("#f-title", "اسم جديد"); pg.evaluate("document.querySelector('#editor').requestSubmit()")
        ok(until(pg, "tasks.find(x=>x.id==='two').title==='اسم جديد'") and t(pg, "two")["planDate"] == was, "renaming it after midnight does not give it a day")

def third_is_logged_as_it_is():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-10),reasons:EV_DEF,hardDays:{}})"); pg.wait_for_timeout(300)
        put(pg, "third", planDate="@0", pp=["@-2", "@-1"]); until(pg, "tasks.some(x=>x.id==='third')"); pg.tab("today"); pg.evaluate("render()")
        pg.evaluate("try{dsClose()}catch(e){}"); pg.click('[data-tomorrow="third"]')
        ev = "Object.values(db.files).filter(f=>f.name.startsWith('events-')).flatMap(f=>Object.values(f.docs)).filter(e=>e.task==='third'&&e.type==='rescheduled'&&e.src!=='auto')"
        ok(until(pg, ev + ".length===1"), "one event"); e = pg.evaluate(ev)[0]
        ok(e["to"] == "" and e.get("boxed") is True, "the event says it has no day now: %s" % {k: e.get(k) for k in ("to", "boxed")})

def with_the_log_off():
    with page(1280, 900, build=SB_BUILD) as pg:
        pg.wait_for_timeout(500); clean(pg)
        pg.gh.sb.drop(pg.gh.uid, "config", "eventlog"); pg.evaluate("db.poll()")
        ok(until(pg, "!evActive()", 9000), "setup: an account that never turned the counter on")
        put(pg, "late3", planDate="@-3"); put(pg, "third", planDate="@0", pp=["@-2", "@-1"])
        until(pg, "tasks.some(x=>x.id==='third')"); pg.tab("today"); pg.evaluate("render()")
        ok(not today_has(pg, "late3") and today_has(pg, "third"), "the rule works with the counter off")
        pg.click('[data-tomorrow="third"]')
        ok(until(pg, "tasks.find(x=>x.id==='third').planDate===''") and len(t(pg, "third").get("pp") or []) == 3, "«أجّل» is counted there too: %s" % t(pg, "third"))

def the_day_passes():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "two", planDate="@-2"); until(pg, "tasks.some(x=>x.id==='two')"); pg.tab("today"); pg.evaluate("render()")
        ok(today_has(pg, "two") and pg.locator("#view .nd").count() == 0, "two days: in today")
        pg.context.clock.set_system_time(testclock.noon() + __import__("datetime").timedelta(days=1))
        pg.evaluate("render()"); pg.wait_for_timeout(200)
        ok(not today_has(pg, "two") and pg.locator("#view .nd").count() == 1, "the third day, with the page open: in the box")

def touch(w):
    """page() with a phone's touch screen (as t_phone_pages.py): the CSS for fingers applies, not as in a narrow desktop window"""
    from playwright.sync_api import Browser
    plain = Browser.new_context
    Browser.new_context = lambda self, **k: plain(self, **{**k, "has_touch": True, "is_mobile": True})
    return page(w, 780, scheme="dark")
def phone():
    with touch(360) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "long", planDate="@-3", title="عنوان طويل جداً لمهمة فيها تفاصيل كثيرة عن العميل والتسليم والمراجعة قبل نهاية الأسبوع")
        until(pg, "tasks.some(x=>x.id==='long')"); pg.tab("today"); pg.evaluate("render()"); open_box(pg)
        small = pg.evaluate("[...document.querySelectorAll('#view .nd button:not(.check)')].map(b=>b.getBoundingClientRect()).filter(r=>r.height<43.5||r.width<43.5).length")
        ok(small == 0, "every control of the box is big enough to press: %d too small" % small)
        c = pg.evaluate("(()=>{const e=document.querySelector('#view .nd .check'),b=e.getBoundingClientRect(),a=getComputedStyle(e,'::before');return [b.width,b.width-2*parseFloat(a.left)]})()")
        ok(c[0] < 30 and c[1] >= 43.5, "the tick looks as on other rows and takes 44px of finger: %s" % c)
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "no sideways scroll at 360px")

def no_day_filter():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "noday"); put(pg, "hasday", planDate="@0"); put(pg, "hasdue", due="@5")
        until(pg, "tasks.some(x=>x.id==='hasdue')"); pg.tab("all")
        pg.click("#chips [data-noday]")
        have = lambda i: pg.locator('#view [data-edit="%s"]' % i).count()
        ok(until(pg, "document.querySelector('#chips [data-noday]').getAttribute('aria-pressed')==='true'"), "«بدون يوم» is pressed")
        ok(have("noday") == 1 and have("hasday") == 0 and have("hasdue") == 0, "it shows only the tasks with no day")
        pg.click("#chips [data-noday]"); ok(have("hasday") == 1, "and off again shows all")

def count_in_details():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "two", planDate="@-2"); until(pg, "tasks.some(x=>x.id==='two')"); pg.tab("today"); pg.evaluate("render()")
        pg.evaluate("openEditor(tasks.find(x=>x.id==='two'))")
        ok(until(pg, "document.querySelector('#ed-count')&&!document.querySelector('#ed-count').hidden"), "the details show the count")
        ok("مرتين" in pg.inner_text("#ed-count"), "twice: " + pg.inner_text("#ed-count"))

def deadlines_and_buttons(build):
    """the review of #238"""
    with page(1280, 900, **({"build": build} if build else {})) as pg:
        pg.wait_for_timeout(500); clean(pg)
        put(pg, "proj", planDate="@-1", due="@9"); put(pg, "st", parentId="proj"); put(pg, "projNear", planDate="@-1", due="@1"); put(pg, "st2", parentId="projNear")
        put(pg, "parkOld", due="@-9", park={"at": 1, "why": ""}); put(pg, "team", due="@1", assignee="p1"); put(pg, "teamMine", due="@1", planDate="@0", assignee="p1")
        pg.evaluate("writeRaw('parkOld',{park:{at:Date.now()-864e5,why:''}})"); pg.evaluate("writeRaw('parkNew',{title:'تاسك parkNew',area:'work',pri:'blue',status:'open',planDate:'',due:plusDays(1),park:{at:Date.now()-5*864e5,why:''},createdAt:1},true)"); until(pg, "tasks.some(x=>x.id==='parkNew')")
        w = lambda i: pg.evaluate("i=>{const t=tasks.find(x=>x.id===i);return [!!inToday(t),needsDay(t)]}", i)
        ok(w("proj") == [False, True], "a project with steps whose day passed waits in the line, also with a deadline: %s" % w("proj")); ok(w("projNear") == [True, False], "until the deadline is near: then it is in «اليوم»: %s" % w("projNear"))
        ok(w("parkOld") == [False, False], "put off to «لاحقاً» when its deadline had passed: it does not come back for it: %s" % w("parkOld")); ok(w("parkNew") == [True, False], "a deadline that was still ahead then brings it back: %s" % w("parkNew"))
        ok(w("team") == [False, False] and w("teamMine")[0], "somebody else's task is not in my «اليوم» for its deadline, unless I gave it a day: %s %s" % (w("team"), w("teamMine")))
        # a button that says «+ النهارده» puts it there, also when it has a later day
        put(pg, "p3"); put(pg, "s3", parentId="p3", planDate="@3"); put(pg, "bk", planDate="@2", area="study", book={"total": 10, "page": 1}); until(pg, "tasks.some(x=>x.id==='bk')"); pg.evaluate("goView('project:p3')")
        b = pg.locator('#view .c-today[data-plan="s3"]'); ok("+" in b.inner_text(), "setup: " + b.inner_text()); b.click(); ok(until(pg, "tasks.find(x=>x.id==='s3').planDate===today()"), "a step planned for Thursday goes to today: " + str(t(pg, "s3")["planDate"]))
        pg.evaluate("goView('project:bk')"); pg.locator('#view .c-today[data-plan="bk"]').first.click(); ok(until(pg, "tasks.find(x=>x.id==='bk').planDate===today()"), "and a book: " + str(t(pg, "bk")["planDate"])); pg.locator('#view .c-today[data-plan="bk"]').first.click(); ok(until(pg, "tasks.find(x=>x.id==='bk').planDate===''"), "pressed again, its day is taken off")
        put(pg, "p4", planDate="@0"); put(pg, "s4", parentId="p4", planDate="@3"); until(pg, "tasks.some(x=>x.id==='s4')"); pg.evaluate("()=>{fdOpen=true;expanded.add('p4');goView('today');expanded.add('p4');render()}"); b = pg.locator('#view .sub:has([data-toggle="s4"]) .mini'); ok("+" in b.inner_text(), "a step planned ahead, in the open task: it can be put today: " + b.inner_text()); b.click(); ok(until(pg, "tasks.find(x=>x.id==='s4').planDate===today()"), "and is")
        # the message says why it stays
        put(pg, "dd", due="@0"); until(pg, "tasks.some(x=>x.id==='dd')"); pg.evaluate("setDay('dd',plusDays(5),true)"); pg.wait_for_timeout(200); ok("موعدها النهائي" in pg.inner_text("#toast"), "another day for a task due today: " + pg.inner_text("#toast")); pg.evaluate("setDay('dd','')"); pg.wait_for_timeout(200); ok("موعدها النهائي" in pg.inner_text("#toast"), "or none: " + pg.inner_text("#toast"))
        put(pg, "dt", due="@1"); put(pg, "df", due="@9"); until(pg, "tasks.some(x=>x.id==='df')"); pg.evaluate("setDay('dt',plusDays(6),true)"); pg.wait_for_timeout(200); ok("موعدها النهائي" in pg.inner_text("#toast") and w("dt")[0], "and one due tomorrow: " + pg.inner_text("#toast")); pg.evaluate("setDay('df',plusDays(3),true)"); pg.wait_for_timeout(200); ok("موعدها" not in pg.inner_text("#toast"), "but not one that really goes: " + pg.inner_text("#toast"))
        pg.evaluate("setDay('team',plusDays(6),true)"); pg.wait_for_timeout(200); ok(w("team") == [False, False] and "موعدها" not in pg.inner_text("#toast"), "somebody else's task given a day next week waits for that day: %s %s" % (w("team"), pg.inner_text("#toast")))

def waiting_is_not_missing():
    with page(1280, 900) as pg:
        pg.wait_for_timeout(500); clean(pg); pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-40),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); until(pg, "evActive()")
        for i in range(5): put(pg, "w%d" % i, planDate="@-20")
        put(pg, "p5", planDate="@-6"); put(pg, "s5", parentId="p5"); until(pg, "tasks.some(x=>x.id==='s5')"); st = lambda: pg.evaluate("dsStats(plusDays(-1)).planned"); was = st(); pg.tab("today"); pg.evaluate("()=>{ndOpenBox=true;render()}"); ok("w0" in boxed(pg) and "p5" in boxed(pg), "setup: they wait in the line")
        for i in ["w%d" % i for i in range(5)] + ["p5"]: pg.evaluate("i=>ndGive(i,'today')", i)
        until(pg, "tasks.find(x=>x.id==='p5').planDate===today()"); ok(st() == was, "days in the line were not planned days: yesterday's sheet is as it was: %s %s" % (was, st())); ok(len(t(pg, "w0")["pp"]) == 3, "the days that put it in the line are kept: %s" % t(pg, "w0")["pp"])

def double_tap():
    with page(390, 844) as pg:
        pg.wait_for_timeout(500); clean(pg)
        for i in ("x1", "x2", "x3"): put(pg, i, planDate="@-4")
        until(pg, "tasks.some(x=>x.id==='x3')"); pg.tab("today"); open_box(pg); b = pg.locator('#view [data-nd="later"]').first.bounding_box(); first = boxed(pg); pg.mouse.dblclick(b["x"] + 10, b["y"] + 10); pg.wait_for_timeout(500)
        ok(len(boxed(pg)) == 2, "a double tap moves one task: %s" % boxed(pg)); gone = [i for i in first if i not in boxed(pg)]; ok(len(gone) == 1 and "تاسك " + gone[0] in pg.inner_text("#toast"), "and the message names it: " + pg.inner_text("#toast"))

a = box_and_today(None); b = box_and_today(SB_BUILD)
ok(a == b, "both stores show the same «اليوم»: %s %s" % (a, b))
for build in (None, SB_BUILD): actions(build); by_hand(build)
for build in (None, SB_BUILD): deadlines_and_buttons(build)
waiting_is_not_missing(); double_tap()
review_fixes(); only_the_box(); midnight_in_the_editor(); third_is_logged_as_it_is()
with_the_log_off(); the_day_passes(); no_day_filter(); count_in_details(); phone()   # last: touch() stays on
done()
