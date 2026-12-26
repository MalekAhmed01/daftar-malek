# 25 Dec 2026 (#45): what the reviews of the daily sheet in accounts found in saving and reading. Each part went wrong before its fix.
from daysheet_kit import *

def signed_in_again(ctx):
    """the session is over (the password was changed elsewhere); the page opens from its offline copy, then the user signs in"""
    sb.put(A, "tasks", "t1", T("قديم")); pg = start(ctx); pg.wait_for_timeout(400); pg.close(); sb.put(A, "tasks", "t1", T("جديد من اللابتوب")); sb.put(A, "tasks", "t2", T("اتضاف من اللابتوب")); sb.refresh.clear(); sb.access.clear()
    pg = open_page(ctx); pg.wait_for_selector("#bt-login"); pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go")
    ok(until(pg, lambda: sorted(pg.evaluate("tasks.map(t=>t.title)")) == ["اتضاف من اللابتوب", "جديد من اللابتوب"], 6000), "it shows what is on the server: %s" % pg.evaluate("tasks.map(t=>t.title)")); ok(until(pg, lambda: pg.evaluate("Object.values(db.files).every(f=>f.fresh)")) and "سجّل" not in pill(pg), "every section was read, and the pill does not ask to sign in: " + pill(pg))

def sent_long_ago(ctx):
    """a page closed in the middle of a save (written, still in the waiting list), opened again after more than a week"""
    sb.put(A, "tasks", "t1", T("الأصل")); pg = start(ctx); pg.evaluate("""()=>{const at=Date.now()-8*864e5,k=at.toString(36)+"_000abcdef";localStorage.setItem(db.sk+":tasks",JSON.stringify({[k]:at}));db.pending={};localStorage.setItem(db.pk,JSON.stringify({tasks:[{t:"update",id:"t1",d:{title:"من 8 أيام"},k}]}))}""")
    sb.put(A, "tasks", "t1", T("الأحدث")); pg.close(); pg = open_page(ctx); until(pg, lambda: pg.evaluate("typeof db!=='undefined'&&!!db&&tasks.length===1")); pg.wait_for_timeout(1200); idle(pg); ok(row("t1")["title"] == "الأحدث", "it is not sent again over a newer one: " + row("t1")["title"])

def long_history(ctx):
    """a file with more history than the import takes: the notebook itself comes first"""
    d = {"events-2026-12-abc": {f"e_{i}": {"id": f"e_{i}", "type": "created", "ts": i, "text": "x" * 1000} for i in range(5100)}, "notes": {"n1": {"text": "نوت", "createdAt": 1}}, "tasks": {"k1": T("مهمة")}}; f = "beta_imp_history.json"; open(f, "w", encoding="utf8").write(json.dumps({"data": d}))
    pg = start(ctx); pg.evaluate("db.collection(evShard()).doc('e0').set({id:'e0'})"); idle(pg); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); n = len(sb.reqs); pg.set_input_files("#bt-imp", f); until(pg, lambda: "اتضافوا" in pg.inner_text("#bt-ae"), 25000); idle(pg); pg.wait_for_timeout(500); os.remove(f)
    ok(not [q for m, _, q in sb.reqs[n:] if m == "GET" and "col=eq.events-" in q], "and the history is not read back")
    ok(row("k1") is not None and row("n1", "notes") is not None and len(events()) == 5101, f"tasks, notes and all of the history come back: {len(events())} events; {pg.inner_text('#bt-ae')}")

def small_reads(ctx):
    eventlog(); closed_days(); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); dev = pg.evaluate("evDev()"); col = pg.evaluate("evShard()")
    for i in range(30): sb.put(A, col, f"old{i}", {"id": f"old{i}", "type": "created", "task": "x"})
    pg.evaluate("evStarted(tasks[0])"); ok(until(pg, lambda: any(e["type"] == "started" for e in events())), "an event is saved"); r = [q for m, _, q in sb.reqs if m == "GET" and "col=eq.events-" in q and "id=in" not in q]; ok(r == [], f"without reading the month's history first: {len(r)} reads")

def old_tab_switch(ctx):
    """what waits from the switch and the morning cards is not in the lists an older tab reads"""
    sb.drop(A, "config", "eventlog"); pg = start(ctx); sb.offline = True; press(pg); until(pg, lambda: "eventlog" in pg.evaluate("JSON.stringify(sbLS.get(db.nk)||'')")); LISTS = "JSON.stringify([db.pk,db.xk].map(k=>sbLS.get(k)))"; ok("eventlog" not in pg.evaluate(LISTS), "the switch: " + pg.evaluate(LISTS)[:120])
    pg.evaluate("db.collection('daysheet').doc('%s').update({dayAsked:true})" % day(1)); ok(day(1) not in pg.evaluate(LISTS), "an answer on a morning card"); sb.offline = False

def login_again(ctx):
    eventlog(); closed_days(); late(n=4); pg = start(ctx); pg.evaluate("evAutoLog()"); until(pg, lambda: len(events()) == 3); idle(pg); n = len(events())
    pg.evaluate("()=>{const old=Date.now()-9*864e5;localStorage.setItem(db.sk+':events-2020-01-zzz',JSON.stringify({a:old}))}")
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.click('[data-bt="logout"]'); pg.wait_for_selector("#bt-login"); login(pg, "sara@example.com", "pass-a-123"); pg.evaluate("evAutoLog()"); pg.wait_for_timeout(3500); idle(pg)
    ok(n == 3 and len(events()) == 3, f"after logging out and in, the same late days are not written again: {n} then {len(events())}"); ok(not pg.evaluate("Object.keys(localStorage).some(k=>k.endsWith('events-2020-01-zzz'))"), "and old lists of sent edits are cleared")

def clock_back(ctx):
    """no network, the clock is put back, the page is opened again, the same task is edited again"""
    sb.put(A, "tasks", "t1", T("الأصل")); pg = start(ctx); sb.offline = True; pg.evaluate("db.collection('moneymonths').doc('2026-12').patch({jobs:[]},{jobs:'rows'},{jobs:[]})"); upd(pg, "t1", {"title": "الأول"}); pg.close()
    pg = open_page(ctx); pg.clock.set_system_time(testclock.noon().timestamp() - 3600); until(pg, lambda: pg.evaluate("typeof db!=='undefined'&&!!db&&tasks.length===1")); upd(pg, "t1", {"title": "التاني"}); pg.wait_for_timeout(300); sb.offline = False; pg.evaluate("db.resume()")
    ok(until(pg, lambda: row("t1")["title"] != "الأصل") and idle(pg) and row("t1")["title"] == "التاني", "the newer title wins: " + row("t1")["title"])

def shown_again(ctx):
    pg = start(ctx); sb.offline = True; put(pg, "o1", T("من غير نت")); pg.wait_for_timeout(9000); sb.offline = False; pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); ok(until(pg, lambda: row("o1"), 2500), "the page is shown again: what waits is sent at once")

def two_reads(ctx):
    """two reads of one section at the same time: the older answer comes last"""
    late(n=2); pg = start(ctx); pg.evaluate("()=>{const o=db.rowsByIds.bind(db);let n=0;db.rowsByIds=async(...a)=>{const r=await o(...a);if(!n++)await new Promise(k=>{window.go=k});return r}}")
    sb.put(A, "tasks", "t1", {**row("t1"), "title": "قديم"}); pg.evaluate("()=>{window.p1=db.fetchNew('tasks')}"); until(pg, lambda: pg.evaluate("!!window.go")); sb.put(A, "tasks", "t1", {**row("t1"), "title": "جديد", "status": "done"}); pg.evaluate("db.current(['tasks'])"); pg.evaluate("go()"); pg.evaluate("p1")
    ok(pg.evaluate("db.files.tasks.docs.t1.title") == "جديد", "the newer one stays: " + pg.evaluate("db.files.tasks.docs.t1.title"))

run_parts((signed_in_again, sent_long_ago, long_history, small_reads, old_tab_switch, login_again, clock_back, shown_again, two_reads))
