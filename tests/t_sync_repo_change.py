import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until, SITE
import testclock
# 22 Dec 2026: second review round of the GitHub-store port (src/js/35_github_store.js); t_sync_wait_pill has the first (cases 1-7).
# 8. edits of the old repo are never put back or sent to a new one when another tab changes the repo or disconnects
# 9. a new key saved in another tab loads what the dead key could not; a late 401 of the old key is ignored
# 10. a refusal (403) that was fixed is forgotten: a later outage retries from the pill
# 11. full browser storage: «رجوع» keeps the browser's question, the edits are only in memory
# 12-13. a wait GitHub asked for covers every call, and the pill says how long is left
# 14. phone: the first failure does not cover the app's «رجوع» toast, and «بيحفظ…» between tries is not a new reason
# 15. network fine but GitHub down: the "saved" toast waits for GitHub, not for the connection
T = testclock.today().isoformat()
TASK = {"title": "تاسك تجربة", "area": "work", "kind": "", "pri": "", "client": "", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
def edit(pg, i):
    pg.evaluate("([id,d])=>{db.collection('tasks').doc(id).set(d)}", ["zz" + str(i), dict(TASK, title="تاسك تجربة " + str(i))])
ERR = "document.getElementById('sync').className.includes('err')"
# --- 8. another tab changes the repo or disconnects while this tab (dead key) has edits: they are gone for good, never sent to the new repo
for how in ("repo", "disconnect"):
    with page() as a:
        a.gh.token = "rotated"
        edit(a, 1); until(a, ERR, 8000); edit(a, 2); a.wait_for_timeout(300)   # the second edit was never seen in the stored queue
        b = a.context.new_page(); b.goto(SITE); b.wait_for_timeout(1200)
        a.evaluate("window._mark=1")
        cfg = "localStorage.setItem('gh-cfg',JSON.stringify({repo:'someone/other',token:'x',branch:'main'}))" if how == "repo" else "localStorage.removeItem('gh-cfg')"
        # the queue's event arrives first; this tab must not put its edit back before it reloads
        a.evaluate("()=>{const q=localStorage.getItem('test:gh-pending');localStorage.removeItem('test:gh-pending');" + cfg + ";"
                   "dispatchEvent(new StorageEvent('storage',{key:'test:gh-pending'}));window._q=localStorage.getItem('test:gh-pending');"
                   "db.write('tasks',{t:'update',id:'zz2',d:{pri:'red'}});window._q2=localStorage.getItem('test:gh-pending');"
                   "sessionStorage.setItem('q',JSON.stringify([window._q,window._q2]))}")
        a.wait_for_timeout(1800)   # it reloads by itself
        ok(a.evaluate("window._mark") is None and not a.evaluate("localStorage.getItem('test:gh-pending')"), "another tab, %s: this tab reloads and the queue stays empty" % how)
        q = json.loads(a.evaluate("sessionStorage.getItem('q')"))
        ok(q == [None, None], "another tab, %s: the old repo's edits are not written back: %s" % (how, str(q)[:160]))
    with page() as pg:   # the same through the connect screen: the settings change before the queue is cleared
        pg.gh.other_repos = ["someone/other"]
        pg.evaluate("window._order=[];const o=Storage.prototype.setItem,r=Storage.prototype.removeItem;"
                    "Storage.prototype.setItem=function(k,v){if(k.endsWith('gh-cfg')||k.endsWith('gh-pending'))_order.push(k);return o.call(this,k,v)};"
                    "Storage.prototype.removeItem=function(k){if(k.endsWith('gh-cfg')||k.endsWith('gh-pending'))_order.push(k);return r.call(this,k)};"
                    "addEventListener('pagehide',()=>o.call(sessionStorage,'order',JSON.stringify(_order)));ghConnectView('')")
        if how == "repo":
            pg.fill("#gh-repo", "someone/other"); pg.fill("#gh-token", "good-token"); pg.click("#gh-form button[type=submit]")
        else:
            pg.click("#gh-forget"); pg.click("#gh-forget")
        pg.wait_for_timeout(1500)
        o = json.loads(pg.evaluate("sessionStorage.getItem('order')") or "[]")
        ok(o[:1] == ["gh-cfg"] and "test:gh-pending" in o, "%s: the settings change first, then the queue is cleared: %s" % (how, o))

# --- 9. a tab opened with a dead key and no offline copy loads when a new key is saved in another tab; a late 401 of the old key is ignored
with page() as pg:
    pg.gh.token = "rotated"
    pg.evaluate("localStorage.removeItem('test:gh-cache')"); pg.reload(); until(pg, "db&&db.authBad", 8000)
    ok(not pg.evaluate("db.files.tasks.loaded"), "dead key, no offline copy: nothing is loaded")
    pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'rotated'}));dispatchEvent(new StorageEvent('storage',{key:'gh-cfg'}))")
    pg.wait_for_timeout(2500)
    ok(pg.evaluate("db.files.tasks.loaded&&!db.authBad"), "a new key saved in another tab loads the notebook here")
    ok("err" not in (pg.get_attribute("#sync", "class") or ""), "and the pill is no longer red")
with page() as pg:
    pg.evaluate("const o=fetch;window.fetch=async(u,q)=>{if(String(u).includes('late=1')){await new Promise(r=>window._go=r);return new Response('{}',{status:401})}return o(u,q)};db.req('/x?late=1');0")
    pg.wait_for_timeout(200); pg.gh.token = "new-key"
    pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'new-key'}));dispatchEvent(new StorageEvent('storage',{key:'gh-cfg'}));_go()")
    pg.wait_for_timeout(500)
    ok(not pg.evaluate("db.authBad"), "a late 401 of the old key does not mark the new key as dead")

# --- 10. a refusal that was fixed is forgotten: a later outage retries from the pill
with page() as pg:
    pg.gh.fail(403, method="PUT", path="data/tasks.json", times=1)
    edit(pg, 1); until(pg, ERR, 8000)
    pg.evaluate("dispatchEvent(new Event('online'))"); until(pg, "!" + ERR, 8000)
    ok("zz1" in pg.gh.load_json("tasks"), "403 fixed: the edit is saved")
    pg.gh.fail(503, method="PUT", path="data/notes.json", times=1)   # another file: the old refusal of tasks must not decide what the pill does
    pg.evaluate("db.collection('notes').doc('nn1').set({text:'نوت تجربة',createdAt:1})"); until(pg, ERR, 8000); pg.click("#sync"); pg.wait_for_timeout(1500)
    ok(pg.locator("#gh-form").count() == 0 and "nn1" in pg.gh.load_json("notes"), "a later 503 on another file: the pill tries again, no key screen")

# --- 11. full browser storage: the edits are only in memory, so «رجوع» keeps the browser's question
with page() as pg:
    asked = []; pg.on("dialog", lambda d: (asked.append(d.type), d.accept()))
    pg.gh.offline = True; edit(pg, 1); until(pg, ERR, 8000)
    pg.evaluate("db.lsBad=true;ghConnectView('')"); pg.click("#gh-back"); pg.wait_for_timeout(1500)
    ok(asked == ["beforeunload"], "full storage: «رجوع» still asks before dropping the edits: %s" % asked)

# --- 12, 13. a wait covers every call, and the pill says so instead of «بيحاول تاني»
with page() as pg:
    pg.gh.fail(429, method="PUT", path="data/tasks.json", times=1, headers={"retry-after": "600"})
    edit(pg, 1); until(pg, ERR, 8000); n = len(pg.gh.log)
    pg.evaluate("db.poll();db.collection('notes').doc('nn1').set({text:'نوت تجربة',createdAt:1})"); pg.wait_for_timeout(1800)
    ok(len(pg.gh.log) == n, "429: no other call goes out during the wait: %s" % pg.gh.log[n:])
    pg.click("#sync"); pg.wait_for_timeout(300); t = pg.inner_text("#toast")
    ok("بيحاول تاني" not in t and "10" in t, "429: the pill says how long is left: " + t)
    pg.clock.fast_forward(601000); pg.wait_for_timeout(2000)
    ok("zz1" in pg.gh.load_json("tasks") and "nn1" in pg.gh.load_json("notes"), "429: after the wait everything is sent")

# --- 14. phone: the first failure does not cover «رجوع» either, and shows once the toast is gone
with page(400, 900) as pg:
    pg.gh.offline = True
    pg.evaluate("toast('اتنقل لبكره',()=>{window._undone=1},'zz1')"); edit(pg, 1); until(pg, ERR, 8000); pg.wait_for_timeout(300)
    ok("اتنقل لبكره" in pg.inner_text("#toast") and pg.locator(".toast-undo").count() == 1, "phone: the first failure keeps the «رجوع» toast: " + pg.inner_text("#toast"))
    pg.clock.fast_forward(6000); pg.wait_for_timeout(300); edit(pg, 2); pg.wait_for_timeout(1500)
    ok(pg.evaluate("setSync._err").startswith("مش متصل"), "phone: the reason is shown after the undo toast is gone")
# busy between tries is not a recovery: the same reason is not shown again
with page(400, 900) as pg:
    pg.evaluate("window._t=[];const o=toast;toast=function(m,...r){_t.push(m);return o(m,...r)};setSync('err','مش متصل، هيحاول تاني');setSync('busy','بيحفظ…');setSync('err','مش متصل، هيحاول تاني، 2 تعديل مستني');setSync('err','مش متصل، 2 تعديل مستني')")
    ok(pg.evaluate("_t.length") == 1, "phone: one toast per reason, also with «بيحفظ…» between tries: %s" % pg.evaluate("_t"))

# --- 15. network fine, GitHub down
with page() as pg:
    pg.gh.fail(503, method="PUT", path="data/tasks.json", times=None)
    edit(pg, 1); until(pg, ERR, 8000); pg.evaluate("toast('اتحفظ')"); t = pg.inner_text("#toast")
    ok("اتحفظ" not in t and "GitHub" in t and "الاتصال" not in t, "503: the toast waits for GitHub, not for the connection: " + t)
# --- the reason asked for by tapping the pill is not replaced by the message that was waiting for the undo toast to close
with page(400, 900) as pg:
    pg.gh.fail(429, method="PUT", path="data/tasks.json", times=1, headers={"retry-after": "600"})
    pg.evaluate("toast('اتنقل لبكره',()=>{window._undone=1},'zz1')"); edit(pg, 1); until(pg, ERR, 8000)
    pg.click("#sync"); a = pg.inner_text("#toast"); pg.wait_for_timeout(1500); pg.evaluate("db.note()"); b = pg.inner_text("#toast")
    ok("هيحاول لوحده" in a and a == b, "phone: tapping the pill: its answer stays: %s / %s" % (a, b))
done()
