import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
import testclock
# 22 Dec 2026: findings from the full review of the GitHub-store port (#6 -> dev/src/js/31_github_store.js).
# 1. a wait GitHub asked for (429 / Retry-After) is kept when the tab is shown again, the network comes back or a new edit is made
# 2. on a phone, a new edit while saving fails does not pop another error toast over the app's own toast (and its «رجوع»)
# 3. the pill on a passing failure (5xx, timeout) tries again; only key, permission and repo problems open the connect screen
# 4. a good poll restarts files that stopped on a passing failure
# 5. reconnecting, «رجوع» and disconnecting reload the page without the browser's "leave site?" question
# 6. another tab changing or removing the GitHub settings reloads this tab, so it never writes the old repo's edits into shared storage
# 7. the "saved" toast never promises the edit goes out by itself when it cannot (dead key)
T = testclock.today().isoformat()
TASK = {"title": "تاسك تجربة", "area": "work", "kind": "", "pri": "", "client": "", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
def edit(pg, i):
    pg.evaluate("([id,d])=>{db.collection('tasks').doc(id).set(d)}", ["zz" + str(i), dict(TASK, title="تاسك تجربة " + str(i))])
puts = lambda pg: pg.gh.count("PUT", "data/tasks.json")
pill = lambda pg: pg.inner_text("#sync-t")

# --- 1. Retry-After is kept
with page() as pg:
    pg.gh.fail(429, method="PUT", path="data/tasks.json", times=None, headers={"retry-after": "600"})
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000)
    n = puts(pg); ok(n == 1, "429: one PUT, then it waits: %d" % n)
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'));dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1500)
    ok(puts(pg) == 1, "429: showing the tab again or coming online does not send before the wait is over: %d PUTs" % puts(pg))
    edit(pg, 2); pg.wait_for_timeout(1800)
    ok(puts(pg) == 1, "429: a new edit does not send before the wait is over either: %d PUTs" % puts(pg))
    pg.gh.rules.clear(); pg.clock.fast_forward(601000)
    until(pg, "true", 100); pg.wait_for_timeout(1500)
    ok("zz1" in pg.gh.load_json("tasks") and "zz2" in pg.gh.load_json("tasks"), "429: after the wait both edits are sent")

# --- 2. phone: no error toast per edit while saving fails
with page(400, 900) as pg:
    pg.gh.offline = True
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000); pg.wait_for_timeout(400)
    pg.evaluate("toast('اتنقل لبكره',()=>{window._undone=1},'zz1')")
    edit(pg, 2); pg.wait_for_timeout(2500)
    ok(pg.evaluate("!!(window.toastUndo&&window.toastUndo.tid==='zz1')"), "phone, offline: a second edit keeps the app's «رجوع» toast: " + pg.inner_text("#toast"))

# --- 3. the red pill on a 5xx tries again instead of asking for a key
with page() as pg:
    pg.gh.fail(503, method="PUT", path="data/tasks.json", times=1)
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000)
    pg.evaluate("const f=db.files.tasks;clearTimeout(f.retryT);f.retryT=null;f.stuck=true")
    pg.click("#sync"); pg.wait_for_timeout(1500)
    ok(pg.locator("#gh-form").count() == 0, "503: the red pill does not open the key screen")
    ok("zz1" in pg.gh.load_json("tasks"), "503: the red pill sends the waiting edit again")
with page() as pg:
    pg.gh.token = "rotated"
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000)
    pg.click("#sync"); pg.wait_for_timeout(300)
    ok(pg.locator("#gh-form").count() == 1, "401: the red pill opens the connect screen")

# --- 4. a good poll restarts a file that stopped on a passing failure
with page() as pg:
    pg.gh.fail(503, method="PUT", path="data/tasks.json", times=1)
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000)
    pg.evaluate("const f=db.files.tasks;clearTimeout(f.retryT);f.retryT=null;f.stuck=true")
    pg.evaluate("db.poll()"); pg.wait_for_timeout(1800)
    ok("zz1" in pg.gh.load_json("tasks"), "a good poll sends the edits of a file that stopped on a 5xx")

# --- 5. no "leave site?" on purpose reloads
with page() as pg:
    asked = []
    pg.on("dialog", lambda d: (asked.append(d.type), d.accept()))
    pg.gh.offline = True
    edit(pg, 1); pg.wait_for_timeout(1200)
    pg.evaluate("document.getElementById('gh-settings')?document.getElementById('gh-settings').click():ghConnectView('')"); pg.wait_for_timeout(200)
    pg.click("#gh-back"); pg.wait_for_timeout(1500)
    ok(asked == [], "«رجوع» with edits waiting reloads without the browser asking: %s" % asked)

# --- 6. another tab changes the GitHub settings
with page() as pg:
    pg.evaluate("window._mark=1")
    pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'someone/other',token:'x',branch:'main'}));"
                "dispatchEvent(new StorageEvent('storage',{key:'gh-cfg'}))")
    pg.wait_for_timeout(1500)
    ok(pg.evaluate("window._mark") is None, "another tab changed the repo: this tab reloads")

# --- 7. dead key: the toast does not say the edit goes out when the connection is back
with page() as pg:
    pg.gh.token = "rotated"
    edit(pg, 1); until(pg, "document.getElementById('sync').className.includes('err')", 8000)
    pg.evaluate("toast('اتحفظ')"); t = pg.inner_text("#toast")
    ok("اتحفظ" not in t and "الاتصال يرجع" not in t and "مفتاح" in t, "dead key: the toast says it waits for a new key: " + t)
done()
