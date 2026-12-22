import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
import testclock
# GitHub store, the normal sync paths on the standard harness (review 6.2): conflict + replay, offline queue and reopen,
# a new key, a file made by another device (422 with no sha), and a data file over 1 MB (the /git/blobs path).
T = testclock.today().isoformat()
TASK = {"title": "تاسك تجربة", "area": "work", "kind": "", "pri": "", "client": "", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
ADD = "([id,d])=>{db.collection('tasks').doc(id).set(d)}"
pill = lambda pg: pg.inner_text("#sync-t")
commits = lambda pg: len([c for c in pg.gh.commits if c[0] == "data/tasks.json"])
def until(pg, cond, ms=20000):   # a 1 MB file takes a while on a busy machine: wait for the result, not a fixed time
    for _ in range(ms // 200):
        if cond(): return
        pg.wait_for_timeout(200)

with page() as pg:
    # one edit, one commit, on the trial branch
    c0 = commits(pg)
    pg.fill("#qa-title", "تاسك من الواجهة"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(1800)
    tt = pg.gh.load_json("tasks")
    ok(any(v["title"] == "تاسك من الواجهة" for v in tt.values()) and commits(pg) - c0 == 1, "quick add reaches GitHub in one commit")

    # conflict: another device adds a task and edits one; this tab (stale sha) edits another field of the same task
    tt["zz-ext"] = dict(TASK, title="من جهاز تاني"); tt["d1018-3"]["notes"] = "نوت من جهاز تاني"
    pg.gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "other device")
    n409 = len([1 for l in pg.gh.log if l[2] == 409])
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(2500)
    tt = pg.gh.load_json("tasks")
    ok(len([1 for l in pg.gh.log if l[2] == 409]) == n409 + 1, "conflict: the stale sha was refused with 409")
    ok("zz-ext" in tt and tt["d1018-3"]["status"] == "done" and tt["d1018-3"]["notes"] == "نوت من جهاز تاني", "conflict: the other device's changes and our tick are all kept")
    ok(pg.evaluate("tasks.some(t=>t.id==='zz-ext')"), "conflict: the screen shows the merged file")

    # a remote delete wins over nothing of ours; our delete is replayed over a remote edit
    del tt["zz-ext"]; pg.gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "other device")
    pg.evaluate(ADD, ["zz-mine", dict(TASK, title="بتاعي")]); pg.wait_for_timeout(2500)
    tt = pg.gh.load_json("tasks")
    ok("zz-ext" not in tt and "zz-mine" in tt, "conflict: a task deleted on the other device stays deleted, ours is added")
    tt["zz-mine"]["notes"] = "اتعدل هناك"; pg.gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "other device")
    pg.evaluate("db.collection('tasks').doc('zz-mine').delete()"); pg.wait_for_timeout(2500)
    ok("zz-mine" not in pg.gh.load_json("tasks"), "conflict: our delete is replayed on top of the other device's edit")

    # offline: edits queue in this browser, survive a reload, and are sent in one commit when the network is back
    pg.gh.offline = True
    pg.evaluate(ADD, ["zz-off1", dict(TASK, title="أوفلاين ١")]); pg.evaluate(ADD, ["zz-off2", dict(TASK, title="أوفلاين ٢")]); pg.wait_for_timeout(1200)
    ok("مش متصل" in pill(pg), "offline: the pill says not connected: " + pill(pg))
    ok(pg.evaluate("(JSON.parse(localStorage.getItem('test:gh-pending')).tasks||[]).length") == 2, "offline: both edits are kept in the browser")
    pg.reload(); pg.wait_for_timeout(1200)
    ok(pg.evaluate("tasks.filter(t=>t.id.startsWith('zz-off')).length") == 2, "offline reopen: the notebook opens from the saved copy with the edits")
    c0 = commits(pg); pg.gh.offline = False
    pg.reload(); pg.wait_for_timeout(2500)
    tt = pg.gh.load_json("tasks")
    ok("zz-off1" in tt and "zz-off2" in tt and commits(pg) - c0 == 1, f"back online: both edits are sent in one commit ({commits(pg) - c0})")
    ok(pg.evaluate("(JSON.parse(localStorage.getItem('test:gh-pending')||'{}').tasks||[]).length") == 0 and "اتحفظ" in pill(pg), "back online: nothing waiting, pill says saved")

    # a file this tab thinks is new was created by another device: PUT with no sha is 422, then merged
    pg.evaluate("db.collection('zzshared').doc('mine').set({v:1})")
    pg.gh.put_text("data/zzshared.json", json.dumps({"theirs": {"v": 2}}), "other device")
    pg.wait_for_timeout(2500)
    ok(pg.gh.load_json("zzshared") == {"theirs": {"v": 2}, "mine": {"v": 1}}, "file created elsewhere first: both sides are kept: " + json.dumps(pg.gh.load_json("zzshared")))

    # the key is rotated: edits wait, the connect screen takes the new key, the edits are sent
    pg.gh.token = "rotated"
    pg.evaluate(ADD, ["zz-key", dict(TASK, title="والمفتاح بايظ")]); pg.wait_for_timeout(1500)
    ok("المفتاح مش شغال" in pill(pg) and "zz-key" not in pg.gh.load_json("tasks"), "rotated key: the pill says so and nothing is written")
    pg.click("#sync"); pg.wait_for_timeout(200)
    pg.fill("#gh-token", "rotated"); pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(2500)
    ok("zz-key" in pg.gh.load_json("tasks"), "new key: the edit made with the dead key is sent")
    ok(json.loads(pg.evaluate("localStorage.getItem('gh-cfg')"))["token"] == "rotated", "new key is stored")

# a data file over 1 MB comes without inline content and is read through /git/blobs
with page() as pg:
    big = {"n%d" % i: {"text": "س" * 600, "at": i} for i in range(1200)}
    pg.gh.put_text("data/zzbig.json", json.dumps(big, ensure_ascii=False), "seed")
    ok(len(pg.gh.files["data/zzbig.json"].encode()) > 1000000, "the fixture file is over 1 MB")
    pg.evaluate("window.__n=-1;db.collection('zzbig').onSnapshot(s=>{window.__n=s.docs.length});0")   # ;0 so evaluate does not call the returned unsubscribe function
    until(pg, lambda: pg.evaluate("window.__n") >= 0)
    ok(pg.gh.count("GET", "/git/blobs/") == 1, "large file: read through /git/blobs")
    ok(pg.evaluate("window.__n") == 1200, "large file: every document arrives: " + str(pg.evaluate("window.__n")))
    pg.evaluate("db.collection('zzbig').doc('n0').update({text:'قصير'})"); until(pg, lambda: pg.gh.load_json("zzbig")["n0"]["text"] == "قصير")
    b = pg.gh.load_json("zzbig")
    ok(len(b) == 1200 and b["n0"]["text"] == "قصير", "large file: an edit is saved without losing the rest")
done()
