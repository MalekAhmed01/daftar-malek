import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
import testclock
# GitHub store: HTTP 404 on a data file means "new file" only when the repo and branch are really there (review 7.1),
# the event-log defaults are never seeded from a cached snapshot (3.2), and a config doc subscriber hears only its own doc (4.4).
T = testclock.today().isoformat()
EV = {"since": "2026-01-01", "reasons": ["سبب تجربة"], "hardDays": {"2026-01-02": True}}
pill = lambda pg: pg.inner_text("#sync-t")
cls = lambda pg: pg.get_attribute("#sync", "class")
cache = lambda pg: pg.evaluate("Object.keys((JSON.parse(localStorage.getItem('test:gh-cache')||'{}').tasks||{docs:{}}).docs).length")
pend = lambda pg: pg.evaluate("localStorage.getItem('test:gh-pending')||''")
def seed_ev(pg):
    pg.gh.put_text("data/config.json", json.dumps({"eventlog": EV}, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.evaluate("localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1500)

# --- 7.1 the key lost the repo: every call answers 404
with page() as pg:
    seed_ev(pg)
    n0 = pg.evaluate("tasks.length"); c0 = cache(pg)
    ok(n0 > 5 and c0 == n0, f"start: {n0} tasks on screen and in the offline copy")
    pg.gh.fail(404, path="/repos/", times=None, body='{"message":"Not Found"}')
    pg.reload(); pg.wait_for_timeout(2500)
    ok(pg.evaluate("tasks.length") == n0 and pg.locator("#view .task").count() > 0, f"repo gone: the tasks stay on screen ({pg.evaluate('tasks.length')} of {n0})")
    ok(cache(pg) == c0, f"repo gone: the offline copy is not replaced by an empty one ({cache(pg)} of {c0})")
    ok("eventlog" not in pend(pg), "repo gone: no default event-log config is queued: " + pend(pg)[:120])
    ok("err" in cls(pg) and "مش لاقي الريبو" in pill(pg), "repo gone: the pill says the repo was not found: " + pill(pg))
    pg.evaluate("document.querySelector('#sync-t').click()"); pg.wait_for_timeout(200)   # the seeded event log opens its sheet over the page, so no mouse click
    ok(pg.locator("#gh-form").count() == 1, "repo gone: the pill opens the connect screen")
    pg.gh.rules.clear(); pg.reload(); pg.wait_for_timeout(2500)
    ok(pg.gh.load_json("config")["eventlog"] == EV, "access back: the real event-log config is untouched: " + json.dumps(pg.gh.load_json("config").get("eventlog"), ensure_ascii=False))
    ok(len(pg.gh.load_json("tasks")) == n0, "access back: tasks.json still has every task")

# --- 7.1 the branch is missing (the trial build reads "test")
with page() as pg:
    n0 = pg.evaluate("tasks.length")
    pg.gh.branches = ["main"]
    pg.reload(); pg.wait_for_timeout(2500)
    ok(pg.evaluate("tasks.length") == n0 and cache(pg) == n0, "branch gone: tasks and offline copy are kept")
    ok("err" in cls(pg) and "test" in pill(pg) and "الفرع" in pill(pg), "branch gone: the pill names the missing branch: " + pill(pg))
    pg.evaluate("db.collection('tasks').doc('zz1').set({title:'تاسك تجربة',area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:'%s',createdAt:1,doneAt:null,doneDate:null})" % T)
    pg.wait_for_timeout(1500)
    pg.gh.branches = ["main", "test"]; pg.reload(); pg.wait_for_timeout(2500)
    tt = pg.gh.load_json("tasks")
    ok("zz1" in tt and len(tt) == n0 + 1, f"branch back: the waiting edit is added to the real file ({len(tt)} tasks)")

# --- 7.1 a 404 on a branch that exists is a new file, and a brand-new empty repo still works
with page() as pg:
    pg.evaluate("db.collection('zzprobe').doc('a').set({x:1})"); pg.wait_for_timeout(1800)
    ok(pg.gh.load_json("zzprobe") == {"a": {"x": 1}}, "new file on a real branch is created")
    ok("err" not in cls(pg), "no error for a file that does not exist yet: " + pill(pg))
with page() as pg:
    pg.gh.files.clear(); pg.gh.shas.clear(); pg.gh.branches = []
    pg.evaluate("localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(2500)
    ok("err" not in cls(pg) and pg.evaluate("tasks.length") == 0, "empty new repo: opens as an empty notebook with no error: " + pill(pg))
    pg.evaluate("db.collection('tasks').doc('zz1').set({title:'أول تاسك',area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:'%s',createdAt:1,doneAt:null,doneDate:null})" % T)
    pg.wait_for_timeout(1800)
    ok("zz1" in pg.gh.load_json("tasks"), "empty new repo: the first task is saved")
    ok(pg.gh.load_json("config").get("eventlog", {}).get("since") == T, "new notebook: the event-log defaults are still created (from a server answer)")

# --- 3.2 a stale cached config (no eventlog doc) must not write defaults over the real doc
with page() as pg:
    seed_ev(pg)
    ok(pg.gh.load_json("config")["eventlog"] == EV, "start: the real event-log config is on GitHub")
    pg.evaluate("""()=>{const c=JSON.parse(localStorage.getItem('test:gh-cache'));c.config={docs:{},sha:null};localStorage.setItem('test:gh-cache',JSON.stringify(c))}""")
    pg.reload(); pg.wait_for_timeout(3000)
    ok(pg.gh.load_json("config")["eventlog"] == EV, "stale cache: the real config is not replaced by defaults: " + json.dumps(pg.gh.load_json("config").get("eventlog"), ensure_ascii=False))
    ok(pg.evaluate("evCfg.since") == "2026-01-01", "stale cache: the page uses the real start date: " + str(pg.evaluate("evCfg.since")))

# --- 4.4 a write to one config doc does not re-render through the other config subscribers
with page() as pg:
    pg.evaluate("document.querySelector('#view').firstElementChild.setAttribute('data-probe','1')")
    pg.evaluate("db.collection('config').doc('zzprobe').set({a:1})"); pg.wait_for_timeout(400)
    ok(pg.locator("#view [data-probe]").count() == 1, "an unrelated config write leaves the current view alone (no re-render)")
    pg.evaluate("db.collection('config').doc('app').set({name:'اسم تجربة'})"); pg.wait_for_timeout(400)
    ok(pg.inner_text("#app-name") == "اسم تجربة", "a real change to a config doc still reaches its subscriber")
    pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("config").get("zzprobe") == {"a": 1}, "both config writes are saved")
done()
