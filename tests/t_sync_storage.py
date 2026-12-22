import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
import testclock
# 22 Dec 2026: GitHub-store port, last review round (cases 1-15 are in t_sync_wait_pill and t_sync_repo_change).
# 16. browser data cleared while the notebook is open: it reloads instead of silently not saving
# 17. a wait GitHub answers to the 60 s check holds everything too, and "saved" is not said for an edit held by a wait
# 18. phone: a refusal that arrived under the «رجوع» toast is shown when that toast closes
# 19. full browser storage: a new key for the same repo is taken without a reload; the pill tries again
T = testclock.today().isoformat()
TASK = {"title": "تاسك تجربة", "area": "work", "kind": "", "pri": "", "client": "", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
def edit(pg, i):
    pg.evaluate("([id,d])=>{db.collection('tasks').doc(id).set(d)}", ["zz" + str(i), dict(TASK, title="تاسك تجربة " + str(i))])
ERR = "document.getElementById('sync').className.includes('err')"
# --- 16
with page() as pg:
    pg.evaluate("window._mark=1;localStorage.clear();dispatchEvent(new StorageEvent('storage',{key:null}))"); pg.wait_for_timeout(1500)
    ok(pg.evaluate("window._mark") is None and pg.locator("#gh-form").count() == 1, "browser data cleared: the page reloads to the connect screen")

# --- 17
with page() as pg:
    pg.gh.fail(429, method="GET", path="/contents/data$", times=1, headers={"retry-after": "600"})
    pg.evaluate("db.poll()"); pg.wait_for_timeout(600); n = len(pg.gh.log)
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok(len(pg.gh.log) == n, "429 on the 60 s check: an edit waits too: %s" % pg.gh.log[n:])
    pg.evaluate("toast('اتحفظ')"); t = pg.inner_text("#toast")
    ok("اتسجّل هنا" in t and "GitHub" in t, "held by a wait: the toast does not say saved: " + t)

# --- 18
with page(400, 900) as pg:
    pg.gh.fail(403, method="PUT", path="data/tasks.json", times=None)
    pg.evaluate("toast('اتنقل لبكره',()=>{window._undone=1},'zz1')"); edit(pg, 1); until(pg, ERR, 8000); pg.wait_for_timeout(200)
    ok("اتنقل لبكره" in pg.inner_text("#toast"), "403 under the undo toast: the undo toast stays")
    for _ in range(4): pg.clock.fast_forward(2000); pg.wait_for_timeout(150)
    ok("مسموحله" in pg.inner_text("#toast"), "403: the reason is shown when the undo toast closes: " + pg.inner_text("#toast"))

# --- 19
with page() as pg:
    pg.gh.token = "new-key"; edit(pg, 1); until(pg, ERR, 8000)
    pg.evaluate("window._mark=1;db.lsBad=true;ghConnectView('')"); pg.fill("#gh-token", "new-key"); pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(2500)
    ok(pg.evaluate("window._mark") == 1 and "zz1" in pg.gh.load_json("tasks"), "full storage: the new key is taken in place and the edit is sent")
    ok(pg.locator("#gh-form").count() == 0, "full storage: the connect screen closes")
with page() as pg:
    pg.gh.fail(503, method="PUT", path="data/tasks.json", times=1); edit(pg, 1); until(pg, ERR, 8000)
    pg.evaluate("db.lsBad=true;const f=db.files.tasks;clearTimeout(f.retryT);f.retryT=null;f.stuck=true"); pg.click("#sync"); pg.wait_for_timeout(1500)
    ok("zz1" in pg.gh.load_json("tasks"), "full storage: the pill tries again")
done()
