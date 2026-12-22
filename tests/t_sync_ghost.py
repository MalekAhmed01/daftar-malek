import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done
import testclock
# GitHub store: update on a document that is gone must not create a half-empty "ghost" document (review 3.1).
T = testclock.today().isoformat()

with page(news=None) as pg:   # news=None: no config/app yet (check 4 needs it missing)
    # 1. another device deleted the task; this tab (stale) ticks it: 409, re-read, replay
    tt = pg.gh.load_json("tasks"); ok("d1018-3" in tt and pg.locator('[data-toggle="d1018-3"]').count() == 1, "fixture task d1018-3 is on screen")
    del tt["d1018-3"]; pg.gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "other device")
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(2500)
    ok(pg.gh.count("PUT", "data/tasks.json") >= 1, "the tick was sent")
    ok("d1018-3" not in pg.gh.load_json("tasks"), "replay: the deleted task is not written back as a ghost: " + json.dumps(pg.gh.load_json("tasks").get("d1018-3"), ensure_ascii=False))
    ok(pg.locator('[data-toggle="d1018-3"]').count() == 0, "replay: the deleted task left the screen")

    # 2. a late update to an id that does not exist on this device
    pg.evaluate("db.collection('tasks').doc('zz-none').update({pri:'red'})")
    pg.evaluate("db.collection('tasks').doc('zz-keep').set({title:'تاسك تجربة',area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:'%s',createdAt:1,doneAt:null,doneDate:null})" % T)
    pg.wait_for_timeout(1800)
    tt = pg.gh.load_json("tasks")
    ok("zz-keep" in tt, "the edit next to it was saved")
    ok("zz-none" not in tt, "update on a missing id creates nothing: " + json.dumps(tt.get("zz-none")))
    ok(pg.evaluate("!tasks.some(t=>t.id==='zz-none')"), "and nothing on screen")

    # 3. update on an existing document still merges
    pg.evaluate("db.collection('tasks').doc('zz-keep').update({pri:'red'})"); pg.wait_for_timeout(1800)
    k = pg.gh.load_json("tasks")["zz-keep"]
    ok(k["pri"] == "red" and k["title"] == "تاسك تجربة", "update on an existing document merges")

    # 4. settings docs are first written with update (config/app): that must keep working
    ok("app" not in pg.gh.load_json("config"), "config/app does not exist yet")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200)
    pg.fill("#app-name-in", "دفتر تجربة"); pg.dispatch_event("#app-name-in", "change"); pg.wait_for_timeout(1800)
    ok(pg.gh.load_json("config").get("app", {}).get("name") == "دفتر تجربة", "the first save of a settings doc still creates it")

# 5. offline: create then update, reopen, replay keeps both
with page() as pg:
    pg.gh.offline = True
    pg.evaluate("db.collection('tasks').doc('zz-new').set({title:'تاسك جديد',area:'work',kind:'',pri:'',client:'',due:'',notes:'',status:'open',planDate:'%s',createdAt:1,doneAt:null,doneDate:null})" % T)
    pg.evaluate("db.collection('tasks').doc('zz-new').update({pri:'red'})"); pg.wait_for_timeout(900)
    pg.gh.offline = False; pg.reload(); pg.wait_for_timeout(2000)
    n = pg.gh.load_json("tasks").get("zz-new", {})
    ok(n.get("title") == "تاسك جديد" and n.get("pri") == "red", "offline create + update are both replayed: " + json.dumps(n, ensure_ascii=False))
done()
