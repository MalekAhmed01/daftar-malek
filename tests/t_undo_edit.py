# #147: closing an existing task's window (Escape or the close arrow) shows «اتحفظ» with «رجوع» when anything changed,
# and «رجوع» puts back only the fields changed while the window was open. Nothing changed => no toast. Both stores.
from harness import *

NORM = "o=>o&&Object.fromEntries(Object.entries(o).filter(([k,v])=>v!==null&&v!==''&&v!==false&&!(Array.isArray(v)&&!v.length)).sort())"
def row(pg, i): return pg.evaluate("i=>(%s)((db.files.tasks||{docs:{}}).docs[i])" % NORM, i)
def put(pg, i, **x):
    base = {"title": "مهمة " + i, "area": "side", "kind": "", "pri": "blue", "client": "", "stage": "", "due": "", "notes": "", "status": "open", "planDate": "", "doneAt": None, "doneDate": None}
    pg.evaluate("([i,d])=>{d.createdAt=Date.now()-5*864e5;return db.collection('tasks').doc(i).set(d)}", [i, {**base, **x}])
    until(pg, "tasks.some(x=>x.id==='%s')" % i)
def opened(pg): pg.evaluate("new Promise(r=>setTimeout(r,60))")
def said(pg): return "" if pg.evaluate("document.querySelector('#toast').hidden") else pg.inner_text("#toast")
def quiet(pg): pg.evaluate("()=>{toastUndo=null;document.querySelector('#toast').hidden=true}")
def has_saved_undo(pg):
    return until(pg, "!document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('اتحفظ') && !!document.querySelector('#toast .toast-undo')", 3000)
def undo(pg):
    if not until(pg, "!!document.querySelector('#toast:not([hidden]) .toast-undo')", 3000): return False
    pg.click("#toast .toast-undo"); pg.evaluate("new Promise(r=>setTimeout(r,80))"); return True

def open_task(pg, i):
    pg.evaluate("i=>openEditor(tasks.find(t=>t.id===i))", i)
    until(pg, "!document.querySelector('#overlay').hidden")
    opened(pg)

def title_escape(pg):
    put(pg, "e1", title="عنوان قديم", notes="ملاحظة ثابتة")
    was = row(pg, "e1")
    # immediate Escape (before 600ms debounce)
    quiet(pg); open_task(pg, "e1"); pg.fill("#f-title", "عنوان جديد")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "title edit + Escape shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(row(pg, "e1")["title"] == "عنوان جديد", "title was saved on Escape")
    ok(undo(pg) and row(pg, "e1") == was, "«رجوع» restores title after Escape: %s" % row(pg, "e1"))

def title_arrow(pg):
    put(pg, "e2", title="أصل السهم", notes="باقية")
    was = row(pg, "e2")
    # edit title, let autosave finish, then close via the close arrow
    quiet(pg); open_task(pg, "e2"); pg.fill("#f-title", "تعديل بالسهم")
    until(pg, "tasks.find(t=>t.id==='e2').title==='تعديل بالسهم'")
    pg.click("#ed-close"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "title edit + close arrow shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg) and row(pg, "e2") == was, "«رجوع» restores title after close arrow: %s" % row(pg, "e2"))

def other_fields(pg):
    due_new = pg.evaluate("plusDays(5)")
    put(pg, "e3", title="مهمة حقول", notes="ملاحظة أولى", due="", pri="blue")
    was = row(pg, "e3")
    quiet(pg); open_task(pg, "e3")
    pg.fill("#f-notes", "ملاحظة معدلة")
    pg.fill("#f-due", due_new)
    pg.click("#ed-flag"); pg.click('[data-edpri="red"]')
    until(pg, "tasks.find(t=>t.id==='e3').pri==='red'")
    pg.click("#ed-close"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "notes/date/priority edit + close shows «اتحفظ» with «رجوع»: " + said(pg))
    now = row(pg, "e3")
    ok(now.get("notes") == "ملاحظة معدلة" and now.get("due") == due_new and now.get("pri") == "red", "all edited fields were saved: %s" % now)
    ok(undo(pg) and row(pg, "e3") == was, "«رجوع» restores notes, due date and priority: %s" % row(pg, "e3"))

def unchanged(pg):
    put(pg, "e4", title="بدون تغيير", notes="كما هي")
    # Escape without changing anything
    quiet(pg); open_task(pg, "e4"); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    pg.wait_for_timeout(150)
    ok(said(pg) == "", "nothing changed + Escape => no toast: " + said(pg))
    # close arrow without changing anything
    quiet(pg); open_task(pg, "e4"); pg.click("#ed-close"); until(pg, "document.querySelector('#overlay').hidden")
    pg.wait_for_timeout(150)
    ok(said(pg) == "", "nothing changed + close arrow => no toast: " + said(pg))
    # changed and changed back to original before closing
    quiet(pg); open_task(pg, "e4"); pg.fill("#f-title", "مؤقت"); pg.fill("#f-title", "بدون تغيير")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    pg.wait_for_timeout(150)
    ok(said(pg) == "", "reverted back before closing => no toast: " + said(pg))
    # new task closed with Escape => no saved toast
    quiet(pg); pg.evaluate("openEditor(null)"); until(pg, "!document.querySelector('#overlay').hidden")
    pg.fill("#f-title", "جديد لم يحفظ"); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    pg.wait_for_timeout(150)
    ok(said(pg) == "", "new task + Escape => no toast: " + said(pg))

def only_changed(pg):
    put(pg, "e5", title="أصل الحقل", notes="نوت أصلية", pri="blue")
    was = row(pg, "e5")
    quiet(pg); open_task(pg, "e5"); pg.fill("#f-title", "عنوان مختلف")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "setup: toast with «رجوع» appeared")
    # another field changes after closing (e.g. another action or device)
    pg.evaluate("write('e5',{notes:'تعديل لاحق'})")
    # spy on col.doc().update to verify only changed fields are sent, never the whole doc
    pg.evaluate("""()=>{window._uKeys=[];const _c=col;window._c=_c;col={doc:i=>{const r=_c.doc(i);return {...r,update:(...a)=>{window._uKeys.push(Object.keys(a[0]));return r.update(...a)}}}}}""")
    ok(undo(pg), "pressed «رجوع»")
    keys = pg.evaluate("()=>{col=window._c;return window._uKeys}")
    ok(keys == [["title"]], "undo writes only the changed field, not the whole doc: %s" % keys)
    ok(row(pg, "e5") == {**was, "notes": "تعديل لاحق"}, "undo restores title and leaves later-changed notes alone: %s" % row(pg, "e5"))

def failed_paths(pg):
    put(pg, "e6", title="قبل الفشل")
    was = row(pg, "e6")
    # failed save on close must not say «اتحفظ»
    quiet(pg); open_task(pg, "e6"); pg.fill("#f-title", "لن يُحفظ")
    pg.evaluate("()=>{window._c=col;col={doc:()=>({update:()=>Promise.reject(new Error('no'))})}}")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    pg.wait_for_timeout(150); pg.evaluate("()=>{col=window._c}")
    ok("ماتحفظش" in said(pg) and pg.locator("#toast .toast-undo").count() == 0, "failed save says not saved, with no undo: " + said(pg))
    ok(row(pg, "e6") == was, "failed save left the task unchanged")
    # failed undo says «تعذّر» and can be pressed again
    quiet(pg); open_task(pg, "e6"); pg.fill("#f-title", "تعديل ثم فشل التراجع")
    pg.click("#ed-close"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "setup: saved toast appeared")
    pg.evaluate("()=>{window._c=col;col={doc:()=>({update:()=>Promise.reject(new Error('no'))})}}")
    undo(pg); pg.evaluate("()=>{col=window._c}")
    ok("تعذّر" in said(pg) and row(pg, "e6")["title"] == "تعديل ثم فشل التراجع", "failed undo says so: " + said(pg))
    ok(undo(pg) and row(pg, "e6") == was, "…and pressing «رجوع» again restores it: %s" % row(pg, "e6"))

def settle(pg):
    pg.evaluate("()=>edWrite.then(()=>new Promise(r=>setTimeout(r,0)))")

def elsewhere_changes(pg):
    # change from elsewhere while open + untouched close => no toast
    put(pg, "e7", title="ثابت", notes="أصل", waitingOn="")
    quiet(pg); open_task(pg, "e7")
    pg.evaluate("write('e7',{waitingOn:'فلان'})")
    until(pg, "tasks.find(t=>t.id==='e7').waitingOn==='فلان'")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden"); settle(pg)
    ok(said(pg) == "", "elsewhere change while open + untouched close => no toast: " + said(pg))
    # change elsewhere + own edit => undo keeps the other change
    put(pg, "e8", title="قبل التعديل", waitingOn="")
    was = row(pg, "e8")
    quiet(pg); open_task(pg, "e8")
    pg.evaluate("write('e8',{waitingOn:'شريك'})")
    until(pg, "tasks.find(t=>t.id==='e8').waitingOn==='شريك'")
    pg.fill("#f-title", "بعد التعديل")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "elsewhere change + own edit shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» after elsewhere change + own edit")
    until(pg, "tasks.find(t=>t.id==='e8').title==='قبل التعديل'")
    ok(row(pg, "e8") == {**was, "waitingOn": "شريك"}, "undo restores own edit and keeps elsewhere change: %s" % row(pg, "e8"))

def repeat_done_toggle(pg):
    put(pg, "e9", title="متكرر", repeat={"days": [0, 1, 2, 3, 4, 5, 6]})
    quiet(pg); open_task(pg, "e9")
    pg.fill("#f-title", "متكرر معدل")
    until(pg, "tasks.find(t=>t.id==='e9').title==='متكرر معدل'")
    pg.click("#ed-done")
    until(pg, "tasks.some(t=>t.repeatOf==='e9'&&t.doneDate===today()) && !document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('خلص')")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden"); settle(pg)
    msg = said(pg)
    ok("خلص" in msg and "اتحفظ" not in msg and pg.locator("#toast .toast-undo").count() == 1, "done toggle on repeating task then close keeps toggle's own undo: " + msg)
    ok(undo(pg), "pressed «رجوع» on repeating task's done toggle")
    until(pg, "!tasks.some(t=>t.repeatOf==='e9') && !tasks.find(t=>t.id==='e9').lastDone")
    ok(not pg.evaluate("tasks.some(t=>t.repeatOf==='e9')") and not row(pg, "e9").get("lastDone"), "repeating task undo leaves no half state: %s" % row(pg, "e9"))
    # a later window write clears `own` so closing offers undo again
    put(pg, "e9b", title="مهمة إنهاء", notes="أول")
    quiet(pg); open_task(pg, "e9b")
    pg.click("#ed-done")
    until(pg, "tasks.find(t=>t.id==='e9b').status==='done' && !document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('خلص')")
    pg.fill("#f-notes", "تعديل بعد الإنهاء")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "later window write after done toggle clears own and offers undo on close: " + said(pg))
    ok(undo(pg), "pressed «رجوع» for edit made after done toggle")
    until(pg, "tasks.find(t=>t.id==='e9b').notes==='أول'")
    ok(row(pg, "e9b").get("notes") == "أول" and row(pg, "e9b").get("status") == "done", "undo restored notes and kept done status: %s" % row(pg, "e9b"))

def switch_task(pg):
    # dock mode at 1400px: edit first task, click second row => toast for first
    td = pg.evaluate("today()")
    put(pg, "d1", title="مهمة دوك ١", planDate=td)
    put(pg, "d2", title="مهمة دوك ٢", planDate=td)
    was1 = row(pg, "d1")
    pg.set_viewport_size({"width": 1400, "height": 900})
    try:
        pg.evaluate("goView('today')")
        until(pg, "document.body.classList.contains('dock-on') && !!document.querySelector('[data-edit=\"d1\"]') && !!document.querySelector('[data-edit=\"d2\"]')")
        quiet(pg)
        pg.click('[data-edit="d1"]')
        until(pg, "!document.querySelector('#overlay').hidden && editing && editing.id==='d1'")
        opened(pg)
        pg.fill("#f-title", "دوك ١ معدل")
        pg.click('[data-edit="d2"]')
        until(pg, "editing && editing.id==='d2'")
        ok(has_saved_undo(pg), "dock switch shows «اتحفظ» with «رجوع» for first task: " + said(pg))
        until(pg, "tasks.find(t=>t.id==='d1').title==='دوك ١ معدل'")
        ok(row(pg, "d1")["title"] == "دوك ١ معدل", "first task was saved on dock switch")
        ok(undo(pg), "pressed «رجوع» after dock switch")
        until(pg, "tasks.find(t=>t.id==='d1').title==='مهمة دوك ١'")
        ok(row(pg, "d1") == was1 and pg.evaluate("editing && editing.id") == "d2", "«رجوع» restored first task and kept second open: %s" % row(pg, "d1"))
        pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    finally:
        pg.set_viewport_size({"width": 1100, "height": 900})
        until(pg, "!document.body.classList.contains('dock-on')")
    # open a subtask from the list inside the window => toast for parent
    put(pg, "p1", title="أب للتبديل")
    put(pg, "p1s", title="فرعي للتبديل", parentId="p1")
    was_p1 = row(pg, "p1")
    quiet(pg); open_task(pg, "p1")
    pg.fill("#f-title", "أب معدل")
    pg.click('[data-edopen="p1s"]')
    until(pg, "editing && editing.id==='p1s'")
    ok(has_saved_undo(pg), "opening subtask shows «اتحفظ» with «رجوع» for parent: " + said(pg))
    ok(undo(pg), "pressed «رجوع» after opening subtask")
    until(pg, "tasks.find(t=>t.id==='p1').title==='أب للتبديل'")
    ok(row(pg, "p1") == was_p1 and pg.evaluate("editing && editing.id") == "p1s", "«رجوع» restored parent while subtask stayed open: %s" % row(pg, "p1"))
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")

def subtask_in_window(pg):
    # subtask added in window => close => «رجوع» removes it
    put(pg, "s1", title="أب إضافة فرعي")
    quiet(pg); open_task(pg, "s1")
    pg.fill("#ed-subin", "فرعي من النافذة"); pg.press("#ed-subin", "Enter")
    until(pg, "tasks.some(t=>t.parentId==='s1'&&t.title==='فرعي من النافذة')")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "subtask added in window + close shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» for subtask added in window")
    until(pg, "!tasks.some(t=>t.parentId==='s1')")
    ok(not pg.evaluate("tasks.some(t=>t.parentId==='s1')"), "«رجوع» removed subtask added in window")
    # done parent: adding subtask reopens it; closing and pressing «رجوع» removes subtask and re-closes parent
    td = pg.evaluate("today()")
    put(pg, "s2", title="أب منتهي", status="done", doneDate=td, doneAt=5)
    was_s2 = row(pg, "s2")
    quiet(pg); open_task(pg, "s2")
    pg.fill("#ed-subin", "فرعي فتح الأب"); pg.press("#ed-subin", "Enter")
    until(pg, "tasks.find(t=>t.id==='s2').status==='open' && tasks.some(t=>t.parentId==='s2')")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "done parent + subtask added in window + close shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» for done parent + subtask")
    until(pg, "tasks.find(t=>t.id==='s2').status==='done' && !tasks.some(t=>t.parentId==='s2')")
    ok(row(pg, "s2") == was_s2, "«رجوع» removed subtask and closed done parent again: %s" % row(pg, "s2"))

def edit_then_project_change(pg):
    put(pg, "pj1", title="مشروع هدف", area="side", long=True)
    put(pg, "m1", title="مهمة قبل المشروع", area="side")
    quiet(pg); open_task(pg, "m1")
    pg.fill("#f-title", "مهمة معدلة قبل المشروع")
    until(pg, "tasks.find(t=>t.id==='m1').title==='مهمة معدلة قبل المشروع'")
    pg.select_option("#f-proj", "pj1")
    until(pg, "tasks.find(t=>t.id==='m1').parentId==='pj1'")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "edit then project change + close still shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» after edit + project change")
    until(pg, "tasks.find(t=>t.id==='m1').title==='مهمة قبل المشروع'")
    ok(row(pg, "m1")["title"] == "مهمة قبل المشروع" and not row(pg, "m1").get("parentId"), "«رجوع» takes back the title and the project: %s" % row(pg, "m1"))
    # area and project together: never a step of one section in a project of another
    put(pg, "pj2", title="مشروع مذاكرة", area="study", long=True); put(pg, "m2", title="من الشغل", area="work", client="عميل أ"); was = row(pg, "m2")
    quiet(pg); open_task(pg, "m2"); pg.evaluate("()=>{const a=document.querySelector('#f-area');a.value='study';a.dispatchEvent(new Event('change',{bubbles:true}))}"); until(pg, "tasks.find(t=>t.id==='m2').area==='study'")
    pg.evaluate("()=>{const a=document.querySelector('#f-proj');a.value='pj2';a.dispatchEvent(new Event('change',{bubbles:true}))}"); until(pg, "tasks.find(t=>t.id==='m2').parentId==='pj2'"); pg.wait_for_timeout(100)
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden"); ok(has_saved_undo(pg) and undo(pg), "setup: area, project, undo"); pg.wait_for_timeout(150)
    ok(row(pg, "m2") == was, "both go back together: %s" % row(pg, "m2"))

def tick_after_typing(pg):
    # the words are saved before the tick: saved after it, they opened the task again
    put(pg, "k1", title="أساسي"); put(pg, "k1a", title="خطوة", parentId="k1"); quiet(pg); open_task(pg, "k1")
    pg.click("#f-notes"); pg.keyboard.type("كلام"); pg.wait_for_timeout(800); pg.click('#editor [data-toggle="k1a"]'); pg.wait_for_timeout(1300)
    ok(row(pg, "k1").get("status") == "done" and row(pg, "k1").get("doneDate") and row(pg, "k1").get("notes") == "كلام", "the last step ticked right after typing: the main task stays finished: %s" % row(pg, "k1"))
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    put(pg, "k2", title="في القائمة", pri="red", planDate=pg.evaluate("today()")); pg.tab("today"); quiet(pg); open_task(pg, "k2")
    pg.click("#f-notes"); pg.keyboard.type("نص"); pg.evaluate("()=>{document.activeElement.blur();document.querySelector('#view [data-toggle=\"k2\"]').click()}"); pg.wait_for_timeout(1300)
    ok(row(pg, "k2").get("status") == "done" and row(pg, "k2").get("notes") == "نص", "ticked in the list right after typing: %s" % row(pg, "k2"))
    pg.evaluate("closeEditor(true)")

def day_in_window(pg):
    put(pg, "y1", title="بيوم", planDate=pg.evaluate("today()")); was = row(pg, "y1"); quiet(pg); open_task(pg, "y1"); pg.fill("#f-title", "بيوم آخر")
    pg.evaluate("setDay('y1',plusDays(3),true)"); until(pg, "tasks.find(t=>t.id==='y1').planDate===plusDays(3)"); pg.wait_for_timeout(80); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg) and undo(pg), "setup: a title, a day, undo"); pg.wait_for_timeout(100); ok(row(pg, "y1") == was, "the day chosen in the window goes back with the title: %s" % row(pg, "y1"))

def written_in_since(pg):
    put(pg, "z1", title="أساسي للسلة"); quiet(pg); open_task(pg, "z1"); pg.fill("#ed-subin", "فرعي له كلام"); pg.press("#ed-subin", "Enter"); until(pg, "tasks.some(t=>t.parentId==='z1')")
    pg.click("#editor [data-edopen]"); until(pg, "editing&&editing.parentId==='z1'"); pg.click("#f-notes"); pg.keyboard.type("كلام مهم"); ok(has_saved_undo(pg) and undo(pg), "setup: undo while the new step is being written in"); pg.wait_for_timeout(400)
    ok(not pg.evaluate("tasks.some(t=>t.parentId==='z1')") and pg.evaluate("trash.some(x=>x.kind==='task'&&(x.data||{}).notes==='كلام مهم')"), "a step written in since it was added is in the bin, words and all: %s" % pg.evaluate("trash.map(x=>x.data)"))

def edit_then_promote(pg):
    put(pg, "prp", title="أب الترقية", area="side", long=True)
    put(pg, "prs", title="فرعي قبل الترقية", notes="ملاحظة قبل", parentId="prp", area="side")
    was_s, was_p = row(pg, "prs"), row(pg, "prp")
    quiet(pg); open_task(pg, "prs")
    pg.fill("#f-title", "فرعي معدل قبل الترقية")
    pg.fill("#f-notes", "ملاحظة معدلة")
    pg.click("#ed-promote")
    until(pg, "document.querySelector('#overlay').hidden && tasks.find(t=>t.id==='prs').parentId===''")
    ok(until(pg, "!document.querySelector('#toast').hidden && document.querySelector('#toast').textContent.includes('بقى تاسك أساسي') && !!document.querySelector('#toast .toast-undo')", 3000), "promote toast with «رجوع» appeared: " + said(pg))
    ok(row(pg, "prs")["title"] == "فرعي معدل قبل الترقية" and "ملاحظة معدلة" in row(pg, "prs")["notes"], "edits were saved into promoted task: %s" % row(pg, "prs"))
    ok(undo(pg), "pressed «رجوع» after edit + promote")
    until(pg, "tasks.find(t=>t.id==='prs').parentId==='prp' && tasks.find(t=>t.id==='prs').title==='فرعي قبل الترقية'")
    ok(row(pg, "prs") == was_s and row(pg, "prp") == was_p, "«رجوع» restored both promote and prior edits: %s" % row(pg, "prs"))

def backdrop_and_cancel(pg):
    put(pg, "b1", title="خلفية قديمة")
    was = row(pg, "b1")
    quiet(pg); open_task(pg, "b1")
    pg.fill("#f-title", "خلفية جديدة")
    pg.locator("#overlay").click(position={"x": 5, "y": 5})
    until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "backdrop close shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» after backdrop close")
    until(pg, "tasks.find(t=>t.id==='b1').title==='خلفية قديمة'")
    ok(row(pg, "b1") == was, "«رجوع» restored title after backdrop close: %s" % row(pg, "b1"))
    # #ed-cancel click event must not be treated as `silent`
    quiet(pg); open_task(pg, "b1")
    pg.fill("#f-title", "إلغاء معدل")
    pg.evaluate("document.querySelector('#ed-cancel').click()")
    until(pg, "document.querySelector('#overlay').hidden")
    ok(has_saved_undo(pg), "#ed-cancel click shows «اتحفظ» with «رجوع»: " + said(pg))
    ok(undo(pg), "pressed «رجوع» after #ed-cancel")
    until(pg, "tasks.find(t=>t.id==='b1').title==='خلفية قديمة'")
    ok(row(pg, "b1") == was, "«رجوع» restored title after #ed-cancel: %s" % row(pg, "b1"))

def partial_fail(pg):
    # title saved, then later notes save fails => still undoable and NO «اتحفظ»
    put(pg, "f1", title="عنوان قبل", notes="نوت قبل")
    was = row(pg, "f1")
    quiet(pg); open_task(pg, "f1")
    pg.fill("#f-title", "عنوان محفوظ")
    until(pg, "tasks.find(t=>t.id==='f1').title==='عنوان محفوظ'")
    pg.evaluate("()=>{window._c=col;col={doc:()=>({update:()=>Promise.reject(new Error('no'))})}}")
    pg.fill("#f-notes", "نوت فاشلة")
    pg.keyboard.press("Escape"); until(pg, "document.querySelector('#overlay').hidden"); settle(pg)
    pg.evaluate("()=>{col=window._c}")
    ok(until(pg, "!document.querySelector('#toast').hidden && !!document.querySelector('#toast .toast-undo')", 3000), "partial failure still offers «رجوع»: " + said(pg))
    msg = said(pg)
    ok("تعذّر حفظ بعض التعديلات" in msg and "اتحفظ" not in msg, "partial failure says partial error, never «اتحفظ»: " + msg)
    ok(row(pg, "f1")["title"] == "عنوان محفوظ" and row(pg, "f1")["notes"] == "نوت قبل", "title stayed saved while failed notes did not: %s" % row(pg, "f1"))
    ok(undo(pg), "pressed «رجوع» after partial failure")
    until(pg, "tasks.find(t=>t.id==='f1').title==='عنوان قبل'")
    ok(row(pg, "f1") == was, "«رجوع» restored saved title after later failure: %s" % row(pg, "f1"))

def explicit_submit_need_resolve(pg):
    put(pg, "nr1", title="أب غير محلول")
    put(pg, "nr1s", title="فرعي مفتوح", parentId="nr1")
    was = row(pg, "nr1")
    quiet(pg); open_task(pg, "nr1")
    pg.fill("#f-title", "أب معدل مع حل")
    pg.evaluate("()=>{document.querySelector('#f-done').value=today();document.querySelector('#editor').requestSubmit()}")
    until(pg, "document.querySelector('#overlay').hidden && !document.querySelector('#resolve-ov').hidden")
    ok(has_saved_undo(pg), "explicit submit with needResolve still offers undo: " + said(pg))
    pg.evaluate("closeResolve()")
    ok(undo(pg), "pressed «رجوع» after needResolve submit")
    until(pg, "tasks.find(t=>t.id==='nr1').title==='أب غير محلول'")
    ok(row(pg, "nr1") == was, "«رجوع» restored title saved alongside needResolve: %s" % row(pg, "nr1"))

import sys
PARTS = (
    title_escape, title_arrow, other_fields, unchanged, only_changed, failed_paths,
    elsewhere_changes, repeat_done_toggle, switch_task, subtask_in_window,
    edit_then_project_change, edit_then_promote, backdrop_and_cancel, partial_fail,
    explicit_submit_need_resolve, tick_after_typing, day_in_window, written_in_since,
)
for build in (None, SB_BUILD):
    print("==", build or "GitHub")
    with (page(1100, 900, build=build) if build else page(1100, 900)) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(300); pg.evaluate("try{dsClose()}catch(e){}")
        for part in PARTS:
            if len(sys.argv) > 1 and part.__name__ not in sys.argv[1:]: continue
            try: part(pg)
            except Exception as e: ok(False, part.__name__ + " stopped: " + str(e).split("\n")[0])
        for _ in range(40):
            if not pg.evaluate("db.busy()"): break
            pg.wait_for_timeout(250)
        stored = pg.gh.load_json("tasks")
        if len(sys.argv) < 2:
            ok(stored.get("e1", {}).get("title") == "عنوان قديم" and stored.get("e2", {}).get("title") == "أصل السهم"
               and stored.get("e3", {}).get("notes") == "ملاحظة أولى" and stored.get("e3", {}).get("pri") == "blue"
               and not stored.get("e3", {}).get("due") and stored.get("e5", {}).get("title") == "أصل الحقل"
               and stored.get("e5", {}).get("notes") == "تعديل لاحق" and stored.get("e6", {}).get("title") == "قبل الفشل"
               and stored.get("e8", {}).get("title") == "قبل التعديل" and stored.get("e8", {}).get("waitingOn") == "شريك"
               and stored.get("d1", {}).get("title") == "مهمة دوك ١" and stored.get("p1", {}).get("title") == "أب للتبديل"
               and stored.get("m1", {}).get("title") == "مهمة قبل المشروع" and not stored.get("m1", {}).get("parentId")
               and stored.get("prs", {}).get("title") == "فرعي قبل الترقية" and stored.get("prs", {}).get("parentId") == "prp"
               and stored.get("b1", {}).get("title") == "خلفية قديمة" and stored.get("f1", {}).get("title") == "عنوان قبل"
               and stored.get("nr1", {}).get("title") == "أب غير محلول",
               "the store matches every restored task: %s" % {k: (stored.get(k, {}).get("title"), stored.get(k, {}).get("notes")) for k in ("e1","e2","e3","e5","e6","e8","d1","p1","m1","prs","b1","f1","nr1")})
done()
