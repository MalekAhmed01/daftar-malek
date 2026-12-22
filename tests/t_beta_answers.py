# 23 Dec 2026 (#45 step 3): the beta store when the server does not answer, asks to wait, or no longer has the row.
# The same protection the GitHub store got in #119 (t_sync_ghost, t_sync_slowput, t_sync_errors). Every check failed before its fix unless it says setup.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
TODAY = testclock.today().isoformat()
T = lambda title, **k: {"title": title, "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1, "notes": "", **k}
pill = lambda pg: pg.inner_text("#sync-t")
def put(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).set(d)}", [col, id, d])
def upd(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).update(d)}", [col, id, d])
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def until(pg, cond, ms=8000):
    for _ in range(ms // 100):
        if cond(): return True
        pg.wait_for_timeout(100)
    return bool(cond())
def part(fn):
    sb.refresh.clear(); sb.access.clear(); sb.offline = False; sb.hold = sb.limit = None; sb.held = []
    for k in [k for k in sb.docs if k[1] != "config"]: sb.drop(*k)
    b, ctx = context(p)
    try: fn(ctx)
    except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e).splitlines()[0][:200]))
    b.close()
def start(ctx): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); return pg

def ghost(ctx):
    sb.put(A, "tasks", "g1", T("هيتمسح من الموبايل")); sb.put(A, "tasks", "g2", T("تاسك باقي")); pg = start(ctx)
    ok(pg.locator('[data-toggle="g1"]').count() == 1, "setup: the task is on screen")
    sb.drop(A, "tasks", "g1"); n = len(sb.log)
    pg.click('[data-toggle="g1"]'); pg.wait_for_timeout(1800)
    ok(row("g1") is None, "a task deleted on another device does not come back half-empty when it is ticked here: %s" % row("g1"))
    ok(not pg.evaluate("tasks.some(t=>t.id==='g1')"), "and it leaves the screen")
    ok(not any(m == "DELETE" for m, _ in sb.log[n:]), "setup: an edit never sends a delete")
    upd(pg, "g-none", {"pri": "red"}); upd(pg, "g2", {"pri": "red"}); pg.wait_for_timeout(1500)
    ok(row("g-none") is None and not pg.evaluate("tasks.some(t=>t.id==='g-none')"), "an edit of a task that does not exist creates nothing: %s" % row("g-none"))
    ok(row("g2")["pri"] == "red" and row("g2")["title"] == "تاسك باقي", "setup: an edit of a task that exists is merged")
    upd(pg, "zznew", {"a": 1}, "config"); pg.wait_for_timeout(1500)
    ok(row("zznew", "config") == {"a": 1}, "setup: a settings row is still created by its first edit")
    sb.offline = True; put(pg, "g3", T("أوفلاين")); upd(pg, "g3", {"pri": "red"}); pg.wait_for_timeout(300)
    pg.on("dialog", lambda d: d.accept()); sb.offline = False; pg.reload(); loaded(pg)
    ok((row("g3") or {}).get("pri") == "red" and row("g3")["title"] == "أوفلاين", "setup: made and edited offline: both reach the server")

def no_answer(ctx):
    pg = start(ctx)
    for name, h in (("the read before a save", lambda m, path, q: m == "GET" and "id=in" in q), ("the save", lambda m, path, q: m == "POST" and path.endswith("/docs"))):
        id = "n%d" % len(name); sb.held = []; sb.hold = h; put(pg, id, T("تاسك معلّق")); until(pg, lambda: sb.held)
        ok(len(sb.held) == 1, "setup: %s gets no answer" % name)
        sb.hold = None; ctx.clock.fast_forward(21000); pg.wait_for_timeout(300)
        ok("مش متصل" in pill(pg), "%s: given up after 20 s, and the pill says so: %s" % (name, pill(pg)))
        ctx.clock.fast_forward(5000); ok(until(pg, lambda: row(id), 3000), "%s: it is tried again and saved" % name)
        loaded(pg)
    # the session renewal hangs: every save waits for it
    pg.evaluate("sbSess.expires_at=0;sbLS.set(SB_SESS,sbSess)"); sb.hold = lambda m, path, q: path == "/auth/v1/token"; sb.held = []
    put(pg, "n-auth", T("والجلسة بتتجدد")); until(pg, lambda: sb.held); sb.hold = None
    ctx.clock.fast_forward(21000); pg.wait_for_timeout(300); ctx.clock.fast_forward(5000)
    ok(until(pg, lambda: row("n-auth"), 3000), "a session renewal without an answer does not stop saving for good")

def slow_upload(ctx):
    pg = start(ctx)
    HOLD = """n=>{window.ab=[];const f0=window.fetch;window.fetch=(u,o)=>new Promise((_,rej)=>o.signal.addEventListener('abort',()=>{ab.push(n);rej(new Error('abort'))}));
      sbFetch('https://x.supabase.co/x',{method:'POST',body:'x'.repeat(n)}).catch(()=>{});window.fetch=f0}"""
    pg.evaluate(HOLD, 1400000); ctx.clock.fast_forward(25000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [], "a big upload on a slow line is not cut off at 25 s")
    ctx.clock.fast_forward(40000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [1400000], "but it is given up in the end")

def asked_to_wait(ctx):
    pg = start(ctx); calls = lambda: len(sb.log)
    sb.limit = (429, {"retry-after": "120"}); put(pg, "w1", T("استنى")); pg.wait_for_timeout(1500)
    ok("طالب نستنى" in pill(pg), "asked to wait: the pill says so: " + pill(pg))
    c = calls(); put(pg, "wn", {"text": "نوت", "createdAt": 1}, "notes"); pg.evaluate("db.poll()"); pg.wait_for_timeout(1200)
    for _ in range(3): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c, "asked to wait 120 s: nothing is sent for a minute, from any section: %d" % (calls() - c))
    pg.evaluate("window._t='';const o=toast;toast=function(m,...r){_t=m;return o(m,...r)}"); pg.evaluate("document.querySelector('#sync').click()"); pg.wait_for_timeout(100)
    ok("1 د" in pg.evaluate("_t"), "the red pill says how long is left: " + pg.evaluate("_t"))
    sb.limit = None; ctx.clock.fast_forward(62000)
    ok(until(pg, lambda: row("w1") and row("wn", "notes"), 4000), "after the time it asked for, both edits are saved")
    loaded(pg)
    sb.limit = (429, {}); put(pg, "w2", T("من غير مدة")); pg.wait_for_timeout(1500); c = calls()
    for _ in range(2): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c, "asked to wait without saying how long: a minute: %d" % (calls() - c))
    sb.limit = None; ctx.clock.fast_forward(25000); ok(until(pg, lambda: row("w2"), 4000), "and then it is saved"); loaded(pg)
    # the renewal of the session is limited too
    pg.evaluate("sbSess.expires_at=0;sbLS.set(SB_SESS,sbSess)"); sb.limit = (429, {"retry-after": "90"}); put(pg, "w3", T("الجلسة")); pg.wait_for_timeout(1500); c = calls()
    for _ in range(3): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c and pg.locator("#bt-login").count() == 0, "a limited session renewal waits as well, with no login screen: %d" % (calls() - c))
    sb.limit = None; ctx.clock.fast_forward(35000); ok(until(pg, lambda: row("w3"), 4000), "and then it is saved")
    # opening the notebook while the server asks to wait
    pg.on("dialog", lambda d: d.accept()); sb.limit = (503, {"retry-after": "60"}); pg.reload(); pg.wait_for_timeout(1500); c = calls()
    for _ in range(2): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c, "opened while the server asks to wait: the sections are not asked for again before then: %d" % (calls() - c))
    sb.limit = None; ctx.clock.fast_forward(25000); pg.wait_for_timeout(1000)
    ok(pg.evaluate("Object.values(db.files).every(f=>f.loaded)&&!!db.files.tasks.st"), "and then they load")

with sync_playwright() as p:
    for fn in (ghost, no_answer, slow_upload, asked_to_wait): part(fn)
done()
