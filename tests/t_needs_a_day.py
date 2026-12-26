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
        small = pg.evaluate("[...document.querySelectorAll('#view .nd button')].map(b=>b.getBoundingClientRect()).filter(r=>r.height<39.5||r.width<39.5).length")
        ok(small == 0, "every control of the box is big enough to press: %d too small" % small)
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

a = box_and_today(None); b = box_and_today(SB_BUILD)
ok(a == b, "both stores show the same «اليوم»: %s %s" % (a, b))
for build in (None, SB_BUILD): actions(build); by_hand(build)
with_the_log_off(); the_day_passes(); no_day_filter(); count_in_details(); phone()   # last: touch() stays on
done()
