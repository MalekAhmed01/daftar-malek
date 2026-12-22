# 12 Dec 2026, review 7.10, 3.10, 4.1: how the beta store talks to the server.
#  7.10 when the re-read before a write fails, nothing is written (it used to send the whole local copy over another device's edit)
#  3.10 deletes go out in chunks of 50 with encoded ids
#  4.1  the minute poll does nothing in a hidden tab, and asks only for id + updated_at: data comes down for changed rows only
import re
from urllib.parse import parse_qs
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
TODAY = testclock.today().isoformat()
T = lambda title, **k: {"title": title, "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1, "notes": "", **k}
sb.put(A, "tasks", "t-shared", T("تاسك مشترك")); sb.put(A, "tasks", "t-same", T("تاسك ثابت")); sb.put(A, "tasks", "t-away", T("تاسك هيتمسح"))
for i in range(120): sb.put(A, "notes", "nd%03d" % i, {"text": "نوت %d" % i, "createdAt": i})
gets = lambda n0: [parse_qs(q) for m, path, q in sb.reqs[n0:] if m == "GET" and path == "/rest/v1/docs"]

with sync_playwright() as p:
    b, ctx = context(p); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    ok("تاسك مشترك" in pg.inner_text("#view"), "setup: the seeded task is on screen")

    # ---------- 4.1 a poll with nothing new downloads no data
    n0 = len(sb.reqs); pg.evaluate("db.poll()"); pg.wait_for_timeout(300)
    g = gets(n0)
    ok(len(g) >= 3 and all("data" not in x["select"][0].split(",") for x in g), "poll, nothing changed: no row data is downloaded (%d light requests)" % len(g))
    # another device changes one task, adds one and deletes one: only those come down
    sb.put(A, "tasks", "t-shared", T("تاسك مشترك اتعدّل")); sb.put(A, "tasks", "t-new", T("تاسك من الموبايل")); sb.drop(A, "tasks", "t-away")
    n0 = len(sb.reqs); pg.evaluate("db.poll()"); pg.wait_for_timeout(400)
    v = pg.inner_text("#view")
    ok("تاسك مشترك اتعدّل" in v and "تاسك من الموبايل" in v and "تاسك هيتمسح" not in v and "تاسك ثابت" in v, "poll: the other device's edit, new task and delete show on screen")
    full = [x for x in gets(n0) if "data" in x["select"][0].split(",")]
    ids = sorted(re.findall(r'"([^"]*)"', full[0]["id"][0])) if len(full) == 1 and "id" in full[0] else None
    ok(ids == ["t-new", "t-shared"], "poll: data is downloaded for the two changed rows only: %s" % ids)
    pg.reload(); loaded(pg)
    v = pg.inner_text("#view")
    ok("تاسك مشترك اتعدّل" in v and "تاسك من الموبايل" in v and "تاسك هيتمسح" not in v, "the polled changes are in the offline copy too (still there after a reload)")

    # ---------- 4.1 the minute timer: nothing in a hidden tab, a poll in a visible one
    pg.evaluate("Object.defineProperty(document,'hidden',{get:()=>true,configurable:true});Object.defineProperty(document,'visibilityState',{get:()=>'hidden',configurable:true})")
    n0 = len(sb.reqs); pg.clock.fast_forward(61000); pg.wait_for_timeout(500)
    ok(len(gets(n0)) == 0, "hidden tab: the minute poll asks the server nothing (%d requests)" % len(gets(n0)))
    pg.evaluate("delete document.hidden;delete document.visibilityState")
    n0 = len(sb.reqs); pg.clock.fast_forward(61000); pg.wait_for_timeout(500)
    ok(len(gets(n0)) >= 3, "visible tab: the minute poll still runs (%d requests)" % len(gets(n0)))

    # ---------- 7.10 the re-read before a write fails while another device has edited the row
    sb.put(A, "tasks", "t-shared", T("تاسك مشترك اتعدّل", notes="من الموبايل"))
    sb.fail_rebase = True
    pg.evaluate("db.collection('tasks').doc('t-shared').update({pri:'red'})"); pg.wait_for_timeout(1800)
    row = sb.rows_of(A, "tasks")["t-shared"]
    ok(row.get("notes") == "من الموبايل" and row.get("pri") == "blue", "re-read fails: nothing is written over the other device's edit: " + str({k: row.get(k) for k in ("notes", "pri")}))
    ok("مش متصل" in pg.inner_text("#sync"), "re-read fails: the pill says not connected (it used to say saved)")
    sb.fail_rebase = False
    for _ in range(40):
        if sb.rows_of(A, "tasks")["t-shared"].get("pri") == "red": break
        pg.wait_for_timeout(250)
    row = sb.rows_of(A, "tasks")["t-shared"]
    ok(row.get("notes") == "من الموبايل" and row.get("pri") == "red", "server back: the edit is retried on top of the other device's change: " + str({k: row.get(k) for k in ("notes", "pri")}))
    loaded(pg)

    # ---------- 4.1 a task written by this tab and then deleted on another device: the next poll drops it
    add_task(pg, "تاسك هيتمسح من الموبايل")
    zid = [i for i, v in sb.rows_of(A, "tasks").items() if v.get("title") == "تاسك هيتمسح من الموبايل"]
    ok(len(zid) == 1, "setup: the task added here is on the server")
    sb.drop(A, "tasks", zid[0]); pg.evaluate("db.poll()"); pg.wait_for_timeout(800)
    ok("تاسك هيتمسح من الموبايل" not in pg.inner_text("#view"), "poll: a task this tab wrote and another device deleted is gone from the screen")
    ok(not pg.evaluate("id=>id in db.files.tasks.docs || id in ((JSON.parse(localStorage.getItem('sbdb:'+db.uid+':cache'))||{}).tasks||{docs:{}}).docs", zid[0]), "poll: it is gone from the offline copy too")
    loaded(pg)

    # ---------- 3.10 deletes: chunks of 50, ids encoded
    odd = "odd+id&x#y"
    pg.evaluate("id=>db.collection('settings').doc(id).set({a:1})", odd); pg.wait_for_timeout(1500)
    ok(odd in sb.rows_of(A, "settings"), "setup: a row whose id has + & # is saved")
    pg.evaluate("id=>db.collection('settings').doc(id).delete()", odd); pg.wait_for_timeout(1500)
    ok(odd not in sb.rows_of(A, "settings"), "a row whose id has + & # is deleted on the server")
    loaded(pg)
    n0 = len(sb.reqs)
    pg.evaluate("for(let i=0;i<120;i++)db.collection('notes').doc('nd'+String(i).padStart(3,'0')).delete()"); pg.wait_for_timeout(3000)
    sizes = [len(re.findall(r'"([^"]*)"', parse_qs(q)["id"][0])) for m, path, q in sb.reqs[n0:] if m == "DELETE"]
    ok(not sb.rows_of(A, "notes"), "120 deletes: all gone on the server (%d left)" % len(sb.rows_of(A, "notes")))
    ok(sizes == [50, 50, 20], "120 deletes go out as 50 + 50 + 20: %s" % sizes)
    ok("مش متصل" not in pg.inner_text("#sync"), "the pill is not red after the deletes")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
done()
