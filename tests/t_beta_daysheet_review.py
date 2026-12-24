# 25 Dec 2026 (#45): what the review of the daily sheet in accounts found. Each part went wrong before its fix.
import datetime
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def start(ctx, wait=None): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept()); return pg
def day(n): return (testclock.today() - datetime.timedelta(days=n)).isoformat()
def events(): return [v for (u, c, i), v in sb.docs.items() if u == A and c.startswith("events-")]
def eventlog(**k): sb.put(A, "config", "eventlog", {"since": day(10), "reasons": [], "hardDays": {}, "sheetTime": "23:59", **k})
def sheet(n, **k): return {"d": day(n), "status": "open", "energy": 0, "mood": 0, "sum": {"k": "", "why": ""}, "note": "", "dayReason": None, "reasons": {}, "skip": {}, "upd": 1, **k}
def idle(pg): return until(pg, lambda: pg.evaluate("!db.busy()"))
def settings(pg): pg.evaluate("goView('settings')"); pg.wait_for_selector("#ds-on", state="attached")
def closed_days(): [sb.put(A, "daysheet", day(n), sheet(n, status="closed")) for n in (1, 2, 3)]
def late(id="t1", n=9, **k): sb.put(A, "tasks", id, T("متأخرة", planDate=day(n), createdAt=1, **k))
COUNT = "evCount(tasks.find(t=>t.id==='t1'))"
def press(pg): settings(pg); pg.evaluate("document.querySelector('#ds-on').click()")

def off_days(ctx):
    """turned off for a while: those days are not postponements, not even afterwards"""
    eventlog(on=False, offAt=day(6), since=day(30)); late(pp=[day(20)]); pg = start(ctx); press(pg); until(pg, lambda: row("eventlog", "config")["on"] is True)
    ok(pg.evaluate(COUNT) == 1 + 3, f"only the days it was on are counted, the earlier ones too: {pg.evaluate(COUNT)}"); pg.evaluate("evAutoLog()"); idle(pg); pg.wait_for_timeout(500); idle(pg)
    ok({e["wd"] for e in events()} == {day(9), day(8), day(7)}, f"and only they are written: {sorted(e['wd'] for e in events())}")
    ok(pg.evaluate("dsPending()") == [] and pg.evaluate("dsUnclosed()") == [], "no sheet is asked for, or closed, for those days")
    n = pg.evaluate(COUNT); press(pg); press(pg); idle(pg); ok(pg.evaluate(COUNT) == n and row("eventlog", "config")["on"] is True, "off and on again on the same day changes nothing")

def off_elsewhere(ctx):
    """the switch is turned off on another device; this page, open for days, is about to write by itself"""
    eventlog(); sb.put(A, "daysheet", day(4), sheet(4, status="done")); [sb.put(A, "daysheet", day(n), sheet(n, status="closed")) for n in (1, 2, 3)]; pg = start(ctx); until(pg, lambda: pg.evaluate("dsLoaded&&!dsBusy")); pg.wait_for_timeout(3000); idle(pg)
    for n in (2, 3): sb.drop(A, "daysheet", day(n)); pg.evaluate("d=>{delete dsDocs[d]}", day(n))
    late(); pg.evaluate("LS.removeItem('ev-auto')"); pg.evaluate("db.fetchNew('tasks')"); until(pg, lambda: pg.evaluate("tasks.length") == 1); eventlog(on=False, offAt=TODAY); pg.evaluate("Promise.all([dsByItself(),evAutoLog()])"); pg.wait_for_timeout(500); idle(pg)
    ok(row(day(2), "daysheet") is None and row(day(3), "daysheet") is None, "no sheet is made for the old days"); ok(events() == [] and "ea_t1" not in (pg.evaluate("LS.getItem('ev-auto')") or ""), "and no day is marked as written that was not")

def long_history(ctx):
    """a file with more history than the import takes: the notebook itself comes first"""
    d = {"events-2026-12-abc": {f"e_{i}": {"id": f"e_{i}", "type": "created", "ts": i} for i in range(5100)}, "notes": {"n1": {"text": "نوت", "createdAt": 1}}, "tasks": {"k1": T("مهمة")}}; f = "beta_imp_history.json"; open(f, "w", encoding="utf8").write(json.dumps({"data": d}))
    pg = start(ctx); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.set_input_files("#bt-imp", f); until(pg, lambda: "اتضافوا" in pg.inner_text("#bt-ae"), 15000); os.remove(f)
    ok(row("k1") is not None and row("n1", "notes") is not None and len(events()) == 5100, f"tasks, notes and all of the history come back: {len(events())} events; {pg.inner_text('#bt-ae')}")

def odd_days(ctx):
    eventlog(); closed_days(); f = "beta_imp_pp.json"; open(f, "w", encoding="utf8").write(json.dumps({"data": {"tasks": {"bad": T("تالفة", pp=5), "bad2": T("تالفة", pp=["<b>"]), "good": T("سليمة", pp=[day(2)])}}}))
    pg = start(ctx); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.set_input_files("#bt-imp", f); until(pg, lambda: "اتضافوا" in pg.inner_text("#bt-ae")); os.remove(f); ok(set(sb.rows_of(A, "tasks")) == {"good"} and pg.errs == [], f"import: a task whose postponed days are not days is left out: {list(sb.rows_of(A, 'tasks'))} {pg.errs}")

def small_reads(ctx):
    eventlog(); closed_days(); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); dev = pg.evaluate("evDev()"); col = pg.evaluate("evShard()")
    for i in range(30): sb.put(A, col, f"old{i}", {"id": f"old{i}", "type": "created", "task": "x"})
    pg.evaluate("evStarted(tasks[0])"); ok(until(pg, lambda: any(e["type"] == "started" for e in events())), "an event is saved"); r = [q for m, _, q in sb.reqs if m == "GET" and "col=eq.events-" in q and "id=in" not in q]; ok(r == [], f"without reading the month's history first: {len(r)} reads")

def old_tab_switch(ctx):
    """what waits from the switch and the morning cards is not in the lists an older tab reads"""
    sb.drop(A, "config", "eventlog"); pg = start(ctx); sb.offline = True; press(pg); pg.wait_for_timeout(300); LISTS = "JSON.stringify([db.pk,db.xk].map(k=>sbLS.get(k)))"; ok("eventlog" not in pg.evaluate(LISTS), "the switch: " + pg.evaluate(LISTS)[:120])
    pg.evaluate("db.collection('daysheet').doc('%s').update({dayAsked:true})" % day(1)); ok(day(1) not in pg.evaluate(LISTS), "an answer on a morning card"); sb.offline = False

def finish_offline(ctx):
    eventlog(); closed_days(); pg = start(ctx); until(pg, lambda: pg.evaluate("dsLoaded")); ctx.set_offline(True); sb.offline = True; pg.evaluate("dsOpen(evWd())"); pg.click("#dsheet [data-dsset='mood|5']"); pg.click("#dsheet [data-dsfin]"); until(pg, lambda: pg.locator("#dsheet").count() == 0)
    ok(until(pg, lambda: "اتسجّل هنا" in pg.inner_text("#toast"), 2000), "with no network the sheet is not called saved: " + pg.inner_text("#toast")); ctx.set_offline(False); sb.offline = False

def login_again(ctx):
    eventlog(); closed_days(); late(n=4); pg = start(ctx); pg.evaluate("evAutoLog()"); until(pg, lambda: len(events()) == 4); idle(pg); n = len(events())
    pg.evaluate("()=>{const old=Date.now()-9*864e5;localStorage.setItem(db.sk+':events-2020-01-zzz',JSON.stringify({a:old}))}")
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.click('[data-bt="logout"]'); pg.wait_for_selector("#bt-login"); login(pg, "sara@example.com", "pass-a-123"); pg.evaluate("evAutoLog()"); pg.wait_for_timeout(3500); idle(pg)
    ok(n == 4 and len(events()) == 4, f"after logging out and in, the same late days are not written again: {n} then {len(events())}"); ok(not pg.evaluate("Object.keys(localStorage).some(k=>k.endsWith('events-2020-01-zzz'))"), "and old lists of sent edits are cleared")

def clock_back(ctx):
    """no network, the clock is put back, the page is opened again, the same task is edited again"""
    sb.put(A, "tasks", "t1", T("الأصل")); pg = start(ctx); sb.offline = True; pg.evaluate("db.collection('moneymonths').doc('2026-12').patch({jobs:[]},{jobs:'rows'},{jobs:[]})"); upd(pg, "t1", {"title": "الأول"}); pg.close()
    pg = open_page(ctx); pg.clock.set_system_time(testclock.noon().timestamp() - 3600); until(pg, lambda: pg.evaluate("typeof db!=='undefined'&&!!db&&tasks.length===1")); upd(pg, "t1", {"title": "التاني"}); pg.wait_for_timeout(300); sb.offline = False; pg.evaluate("db.resume()")
    ok(until(pg, lambda: row("t1")["title"] != "الأصل") and idle(pg) and row("t1")["title"] == "التاني", "the newer title wins: " + row("t1")["title"])

def parked_while_off(ctx):
    eventlog(on=False, offAt=TODAY); sb.put(A, "tasks", "t1", T("مركونة", planDate="", park={"at": 1, "why": ""})); pg = start(ctx); pg.evaluate("write('t1',{planDate:today()})"); idle(pg); ok(row("t1")["park"] is None and row("t1")["planDate"] == TODAY, "a parked task that gets a day while the sheet is off is no longer parked")

def dead_window(ctx):
    eventlog(); closed_days(); late(n=4); pg = start(ctx); pg.evaluate("LS.removeItem('ev-sheets');evCheckSheet()"); ok(until(pg, lambda: pg.locator("#ev-sheet").count() == 1), "setup: the decision window is open"); sb.drop(A, "tasks", "t1"); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("tasks.length") == 0)
    pg.click('#ev-sheet [data-evd="park"]'); ok(until(pg, lambda: pg.locator("#ev-sheet").count() == 0, 1500), "its task was deleted on another device: a tap closes the window")

def shown_again(ctx):
    pg = start(ctx); sb.offline = True; put(pg, "o1", T("من غير نت")); pg.wait_for_timeout(9000); sb.offline = False; pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); ok(until(pg, lambda: row("o1"), 2500), "the page is shown again: what waits is sent at once")

def two_reads(ctx):
    """two reads of one section at the same time: the older answer comes last"""
    late(n=2); pg = start(ctx); pg.evaluate("()=>{const o=db.rowsByIds.bind(db);let n=0;db.rowsByIds=async(...a)=>{const r=await o(...a);if(!n++)await new Promise(k=>{window.go=k});return r}}")
    sb.put(A, "tasks", "t1", {**row("t1"), "title": "قديم"}); pg.evaluate("()=>{window.p1=db.fetchNew('tasks')}"); until(pg, lambda: pg.evaluate("!!window.go")); sb.put(A, "tasks", "t1", {**row("t1"), "title": "جديد", "status": "done"}); pg.evaluate("db.current(['tasks'])"); pg.evaluate("go()"); pg.evaluate("p1")
    ok(pg.evaluate("db.files.tasks.docs.t1.title") == "جديد", "the newer one stays: " + pg.evaluate("db.files.tasks.docs.t1.title"))

def before_loaded(ctx):
    eventlog(); sb.hold = lambda m, p, q: m == "GET" and "col=eq.config" in q; pg = open_page(ctx); pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go"); until(pg, lambda: sb.held); pg.wait_for_timeout(300); settings(pg)
    ok(pg.is_disabled("#ds-on"), "before the settings have arrived the switch cannot be pressed"); sb.release(); ok(until(pg, lambda: pg.is_enabled("#ds-on") and pg.is_checked("#ds-on")), "then it shows what the account has")

def bar_stays(ctx):
    eventlog(sheetTime="10:00"); closed_days(); pg = start(ctx); pg.evaluate("LS.setItem('ds-opened',evWd()+':0')"); until(pg, lambda: pg.evaluate("dsLoaded")); pg.wait_for_timeout(600); pg.evaluate("dsClose()"); ok(until(pg, lambda: pg.locator(".ds-bar:visible").count() == 1), "setup: the bar shows, its hour has passed")
    sb.put(A, "config", "eventlog", {**row("eventlog", "config"), "hardDays": {day(5): True}}); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("!!evCfg.hardDays['%s']" % day(5))); pg.wait_for_timeout(600); ok(pg.locator(".ds-bar:visible").count() == 1, "it stays when another device changes the settings of the sheet")

def full_storage(ctx):
    eventlog(); closed_days(); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); pg.evaluate("()=>{LS.removeItem('ev-dev');window.evId='';const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.endsWith('ev-dev'))throw new Error('full');return s.call(this,k,v)}}")
    pg.evaluate("write('t1',{planDate:plusDays(1)})"); idle(pg); ok(row("t1").get("pp") == [TODAY] and any(e["type"] == "rescheduled" for e in events()), "a browser with no room left: the postponement is still counted and written")

run_parts((off_days, off_elsewhere, long_history, odd_days, small_reads, old_tab_switch, finish_offline, login_again, clock_back, parked_while_off, dead_window, shown_again, two_reads, before_loaded, bar_stays, full_storage))
