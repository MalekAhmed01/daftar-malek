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

import sys
for build in (None, SB_BUILD):
    print("==", build or "GitHub")
    with (page(1100, 900, build=build) if build else page(1100, 900)) as pg:
        pg.set_default_timeout(5000); pg.wait_for_timeout(300); pg.evaluate("try{dsClose()}catch(e){}")
        for part in (title_escape, title_arrow, other_fields, unchanged, only_changed, failed_paths):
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
               and stored.get("e5", {}).get("notes") == "تعديل لاحق" and stored.get("e6", {}).get("title") == "قبل الفشل",
               "the store matches every restored task: %s" % {k: (stored.get(k, {}).get("title"), stored.get(k, {}).get("notes")) for k in ("e1","e2","e3","e5","e6")})
done()
