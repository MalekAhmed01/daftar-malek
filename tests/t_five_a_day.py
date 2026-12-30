# 30 Dec: «اليوم» opens with five tasks at most, and the others wait under «إن بقي وقت». Which five is worked out when the page is drawn: the page
# writes nothing by itself. What is finished or put off today keeps its place, so the day only gets shorter.
import json, re
from harness import *
OLD = "Date.parse('2026-01-05')"
def put(pg, id, **k):
    d = {"title": "تاسك " + id, "area": "work", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open",
         "planDate": "", "doneAt": None, "doneDate": None}
    created = k.pop("createdAt", OLD)
    # days are written as JS calls: "@-3" is three days ago
    js = re.sub(r'"@(-?\d+)"', lambda m: "plusDays(%s)" % m.group(1), json.dumps({**d, **k}, ensure_ascii=False))
    pg.evaluate("writeRaw(%s,{...%s,createdAt:%s},true)" % (json.dumps(id), js, created))
def t(pg, id): return pg.evaluate("tasks.find(x=>x.id===%s)" % json.dumps(id))
def day(pg, n): return pg.evaluate("plusDays(%d)" % n)
@contextlib.contextmanager
def opened(build, w=1280):
    """the notebook with the fixtures' own tasks out of the way"""
    with page(w, 900, **({} if build is None else {"build": build})) as pg:
        pg.wait_for_timeout(500)
        pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{planDate:'',due:'',status:'done',doneDate:'2026-01-01'})))")
        until(pg, "tasks.every(t=>t.status==='done')&&!db.busy()", 20000)
        yield pg
def ready(pg, last):
    until(pg, "tasks.some(x=>x.id==='%s')" % last); pg.tab("today"); pg.evaluate("render()"); ok(until(pg, "!db.busy()", 20000), "setup saved")

def front(pg): return pg.evaluate("[...document.querySelectorAll('#view .section:not(.fd):not(.nd) .task:not(.is-done)')].map(e=>e.querySelector('[data-edit]').dataset.edit).sort()")
def rest(pg): return pg.evaluate("[...document.querySelectorAll('#view .fd .task')].map(e=>e.querySelector('[data-edit]').dataset.edit).sort()")
def line(pg): return pg.inner_text("#view .fd .h-t") if pg.locator("#view .fd").count() else ""
def open_rest(pg):
    if pg.locator("#view [data-fdfold]").get_attribute("aria-expanded") == "false": pg.click("#view [data-fdfold]")
def nav(pg): return pg.evaluate("navCounts().today")
def undo(pg): pg.locator("#toast .toast-undo").click()

def five(build, w=1280):
    with opened(build, w) as pg:
        # reds first, then a repeating task of today, then the ones put off fewer times, and the oldest of those
        for i in (1, 2): put(pg, "red%d" % i, pri="red", planDate="@0")
        put(pg, "rep", repeat={"days": [0, 1, 2, 3, 4, 5, 6]}, pri="black")
        put(pg, "blueA", planDate="@0"); put(pg, "blueB", planDate="@0", createdAt=OLD + "+5"); put(pg, "blueLate", planDate="@-2")
        for i in range(6): put(pg, "black%d" % i, pri="black", planDate="@0")
        ready(pg, "black5"); before = pg.gh.load_json("tasks")
        ok(front(pg) == ["blueA", "blueB", "red1", "red2", "rep"], "12 for today: five show, the important first: %s" % front(pg))
        ok(line(pg) == "إن بقي وقت: 7" and rest(pg) == [], "the others are one closed line with their number: " + line(pg))
        ok(nav(pg) == 5 and "من 5" in pg.locator("#counts .dprog").get_attribute("aria-label"), "the number in the menu and at the top is what shows: %s" % nav(pg))
        ok("متأخر" not in pg.inner_text("#view") and pg.locator("[data-lateall]").count() == 0, "no «late» heap any more")
        open_rest(pg)
        ok(rest(pg) == ["black%d" % i for i in range(6)] + ["blueLate"], "the line opens on the other seven: %s" % rest(pg))
        ok(pg.evaluate("document.activeElement.matches('[data-fdfold]')"), "the keyboard stays on the line")
        pg.reload(); pg.wait_for_selector("#view .fd")
        ok(rest(pg) == [], "it is closed again the next time the page opens")
        ok(pg.gh.load_json("tasks") == before, "nothing was written")

def deadlines(build):
    with opened(build) as pg:
        for i in range(4): put(pg, "d%d" % i, due="@0", planDate="@0")
        put(pg, "past", due="@-3"); put(pg, "tom", due="@1"); put(pg, "black", due="@0", pri="black"); put(pg, "red", pri="red", planDate="@0"); put(pg, "far", due="@9", planDate="@0")
        ready(pg, "far")
        ok(front(pg) == ["black", "d0", "d1", "d2", "d3", "past", "tom"], "seven with a deadline by tomorrow: all of them show, even past five: %s" % front(pg))
        ok(line(pg) == "إن بقي وقت: 2" and nav(pg) == 7, "and nothing else does, however important")

def shorter(build):
    """finishing, putting off, skipping: nothing comes up in its place"""
    with opened(build) as pg:
        for i in range(4): put(pg, "red%d" % i, pri="red", planDate="@0")
        put(pg, "rep", repeat={"days": [0, 1, 2, 3, 4, 5, 6]})
        for i in range(4): put(pg, "x%d" % i, pri="black", planDate="@0")
        ready(pg, "x3"); ok(front(pg) == ["red0", "red1", "red2", "red3", "rep"], "setup: five and four")
        pg.click('#view [data-toggle="red0"]'); until(pg, "tasks.find(t=>t.id==='red0').status==='done'&&!document.querySelector('.ticking')")
        ok(front(pg) == ["red1", "red2", "red3", "rep"] and line(pg) == "إن بقي وقت: 4", "one finished: four are left, nothing takes its place: %s" % front(pg))
        ok("خلص 1 من 5" in pg.locator("#counts .dprog").get_attribute("aria-label"), "one of five")
        pg.click('#view [data-tomorrow="red1"]'); until(pg, "tasks.find(t=>t.id==='red1').planDate===plusDays(1)")
        ok(front(pg) == ["red2", "red3", "rep"], "one put off: three are left: %s" % front(pg))
        undo(pg); until(pg, "tasks.find(t=>t.id==='red1').planDate===today()")
        ok(front(pg) == ["red1", "red2", "red3", "rep"], "taken back: it is in its place again")
        pg.evaluate("setDay('red1','')"); until(pg, "!tasks.find(t=>t.id==='red1').planDate")
        ok(front(pg) == ["red2", "red3", "rep"], "its day removed: the same")
        pg.click('#view [data-toggle="rep"]'); until(pg, "tasks.find(t=>t.id==='rep').lastDone===today()"); pg.wait_for_timeout(300)
        ok(front(pg) == ["red2", "red3"] and line(pg) == "إن بقي وقت: 4", "a repeating task finished: the same, and it counts once: %s" % front(pg))
        open_rest(pg); pg.click('#view .fd [data-toggle="x0"]'); until(pg, "tasks.find(t=>t.id==='x0').status==='done'"); pg.wait_for_timeout(300)
        ok(front(pg) == ["red2", "red3"] and line(pg) == "إن بقي وقت: 3", "one of the others finished: it takes no place from the five: %s" % front(pg))
        for i in ("red2", "red3"): pg.evaluate("applyDone(tasks.find(t=>t.id==='%s'),true)" % i)
        until(pg, "tasks.filter(t=>t.pri==='red'&&t.status==='done').length===3"); pg.evaluate("render()")
        said = pg.inner_text("#view .all-done")
        ok("اكتملت مهام اليوم" in said and line(pg) == "إن بقي وقت: 3", "all five are over: the day says it is complete, and the rest is not pushed: " + said)

def skipped_and_sent(build):
    with opened(build) as pg:
        put(pg, "rep", repeat={"days": [0, 1, 2, 3, 4, 5, 6]}, pri="red")
        put(pg, "job", pri="red", client="عميل", planDate="@0")
        for i in range(3): put(pg, "red%d" % i, pri="red", planDate="@0")
        put(pg, "x", pri="black", planDate="@0"); ready(pg, "x")
        ok(front(pg) == ["job", "red0", "red1", "red2", "rep"], "setup")
        pg.evaluate("stSet('job','review')"); until(pg, "inReview(tasks.find(t=>t.id==='job'))")
        ok(front(pg) == ["red0", "red1", "red2", "rep"], "sent to the client: nothing takes its place: %s" % front(pg))
        pg.evaluate("write('rep',{skip:today(),planDate:''}).then(render)"); until(pg, "tasks.find(t=>t.id==='rep').skip===today()")
        ok(front(pg) == ["red0", "red1", "red2"] and line(pg) == "إن بقي وقت: 1", "a repeating task skipped today: the same: %s" % front(pg))

def by_hand(build, w=1280):
    with opened(build, w) as pg:
        for i in range(5): put(pg, "red%d" % i, pri="red", planDate="@0", createdAt=OLD + "+%d" % i)
        put(pg, "x", pri="black", planDate="@-1"); put(pg, "y", pri="black"); ready(pg, "y")
        open_rest(pg); pg.click('#view .fd [data-fdup="x"]')
        ok(until(pg, "tasks.find(t=>t.id==='x').pick===today()"), "«إلى اليوم» is kept as a choice of today")
        until(pg, "!document.querySelector('#view .fd [data-fdup=x]')")
        ok(front(pg) == ["red0", "red1", "red2", "red3", "x"], "it shows, and the day is still five: %s" % front(pg))
        ok(day(pg, -1) == t(pg, "x")["planDate"], "its day is as it was: a day missed is still counted")
        ok(rest(pg) == ["red4"], "the last of the five waits instead of it: %s" % rest(pg))
        ok("تاسك x" in pg.inner_text("#toast") and "تاسك red4" in pg.inner_text("#toast"), "and the message names both: " + pg.inner_text("#toast"))
        undo(pg); ok(until(pg, "!tasks.find(t=>t.id==='x').pick") and until(pg, "!!document.querySelector('#view .fd [data-fdup=x]')") and front(pg) == ["red%d" % i for i in range(5)], "undo: as before")
        pg.evaluate("setDay('y',today())"); until(pg, "tasks.find(t=>t.id==='y').planDate===today()")
        ok("y" in front(pg), "a task given today by hand always shows")
        pg.evaluate("write('y',{planDate:plusDays(1)}).then(render)"); until(pg, "tasks.find(t=>t.id==='y').planDate===plusDays(1)")
        ok(front(pg) == ["red%d" % i for i in range(4)] and "red4" in rest(pg), "put off again: nothing takes its place, the same as any other: %s" % front(pg))
        pg.evaluate("write('red4',{planDate:plusDays(3)}).then(render)"); until(pg, "tasks.find(t=>t.id==='red4').planDate===plusDays(3)")
        ok(len(front(pg)) == 4 and not t(pg, "red4").get("out"), "one that waited in the line is put off: it had no place, so the five are as they were: %s" % front(pg))
        for i in range(6):
            pg.fill("#qa-title", "مكتوبة %d" % i); pg.press("#qa-title", "Enter"); until(pg, "tasks.some(t=>t.title==='مكتوبة %d')" % i)
            if i == 0: ok(until(pg, "document.querySelector('#toast').innerText.includes('إن بقي وقت')"), "the message says which task it moved under the line: " + pg.inner_text("#toast"))
        ok(until(pg, "tasks.filter(t=>t.title.startsWith('مكتوبة')).every(t=>document.querySelector('#view .section:not(.fd) [data-edit=\"'+t.id+'\"]'))"), "six written for today by hand: all six show")
        ok(len(front(pg)) == 6 and nav(pg) == 6, "and only they do: %s" % len(front(pg)))
        # a task made for today by something else than the page's user has no such mark (scripts/daftar_tasks.py)
        put(pg, "tool", pri="red", planDate="@0"); pg.evaluate("render()")
        ok("tool" not in front(pg), "a task that arrives by itself waits under «إن بقي وقت»")

def places(build):
    """a place that was left stays empty, whatever changed on the task when it left. Found by the full review"""
    with opened(build) as pg:
        put(pg, "tom", pri="black", planDate="@0", due="@1"); put(pg, "rep", repeat={"days": [0, 1, 2, 3, 4, 5, 6]}, pri="black")
        for i in range(6): put(pg, "red%d" % i, pri="red", planDate="@0", createdAt=OLD + "+%d" % i)
        ready(pg, "red5"); ok(front(pg) == ["red0", "red1", "red2", "red3", "tom"], "setup: %s" % front(pg))
        pg.evaluate("setDay('tom',plusDays(1))"); until(pg, "tasks.find(t=>t.id==='tom').planDate===plusDays(1)")
        ok(front(pg) == ["red0", "red1", "red2", "red3"], "due tomorrow and put off to it: nothing takes its place: %s" % front(pg))
        open_rest(pg); pg.click('#view .fd [data-fdup="rep"]'); until(pg, "!document.querySelector('#view .fd [data-fdup=rep]')")
        ok(front(pg) == ["red0", "red1", "red2", "rep"], "a repeating task brought up from the line: %s" % front(pg))
        pg.click('#view [data-toggle="rep"]'); until(pg, "tasks.find(t=>t.id==='rep').lastDone===today()"); pg.wait_for_timeout(300)
        ok(front(pg) == ["red0", "red1", "red2"], "and finished: the one it moved down does not come back: %s" % front(pg))
        # finished after midnight and counted on yesterday: not a task of today
        pg.evaluate("applyDone(tasks.find(t=>t.id==='red0'),true).then(()=>write('red0',{doneDate:plusDays(-1),doneAt:new Date(today()+'T02:00').getTime()})).then(render)"); until(pg, "tasks.find(t=>t.id==='red0').doneDate===plusDays(-1)")
        ok(front(pg) == ["red1", "red2", "red3"], "counted on yesterday: it takes no place from today: %s" % front(pg))
        # finished in the daytime with yesterday as its day: it was one of today's five, so its place stays empty
        put(pg, "red6", pri="red", planDate="@0"); until(pg, "tasks.some(t=>t.id==='red6')"); pg.evaluate("render()"); was = front(pg)
        pg.evaluate("openEditor(tasks.find(t=>t.id==='red1'))"); pg.wait_for_timeout(150)
        pg.evaluate("()=>{$('#f-done').value=plusDays(-1);$('#f-done').dispatchEvent(new Event('change',{bubbles:true}))}"); until(pg, "tasks.find(t=>t.id==='red1').status==='done'"); pg.evaluate("closeEditor()"); pg.wait_for_timeout(300)
        ok(front(pg) == [x for x in was if x != "red1"], "finished with an earlier day: nothing takes its place: %s, before %s" % (front(pg), was))
    with opened(build) as pg:
        for i in range(6): put(pg, "red%d" % i, pri="red", planDate="@0", createdAt=OLD + "+%d" % i)
        put(pg, "old", pri="red", planDate="@3", out="@-1", pick="@-1"); put(pg, "none", pri="red"); ready(pg, "none")
        ok(len(front(pg)) == 5, "marks of yesterday count for nothing: %s" % front(pg))
        pg.evaluate("setDay('none',today())"); until(pg, "tasks.find(t=>t.id==='none').planDate===today()"); undo(pg); until(pg, "!tasks.find(t=>t.id==='none').planDate")
        ok(len(front(pg)) == 5, "given today and taken back: it leaves no empty place: %s" % front(pg))
        # the second tap of a double tap lands on the button of the task that took this one's place
        for i in range(3): put(pg, "x%d" % i, pri="black", planDate="@0", createdAt=OLD + "+%d" % i)
        until(pg, "tasks.some(t=>t.id==='x2')"); pg.evaluate("render()"); open_rest(pg); b = pg.locator("#view .fd [data-fdup]").first.bounding_box()
        pg.mouse.dblclick(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2); pg.wait_for_timeout(500)
        ok(pg.evaluate("tasks.filter(t=>t.pick===today()).length") == 1, "a double tap brings one task up: %s" % pg.evaluate("tasks.filter(t=>t.pick===today()).map(t=>t.id)"))
        pg.locator("#view .fd [data-fdup]").first.focus(); pg.keyboard.press("Enter"); until(pg, "tasks.filter(t=>t.pick===today()).length===2"); pg.wait_for_timeout(200)
        ok(pg.evaluate("document.activeElement.matches('#view .fd [data-fdup]')"), "from the keyboard: on the next one's button, not in the task that moved")

def sheet(build):
    """the evening sheet asks «why» about a low day: what waits under the line does not make a day low"""
    with opened(build) as pg:
        for i in range(9): put(pg, "p%d" % i, planDate="@0")
        ready(pg, "p8"); low = "dsStats(today()).low"
        pg.evaluate("applyDone(tasks.find(t=>t.id==='p0'),true)"); until(pg, "tasks.find(t=>t.id==='p0').status==='done'")
        ok(pg.evaluate(low), "nine planned and one done: a low day")
        pg.evaluate("applyDone(tasks.find(t=>t.id==='p1'),true)"); until(pg, "tasks.find(t=>t.id==='p1').status==='done'")
        ok(not pg.evaluate(low), "two of the five shown are done: not a low day, however many waited: %s" % pg.evaluate("dsStats(today())"))

    # what is left from yesterday is in today's five too, and the button that gave it today's date is gone
    with opened(build) as pg:
        for i in range(5): put(pg, "c%d" % i, planDate="@-1")
        ready(pg, "c4"); ok(len(front(pg)) == 5, "setup: five from yesterday are today's five")
        st = pg.evaluate("dsStats(today())"); ok(st["planned"] == 5 and st["low"], "none of them done: a low day: %s" % st)
        for i in (0, 1): pg.evaluate("applyDone(tasks.find(t=>t.id==='c%d'),true)" % i)
        until(pg, "tasks.filter(t=>t.status==='done'&&t.id.startsWith('c')).length===2"); st = pg.evaluate("dsStats(today())")
        ok(st["planned"] == 5 and st["done"] == 2 and not st["low"], "two of them done: not a low day: %s" % st)
        ok(pg.evaluate("dsStats(plusDays(-6)).planned") == 0, "a day of last week is judged by its own tasks only")
    # yesterday is judged by what it had then, not by what the tasks became since
    with opened(build) as pg:
        for i in range(5): put(pg, "k%d" % i, planDate="@-3")
        ready(pg, "k4"); ok(pg.evaluate("tasks.filter(t=>t.id.startsWith('k')&&needsDay(t)).length") == 5, "setup: three days missed, so today they need a day")
        st = pg.evaluate("dsStats(plusDays(-1))"); ok(st["planned"] == 5 and st["low"], "yesterday they were among the five: still a low day: %s" % st)
        ok(pg.evaluate("dsStats(today()).planned") == 0, "today they are not planned")
    with opened(build) as pg:
        for i in range(5): put(pg, "m%d" % i, planDate="@-2")
        ready(pg, "m4")
        for i in range(3): pg.evaluate("applyDone(tasks.find(t=>t.id==='m%d'),true)" % i)
        until(pg, "tasks.filter(t=>t.status==='done'&&t.id.startsWith('m')).length===3"); st = pg.evaluate("dsStats(plusDays(-1))")
        ok(st["planned"] == 5 and st["done"] == 0 and st["low"], "finished this morning: yesterday stays as it was: %s" % st)
    with opened(build) as pg:
        for i in range(9): put(pg, "y%d" % i, planDate="@-1")
        ready(pg, "y8"); pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-9),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); until(pg, "dsOn()&&dsLoaded")
        pg.evaluate("db.collection('daysheet').doc(plusDays(-1)).set({d:plusDays(-1),status:'closed',sum:{k:'',why:''},upd:1})"); until(pg, "dsClosed(dsDoc(plusDays(-1)))")
        got = pg.evaluate("(()=>{const h=dsCards();return h.includes('من 9')?'9':h.includes('من 5')?'5':'none: '+h.slice(0,80)})()"); ok(got == "5", "the morning card says how many of five: " + got)

def keys(build):
    """the last of the five is ticked from the keyboard: the cursor goes on to the line"""
    with opened(build) as pg:
        for i in range(5): put(pg, "due%d" % i, due="@0")
        put(pg, "needs", planDate="@-5"); put(pg, "z", pri="black", planDate="@0"); ready(pg, "z"); ok(pg.locator("#view .nd").count() == 1, "setup: the box of tasks that need a day is above")
        for i in range(4): pg.evaluate("applyDone(tasks.find(t=>t.id==='due%d'),true)" % i)
        pg.evaluate("folded.add('t:done');render()"); until(pg, "dayPlan().front.length===1")
        left = front(pg)
        if left: pg.keyboard.press("Tab"); pg.focus('#view [data-toggle="%s"]' % left[0]); pg.keyboard.press("Enter"); until(pg, "!dayPlan().front.length"); pg.wait_for_timeout(700)
        ok(bool(left) and pg.evaluate("document.activeElement.hasAttribute('data-fdfold')"), "after the last tick the cursor is on the line: %s" % pg.evaluate("document.activeElement.outerHTML.slice(0,80)"))

def elsewhere(build):
    """the places that take «the first task of today», and the copy for paper"""
    with opened(build) as pg:
        put(pg, "due", pri="black", due="@0", title="تسليم اليوم")
        for i in range(5): put(pg, "blue%d" % i, planDate="@0", createdAt=OLD + "+%d" % i, title="زرقاء %d" % i)
        ready(pg, "blue4")
        paper = pg.evaluate("paperText()"); head, _, tail = paper.partition("إن بقي وقت:")
        ok("تسليم اليوم" in head and "زرقاء 3" in head and "زرقاء 4" not in head and "زرقاء 4" in tail, "on paper too, the rest is apart: " + paper.replace("\n", " / "))
        ok("لو فضل وقت" not in paper, "and one name is not used for two things")
        ctx = pg.evaluate("aiContext()")
        ok(re.search(r"زرقاء 4[^\n]*إن بقي وقت", ctx) and not re.search(r"زرقاء 3[^\n]*إن بقي وقت", ctx), "the assistant is told which are which")
        for i in range(4): pg.evaluate("write('blue%d',{pri:'black'})" % i)
        pg.evaluate("write('blue4',{pri:'red',planDate:plusDays(-2)}).then(()=>{fsPicked=false;fsTask='';goView('focus')})"); pg.wait_for_selector("#fs-task")
        ok(pg.input_value("#fs-task") in pg.evaluate("dayPlan().front.map(t=>t.id)"), "the timer starts with one of the five")

def phone(build):
    with opened(build, 390) as pg:
        for i in range(5): put(pg, "red%d" % i, pri="red", planDate="@0")
        put(pg, "long", pri="black", planDate="@0", title="ترتيب ملفات المشروع القديم على الهارد الخارجي وحذف النسخ المكررة من الصور"); put(pg, "en", pri="black", planDate="@0", title="Color grading lesson number four with exercises"); ready(pg, "en")
        open_rest(pg); b = pg.locator('#view .fd [data-fdup="long"]')
        ok(b.is_visible(), "on a phone the button is there")
        ok(front(pg) == ["red%d" % i for i in range(5)] and rest(pg) == ["en", "long"], "the same five as on a computer")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "and nothing is wider than the screen")
        ok("ترتيب ملفات" in b.get_attribute("aria-label"), "its name says which task")

def checked_file():
    """a file with a bad day in the new fields is refused in an account"""
    with opened(SB_BUILD) as pg:
        good = {"title": "x", "pick": "2026-12-30", "out": "2026-12-30"}
        ok(pg.evaluate("r=>BT_ROW.tasks(r)", good) and not pg.evaluate("r=>BT_ROW.tasks(r)", {**good, "pick": "<b>"}) and not pg.evaluate("r=>BT_ROW.tasks(r)", {**good, "out": 5}), "the two new fields are checked when a file is restored")

# the same in an account: t_five_a_day_supabase.py
b = SB_BUILD if os.environ.get("DAFTAR_BUILD") == SB_BUILD else None
five(b); deadlines(b); shorter(b); skipped_and_sent(b); by_hand(b); elsewhere(b); phone(b); places(b); sheet(b); keys(b)
if b: checked_file()
done()
