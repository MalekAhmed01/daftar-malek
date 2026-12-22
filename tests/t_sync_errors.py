import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
import testclock
# GitHub store, failure handling (src/js/31_github_store.js). Review 7.2, 7.3, 7.4, 7.8, the localStorage quota error and the hidden-tab poll.
# Every case runs in its own page against the fake GitHub; gh.fail() forces the answer the real API would give.
T = testclock.today().isoformat()
TASK = {"title": "تاسك تجربة", "area": "work", "kind": "", "pri": "", "client": "", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
def edit(pg, i):
    pg.evaluate("([id,d])=>{db.collection('tasks').doc(id).set(d)}", ["zz" + str(i), dict(TASK, title="تاسك تجربة " + str(i))])
pill = lambda pg: pg.inner_text("#sync-t")
cls = lambda pg: pg.get_attribute("#sync", "class")
puts = lambda pg: pg.gh.count("PUT", "data/tasks.json")
saved = lambda pg, i: "zz" + str(i) in pg.gh.load_json("tasks")
def skip(pg, minutes, step=6):   # move the page clock forward in steps, letting each retry reach the fake GitHub
    for _ in range(int(minutes / step)):
        pg.clock.fast_forward(step * 60000); pg.wait_for_timeout(70)

# --- 7.2 a dead key stays visible and reachable after more edits; 7.8 no "saved" toast while the key is dead
with page() as pg:
    pg.gh.token = "rotated"
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok("المفتاح مش شغال" in pill(pg) and "err" in cls(pg), "401: the pill says the key stopped working: " + pill(pg))
    edit(pg, 2); pg.wait_for_timeout(1500)
    ok("المفتاح مش شغال" in pill(pg) and "err" in cls(pg), "401: a second edit does not hide it behind 'saving': " + pill(pg) + " / " + cls(pg))
    ok("2" in pill(pg), "401: the pill counts the edits that are waiting: " + pill(pg))
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200)
    pg.fill("#app-name-in", "دفتر تجربة"); pg.dispatch_event("#app-name-in", "change"); pg.wait_for_timeout(200)
    tt = pg.inner_text("#toast")
    ok("اتحفظ" not in tt and "هيتبعت" in tt, "dead key: the toast says the edit is waiting, not saved: " + tt)
    ok("المفتاح مش شغال" in pill(pg), "401: still shown after a settings edit")
    pg.click("#sync"); pg.wait_for_timeout(200)
    ok(pg.is_visible("#gh-form"), "401: the pill still opens the connect screen")
    ok(not saved(pg, 1), "401: nothing was written with the dead key")

# --- 7.8 offline: the toast says queued; back online it says saved again
with page() as pg:
    pg.context.set_offline(True); pg.gh.offline = True
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200)
    pg.fill("#app-name-in", "دفتر تجربة"); pg.dispatch_event("#app-name-in", "change"); pg.wait_for_timeout(200)
    tt = pg.inner_text("#toast")
    ok("اتحفظ" not in tt and "هيتبعت" in tt, "offline: the toast says the edit is waiting, not saved: " + tt)
    pg.context.set_offline(False); pg.gh.offline = False
    pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(2500)
    ok(pg.gh.load_json("config").get("app", {}).get("name") == "دفتر تجربة", "back online: the 'online' event sends the waiting edit")
    pg.fill("#app-name-in", "دفتر تاني"); pg.dispatch_event("#app-name-in", "change"); pg.wait_for_timeout(200)
    ok("اتحفظ" in pg.inner_text("#toast"), "online: the toast says saved: " + pg.inner_text("#toast"))

# --- 7.4 403 on write (key cannot write): named, and not retried
with page() as pg:
    pg.gh.fail(403, "PUT", "data/tasks", times=None, body='{"message":"Resource not accessible by personal access token"}')
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok("مش مسموحله يكتب" in pill(pg) and "err" in cls(pg), "403 on write: the pill says the key cannot write: " + pill(pg))
    n = puts(pg); skip(pg, 30)
    ok(puts(pg) == n == 1, f"403 on write: not retried ({n} PUT, then {puts(pg)} after 30 minutes)")
    pg.click("#sync"); pg.wait_for_timeout(200)
    ok(pg.is_visible("#gh-form") and "مش مسموحله يكتب" in pg.inner_text("#gh-form"), "403 on write: the pill opens the connect screen with the reason")

# --- 7.4 rate limit: waits for Retry-After instead of hammering
with page() as pg:
    pg.gh.fail(403, "PUT", "data/tasks", times=1, headers={"retry-after": "120"}, body='{"message":"You have exceeded a secondary rate limit"}')
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok("استنى" in pill(pg), "rate limit: the pill says GitHub asked to wait: " + pill(pg))
    for _ in range(6): pg.clock.fast_forward(15000); pg.wait_for_timeout(70)
    ok(puts(pg) == 1 and not saved(pg, 1), f"rate limit: no retry before Retry-After has passed ({puts(pg)} PUT after 90 s)")
    pg.clock.fast_forward(40000); pg.wait_for_timeout(600)
    ok(saved(pg, 1), "rate limit: retried after Retry-After and saved")
    ok("err" not in cls(pg), "rate limit: the error is gone after the save: " + pill(pg))

# --- 7.4 server errors: back-off with a cap on the number of tries, restarted by the 'online' event
with page() as pg:
    pg.gh.fail(500, "PUT", "data/tasks", times=None)
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok("500" in pill(pg) and "err" in cls(pg), "500: the pill names the server error: " + pill(pg))
    skip(pg, 180)
    n = puts(pg)
    ok(2 <= n <= 10, f"500: retried with back-off, then stopped ({n} PUT in 3 hours)")
    skip(pg, 60)
    ok(puts(pg) == n and "err" in cls(pg), f"500: no more tries after giving up ({puts(pg)}), and the pill stays red: " + pill(pg))
    pg.gh.rules.clear()
    pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1500)
    ok(saved(pg, 1), "500: the 'online' event starts the tries again and the edit is saved")

# --- 7.4 a data file that is not valid JSON: named, not retried, never overwritten
with page() as pg:
    pg.gh.put_text("data/notes.json", "{broken", "hand edit")
    pg.evaluate("localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1500)
    ok("notes.json" in pill(pg) and "err" in cls(pg), "broken file: the pill names the file: " + pill(pg))
    n = pg.gh.count("GET", "data/notes.json"); skip(pg, 30)
    ok(pg.gh.count("GET", "data/notes.json") == n, f"broken file: not re-read every few seconds ({n} then {pg.gh.count('GET', 'data/notes.json')} GET)")
    pg.evaluate("db.collection('notes').doc('zzn').set({text:'x',at:1})"); pg.wait_for_timeout(1500)
    ok(pg.gh.files["data/notes.json"] == "{broken", "broken file: never overwritten")
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok(saved(pg, 1), "broken file: the other files still save")

# --- 7.4 422 with a sha is a refusal, not a conflict; a conflict that never ends is capped
with page() as pg:
    pg.gh.fail(422, "PUT", "data/tasks", times=None, body='{"message":"Invalid request."}')
    edit(pg, 1); pg.wait_for_timeout(2000)
    ok(puts(pg) <= 2, f"422: not treated as a conflict and re-sent in a loop ({puts(pg)} PUT in 2 s)")
    ok("رفض" in pill(pg) and "err" in cls(pg), "422: the pill says GitHub refused the save: " + pill(pg))
with page() as pg:
    pg.gh.fail(409, "PUT", "data/tasks", times=None)
    edit(pg, 1); pg.wait_for_timeout(2500)
    ok(puts(pg) <= 5, f"409 that never ends: the re-read and re-send loop is capped ({puts(pg)} PUT in 2.5 s)")
    pg.gh.rules.clear(); skip(pg, 6, 1)
    ok(saved(pg, 1), "409: saved once the conflict clears")
with page() as pg:
    # the re-read after each 409 must not restart the count of tries, or a conflict that never clears is retried forever
    pg.gh.fail(409, "PUT", "data/tasks", times=None)
    edit(pg, 1); pg.wait_for_timeout(2500)
    skip(pg, 180); n = puts(pg); skip(pg, 60)
    ok(puts(pg) == n and n <= 40, f"409 that never ends: the tries stop ({n} PUT in 3 hours, {puts(pg)} an hour later)")
    ok("err" in cls(pg) and "هيحاول تاني" not in pill(pg), "409 that never ends: the pill stays red and no longer promises a retry: " + pill(pg))

# --- 7.3 a request that never settles is given up after the timeout, and the file is sent again
with page() as pg:
    pg.gh.fail(method="PUT", path="data/tasks", times=1, hang=True)
    edit(pg, 1); pg.wait_for_timeout(1200)
    ok(puts(pg) == 1 and not saved(pg, 1), "hung PUT: the first request is still open")
    edit(pg, 2); pg.wait_for_timeout(1200)
    ok(puts(pg) == 1, "hung PUT: the next edit waits behind it")
    pg.clock.fast_forward(21000); pg.wait_for_timeout(200)
    ok("err" in cls(pg), "hung PUT: after 20 s it is reported: " + pill(pg))
    for _ in range(4): pg.clock.fast_forward(5000); pg.wait_for_timeout(200)
    ok(saved(pg, 1) and saved(pg, 2), "hung PUT: given up and sent again, both edits saved")

# --- localStorage quota: the queue cannot be written, the user is told, the edit still goes to GitHub
with page() as pg:
    pg.evaluate("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
      if(window.__full&&String(k).endsWith('gh-pending'))throw new DOMException('full','QuotaExceededError');return o.call(this,k,v)}}""")
    pg.gh.offline = True; pg.evaluate("window.__full=true")
    edit(pg, 1); pg.wait_for_timeout(1500)
    ok("مساحة المتصفح" in pill(pg) and "err" in cls(pg), "quota: the pill says the browser storage is full: " + pill(pg))
    pg.gh.offline = False
    pg.evaluate("dispatchEvent(new Event('online'))"); pg.wait_for_timeout(1500)
    ok(saved(pg, 1), "quota: the edit kept in memory still reaches GitHub")
    ok("err" not in cls(pg), "quota: no error once nothing is waiting: " + pill(pg))

# --- localStorage quota on the offline copy: it is dropped to make room, the user is told once, saving goes on
with page() as pg:
    pg.evaluate("""()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){
      if(String(k).endsWith('gh-cache'))throw new DOMException('full','QuotaExceededError');return o.call(this,k,v)}}""")
    edit(pg, 1); pg.wait_for_timeout(200)
    ok("مساحة المتصفح" in pg.inner_text("#toast"), "quota on the offline copy: a toast says so: " + pg.inner_text("#toast"))
    ok(pg.evaluate("localStorage.getItem('test:gh-cache')===null&&(JSON.parse(localStorage.getItem('test:gh-pending')).tasks||[]).length===1"), "quota on the offline copy: the copy is dropped, the queue is kept")
    pg.wait_for_timeout(1500)
    ok(saved(pg, 1) and "err" not in cls(pg), "quota on the offline copy: the edit is saved to GitHub")

# --- the 60 s poll skips a hidden tab
with page() as pg:
    lists = lambda: len([1 for m, p in pg.gh.calls if m == "GET" and p.endswith("/contents/data")])
    pg.evaluate("Object.defineProperty(document,'hidden',{get:()=>window.__hid===true,configurable:true})")
    pg.evaluate("window.__hid=true"); n = lists()
    pg.clock.fast_forward(61000); pg.wait_for_timeout(200)
    ok(lists() == n, f"hidden tab: the 60 s poll is skipped ({n} then {lists()} listings)")
    pg.evaluate("window.__hid=false")
    pg.clock.fast_forward(61000); pg.wait_for_timeout(200)
    ok(lists() == n + 1, f"visible tab: the poll runs ({lists()} listings)")
done()
