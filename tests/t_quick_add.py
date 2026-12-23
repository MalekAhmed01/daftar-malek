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
    ok(pg.evaluate("view") == "week", "and stays on the screen I was on")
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
    pg.evaluate("openEditor(null)"); pg.wait_for_timeout(150)
    pg.evaluate("document.activeElement.blur()"); pg.keyboard.press("n")
    ok(not pg.evaluate(OPEN) or pg.evaluate("document.body.classList.contains('dock-on')"), "not on top of an open dialog")
done()
