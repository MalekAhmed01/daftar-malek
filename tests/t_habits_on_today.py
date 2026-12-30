# The daily habits are ticks on «اليوم», above the tasks and seen without scrolling, and a new one is added in the same place. They are the routine items of the settings.
from harness import *
IDLE = "Object.values(db.files).every(f=>f.fresh)&&!db.busy()"
ROWS = "#view .rt-list [data-rt]"
names = lambda pg: pg.evaluate("[...document.querySelectorAll('#view .rt-list [data-rt] .rt-n')].map(e=>e.textContent)")
def stored(pg): until(pg, IDLE, 10000); return [i["t"] for i in ((pg.gh.load_json("config") or {}).get("routine") or {}).get("items", [])]
def add(pg, text, key=True):
    if not pg.locator("#rt-new").count(): pg.click("#view [data-rtplus]")
    pg.fill("#rt-new", text); pg.press("#rt-new", "Enter") if key else pg.click("#view [data-rtadd]")
def run(build):
    for w in (390, 1280):
        with page(w, 844, build=build) as pg:
            until(pg, IDLE, 10000)
            pg.evaluate("db.collection('config').doc('routine').set({items:[{id:'a',t:'الورد'},{id:'b',t:'Read 10 pages of the book'}]})"); until(pg, "routineItems.length===2&&" + IDLE); pg.tab("today")
            ok(names(pg) == ["الورد", "Read 10 pages of the book"] and pg.locator(ROWS + ":visible").count() == 2, f"{w}: every habit is on the page, nothing to open first")
            ok("العادات" in pg.inner_text("#view .rt-sec h2") and "0/2" in pg.inner_text("#view .rt-sec h2"), f"{w}: under one name, with how many are done")
            ok(pg.locator("#rt-new").count() == 0, f"{w}: the box for a new one is not in the way")
            seen = pg.evaluate("(()=>{scrollTo(0,0);const bar=document.querySelector('#tabs'),end=bar&&bar.getClientRects().length&&bar.getBoundingClientRect().top>300?bar.getBoundingClientRect().top:innerHeight;const f=s=>[...document.querySelectorAll(s)].filter(e=>{const r=e.getBoundingClientRect();return r.height&&r.bottom<=end}).length;return [f('#view .rt-list .rt'),f('#view .task'),f('#view [data-rtplus]')]})()")
            ok(seen[0] == 2 and seen[1] >= 1 and seen[2] == 1, f"{w}: habits, «+ عادة» and tasks are all seen without scrolling {seen}")
            ok(pg.is_visible("#view [data-rtedit]"), f"{w}: changing them is on the page too, not behind «+ عادة»")
            n = pg.evaluate("navCounts().today"); pg.locator(ROWS).first.click()
            ok(until(pg, "(routineDays[today()]||{done:{}}).done.a===true") and pg.get_attribute(ROWS + " >> nth=0", "aria-pressed") == "true" and "1/2" in pg.inner_text("#view .rt-sec h2"), f"{w}: one press ticks it")
            ok(pg.evaluate("navCounts().today") == n and pg.evaluate("tasks.every(t=>t.title!=='الورد')"), f"{w}: a habit is not one of the tasks of the day")
            add(pg, "  رياضة نصف ساعة ")
            ok(names(pg)[-1] == "رياضة نصف ساعة" and pg.input_value("#rt-new") == "" and pg.evaluate("document.activeElement.id") == "rt-new", f"{w}: Enter adds one, and the box is ready for the next")
            ok(stored(pg) == ["الورد", "Read 10 pages of the book", "رياضة نصف ساعة"], f"{w}: stored: {stored(pg)}")
            add(pg, "شرب الماء", False); ok(names(pg)[-1] == "شرب الماء", f"{w}: the button adds too")
            pg.click("#toast .toast-undo"); ok(until(pg, "routineItems.length===3") and stored(pg)[-1] == "رياضة نصف ساعة", f"{w}: undo takes the last one away only")
            add(pg, " رياضة نصف ساعة"); ok(len(names(pg)) == 3 and "موجودة" in pg.inner_text("#toast"), f"{w}: one that is there is not added twice"); pg.fill("#rt-new", "")
            add(pg, "   "); ok(len(names(pg)) == 3, f"{w}: blank adds nothing")
            pg.fill("#rt-new", "نصف كلمة"); pg.evaluate("document.activeElement.blur();render()"); ok(pg.input_value("#rt-new") == "نصف كلمة", f"{w}: a redraw keeps what is typed"); pg.fill("#rt-new", "")
            pg.focus("#rt-new"); pg.keyboard.press("Escape"); ok(pg.locator("#rt-new").count() == 0 and pg.evaluate("document.activeElement.hasAttribute('data-rtplus')") and pg.evaluate("view") == "today", f"{w}: Escape closes the box, the cursor is on its button")
            pg.click("#view [data-rtfold]"); ok(pg.locator(ROWS).count() == 0, f"{w}: the list folds"); pg.evaluate("render()"); pg.click("#view [data-rtfold]"); ok(pg.locator(ROWS).count() == 3, f"{w}: and opens")
            # all done: one line is left
            for i in (1, 2): pg.locator(ROWS).nth(i).click()
            ok(pg.locator(ROWS).count() == 3, f"{w}: the last tick is seen before the list closes, so a second quick press lands on nothing else")
            ok(until(pg, "!document.querySelector('#view .rt-list')") and "اكتملت" in pg.inner_text("#view .rt-sec h2") and "اكتملت" in pg.inner_text("#toast"), f"{w}: all done: one line is left, and it says so")
            pg.click("#toast .toast-undo"); ok(until(pg, "document.querySelectorAll('#view .rt-list .rt').length===3") and "2/3" in pg.inner_text("#view .rt-sec h2"), f"{w}: undo takes back the last tick")
            pg.keyboard.press("Tab"); pg.locator(ROWS).nth(2).focus(); pg.keyboard.press("Enter"); until(pg, "!document.querySelector('#view .rt-list')")
            ok(pg.evaluate("document.activeElement.hasAttribute('data-rtfold')"), f"{w}: by keyboard the cursor stays, on the heading")
            pg.keyboard.press("Enter"); ok(pg.locator(ROWS).count() == 3, f"{w}: a finished list opens to correct a tick"); pg.locator(ROWS).nth(2).click(); until(pg, "!routineDays[today()].done[routineItems[2].id]")
            pg.click("#view [data-rtplus]"); ok(pg.evaluate("document.activeElement.id") == "rt-new", f"{w}: «+ عادة» puts the cursor in the box")
            pg.click("#view [data-rtedit]"); pg.wait_for_timeout(300)
            ok(pg.evaluate("view") == "settings" and pg.evaluate("document.activeElement.dataset.setsec") == "routine" and pg.locator("[data-srt]").count() == 3, f"{w}: renaming, order and removing are one press away")
            ok("العادات" in pg.inner_text('[data-setsec="routine"] h2'), f"{w}: under the same name in the settings")
            pg.fill("[data-srt] >> nth=0", "الورد اليومي"); pg.evaluate("goView('today')"); ok(until(pg, "routineItems[0].t==='الورد اليومي'"), f"{w}: renamed there, new here")
            add(pg, "بعد الإعدادات"); pg.evaluate("goView('settings')"); ok(pg.locator("[data-srt]").count() == 4, f"{w}: the settings know the new one"); pg.fill("[data-srt] >> nth=1", "قراءة"); pg.evaluate("goView('today')")
            ok(until(pg, "routineItems.length===4&&routineItems[1].t==='قراءة'") and stored(pg)[-1] == "بعد الإعدادات", f"{w}: and saving them does not drop it: {stored(pg)}")
            ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), f"{w}: no sideways scroll")
            ok(pg.evaluate("[...document.querySelectorAll('#view .rt-list .rt-n')].every(e=>e.dir==='auto'&&getComputedStyle(e).textAlign==='right')"), f"{w}: English names stay on the right")
    # ten habits on a phone: all are seen, and a task too
    with page(390, 844, build=build) as pg:
        until(pg, IDLE, 10000)
        pg.evaluate("""()=>{routineItems=['الفجر','الظهر','العصر','المغرب','العشاء','الورد اليومي','أذكار الصباح','أذكار المساء','رياضة نصف ساعة','Read 10 pages'].map((t,i)=>({id:'t'+i,t}));goView('today');render();scrollTo(0,0)}""")
        n = pg.evaluate("(()=>{const end=document.querySelector('#tabs').getBoundingClientRect().top;return [...document.querySelectorAll('#view .rt-list .rt')].filter(e=>e.getBoundingClientRect().bottom<=end).length})()"); ok(n == 10, f"ten habits: all on the first screen of a phone ({n})")
        pg.evaluate("()=>{routineItems=[{id:'l',t:'عادة طويلة جداً مكتوبة حتى آخر الحروف المسموحة'}];render()}"); ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "a long name does not widen the page")
    # two devices add at the same time; a save that fails
    with page(1000, 800, build=build) as pg:
        until(pg, IDLE, 10000); pg.evaluate("db.collection('config').doc('routine').set({items:[{id:'a',t:'الورد'}]})"); until(pg, "routineItems.length===1&&" + IDLE); pg.tab("today")
        c = pg.gh.load_json("config"); c["routine"]["items"].append({"id": "x9", "t": "من الهاتف"}); pg.gh.put_text("data/config.json", json.dumps(c)) if build != SB_BUILD else pg.evaluate("0")
        add(pg, "من اللابتوب"); got = stored(pg)
        ok("من اللابتوب" in got and (build == SB_BUILD or "من الهاتف" in got), "two devices: neither is lost: %s" % got)
        pg.evaluate("window._c=db.collection.bind(db);db.collection=n=>n==='config'?{doc:()=>({patch:()=>Promise.reject(new Error('x'))})}:_c(n)")
        add(pg, "لن تُحفظ"); until(pg, "$('#toast').textContent.includes('تعذّر')")
        ok("لن تُحفظ" not in names(pg) and pg.input_value("#rt-new") == "لن تُحفظ" and "تعذّر" in pg.inner_text("#toast"), "a failed save says so and gives the words back")
    # the settings are open here while another device adds a habit: saving a section's name does not take it away
    with page(1000, 800, build=build) as pg:
        until(pg, IDLE, 10000); pg.evaluate("db.collection('config').doc('routine').set({items:[{id:'a',t:'الورد'},{id:'b',t:'قراءة'},{id:'c',t:'رياضة'}]})"); until(pg, "routineItems.length===3&&" + IDLE)
        pg.evaluate("goView('settings')"); pg.evaluate("db.collection('config').doc('routine').patch({items:[{id:'x9',t:'من الهاتف',_add:3}]},{items:'rows'},null)"); until(pg, "routineItems.length===4")
        def name(t): pg.fill("[data-sname] >> nth=0", t); pg.press("[data-sname] >> nth=0", "Tab"); ok(until(pg, "areaCfg&&areaCfg.list[0][1]==='%s'" % t), "setup: the section is renamed")
        name("اسم أول"); ok(stored(pg) == ["الورد", "قراءة", "رياضة", "من الهاتف"], "a habit from another device stays: %s" % stored(pg))
        pg.click("[data-srtup='2']"); pg.wait_for_timeout(500); pg.click("[data-srtdel='0']"); pg.wait_for_timeout(700)
        ok(stored(pg) == ["رياضة", "قراءة", "من الهاتف"] and pg.evaluate("routineItems.map(i=>i.t)") == ["رياضة", "قراءة", "من الهاتف"], "moved and removed in the settings: %s" % stored(pg))
        pg.click("[data-srtdel='1']"); pg.click("[data-srtdel='0']"); pg.wait_for_timeout(700); ok(stored(pg) == ["من الهاتف"], "all of this page's are removed, the other device's stays: %s" % stored(pg))
        pg.evaluate("goView('today');goView('settings')"); pg.click("[data-srtdel='0']"); pg.click("#toast .toast-undo"); pg.wait_for_timeout(700)
        ok(stored(pg) == ["من الهاتف"] and pg.locator("[data-srt]").count() == 1, "removed and taken back at once: %s" % stored(pg))
        pg.click("[data-srtdel='0']"); pg.wait_for_timeout(800); ok(stored(pg) == [], "setup: removed"); pg.click("#toast .toast-undo"); ok(until(pg, "routineItems.length===1") and stored(pg) == ["من الهاتف"] and pg.evaluate("routineItems[0].id") == "x9", "and taken back after it was saved, the same one")
        pg.click("[data-srtdel='0']"); pg.wait_for_timeout(700); ok(stored(pg) == [] and pg.evaluate("routineItems.length") == 0, "the last one can go too")
        name("اسم ثان"); pg.evaluate("goView('today')"); add(pg, "أول عادة من جديد"); ok(stored(pg) == ["أول عادة من جديد"], "sections are saved with no habits, and a first one is added: %s" % stored(pg))
        pg.evaluate("routineItems=[];arrived.config=undefined;render()"); ok(pg.locator("#rt-new").count() == 0 and "جارٍ التحميل" in pg.inner_text("#view .rt-sec"), "before the settings came it does not say that there are none")
        pg.evaluate("arrived.config=undefined;weekFail('config')"); ok("تعذّر تحميل" in pg.inner_text("#view .rt-sec") and pg.is_visible("#view .rt-sec [data-weekretry]"), "when they fail to come it says so, with a retry")
        # nothing at all came: the page that says so is not drawn over by an empty day
        pg.evaluate("window._a=arrived.tasks;arrived.tasks='bad';arrived.config=undefined;$('#view').innerHTML='<p id=notasks>x</p>';weekFail('config')"); ok(pg.locator("#notasks").count() == 1, "with no tasks either, the message about them stays"); pg.evaluate("arrived.tasks=window._a")
        # renamed on another device while they are put in order here
        pg.evaluate("arrived.config=true"); pg.evaluate("db.collection('config').doc('routine').set({items:[{id:'a',t:'الورد'},{id:'b',t:'قراءة'}]})"); until(pg, "routineItems.length===2"); pg.evaluate("goView('today');goView('settings')")
        pg.evaluate("db.collection('config').doc('routine').patch({items:[{id:'b',t:'قراءة كتاب'}]},{items:'rows'},null)"); until(pg, "routineItems[1].t==='قراءة كتاب'"); pg.click("[data-srtup='1']"); pg.wait_for_timeout(700)
        ok(stored(pg) == ["قراءة كتاب", "الورد"], "moved here, renamed there: both stay: %s" % stored(pg))
        # a prayer written by hand is the one the settings add
        pg.evaluate("goView('today')"); add(pg, "الفجر"); ok(pg.evaluate("routineItems[2].id") == "p_fajr", "a prayer typed by hand is the settings' own"); pg.evaluate("rtOpenBox(false)")
        # a tick that is not saved goes back
        pg.evaluate("window._p=routCol.doc.bind(routCol);routCol.doc=()=>({patch:()=>Promise.reject(new Error('x'))})"); pg.locator(ROWS).first.click()
        ok(until(pg, "$('#toast').textContent.includes('تعذّر')") and pg.get_attribute(ROWS + " >> nth=0", "aria-pressed") == "false", "a tick that was not saved does not stay"); pg.evaluate("routCol.doc=window._p")
        pg.evaluate("arrived.config=true;render()")
    # a notebook with no habits
    with page(390, 844, build=build) as pg:
        until(pg, IDLE, 10000); pg.evaluate("db.collection('config').doc('routine').set({items:[]})"); until(pg, "routineItems.length===0&&" + IDLE); pg.evaluate("goView('today');render()")
        ok(pg.is_visible("#view [data-rtplus]") and "0/0" not in pg.inner_text("#view .rt-sec") and pg.evaluate("document.querySelector('.rt-sec').offsetHeight") < 80, "no habits yet: one line with the button, and no 0/0")
        add(pg, "أول عادة"); ok(names(pg) == ["أول عادة"], "and it adds the first one")
import json
for b in ("stage_full.html", SB_BUILD): run(b)
done()
