# Shared by the tests of the daily sheet in accounts (t_beta_daysheet*.py): one account, and rows with invented data.
import datetime
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def start(ctx): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept()); return pg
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
WRITES = lambda m, path, q: m in ("POST", "PATCH") and path.endswith("/docs")
