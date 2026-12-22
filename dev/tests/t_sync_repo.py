import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
import testclock
# Connect screen: changing the repo or disconnecting with unsent edits warns first; repo names are compared without case (review 7.6).
T = testclock.today().isoformat()
ADD = "([id,day])=>{db.collection('tasks').doc(id).set({title:'تاسك تجربة',area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:day,createdAt:1,doneAt:null,doneDate:null})}"
ids = lambda pg: pg.evaluate("(JSON.parse(localStorage.getItem('test:gh-pending')||'{}').tasks||[]).map(o=>o.id)")
def queue_one(pg):
    pg.gh.offline = True; pg.evaluate(ADD, ["zz1", T]); pg.wait_for_timeout(900); pg.gh.offline = False
    pg.evaluate("ghConnectView('')"); pg.wait_for_timeout(150)

# same repo typed in another case: the unsent edit is kept and sent
with page() as pg:
    queue_one(pg)
    pg.fill("#gh-repo", "malekahmed01/DAFTAR-malek-data"); pg.fill("#gh-token", "good-token")
    pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(2500)
    ok("zz1" in pg.gh.load_json("tasks"), "same repo in another letter case: the unsent edit survives and is sent")

# a different repo: warn with the count, wipe only after a second press
with page() as pg:
    pg.gh.other_repos = ["Someone/other-data"]
    queue_one(pg)
    pg.fill("#gh-repo", "Someone/other-data"); pg.fill("#gh-token", "good-token")
    pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(800)
    ok(pg.is_visible("#gh-form") and ids(pg) == ["zz1"], "other repo: the first press does not wipe the unsent edit: " + str(ids(pg)))
    w = pg.inner_text("#gh-form .err") if pg.locator("#gh-form .err").count() else ""
    ok("1" in w and "ماتبعتش" in w, "other repo: the warning says how many edits would be lost: " + w)
    form = pg.locator("#gh-form").count() == 1
    ok(form and pg.input_value("#gh-repo") == "Someone/other-data" and pg.input_value("#gh-token") == "good-token", "other repo: the form keeps what was typed")
    ok(json.loads(pg.evaluate("localStorage.getItem('gh-cfg')"))["repo"] == "MalekAhmed01/daftar-malek-data", "other repo: still connected to the old repo")
    if form: pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(1500)
    ok(json.loads(pg.evaluate("localStorage.getItem('gh-cfg')"))["repo"] == "Someone/other-data" and ids(pg) == [], "other repo: the second press switches and clears the queue")

# disconnect: the confirmation says how many edits would be lost
with page() as pg:
    queue_one(pg)
    pg.click("#gh-forget"); pg.wait_for_timeout(150)
    t = pg.inner_text("#gh-forget")
    ok("1" in t and "ماتبعتش" in t, "disconnect: the confirmation counts the unsent edits: " + t)
    ok(ids(pg) == ["zz1"] and pg.evaluate("!!localStorage.getItem('gh-cfg')"), "disconnect: nothing is deleted on the first press")
    pg.click("#gh-forget"); pg.wait_for_timeout(600)
    ok(pg.evaluate("!localStorage.getItem('gh-cfg')") and ids(pg) == [], "disconnect: the second press disconnects")
with page() as pg:
    pg.evaluate("ghConnectView('')"); pg.wait_for_timeout(150)
    pg.click("#gh-forget"); pg.wait_for_timeout(150)
    ok(pg.inner_text("#gh-forget") == "متأكد؟ اضغط تاني", "disconnect with nothing waiting: the plain confirmation")

# 7.3 the connect check has a timeout too: a GitHub that never answers does not leave the button on «بيتأكد…»
with page() as pg:
    pg.evaluate("ghConnectView('')"); pg.wait_for_timeout(150)
    pg.gh.fail(method="GET", path="/repos/[^/]+/[^/]+$", times=1, hang=True)
    pg.fill("#gh-token", "good-token"); pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(500)
    ok(pg.inner_text("#gh-form button[type=submit]") == "بيتأكد…", "connect: the check is running")
    pg.clock.fast_forward(21000); pg.wait_for_timeout(300)
    ok("GitHub مش بيرد" in pg.inner_text("#gh-form") and pg.is_enabled("#gh-form button[type=submit]"), "connect: after 20 s without an answer the form is back with a message")
done()
