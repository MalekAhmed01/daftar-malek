# #48: an id comes from the data file too. Inside an HTML attribute it must go through esc() like any other text.
from harness import *
import json, re, glob, testclock

# ---------- the source: no ${…id…} inside an attribute without esc()
def holes(s):
    i = s.find("${")
    while i >= 0:
        d, j = 1, i + 2
        while j < len(s) and d: d += {"{": 1, "}": -1}.get(s[j], 0); j += 1
        yield i, s[i+2:j-1]
        i = s.find("${", i + 2)
IDEXPR = re.compile(r"^\(?([\w$]+\??\.)*(id|\w+Id|key|k|tid|cid|lid|pid)\)?$")   # t.id, id, t.parentId, and the names ids travel under
bare = []
for f in sorted(glob.glob("../src/js/*.js")) + sorted(glob.glob("../scripts/patch_*.py")):
    for n, line in enumerate(open(f, encoding="utf8"), 1):
        for i, e in holes(line):
            if IDEXPR.match(e) and re.search(r'[\w-]+=\\?"[^"<>]*$', line[:i]): bare.append(f"{f[3:]}:{n} ${{{e}}}")
ok(not bare, f"every id in an attribute goes through esc(): {len(bare)} bare {bare[:5]}")

# ---------- the page: hostile ids in the data are shown as text
X = '"><img src=x onerror="window.__xss=1">'
TODAY = testclock.today().isoformat()
def merge(pg, name, docs):
    d = pg.gh.load_json(name); d.update(docs)
    pg.gh.put_text(f"data/{name}.json", json.dumps(d, ensure_ascii=False, indent=1) + "\n", "seed")
def task(title, **k):
    t = {"area": "work", "client": "", "createdAt": 1700000000000, "doneAt": None, "doneDate": None, "due": "", "kind": "", "notes": "",
         "planDate": TODAY, "pri": "blue", "stage": "", "status": "open", "title": title}
    t.update(k); return t
def clean(pg):
    pg.wait_for_timeout(300)
    r = pg.evaluate("()=>!window.__xss&&!document.querySelector('img[src=\"x\"],[onerror]')"); pg.evaluate("window.__xss=0"); return r
with page(1366, 860) as pg:
    merge(pg, "tasks", {"t"+X: task("تاسك id غريب"), "s"+X: task("خطوة id غريب", parentId="t"+X), "d"+X: task("خلصان id غريب", status="done", doneDate=TODAY, doneAt=1700000001000),
        "ds"+X: task("خطوة خلصانة id غريب", parentId="t"+X, status="done", doneDate=TODAY, doneAt=1700000001000),
        "b"+X: task("كتاب id غريب", kind="book", area="study", book={"total": 100, "page": 1, "log": []}),
        "c"+X: task("كورس id غريب", kind="course", area="study", course={"chapters": [{"id": "ch"+X, "t": "فصل id غريب", "lessons": [{"id": "l"+X, "t": "درس id غريب", "done": False}]}]})})
    merge(pg, "notes", {"n"+X: {"area": "work", "by": "user", "createdAt": 1700000000000, "d": TODAY, "resolved": False, "review": False, "title": "نوت id غريب", "text": "x", "color": "", "labels": [],
                                "items": [{"id": "i"+X, "t": "بند", "done": False}]}})
    merge(pg, "focus", {"f"+X: {"taskId": "t"+X, "title": "جلسة", "area": "work", "client": "", "min": 5, "date": TODAY, "at": 1700000000000}})
    merge(pg, "meetings", {"m"+X: {"title": "ميتنج id غريب", "date": TODAY, "time": "23:30", "createdAt": 1700000000000}})
    merge(pg, "files", {"fl"+X: {"name": "ملف.md", "type": "text/markdown", "size": 1, "at": 1700000000000, "path": "files/a.md", "sha": "0"}})
    merge(pg, "config", {"team": {"people": [{"id": "p"+X, "name": "زميل", "sheet": ""}]}, "routine": {"items": [{"id": "r"+X, "t": "روتين"}]}, "app": {"welcomed": True, "introDone": True}})
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1100)
    ok(pg.evaluate("([x])=>tasks.some(t=>t.id==='t'+x)&&notes.some(n=>n.id==='n'+x)", [X]), "setup: the hostile ids are loaded")
    for v in ["today", "all", "area:work", "area:study", "week", "upcoming", "focus", "clients", "notes", "journal", "files", "habits", "money", "proj", "content", "team", "settings"]:
        pg.evaluate(f"goView('{v}')"); ok(clean(pg), f"hostile ids stay text in: {v}")
    for p in ["t", "b", "c"]:
        pg.evaluate("([i])=>goView('project:'+i)", [p+X]); ok(clean(pg), f"hostile ids stay text on the page of: {p}")
        ok({"t": "تاسك id غريب", "b": "كتاب id غريب", "c": "فصل id غريب"}[p] in pg.evaluate("document.body.textContent+[...document.querySelectorAll('input')].map(e=>e.value).join(' ')"), f"setup: that page really shows its rows: {p}")
    pg.evaluate("([i])=>{expanded.add(i);goView('today')}", ["t"+X]); ok(clean(pg), "expanded row")
    pg.evaluate("([i])=>openEditor(tasks.find(t=>t.id===i))", ["t"+X]); ok(clean(pg), "task editor"); pg.evaluate("closeEditor()")
    pg.evaluate("([i])=>{fsTask=i;fsPickedNow=true;goView('focus')}", ["t"+X]); ok(clean(pg), "focus picker")
    pg.evaluate("document.querySelector('#news')?.remove()")   # the floating «what is new» card can sit over a row of the list
    pg.evaluate("goView('notes')"); pg.locator(".kcard").filter(has_text="نوت id غريب").first.click(); ok(clean(pg), "open note")
    # ---------- ids inside selectors: an action on a hostile row still works (no script error at the end)
    pg.evaluate("([i])=>goView('project:'+i)", ["t"+X]); pg.locator("[data-fold^='pj:done:']").first.dispatch_event("click"); ok(clean(pg), "fold the finished steps")
    pg.evaluate("([i])=>goView('project:'+i)", ["c"+X]); ok(clean(pg), "course page")
    pg.locator("[data-chedit]").first.dispatch_event("click")
    if not pg.locator("form[data-lesadd2]").count(): pg.locator("[data-fold^='ch:']").first.dispatch_event("click")
    pg.evaluate("""()=>{const f=document.querySelector('form[data-lesadd2]');f.querySelector('input,textarea').value='NEWLESSON';f.requestSubmit()}""")
    ok(until(pg, "JSON.stringify(tasks).includes('NEWLESSON')"), "a lesson can be added under a hostile id")
    pg.evaluate("goView('team')"); pg.locator("[data-tmedit]").first.dispatch_event("click")
    pg.evaluate("document.querySelector('form[data-tmsave] input').value='NEWNAME'"); pg.evaluate("document.querySelector('form[data-tmsave]').requestSubmit()")
    ok(until(pg, "document.body.textContent.includes('NEWNAME')"), "a team member with a hostile id can be saved"); ok(clean(pg), "after the actions")
done()
