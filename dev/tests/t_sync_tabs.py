import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, SITE
import testclock
# GitHub store: two tabs of the notebook share one unsent queue in localStorage and must not overwrite each other (review 3.3).
T = testclock.today().isoformat()
ADD = "([id,title,day])=>{db.collection('tasks').doc(id).set({title,area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:day,createdAt:1,doneAt:null,doneDate:null})}"
ids = lambda pg: pg.evaluate("(JSON.parse(localStorage.getItem('test:gh-pending')||'{}').tasks||[]).map(o=>o.id)")

with page() as a:
    b = a.context.new_page(); b.errs = []; b.on("pageerror", lambda e: b.errs.append(str(e)))
    b.goto(SITE); b.wait_for_timeout(1200)
    ok(b.evaluate("tasks.length") == a.evaluate("tasks.length") > 5, "two tabs are open on the same notebook")
    a.gh.offline = True
    a.evaluate(ADD, ["zzA", "من التاب الأول", T]); a.wait_for_timeout(200)
    b.evaluate(ADD, ["zzB", "من التاب التاني", T]); b.wait_for_timeout(200)
    ok(sorted(ids(a)) == ["zzA", "zzB"], "offline: the stored queue holds the edits of both tabs: " + str(ids(a)))
    ok(b.evaluate("tasks.some(t=>t.id==='zzA')") and a.evaluate("tasks.some(t=>t.id==='zzB')"), "each tab shows the other tab's edit")
    a.evaluate(ADD, ["zzA2", "تاني من الأول", T]); a.wait_for_timeout(200)
    ok(sorted(ids(b)) == ["zzA", "zzA2", "zzB"], "a later edit keeps the others: " + str(ids(b)))

    # the offline copy: a file only one tab has open is not dropped when the other tab saves
    a.evaluate("db.collection('zzonly').doc('x').set({v:1})"); a.wait_for_timeout(200)
    b.evaluate(ADD, ["zzB2", "تاني من التاني", T]); b.wait_for_timeout(200)
    ok(b.evaluate("!!(JSON.parse(localStorage.getItem('test:gh-cache')||'{}').zzonly)"), "the offline copy keeps a file that only the other tab has open")

    # the phone kills both tabs; the next open sends everything
    a.evaluate("location.href='about:blank'"); b.close(); a.wait_for_timeout(200)
    a.gh.offline = False
    a.goto(SITE); a.wait_for_timeout(2500)
    tt = a.gh.load_json("tasks")
    ok(all(k in tt for k in ["zzA", "zzB", "zzA2", "zzB2"]), "after reopening, the edits of both tabs reach GitHub: " + str([k for k in tt if k.startswith("zz")]))
    ok(ids(a) == [], "nothing left waiting")
    ok(b.errs == [], "no script errors in the second tab " + str(b.errs))

# both tabs alive and online: the edit of one tab is sent once, not once per tab
with page() as a:
    b = a.context.new_page(); b.goto(SITE); b.wait_for_timeout(1200)
    c0 = len([c for c in a.gh.commits if c[0] == "data/tasks.json"])
    a.evaluate(ADD, ["zzC", "مرة واحدة", T]); a.wait_for_timeout(1500)
    b.clock.fast_forward(6000); b.wait_for_timeout(800)
    n = len([c for c in a.gh.commits if c[0] == "data/tasks.json"]) - c0
    ok("zzC" in a.gh.load_json("tasks") and n == 1, f"online, two tabs: one edit makes one commit ({n})")
    ok(b.evaluate("(db.pending.tasks||[]).length") == 0, "the second tab dropped the edit once the first tab sent it")

# one tab sends the other tab's edit: the first tab must not send it again later, over a newer edit made since
with page() as a:
    b = a.context.new_page(); b.goto(SITE); b.wait_for_timeout(1200)
    a.evaluate("db.flushSoon=()=>{}")      # tab A does not get round to sending
    a.evaluate(ADD, ["zzD", "من التاب الأول", T]); a.wait_for_timeout(300)
    b.evaluate("db.collection('tasks').doc('zzD').update({title:'اتعدل في التاب التاني'})"); b.wait_for_timeout(1800)
    ok(a.gh.load_json("tasks").get("zzD", {}).get("title") == "اتعدل في التاب التاني", "tab B sent tab A's task with its own newer edit")
    ok(a.evaluate("(db.pending.tasks||[]).length") == 0, "tab A knows its edit was sent by tab B: " + str(a.evaluate("(db.pending.tasks||[]).map(o=>o.id)")))
    a.evaluate("delete db.flushSoon;db.flush('tasks')"); a.wait_for_timeout(1500)
    ok(a.gh.load_json("tasks").get("zzD", {}).get("title") == "اتعدل في التاب التاني", "tab A does not send its old edit again over the newer one: " + str(a.gh.load_json("tasks").get("zzD", {}).get("title")))
# tab A still has the old, dead key; tab B was reconnected with a new one. tab B sends tab A's edits once,
# and the two tabs must not then hand the same edit back and forth (one commit every 5 s, forever)
with page() as a:
    b = a.context.new_page(); b.goto(SITE); b.wait_for_timeout(1200)
    a.gh.token = "new-token"
    b.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'new-token'}))"); b.reload(); b.wait_for_timeout(1500)
    # 22 Dec: a tab now takes a new key saved in another tab (review of the port); to keep testing a tab whose key is dead
    # next to a working one, tab A goes back to the old key in memory only
    ok(a.evaluate("db.cfg.token") == "new-token", "a new key saved in another tab is taken here too, without a reload")
    a.evaluate("db.cfg.token='old-dead-key'")
    a.evaluate(ADD, ["zzE1", "بالمفتاح القديم", T]); a.wait_for_timeout(1500)
    ok(a.evaluate("db.authBad") and not b.evaluate("db.authBad"), "tab A's key is dead, tab B's works")
    a.evaluate(ADD, ["zzE2", "تاني بالمفتاح القديم", T]); a.wait_for_timeout(500)
    tc = lambda: len([c for c in a.gh.commits if c[0] == "data/tasks.json"])
    n = []
    for i in range(12):
        b.clock.fast_forward(6000); b.wait_for_timeout(500); n.append(tc())
    tt = a.gh.load_json("tasks")
    ok("zzE1" in tt and "zzE2" in tt, "tab B sent both edits of the tab with the dead key")
    ok(n[-1] == n[3], f"after that no more commits (commits per 6 s round: {n})")
done()
