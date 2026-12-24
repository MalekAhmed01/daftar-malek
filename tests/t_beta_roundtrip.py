# 12 Dec 2026, review 3.8: «نزّل داتاي» then «رجّع داتا من ملف» into a new account brings back every collection the notebook uses
# (projects, daily sheets and money months were dropped without a word), and the message names what was left out.
import tempfile
from beta_harness import *
A = user("sara@example.com", "pass-a-123"); C = user("nour@example.com", "pass-c-789")
SEED = {
    "tasks":       {"t1": {"title": "تاسك للتصدير", "area": "work", "pri": "blue", "status": "open", "planDate": "", "createdAt": 1},
                    "t2": {"title": "تاسك متسلّم", "area": "work", "pri": "blue", "status": "done", "planDate": "", "doneDate": "2026-12-01", "deliveredOn": "2026-12-02", "closedAt": 5, "createdAt": 1}},
    "deals":       {"d1": {"clientId": "c1", "count": 4, "start": "2026-12-01", "end": "2026-12-31", "price": 100.5, "cur": "USD", "bdone": 1, "bpaid": 20, "createdAt": 1},
                    "d2": {"clientId": "c1", "count": 4, "start": "2027-01-01", "end": "2027-01-31", "price": None, "cur": "EGP", "bdone": 0, "bpaid": 0, "createdAt": 1}},
    "dealpays":    {"p1": {"dealId": "d1", "amount": 50, "egp": 2500.5, "day": "2026-12-03", "createdAt": 1}},
    "dealedits":   {"e1": {"dealId": "d1", "at": 5, "from": {"count": 5, "price": 50, "cur": "USD"}, "to": {"count": 4, "price": 100.5, "cur": "USD"}, "note": "سبب"}},
    "projects":    {"pj1": {"name": "مشروع للتصدير", "area": "work", "createdAt": 1}},
    "daysheet":    {"2026-12-01": {"d": "2026-12-01", "upd": 1}},
    "moneymonths": {"2026-11": {"m": "2026-11", "jobs": [], "upd": 1}},
    "notes":       {"n1": {"text": "نوت للتصدير", "createdAt": 1}},
    "events-2026-12-a1b": {"e_a1b_1_x": {"id": "e_a1b_1_x", "type": "created", "task": "t1", "ts": 1}},   # the event history: one collection per device and month
    "events-x\"y":  {"x1": {"a": 1}},         # not a name the notebook makes
    "oldstuff":    {"x1": {"a": 1}},          # a collection this version of the notebook does not know
}
for col, docs in SEED.items():
    for i, d in docs.items(): sb.put(A, col, i, d)
KNOWN = [c for c in SEED if c not in ("oldstuff", "events-x\"y")]

with sync_playwright() as p:
    b, ctx = context(p); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
    with pg.expect_download() as dl: pg.click('[data-bt="export"]')
    f = os.path.join(tempfile.mkdtemp(), "daftar-export.json"); dl.value.save_as(f); j = json.load(open(f, encoding="utf8"))
    ok(all(j["data"].get(c) == SEED[c] for c in SEED), "export has every collection of the account: " + ",".join(sorted(j["data"])))
    b.close()

    b, ctx = context(p); pg = open_page(ctx); login(pg, "nour@example.com", "pass-c-789")
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
    pg.set_input_files("#bt-imp", f)
    pg.wait_for_function("document.getElementById('bt-ae')&&/اتضاف/.test(document.getElementById('bt-ae').textContent)&&!/…/.test(document.getElementById('bt-ae').textContent)", timeout=15000)
    msg = pg.inner_text("#bt-ae")
    for c in KNOWN:
        ok(sb.rows_of(C, c) == SEED[c], "import brings back «%s»: %s" % (c, json.dumps(sb.rows_of(C, c), ensure_ascii=False)[:80]))
    ok(not sb.rows_of(C, "oldstuff") and not sb.rows_of(C, "events-x\"y"), "a collection the notebook does not know is not imported")
    ok("oldstuff" in msg and "مش عارفها فاتسابت" in msg, "the message names the collection that was left out: " + msg)
    pg.wait_for_function("projects.length>0", timeout=15000); loaded(pg)   # 22 Dec: read again in place, no page reload
    ok(pg.evaluate("projects.some(p=>p.name==='مشروع للتصدير')"), "after the import the notebook has the project (the page of these old projects is gone)")
    # a file with nothing the notebook knows: the «nothing to add» message names what it left out too
    f2 = os.path.join(tempfile.mkdtemp(), "only-old.json"); json.dump({"data": {"oldstuff": {"x1": {"a": 1}}}}, open(f2, "w", encoding="utf8"))
    pg.set_input_files("#bt-imp", f2); pg.wait_for_timeout(600)
    msg = pg.inner_text("#bt-ae")
    ok("مفيش حاجة" in msg and "oldstuff" in msg, "nothing to add: the message names the collection that was left out: " + msg)
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
done()
