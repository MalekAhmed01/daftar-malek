# 23 Dec 2026 (#45 step 3): the beta store when the server does not answer, asks to wait, or no longer has the row.
# The same protection the GitHub store got in #119 (t_sync_ghost, t_sync_slowput, t_sync_errors).
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
def row(id, col="tasks"): return sb.rows_of(A, col).get(id)
def start(ctx): pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); return pg
EXPOSE = {"access-control-expose-headers": "Retry-After"}

def ghost(ctx):
    sb.put(A, "tasks", "g1", T("هيتمسح من الموبايل")); sb.put(A, "tasks", "g2", T("تاسك باقي")); pg = start(ctx)
    ok(pg.locator('[data-toggle="g1"]').count() == 1, "setup: the task is on screen")
    sb.drop(A, "tasks", "g1"); n = len(sb.log)
    pg.click('[data-toggle="g1"]'); pg.wait_for_timeout(1800)
    ok(row("g1") is None, "a task deleted on another device does not come back half-empty when it is ticked here: %s" % row("g1"))
    ok(not pg.evaluate("tasks.some(t=>t.id==='g1')"), "and it leaves the screen")
    ok(not any(m == "DELETE" for m, _ in sb.log[n:]), "setup: an edit never sends a delete")
    # what was written is not dropped without a word, and can be brought back
    sb.put(A, "tasks", "g4", T("نوتس طويلة")); pg.evaluate("db.poll()"); until(pg, lambda: pg.evaluate("tasks.some(t=>t.id==='g4')"))
    sb.drop(A, "tasks", "g4"); upd(pg, "g4", {"notes": "كلام كتير اتكتب هنا"}); pg.wait_for_timeout(1800)
    ok("اتمسح" in pg.inner_text("#toast") and row("g4") is None, "an edit dropped because its task was deleted elsewhere is named: " + pg.inner_text("#toast"))
    pg.evaluate("document.querySelector('#toast .toast-undo').click()"); until(pg, lambda: row("g4"))
    ok((row("g4") or {}).get("notes") == "كلام كتير اتكتب هنا" and row("g4")["title"] == "نوتس طويلة", "and «رجوع» brings the task back whole, with the edit: %s" % row("g4"))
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
    for name, h in (("the read before a save", lambda m, path, q: m == "GET" and "id=in" in q), ("the save", lambda m, path, q: m in ("POST", "PATCH") and path.endswith("/docs"))):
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
    pg.evaluate("n=>{window.big='ك'.repeat(n)}", 1000000)
    pg.evaluate(HOLD.replace("'x'.repeat(n)", "big"), 2); ctx.clock.fast_forward(45000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [], "Arabic text counts as the bytes it is sent as: 2 MB are not cut off at 45 s")
    ctx.clock.fast_forward(20000); pg.wait_for_timeout(100)
    pg.evaluate(HOLD, 1400000); ctx.clock.fast_forward(25000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [], "a big upload on a slow line is not cut off at 25 s")
    ctx.clock.fast_forward(40000); pg.wait_for_timeout(100)
    ok(pg.evaluate("ab") == [1400000], "but it is given up in the end")

def asked_to_wait(ctx):
    pg = start(ctx); calls = lambda: len(sb.log)
    sb.limit = (429, {"retry-after": "120", **EXPOSE}); put(pg, "w1", T("استنى")); pg.wait_for_timeout(1500)
    ok("طالب نستنى" in pill(pg), "asked to wait: the pill says so: " + pill(pg))
    ok("د" not in pill(pg).split("نستنى")[-1], "the pill has no minutes in it: on a phone each new minute would be shown as a new toast")
    pg.evaluate("toast('اتحفظ')"); ok("لما السيرفر يرد" in pg.inner_text("#toast"), "no toast says saved meanwhile: " + pg.inner_text("#toast"))
    pg.evaluate("btAccount()"); pg.click('[data-bt="logout"]'); pg.wait_for_timeout(400)
    ok("طالب نستنى" in pg.inner_text("#bt-ae"), "logout says why at once: " + pg.inner_text("#bt-ae")); pg.click('[data-bt="close-acc"]')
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
    # a poll with nothing waiting is told to wait
    sb.limit = (429, {}); pg.evaluate("db.poll()"); pg.wait_for_timeout(500); c = calls(); pg.evaluate("db.poll()"); pg.wait_for_timeout(500)
    ok(calls() == c, "a poll that was told to wait does not ask again: %d" % (calls() - c)); sb.limit = None; ctx.clock.fast_forward(61000); pg.wait_for_timeout(500)
    # offline
    sb.offline = True; put(pg, "w4", T("أوفلاين")); pg.wait_for_timeout(1500); pg.evaluate("toast('اتحفظ')")
    ok("لما الاتصال يرجع" in pg.inner_text("#toast"), "offline: no toast says saved: " + pg.inner_text("#toast")); sb.offline = False; ctx.clock.fast_forward(70000); until(pg, lambda: row("w4")); loaded(pg)
    # the renewal of the session is limited too
    pg.evaluate("sbSess.expires_at=0;sbLS.set(SB_SESS,sbSess)"); sb.limit = (429, {"retry-after": "90", **EXPOSE}); put(pg, "w3", T("الجلسة")); pg.wait_for_timeout(1500); c = calls()
    for _ in range(3): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c and pg.locator("#bt-login").count() == 0, "a limited session renewal waits as well, with no login screen: %d" % (calls() - c))
    sb.limit = None; ctx.clock.fast_forward(35000); ok(until(pg, lambda: row("w3"), 4000), "and then it is saved")
    # opening the notebook while the server asks to wait
    pg.on("dialog", lambda d: d.accept()); sb.limit = (503, {"retry-after": "60", **EXPOSE}); pg.reload(); pg.wait_for_timeout(1500); c = calls()
    for _ in range(2): ctx.clock.fast_forward(20000); pg.wait_for_timeout(200)
    ok(calls() == c, "opened while the server asks to wait: the sections are not asked for again before then: %d" % (calls() - c))
    sb.limit = None; ctx.clock.fast_forward(25000); pg.wait_for_timeout(1000)
    ok(pg.evaluate("Object.values(db.files).every(f=>f.loaded)&&!!db.files.tasks.st"), "and then they load")

run_parts((ghost, no_answer, slow_upload, asked_to_wait))
