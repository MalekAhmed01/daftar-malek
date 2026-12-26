from harness import *
# #121: «+» opens the quick add sheet from any screen, ready to type.

ACT = "document.activeElement&&document.activeElement.id"
OPEN = "(()=>{const b=document.getElementById('cap-back');return !!b&&!b.hidden})()"
FIND = "(t)=>{const x=tasks.find(k=>k.title===t);return x?{area:x.area,planDate:x.planDate,pri:x.pri,client:x.client,parentId:x.parentId||''}:null}"
BTN = "([...document.querySelectorAll('#cap button')].find(b=>b.offsetParent&&b.innerText.includes(%r)))"


def add(pg, text):
    pg.fill("#cap-title", text)
    pg.press("#cap-title", "Enter")
    pg.wait_for_timeout(200)


def close(pg):
    pg.keyboard.press("Escape")
    pg.wait_for_timeout(100)


def day(pg, n):
    return pg.evaluate(f"plusDays({n})")


with page(390, 844) as pg:
    pg.evaluate("goView('week')")
    # the focus happens inside the tap itself (iOS): read it in the same task as the click
    got = pg.evaluate("(()=>{document.querySelector('#tabs [data-quickadd]').click();return document.activeElement.id})()")
    ok(got == "cap-title", "«+» puts the cursor in the sheet inside the tap itself: " + str(got))
    ok(pg.evaluate("view") == "analytics", "and stays on the screen I was on")
    ok(pg.evaluate("document.querySelector('#cap').getAttribute('aria-modal')") == "true", "it is a modal dialog")
    ok(pg.inner_text("#cap-daylbl") == "بدون يوم", "no day on other screens: " + pg.inner_text("#cap-daylbl"))
    add(pg, "مهمة من الأسبوع")
    ok(pg.evaluate(FIND, "مهمة من الأسبوع")["planDate"] == "", "saved without a day")
    ok(pg.evaluate(OPEN) and pg.evaluate(ACT) == "cap-title" and pg.input_value("#cap-title") == "", "Enter saves, empties the field and stays open")
    ok("تم الحفظ: بدون يوم" in pg.inner_text("#cap-done"), "status: " + pg.inner_text("#cap-done"))
    add(pg, "تسليم الملف غداً")
    ok(pg.evaluate(FIND, "تسليم الملف")["planDate"] == day(pg, 1), "a written day wins and leaves the title")
    ok("غداً" in pg.inner_text("#cap-done") and pg.inner_text("#cap-daylbl") == "بدون يوم", "status says «غداً», the day goes back to the default")
    pg.click("#cap-undo"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "تسليم الملف") is None and pg.evaluate(FIND, "مهمة من الأسبوع") is not None, "undo removes the last one only")
    ok(pg.evaluate(ACT) == "cap-title", "and the cursor is back in the field")
    pg.fill("#cap-title", "مكالمة غير مهمة بعد غد")
    ok(pg.inner_text("#cap-daylbl") == "بعد غد", "the day button follows the text")
    # tapping a kind, day or section keeps the keyboard (the field keeps the focus)
    for label, sel in [("day", "#cap-day"), ("section", "#cap-area")]:
        pg.click(sel)
        ok(pg.evaluate(ACT) == "cap-title" and pg.is_visible("#cap-opts button"), f"{label} button: options show, the field keeps the focus")
        pg.click("#cap-opts button >> nth=1")
        ok(pg.evaluate(ACT) == "cap-title", f"{label} option: the field keeps the focus")
    pg.click('#cap [data-capkind="idea"]')
    ok(pg.evaluate(ACT) == "cap-title", "kind: the field keeps the focus")
    pg.click('#cap [data-capkind="task"]')
    pg.fill("#cap-title", "! مهمة عاجلة")
    pg.press("#cap-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "مهمة عاجلة")["pri"] == "red", "«!» still marks it urgent")
    ok(pg.evaluate(FIND, "مهمة عاجلة")["area"] != "work" and "#" in pg.inner_text("#cap-area"), "the chosen section stays for the next one")
    ok(not pg.evaluate("!!document.querySelector('#cap .qa-pri,#cap .pdot')"), "no colour button")
    close(pg)
    ok(not pg.evaluate(OPEN), "Escape closes it")

with page(390, 844) as pg:
    for view, want in [("today", 0), ("upcoming", 1), ("all", None)]:
        pg.tab(view); pg.click("#tabs [data-quickadd]")
        add(pg, "افتراضي " + view)
        ok(pg.evaluate(FIND, "افتراضي " + view)["planDate"] == ("" if want is None else day(pg, want)), "default day on " + view)
        close(pg)
    pg.tab("area:study"); pg.click("#tabs [data-quickadd]"); add(pg, "من فلتر المذاكرة")
    ok(pg.evaluate(FIND, "من فلتر المذاكرة")["area"] == "study", "a section filter fills the section")
    close(pg)

    # from a client page: the client is filled in a visible button that can be removed
    name = pg.evaluate("Object.keys(clients)[0]||tasks.find(t=>t.client).client")
    pg.evaluate("n=>{goView('clients');clOpen=n;render()}", name)
    pg.click("#tabs [data-quickadd]")
    ok(pg.is_visible("#cap-ctx") and name in pg.inner_text("#cap-ctx"), "the client shows in a button")
    add(pg, "مهمة للعميل")
    ok(pg.evaluate(FIND, "مهمة للعميل")["client"] == name and pg.evaluate(FIND, "مهمة للعميل")["area"] == "work", "saved for that client")
    pg.click("#cap-ctx"); add(pg, "مهمة بلا عميل")
    ok(pg.evaluate(FIND, "مهمة بلا عميل")["client"] == "" and not pg.is_visible("#cap-ctx"), "removed: no client")
    close(pg)
    # from a project page: a step of that project
    pid = pg.evaluate("tasks.find(t=>t.status!=='done'&&!t.parentId&&!t.course&&!t.book&&!t.repeat&&!t.repeatOf).id")
    pg.evaluate("id=>goView('project:'+id)", pid)
    pg.click("#tabs [data-quickadd]")
    ok(pg.is_visible("#cap-ctx"), "the project shows in a button")
    add(pg, "خطوة من زرار الإضافة")
    ok(pg.evaluate(FIND, "خطوة من زرار الإضافة")["parentId"] == pid, "saved as a step of the project")
    close(pg)

    # an idea goes to the notes as typed
    pg.tab("today"); pg.click("#tabs [data-quickadd]")
    pg.click('#cap [data-capkind="idea"]')
    ok(not pg.is_visible("#cap-day") and not pg.is_visible("#cap-area"), "an idea has no day and no section")
    add(pg, "! فكرة اجتماع غداً الساعة 5")
    ok(until(pg, "notes.some(n=>n.text==='! فكرة اجتماع غداً الساعة 5')"), "the idea is saved in the notes exactly as typed")
    ok(pg.evaluate("meetings.filter(m=>(m.title||'').includes('فكرة')).length") == 0, "no meeting from an idea")
    pg.click("#cap-undo"); pg.wait_for_timeout(300)
    ok(pg.evaluate("!notes.some(n=>n.text==='! فكرة اجتماع غداً الساعة 5')"), "undo removes the idea")
    close(pg)

    # meetings, as in today's box
    pg.evaluate("window.open=()=>null")
    pg.click("#tabs [data-quickadd]")
    pg.fill("#cap-title", "اجتماع الفريق غداً الساعة 5")
    ok(pg.is_visible("#cap-meet"), "the sheet says it read a meeting")
    pg.press("#cap-title", "Enter")
    ok(until(pg, "meetings.some(m=>m.title==='اجتماع الفريق'&&m.time==='17:00')"), "saved as a meeting")
    pg.fill("#cap-title", "اجتماع المراجعة غداً")
    ok(pg.is_visible("#cap-time"), "a meeting without a time asks for one (optional)")
    pg.fill("#cap-time", "11:30"); pg.press("#cap-title", "Enter")
    ok(until(pg, "meetings.some(m=>m.title==='اجتماع المراجعة'&&m.time==='11:30'&&m.date===plusDays(1))"), "with the time it is a meeting, on the day written")

    # a failed save keeps the words
    pg.evaluate("window._d=col.doc.bind(col);col.doc=id=>({set:()=>Promise.reject(new Error('x')),delete:()=>Promise.resolve()})")
    add(pg, "مهمة لن تُحفظ")
    ok(pg.input_value("#cap-title") == "مهمة لن تُحفظ", "the words stay in the field")
    ok(pg.is_visible("#cap-err") and "تعذّر الحفظ" in pg.inner_text("#cap-err"), "with a message")
    ok(not pg.is_visible("#cap-done"), "and no «saved» line")
    pg.evaluate("col.doc=window._d")
    pg.press("#cap-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "مهمة لن تُحفظ") is not None and not pg.is_visible("#cap-err"), "trying again works")
    pg.click("#cap-x")
    ok(not pg.evaluate(OPEN), "the close button closes it")

# the sheet fits and sits above the keyboard
for w in (360, 390):
    with page(w, 800) as pg:
        pg.click("#tabs [data-quickadd]")
        pg.fill("#cap-title", "اجتماع " + "بعنوان طويل جداً " * 6)
        pg.click("#cap-day")
        cut = pg.evaluate("[...document.querySelectorAll('#cap,#cap *')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().right>innerWidth+.5||e.getBoundingClientRect().left<-.5)).length")
        ok(cut == 0, f"nothing is cut at {w}px ({cut})")
        ok(abs(pg.evaluate("document.querySelector('#cap').getBoundingClientRect().bottom") - 800) < 2, "the sheet is at the bottom")
        # a keyboard shrinks the visual viewport; the sheet must end where it ends
        pg.set_viewport_size({"width": w, "height": 450}); pg.wait_for_timeout(200)
        r = pg.evaluate("(()=>{const r=document.querySelector('#cap').getBoundingClientRect();return [r.top,r.bottom]})()")
        ok(r[0] >= 0 and r[1] <= 450.5, f"with the keyboard open it fits above it: {r}")
        pg.evaluate("Object.defineProperty(visualViewport,'height',{get:()=>300,configurable:true});visualViewport.dispatchEvent(new Event('resize'))")
        ok(pg.evaluate("document.querySelector('#cap').getBoundingClientRect().bottom") <= 300.5, "follows visualViewport (iOS keeps the page height)")

# computer: a button above the side list, and N
with page(1280, 800) as pg:
    ok(pg.is_visible("#side .side-add") and "إضافة" in pg.inner_text("#side .side-add"), "«+ إضافة» above the side list")
    ok(pg.evaluate("document.querySelector('#side .side-add').getBoundingClientRect().top<document.querySelector('#side .nv').getBoundingClientRect().top"), "above the list")
    pg.click("#side .side-add")
    ok(pg.evaluate(ACT) == "cap-title", "the button opens it")
    close(pg)
    pg.evaluate("goView('week');document.activeElement.blur()")
    pg.keyboard.press("n")
    ok(pg.evaluate(ACT) == "cap-title" and pg.input_value("#cap-title") == "", "N opens it, without typing an n")
    close(pg)
    pg.evaluate("document.activeElement.blur();document.body.dispatchEvent(new KeyboardEvent('keydown',{key:'ى',code:'KeyN',bubbles:true}))")
    ok(pg.evaluate(OPEN), "N works with an Arabic keyboard")
    close(pg)
    pg.tab("today"); pg.click("#qa-title"); pg.keyboard.press("n")
    ok(not pg.evaluate(OPEN) and pg.input_value("#qa-title") == "n", "not while typing in a field")
    pg.fill("#qa-title", ""); pg.evaluate("document.activeElement.blur()"); pg.keyboard.press("Control+n")
    ok(not pg.evaluate(OPEN), "Ctrl+N is left to the browser")
# from the review
with page(390, 844) as pg:
    pg.evaluate("window.open=()=>null")
    # a meeting word with no time is a task: it keeps the chosen day, and the date field shows that day
    pg.tab("week"); pg.click("#tabs [data-quickadd]")
    add(pg, "مكالمة المورد")
    ok(pg.evaluate(FIND, "مكالمة المورد")["planDate"] == "", "no time and no day chosen: no day")
    pg.click("#cap-day"); pg.click("#cap-opts [data-capday] >> nth=1")
    pg.fill("#cap-title", "مكالمة المحاسب")
    ok(pg.input_value("#cap-date") == day(pg, 1), "the date field shows the chosen day")
    pg.press("#cap-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "مكالمة المحاسب")["planDate"] == day(pg, 1), "no time: the chosen day wins")
    close(pg)
    # the same in today's box
    pg.tab("all"); pg.fill("#qa-title", "مكالمة من الخانة القديمة"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "مكالمة من الخانة القديمة")["planDate"] == "", "today's box on «الكل»: still no day")
    # a meeting time typed before closing is still used after opening again
    pg.click("#tabs [data-quickadd]")
    pg.fill("#cap-title", "اجتماع التقرير غداً"); pg.fill("#cap-time", "11:30"); close(pg)
    pg.click("#tabs [data-quickadd]")
    ok(pg.input_value("#cap-time") == "11:30", "the typed time is still there")
    pg.press("#cap-title", "Enter")
    ok(until(pg, "meetings.some(m=>m.title==='اجتماع التقرير'&&m.time==='11:30')"), "and it is saved as a meeting")
    # typing a date: nothing is rebuilt or saved while the year is half typed
    pg.fill("#cap-title", "مهمة بتاريخ"); pg.click("#cap-day")
    pg.evaluate("(()=>{const i=document.getElementById('cap-day-in');window._in=i;i.focus();i.value='0002-12-25';i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}))})()")
    ok(pg.evaluate("window._in.isConnected&&document.activeElement===window._in"), "a half-typed year: the field stays, with the focus")
    pg.evaluate("(d)=>{const i=window._in;i.value=d;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}))}", day(pg, 9))
    pg.press("#cap-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate(FIND, "مهمة بتاريخ")["planDate"] == day(pg, 9), "the full date is used")
    # a long idea switched to a task is cut to the task length
    pg.click('#cap [data-capkind="idea"]'); pg.fill("#cap-title", "ط" * 300); pg.click('#cap [data-capkind="task"]')
    pg.press("#cap-title", "Enter"); pg.wait_for_timeout(200)
    ok(pg.evaluate("Math.max(...tasks.map(t=>t.title.length))") <= 160, "a task title stays within 160")
    # a draft idea comes back as an idea
    pg.click('#cap [data-capkind="idea"]'); pg.fill("#cap-title", "مسودة"); close(pg)
    pg.click("#tabs [data-quickadd]")
    ok(pg.get_attribute('#cap [data-capkind="idea"]', "aria-pressed") == "true", "the draft keeps its kind")
    pg.fill("#cap-title", "")
    # held edits: the line says the words are only on this device
    pg.click('#cap [data-capkind="task"]')
    pg.evaluate("db.held=()=>true")
    add(pg, "مهمة بلا اتصال")
    ok("على هذا الجهاز" in pg.inner_text("#cap-done"), "offline: " + pg.inner_text("#cap-done"))
    pg.evaluate("db.held=()=>false;db.savePending=function(){this.lsBad=true}")   # storage full: the store sets this on every write
    add(pg, "مهمة والذاكرة ممتلئة")
    ok("لا تغلق الصفحة" in pg.inner_text("#cap-done"), "browser storage full: " + pg.inner_text("#cap-done"))
    pg.evaluate("delete db.savePending;db.lsBad=false")
    # an undo that fails says so
    pg.evaluate("window._d=col.doc.bind(col);col.doc=id=>({delete:()=>Promise.reject(new Error('x'))})")
    pg.click("#cap-undo"); pg.wait_for_timeout(200)
    ok("تعذّر الحذف" in pg.inner_text("#toast"), "failed undo says so")
    pg.evaluate("col.doc=window._d")
    ok(pg.get_attribute("#cap-day", "aria-expanded") == "false" and "اليوم" in pg.get_attribute("#cap-day", "aria-label"), "the day button has a name and a state")
    # keys pressed in the open sheet stay in it
    pg.focus("#cap-x"); pg.keyboard.press("n"); pg.keyboard.press("Shift+N")
    ok(pg.evaluate(OPEN) and pg.evaluate("view") == "all", "N on a button in the sheet does nothing behind it")
    # phone «back» closes the sheet and stays on the screen
    pg.go_back(); pg.wait_for_timeout(300)
    ok(not pg.evaluate(OPEN) and pg.evaluate("view") == "all", "back closes the sheet only: " + pg.evaluate("view"))

# N does nothing on top of another window
with page(1000, 800) as pg:
    for name, js in [("the editor", "openEditor(null)"), ("search", "document.getElementById('search-ov').hidden=false"), ("the paper copy", "document.getElementById('paper-ov').hidden=false")]:
        pg.tab("week"); pg.evaluate(js); pg.wait_for_timeout(200); pg.evaluate("document.activeElement.blur()")
        pg.keyboard.press("n"); pg.wait_for_timeout(100)
        ok(not pg.evaluate(OPEN) and pg.evaluate("view") == "analytics", "N does nothing over " + name)
        pg.evaluate("document.querySelectorAll('.overlay').forEach(e=>e.hidden=true)"); pg.wait_for_timeout(200)
    pg.evaluate("document.activeElement.blur()"); pg.keyboard.press("Shift+N")
    ok(not pg.evaluate(OPEN) and pg.evaluate("view") == "analytics", "Shift+N does nothing")
done()
