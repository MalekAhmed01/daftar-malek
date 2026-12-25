# 12 Dec 2026: review 1.1 + 6.9. Hostile text in the DATA (not typed in Settings): every field that reaches an HTML string,
# including the three the code treats as enums or dates (task pri, note colour, meeting date/time), must be shown as text.
# The hostile rows are written straight into the fake data repo, the way a tampered file or a crafted import would arrive.
# Each check FAILED on the build before the fix (v3parts/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz_sec_esc.py).
from harness import *
import json, testclock

XA = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
XB = '"><svg onload="window.__xss=(window.__xss||0)+1">'
TODAY = testclock.today().isoformat()   # the test browser's day, not the machine's

def leaked(pg):
    pg.wait_for_timeout(350)
    return pg.evaluate("()=>({x:window.__xss||0,img:document.querySelectorAll('img[src=\"x\"]').length,svg:document.querySelectorAll('svg[onload]').length,att:[...document.querySelectorAll('[onerror],[onload]')].length})")
def clean(r): return r["x"] == 0 and r["img"] == 0 and r["svg"] == 0 and r["att"] == 0
def merge(pg, name, docs):
    d = pg.gh.load_json(name); d.update(docs)
    pg.gh.put_text(f"data/{name}.json", json.dumps(d, ensure_ascii=False, indent=1) + "\n", "seed")

def task(title, **k):
    t = {"area": "work", "client": "", "createdAt": 1700000000000, "doneAt": None, "doneDate": None, "due": "", "kind": "", "notes": "",
         "planDate": TODAY, "pri": "blue", "stage": "", "status": "open", "title": title}
    t.update(k); return t

# a word from a hostile row that must be visible in that view, so a view that silently shows nothing cannot pass
SEEN_IN = {"today": "تاسك لونه غريب", "all": "تاسك أب", "clients": "عميل", "notes": "نص النوت", "journal": "يومية", "files": "ملف", "content": "فيديو", "team": "زميل", "settings": "روتين"}
with page(1366, 860) as pg:
    merge(pg, "tasks", {
        "x-pri": task("تاسك لونه غريب", pri=XB),
        "x-book": task("كتاب صفحاته غريبة", planDate="", book={"total": XB, "page": XA, "log": []}),   # review round: book.total went raw into value= and text
        "x-par": task("تاسك أب " + XA, notes=XB + XA, client=XB, kind=XB, stage=XA),
        "x-sub": task("تاسك فرعي " + XA, pri=XB, parentId="x-par", planDate=""),
        "x-done": task("تاسك خلصان " + XB, pri=XB, status="done", doneDate=TODAY, doneAt=1700000001000),
    })
    merge(pg, "notes", {
        "x-note": {"area": "work", "by": "user", "createdAt": 1700000000000, "d": TODAY, "resolved": False, "review": False,
                   "title": "نوت " + XA, "text": "نص النوت " + XA + XB, "color": XB, "labels": [XA, XB]},
    })
    merge(pg, "clients", {"x-cl": {"createdAt": 1700000000000, "mode": "single", "name": "عميل " + XA + XB, "since": TODAY, "target": None}})
    merge(pg, "meetings", {
        "x-meet": {"title": "ميتنج " + XA, "date": TODAY, "time": "23:30", "createdAt": 1700000000000},
        "x-meet2": {"title": "ميتنج تاريخه غريب", "date": TODAY + "-" + XB, "time": "23:45:" + XB, "createdAt": 1700000000000},
    })
    merge(pg, "config", {"notelabels": {"list": [XA, XB]}, "app": {"name": "دفتر " + XA, "welcomed": True, "introDone": True},
                         "team": {"people": [{"id": "x-p1", "name": "زميل " + XA + XB, "sheet": "https://example.com/" + XB}]},
                         "routine": {"items": [{"id": "x-r1", "t": "روتين " + XA + XB}]}})
    merge(pg, "journal", {TODAY: {"text": "يومية " + XA + XB + " [[صفحة " + XB + "]] #وسم", "at": 1700000000000}})
    merge(pg, "files", {"x-file": {"name": "ملف " + XA + XB + ".md", "type": XB, "size": 12, "at": 1700000000000, "path": "files/x-file.md", "sha": "0"}})
    merge(pg, "videos", {"x-vid": {"title": "فيديو " + XA + XB, "status": "idea", "order": 100, "f": {}, "createdAt": 1700000001000, "updatedAt": 1700000001000}})
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1100)
    ok(pg.evaluate("tasks.some(t=>t.id==='x-pri')&&notes.some(n=>n.id==='x-note')&&meetings.some(m=>m.id==='x-meet')"), "setup: the hostile rows are loaded")

    # ---------- every view
    for v in ["today", "all", "area:work", "week", "upcoming", "focus", "clients", "notes", "journal", "files", "habits", "money", "proj", "content", "team", "settings"]:
        pg.evaluate("window.__xss=0"); pg.evaluate(f"goView('{v}')"); r = leaked(pg)
        ok(clean(r), f"hostile data is shown as text in: {v} {'' if clean(r) else r}")
        if v in SEEN_IN: ok(SEEN_IN[v] in pg.evaluate("document.body.textContent+[...document.querySelectorAll('input,textarea')].map(e=>e.value).join(' ')"), f"setup: the hostile row is really on the page in: {v} («{SEEN_IN[v]}»)")

    # ---------- task pri: the row gets a known colour class, nothing else
    pg.evaluate("goView('today')"); pg.wait_for_timeout(250)
    cls = pg.evaluate("""()=>{const b=document.querySelector('[data-edit="x-pri"],[data-toggle="x-pri"]');const r=b&&b.closest('.task,.sub');return r?r.className:null}""")
    ok(cls is not None and "p-blue" in cls.split() and "svg" not in cls and '"' not in cls, f"task with an unknown pri is drawn as the default colour: {cls!r}")
    pg.evaluate("window.__xss=0;openEditor('x-par')"); r = leaked(pg)
    ok(clean(r), f"task editor with a hostile sub-task {'' if clean(r) else r}")
    pg.evaluate("closeEditor()")
    pg.evaluate("window.__xss=0;doneDay=today();goView('today')"); r = leaked(pg)
    ok(clean(r), f"done list {'' if clean(r) else r}")

    # ---------- note colour: card and open note
    pg.evaluate("goView('notes')"); pg.wait_for_timeout(300)
    c = pg.evaluate("""()=>{const e=document.querySelector('[data-nid="x-note"]');return e?e.getAttribute('data-c'):null}""")
    ok(c == "", f"note card with an unknown colour has no colour (data-c is empty): {c!r}")
    pg.evaluate("document.querySelector('#news')?.remove()")   # the floating «what is new» card can sit over a row of the list
    pg.evaluate("window.__xss=0"); pg.click('[data-nid="x-note"]'); r = leaked(pg)
    c = pg.evaluate("()=>{const e=document.querySelector('#kmodal .kmod');return e?e.getAttribute('data-c'):null}")
    ok(clean(r) and c == "", f"open note: colour attribute is empty and nothing runs: {c!r} {'' if clean(r) else r}")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # ---------- esc() on its own: a bad pri / colour put straight into memory (the load-time check cannot clean it)
    pg.evaluate("""()=>{const t=tasks.find(x=>x.id==='x-pri');t.pri='"><svg onload="window.__xss=(window.__xss||0)+1">';window.__xss=0;goView('today')}"""); r = leaked(pg)
    cls = pg.evaluate("""()=>{const b=document.querySelector('[data-edit="x-pri"],[data-toggle="x-pri"]');const r=b&&b.closest('.task,.sub');return r?r.className:null}""")
    ok(clean(r) and cls is not None and cls.startswith('task p-"><svg'), f"a bad pri in memory stays inside the row class (escaped, no element made) {cls!r} {'' if clean(r) else r}")
    pg.evaluate("""()=>{const n=notes.find(x=>x.id==='x-note');n.color='"><svg onload="window.__xss=(window.__xss||0)+1">';window.__xss=0;goView('notes')}"""); r = leaked(pg)
    ok(clean(r), f"a bad note colour in memory is escaped on the card {'' if clean(r) else r}")
    pg.evaluate("window.__xss=0"); pg.click('[data-nid="x-note"]'); r = leaked(pg)
    ok(clean(r), f"a bad note colour in memory is escaped in the open note {'' if clean(r) else r}")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)

    # ---------- book: a total or page that is not a number
    ok(pg.evaluate("(()=>{const b=(tasks.find(t=>t.id==='x-book')||{}).book||{};return b.total===0&&b.page===0})()"), "a book total/page that is not a number is read as 0")
    pg.evaluate("window.__xss=0;goView('project:x-book')"); r = leaked(pg)
    ok(clean(r) and "كتاب صفحاته غريبة" in pg.inner_text("body"), f"book page with a hostile total: nothing runs {'' if clean(r) else r}")

    # ---------- meeting date/time: the edit form
    pg.evaluate("goView('today')"); pg.wait_for_timeout(250)
    ok(pg.locator('[data-meetedit="x-meet"]').count() == 1, "setup: the normal meeting is on today")
    ok(pg.locator('[data-meetedit="x-meet2"]').count() == 0 and pg.evaluate("(meetings.find(m=>m.id==='x-meet2')||{}).date") == "", "a meeting whose date is not a date is not shown as upcoming")
    # (meetAt reads only the first three date parts and two time parts, so "2026-12-12-<html>" still counts as a real day)
    # the worst case for the form itself: the bad value arrives while the page is open (in memory, after the snapshot check)
    pg.evaluate("""([b])=>{const m=meetings.find(x=>x.id==='x-meet');m.date=m.date+'-'+b;m.time=m.time+':'+b;window.__xss=0;meetEdit='x-meet';render()}""", [XB])
    r = leaked(pg)
    n = pg.evaluate("document.querySelectorAll('form.meet-ed > *').length")
    ok(clean(r) and n == 5, f"meeting edit form: date and time go in as attribute text (5 fields, nothing injected): {n} {'' if clean(r) else r}")
done()
