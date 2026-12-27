# 24 Dec: the friends beta has its own store (Supabase). As in t_stale_days.py: a routine tick, one money cell or journal
# typing from a page that has not read another device's edit must not drop that edit.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
M = TODAY[:7]
job = lambda i, n, price: {"id": i, "name": n, "client": "", "price": price, "paid": 0, "gave": False, "note": ""}
sb.put(A, "config", "routine", {"items": [{"id": "walk", "t": "المشي"}, {"id": "read", "t": "القراءة"}]})
sb.put(A, "config", "money", {"on": True, "charity": 15})
sb.put(A, "moneymonths", M, {"m": M, "upd": 1, "avail": 100, "jobs": [job("j1", "أول", 100), job("j2", "تاني", 200)], "exp": []})
sb.put(A, "journal", TODAY, {"d": TODAY, "text": "سطر أول", "at": 1})

def row(col, id): return sb.rows_of(A, col).get(id) or {}
def sent(pg):
    pg.wait_for_timeout(900); ok(until(pg, lambda: not pg.evaluate("db.busy()")), "the edit was sent")

with sync_playwright() as p:
    b, ctx = context(p, 1280, 900); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")

    # ---------- routine: a day neither device has yet, then one both have
    sb.put(A, "routine", TODAY, {"d": TODAY, "done": {"read": True}})
    pg.click('[data-rt="walk"]'); sent(pg)
    got = row("routine", TODAY).get("done", {})
    ok(got.get("walk") is True and got.get("read") is True, "routine: both devices' ticks %s" % got)
    sb.put(A, "routine", TODAY, {"d": TODAY, "done": {"walk": True, "read": True, "other": True}})
    pg.evaluate("toggleRoutine('walk')"); sent(pg)
    got = row("routine", TODAY).get("done", {})
    ok(not got.get("walk") and got.get("read") is True and got.get("other") is True, "routine: an untick keeps the other device's ticks %s" % got)

    # ---------- money: one cell
    pg.evaluate("mnyMonth='';ldTab='sheets';goView('money')"); pg.wait_for_selector('[data-mf="job|j1|price"]')
    sb.put(A, "moneymonths", M, {"m": M, "upd": 2, "avail": 900, "jobs": [job("j1", "أول", 100), job("j2", "تاني", 250), job("j3", "من الموبايل", 300)], "exp": []})
    pg.fill('[data-mf="job|j1|price"]', "150"); pg.dispatch_event('[data-mf="job|j1|price"]', "change"); sent(pg)
    m = row("moneymonths", M); jobs = {j["id"]: j for j in m.get("jobs", [])}
    ok(jobs.get("j1", {}).get("price") == 150, "money: the cell edited here is saved %s" % m)
    ok(list(jobs) == ["j1", "j2", "j3"] and jobs["j2"]["price"] == 250 and m.get("avail") == 900, "money: the other device's row and cells are kept %s" % m)
    pg.click('[data-mnyadd="exp"]'); sent(pg)
    ok(len(row("moneymonths", M).get("exp", [])) == 1 and len(row("moneymonths", M)["jobs"]) == 3, "money: add a row %s" % row("moneymonths", M))

    # ---------- journal: typing in a day
    pg.evaluate("jDay='';goView('journal')"); pg.wait_for_selector("#j-text")
    sb.put(A, "journal", TODAY, {"d": TODAY, "text": "سطر أول\nمن الموبايل", "at": 2})
    pg.click("#j-text"); pg.evaluate("(()=>{const t=document.getElementById('j-text');t.setSelectionRange(t.value.length,t.value.length)})()")
    pg.keyboard.type("\nمن اللابتوب"); sent(pg)
    lines = [l for l in row("journal", TODAY).get("text", "").split("\n") if l]
    ok(sorted(lines) == sorted(["سطر أول", "من الموبايل", "من اللابتوب"]), "journal: both devices' lines, once each %s" % lines)
    pg.keyboard.type(" وكمان"); sent(pg)
    lines = [l for l in row("journal", TODAY).get("text", "").split("\n") if l]
    ok(sorted(lines) == sorted(["سطر أول", "من الموبايل", "من اللابتوب وكمان"]), "journal: typing on %s" % lines)

    # ---------- days neither device has, and what an older open tab would make of the waiting edits
    Y = pg.evaluate("daysAgo(1)")
    sb.offline = True
    pg.evaluate("y=>jGo(y)", Y); pg.wait_for_timeout(300); pg.click("#j-text"); pg.keyboard.type("أمبارح")
    pg.evaluate("y=>rtToggle(y,'walk')", Y); pg.wait_for_timeout(1200)
    q = lambda k: pg.evaluate("k=>Object.values(JSON.parse(localStorage.getItem(k)||'{}')).flat().map(o=>o.t)", "sbdb:%s:%s" % (A, k))
    ok(q("pending") == [] and len(q("patches")) >= 2, "the edits wait where older code, which would delete a row on an unknown type, does not look: %s %s" % (q("pending"), q("patches")))
    sb.offline = False; pg.evaluate("db.flushAll()")
    ok(until(pg, lambda: row("journal", Y).get("text") == "أمبارح" and row("routine", Y).get("done", {}).get("walk") is True, 40000), "both new days are created: %s %s" % (row("journal", Y), row("routine", Y)))

    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
done()
