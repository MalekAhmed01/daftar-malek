# 24 Dec 2026 (#45): the daily sheet, the postponement counter and the event history in an account (Supabase). The same tests that run on the
# GitHub store also run on an account (t_dailysheet_supabase, t_eventlog_supabase, t_stale_sheet_supabase); here is what only accounts have:
# the switch, two devices at the same moment, and tabs that still run an older version.
from daysheet_kit import *

def off_for_friends(ctx):
    sb.drop(A, "config", "eventlog"); sb.put(A, "tasks", "t1", T("متأخرة", planDate=day(5), createdAt=1)); pg = start(ctx); pg.wait_for_timeout(3000)
    ok(not pg.evaluate("evOn()") and "اتأجل" not in pg.inner_text("#view") and pg.locator(".ds-bar,#dsheet,#ev-sheet").count() == 0, "a friend's notebook: no counter, no sheet, no bar")
    pg.evaluate("write('t1',{planDate:plusDays(1)})"); idle(pg); ok(events() == [] and row("eventlog", "config") is None, "nothing is recorded, and no setting is written by itself"); ok(len(row("t1").get("pp") or []) == 3, "only the task keeps the days that put it in the line (not those it waited there), for «تحتاج إلى موعد» (#77)")
    settings(pg); ok(not pg.is_checked("#ds-on") and pg.locator("#ds-time").count() == 0, "Settings has the switch, off, and nothing else of the sheet"); ok(pg.errs == [], str(pg.errs))

def switch(ctx):
    sb.drop(A, "config", "eventlog"); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); settings(pg); pg.evaluate("document.querySelector('#ds-on').focus()"); pg.keyboard.press("Space")
    ok(until(pg, lambda: row("eventlog", "config")) and row("eventlog", "config")["on"] is True and row("eventlog", "config")["since"] == TODAY, f"turned on: it counts from today: {row('eventlog', 'config')}")
    ok(pg.is_checked("#ds-on") and pg.locator("#ds-time").count() == 1 and pg.evaluate("document.activeElement.id") == "ds-on", "its other settings show, and the keyboard stays on the switch")
    pg.evaluate("goView('today')"); pg.evaluate("write('t1',{planDate:plusDays(1)})"); ok(until(pg, lambda: any(e["type"] == "rescheduled" for e in events())), "a postponement is recorded: %s" % [e["type"] for e in events()])
    idle(pg); ok(row("t1").get("pp") == [TODAY], "and counted on the task")
    pg.evaluate("dsOpen()"); pg.click("#dsheet [data-dssum=good]"); pg.click("#dsheet [data-dsfin]"); ok(until(pg, lambda: ((row(TODAY, "daysheet") or {}).get("sum") or {}).get("k") == "good") and row(TODAY, "daysheet")["status"] in ("done", "closed"), "the sheet is saved")
    pg.evaluate("dsOpen()"); settings(pg); pg.evaluate("document.querySelector('#ds-on').click()"); ok(until(pg, lambda: row("eventlog", "config")["on"] is False), "turned off")
    ok(pg.locator("#dsheet,.ds-bar,#ds-time").count() == 0 and not pg.evaluate("evOn()"), "the open sheet and its settings are gone"); idle(pg); n = len(events())
    pg.evaluate("write('t1',{planDate:plusDays(2)})"); idle(pg); ok(len(events()) == n and row(TODAY, "daysheet")["sum"]["k"] == "good", "nothing more is recorded, and what was recorded stays")
    sb.put(A, "config", "eventlog", {**row("eventlog", "config"), "since": day(4)}); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("evRow&&evRow.since") == day(4)); pg.evaluate("document.querySelector('#ds-on').click()")
    ok(until(pg, lambda: row("eventlog", "config")["on"] is True) and row("eventlog", "config")["since"] == day(4), "on again: it counts from the first day, as before"); ok(pg.errs == [], str(pg.errs))

def on_from_another_device(ctx):
    """turned on here from an old copy, while another device has had it on for a month"""
    sb.drop(A, "config", "eventlog"); pg = start(ctx); settings(pg); eventlog(on=False, since=day(30), hardDays={day(5): True}); pg.evaluate("document.querySelector('#ds-on').click()")
    ok(until(pg, lambda: row("eventlog", "config")["on"] is True), "turned on"); ok(row("eventlog", "config")["since"] == day(30) and row("eventlog", "config")["hardDays"] == {day(5): True}, f"the other device's first day and data stay: {row('eventlog', 'config')}")

def moved_notebook(ctx):
    """a notebook copied from GitHub has the row without «on»"""
    eventlog(); closed_days(); sb.put(A, "daysheet", day(1), sheet(1, status="done", mood=8, note="سطر امبارح")); sb.put(A, "tasks", "t1", T("متأخرة", planDate=day(2), createdAt=1)); pg = start(ctx)
    ok(until(pg, lambda: "سطر امبارح" in pg.inner_text("body")) and pg.evaluate("evOn()&&evCount(tasks.find(t=>t.id==='t1'))===2"), "the sheet is on: yesterday's note shows, the counter runs")
    settings(pg); ok(pg.is_checked("#ds-on"), "and so is its switch")

def same_moment(ctx):
    eventlog(); closed_days(); sb.put(A, "daysheet", TODAY, sheet(0, sum={"k": "ok", "why": "زحمة"})); one, two = start(ctx), start(device(ctx.browser)); until(one, lambda: one.evaluate("dsLoaded")); until(two, lambda: two.evaluate("dsLoaded"))
    one.evaluate("dsOpen(evWd())"); two.evaluate("dsOpen(evWd())"); sb.hold = WRITES
    one.click("#dsheet [data-dsfeel=upset]"); one.click("#dsheet [data-dscause=sleep]"); two.click("#dsheet [data-dsfeel=tired]"); two.click("#dsheet [data-dscause=client]")
    ok(until(one, lambda: two.evaluate("1") and len(sb.held) >= 2), "setup: both devices are saving the same sheet"); sb.release(); idle(one); idle(two); s = row(TODAY, "daysheet")
    ok(s["feel"] == {"upset": True, "tired": True} and s["why"] == {"sleep": True, "client": True} and s["sum"] == {"k": "ok", "why": "زحمة"}, f"every answer of both is there: {s}")
    one.click("#dsheet [data-dsfin]"); idle(one); two.click("#dsheet [data-dssum=heavy]"); two.click("#dsheet [data-dsx]"); idle(two); ok(row(TODAY, "daysheet")["status"] in ("done", "closed"), "a finished day is not opened again by the other device: " + row(TODAY, "daysheet")["status"])

def made_twice(ctx):
    """both devices make the sheet of a day neither has seen"""
    eventlog(); closed_days(); one, two = start(ctx), start(device(ctx.browser)); sb.hold = WRITES
    for pg in (one, two): pg.evaluate("dsOpen(evWd())")
    one.click("#dsheet [data-dssum=ok]"); two.fill("#ds-note", "من الثاني")
    until(one, lambda: two.evaluate("1") and len(sb.held) >= 2); sb.release(); idle(one); idle(two); s = row(TODAY, "daysheet"); ok(s["sum"]["k"] == "ok" and s["note"] == "من الثاني", f"one row with both answers: {s}")

def by_itself(ctx):
    """closing old days and opening by itself wait for the server"""
    eventlog(sheetTime="00:00"); sb.put(A, "daysheet", day(1), sheet(1, status="closed")); pg = start(ctx); until(pg, lambda: pg.locator("#dsheet").count()); ok(pg.locator("#dsheet").count() == 1, "it opens by itself when it is time")
    pg.evaluate("dsClose()"); idle(pg); sb.offline = True; pg.evaluate("LS.removeItem('ds-opened')"); pg.reload(); pg.wait_for_timeout(1800); ok(pg.locator("#dsheet").count() == 0 and pg.locator(".ds-bar:visible").count() == 1, "with no network only the bar shows")
    for n in (2, 3): sb.put(A, "daysheet", day(n), sheet(n, status="done", mood=7, note="من اللابتوب"))
    ok(pg.evaluate("(db.pending.daysheet||[]).length") == 0, "and nothing is written from the old copy"); sb.offline = False; pg.evaluate("dispatchEvent(new Event('online'))")
    ok(until(pg, lambda: pg.locator("#dsheet").count() == 1, 6000), "the network is back: it opens soon after"); idle(pg); ok(all(row(day(n), "daysheet")["mood"] == 7 and row(day(n), "daysheet")["status"] == "done" for n in (2, 3)), "days filled on the laptop are not closed over")

def older_tab(ctx):
    """a tab of the version before does not know these edits, and would delete the row: it must not find them in the lists it reads"""
    eventlog(); closed_days(); pg = start(ctx); until(pg, lambda: pg.evaluate("dsLoaded")); sb.offline = True; pg.evaluate("dsOpen(evWd())"); pg.click("#dsheet [data-dssum=ok]"); pg.click("#dsheet [data-dsfin]"); pg.wait_for_timeout(900)
    old = json.loads(pg.evaluate("JSON.stringify([db.pk,db.xk].map(k=>sbLS.get(k)))")); known = [o for q in old if q for l in q.values() for o in l]
    ok(not [o for o in known if o.get("t") == "create" or o.get("unless") or o.get("merge") or o["id"] == TODAY], "none of the sheet's edits are in the old lists: %s" % known)
    pg.close(); sb.offline = False; pg = open_page(ctx); ok(until(pg, lambda: ((row(TODAY, "daysheet") or {}).get("sum") or {}).get("k") == "ok") and row(TODAY, "daysheet")["status"] in ("done", "closed"), "closed with no network and opened again: the whole sheet is sent, in order: %s" % row(TODAY, "daysheet"))
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300); pg.click('[data-bt="logout"]'); pg.wait_for_selector("#bt-login"); left = pg.evaluate("Object.keys(localStorage).filter(k=>/^sbdb:/.test(k)&&!/:sent:/.test(k))"); ok(left == [], "logout leaves no edits behind: %s" % left)

def light(ctx):
    eventlog(); closed_days(); sb.put(A, "tasks", "t1", T("مهمة", createdAt=1)); pg = start(ctx); pg.evaluate("write('t1',{planDate:plusDays(1)})"); ok(until(pg, events), "setup: an event is saved"); idle(pg)
    n = len(sb.reqs); pg.evaluate("db.poll()"); pg.wait_for_timeout(600); ok(not any("col=eq.events-" in q for _, _, q in sb.reqs[n:]) and any("col=eq.tasks" in q for _, _, q in sb.reqs[n:]), "the minute check does not read the event history: only this device writes it")
    ok(not any(k.startswith("events-") for k in pg.evaluate("Object.keys(sbLS.get(db.ck)||{})")), "nor is it kept in the offline copy, which would fill the browser")
    n = len([1 for m, p, q in sb.reqs if WRITES(m, p, q)]); pg.evaluate("db.collection('daysheet').doc('%s').update({status:'partial'},['closed'])" % day(1)); idle(pg); ok(len([1 for m, p, q in sb.reqs if WRITES(m, p, q)]) == n and row(day(1), "daysheet")["status"] == "closed", "an edit that changes nothing is not written")

def back_online(ctx):
    pg = start(ctx); sb.offline = True; put(pg, "o1", T("من غير نت")); pg.wait_for_timeout(9000); sb.offline = False; pg.evaluate("dispatchEvent(new Event('online'))"); ok(until(pg, lambda: row("o1"), 2500), "the network is back: what waits is sent at once, not on the next try")

run_parts((off_for_friends, switch, on_from_another_device, moved_notebook, same_moment, made_twice, by_itself, older_tab, light, back_online))
