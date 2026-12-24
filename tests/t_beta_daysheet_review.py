# 25 Dec 2026 (#45): what the reviews of the daily sheet in accounts found, on the screen and around the switch. Each part went wrong before its fix.
from daysheet_kit import *

def off_days(ctx):
    """turned off for a while: those days are not postponements, not even afterwards"""
    eventlog(on=False, offAt=day(6), since=day(30)); late(pp=[day(20)]); pg = start(ctx); press(pg); until(pg, lambda: row("eventlog", "config")["on"] is True)
    ok(pg.evaluate(COUNT) == 1 + 3, f"only the days it was on are counted, the earlier ones too: {pg.evaluate(COUNT)}"); pg.evaluate("evAutoLog()"); idle(pg); pg.wait_for_timeout(500); idle(pg)
    ok({e["wd"] for e in events()} == {day(9), day(8), day(7)}, f"and only they are written: {sorted(e['wd'] for e in events())}")
    ok(pg.evaluate("dsPending()") == [] and pg.evaluate("dsUnclosed()") == [], "no sheet is asked for, or closed, for those days")
    n = pg.evaluate(COUNT); press(pg); ok(until(pg, lambda: row("eventlog", "config")["on"] is False), "turned off"); press(pg); until(pg, lambda: row("eventlog", "config")["on"] is True); idle(pg); pg.wait_for_timeout(300); ok(pg.evaluate(COUNT) == n and row("eventlog", "config")["on"] is True, "off and on again on the same day changes nothing")

def off_in_the_night(ctx):
    """turned on again at two in the morning: the sheet's day is still the day before, when it was off"""
    eventlog(offs=[[day(4), TODAY]], since=day(30), sheetTime="21:00"); sb.put(A, "daysheet", day(6), sheet(6, status="done")); pg = open_page(ctx); pg.clock.set_system_time(testclock.noon().timestamp() - 10 * 3600); login(pg, "sara@example.com", "pass-a-123"); until(pg, lambda: pg.evaluate("dsLoaded")); pg.evaluate("dsTick()"); pg.wait_for_timeout(800)
    ok(pg.evaluate("evWd()") == day(1) and pg.evaluate("dsPending()") == [] and pg.locator("#dsheet,.ds-bar:visible").count() == 0, f"at 2 am nothing is asked for a day it was off: {pg.evaluate('dsPending()')}")

def two_switches(ctx):
    """the switch was used on another device since this page read the settings"""
    eventlog(since=day(30)); closed_days(); pg = start(ctx); settings(pg); eventlog(since=day(30), on=False, offAt=day(5)); pg.evaluate("document.querySelector('#ds-on').click()"); pg.wait_for_timeout(900); idle(pg)
    ok(row("eventlog", "config")["on"] is False and row("eventlog", "config")["offAt"] == day(5), f"turned off there 5 days ago, turned off here now: the first day stays: {row('eventlog', 'config')}")
    ok(until(pg, lambda: not pg.is_checked("#ds-on") and pg.is_enabled("#ds-on")), "and the switch shows off"); sb.put(A, "config", "eventlog", {**row("eventlog", "config"), "offs": [[day(9), day(8)]]})
    pg.evaluate("document.querySelector('#ds-on').click()"); until(pg, lambda: row("eventlog", "config")["on"] is True); ok(row("eventlog", "config")["offs"] == [[day(9), day(8)], [day(5), TODAY]], f"on again: the other device's days off stay in the list: {row('eventlog', 'config')['offs']}")

def typing_meanwhile(ctx):
    """the server is slow to answer the switch, and the user goes on to type in another box"""
    eventlog(on=False, offAt=TODAY); pg = start(ctx); settings(pg); sb.hold = lambda m, p, q: m == "GET" and "col=eq.config" in q; pg.evaluate("document.querySelector('#ds-on').click()"); until(pg, lambda: sb.held); ok("بيحفظ" in pill(pg), "while it waits the pill says it is saving: " + pill(pg))
    pg.focus("#app-name-in"); sb.release(); ok(until(pg, lambda: row("eventlog", "config")["on"] is True), "turned on"); pg.wait_for_timeout(300); ok(pg.evaluate("document.activeElement.id") == "app-name-in", "the keyboard stays in the box: " + pg.evaluate("document.activeElement.id"))

def off_elsewhere(ctx):
    """the switch is turned off on another device; this page, open for days, is about to write by itself"""
    eventlog(); sb.put(A, "daysheet", day(4), sheet(4, status="done")); [sb.put(A, "daysheet", day(n), sheet(n, status="closed")) for n in (1, 2, 3)]; pg = start(ctx); until(pg, lambda: pg.evaluate("dsLoaded&&!dsBusy")); pg.wait_for_timeout(3000); idle(pg)
    for n in (2, 3): sb.drop(A, "daysheet", day(n)); pg.evaluate("d=>{delete dsDocs[d]}", day(n))
    late(); pg.evaluate("LS.removeItem('ev-auto')"); pg.evaluate("db.fetchNew('tasks')"); until(pg, lambda: pg.evaluate("tasks.length") == 1); eventlog(on=False, offAt=TODAY); pg.evaluate("Promise.all([dsByItself(),evAutoLog()])"); pg.wait_for_timeout(500); idle(pg)
    ok(row(day(2), "daysheet") is None and row(day(3), "daysheet") is None, "no sheet is made for the old days"); ok(events() == [] and "ea_t1" not in (pg.evaluate("LS.getItem('ev-auto')") or ""), "and no day is marked as written that was not")

def odd_days(ctx):
    eventlog(); closed_days(); f = "beta_imp_pp.json"; open(f, "w", encoding="utf8").write(json.dumps({"data": {"tasks": {"bad": T("تالفة", pp=5), "bad2": T("تالفة", pp=["<b>"]), "good": T("سليمة", pp=[day(2)])}}}))
    pg = start(ctx); pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.set_input_files("#bt-imp", f); until(pg, lambda: "اتضافوا" in pg.inner_text("#bt-ae")); os.remove(f); ok(set(sb.rows_of(A, "tasks")) == {"good"} and pg.errs == [], f"import: a task whose postponed days are not days is left out: {list(sb.rows_of(A, 'tasks'))} {pg.errs}")

def finish_offline(ctx):
    eventlog(); closed_days(); pg = start(ctx); until(pg, lambda: pg.evaluate("dsLoaded")); ctx.set_offline(True); sb.offline = True; pg.evaluate("dsOpen(evWd())"); pg.click("#dsheet [data-dsset='mood|5']"); pg.click("#dsheet [data-dsfin]"); until(pg, lambda: pg.locator("#dsheet").count() == 0)
    ok(until(pg, lambda: "اتسجّل هنا" in pg.inner_text("#toast"), 2000), "with no network the sheet is not called saved: " + pg.inner_text("#toast")); ctx.set_offline(False); sb.offline = False

def parked_while_off(ctx):
    eventlog(on=False, offAt=TODAY); sb.put(A, "tasks", "t1", T("مركونة", planDate="", park={"at": 1, "why": ""})); pg = start(ctx); pg.evaluate("write('t1',{planDate:today()})"); idle(pg); ok(row("t1")["park"] is None and row("t1")["planDate"] == TODAY, "a parked task that gets a day while the sheet is off is no longer parked")

def dead_window(ctx):
    eventlog(); closed_days(); late(n=4); pg = start(ctx); pg.evaluate("LS.removeItem('ev-sheets');evCheckSheet()"); ok(until(pg, lambda: pg.locator("#ev-sheet").count() == 1), "setup: the decision window is open"); sb.drop(A, "tasks", "t1"); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("tasks.length") == 0)
    pg.click('#ev-sheet [data-evd="park"]'); ok(until(pg, lambda: pg.locator("#ev-sheet").count() == 0, 1500), "its task was deleted on another device: a tap closes the window")

def before_loaded(ctx):
    eventlog(); sb.hold = lambda m, p, q: m == "GET" and "col=eq.config" in q; pg = open_page(ctx); pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go"); until(pg, lambda: sb.held); pg.wait_for_timeout(300); settings(pg)
    ok(pg.is_disabled("#ds-on"), "before the settings have arrived the switch cannot be pressed"); sb.release(); ok(until(pg, lambda: pg.is_enabled("#ds-on") and pg.is_checked("#ds-on")), "then it shows what the account has")

def bar_stays(ctx):
    eventlog(sheetTime="10:00"); closed_days(); pg = start(ctx); pg.evaluate("LS.setItem('ds-opened',evWd()+':0')"); until(pg, lambda: pg.evaluate("dsLoaded")); pg.wait_for_timeout(600); pg.evaluate("dsClose()"); ok(until(pg, lambda: pg.locator(".ds-bar:visible").count() == 1), "setup: the bar shows, its hour has passed")
    sb.put(A, "config", "eventlog", {**row("eventlog", "config"), "hardDays": {day(5): True}}); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("!!evCfg.hardDays['%s']" % day(5))); pg.wait_for_timeout(600); ok(pg.locator(".ds-bar:visible").count() == 1, "it stays when another device changes the settings of the sheet")

def full_storage(ctx):
    eventlog(); closed_days(); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); pg.evaluate("()=>{LS.removeItem('ev-dev');window.evId='';const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k.endsWith('ev-dev'))throw new Error('full');return s.call(this,k,v)}}")
    pg.evaluate("write('t1',{planDate:plusDays(1)})"); idle(pg); ok(row("t1").get("pp") == [TODAY] and any(e["type"] == "rescheduled" for e in events()), "a browser with no room left: the postponement is still counted and written")

run_parts((off_days, off_in_the_night, two_switches, typing_meanwhile, off_elsewhere, odd_days, finish_offline, parked_while_off, dead_window, before_loaded, bar_stays, full_storage))
