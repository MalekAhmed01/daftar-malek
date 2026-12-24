# 24 Dec 2026 (#45): the beta page opened by an account filled with `sb_backup.py import`: name, menu, kinds and routine
# as they were, no welcome as for a new user, and the daily sheet on, with its old days.
from beta_harness import *
import sys; sys.path.insert(0, os.path.join(S, "..", "scripts")); import sb_backup
A = sb.add_user("sara@example.com", "pass-a-123")
def moved(ctx):
    raw = {("config", "app"): {"name": "دفتر منقول", "seenRelease": LAST}, ("config", "menu"): {"hidden": ["team"]}, ("tasks", "t1"): T("تاسك منقول", area="content", kind="shoot"), ("routine", TODAY): {"done": {"ward": True}},
           ("config", "eventlog"): {"since": "2026-12-01", "reasons": [], "hardDays": {}, "sheetTime": "23:59"}, ("daysheet", "2026-12-02"): {"d": "2026-12-02", "status": "done", "mood": 7}}
    for (c, i), v in sb_backup.for_account(raw)[0].items(): sb.put(A, c, i, v)
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(800)
    ok(pg.locator(".wl-card").count() == 0 and pg.evaluate("!document.querySelector('[class*=tour]:not([hidden])')"), "no welcome form and no tour")
    ok("دفتر منقول" in pg.evaluate("document.title+document.body.innerText"), "the notebook's name is there")
    ok(pg.evaluate("tasks.length") == 1 and pg.evaluate("kindName(tasks[0])") == "تصوير", "a kind that was only in the page's code still has its name: " + pg.evaluate("kindName(tasks[0])"))
    ok(pg.evaluate("routineItems.map(i=>i.id)") == ["ward", "sabah", "masaa"], "the routine is there")
    ok(until(pg, lambda: pg.evaluate("evOn()&&dsLoaded&&(dsDocs['2026-12-02']||{}).mood===7")), "the daily sheet is on, and an old day is there")
    ok(sb.rows_of(A, "config")["menu"] == {"hidden": ["team"]}, "the menu is not changed"); ok(pg.errs == [], "no page errors: %s" % pg.errs)
run_parts((moved,))
