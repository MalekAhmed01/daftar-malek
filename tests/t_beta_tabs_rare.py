# 23 Dec 2026 (#45 step 3, from the full review): two tabs of one account in rare timings. Freezes and late events are simulated:
# a browser stops a hidden tab's code, and two tabs' reads and writes of localStorage can cross.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
PK, SK = "sbdb:%s:pending" % A, "sbdb:%s:sent" % A
def row(id, col="tasks"): return sb.rows_of(A, col).get(id, {})
def stored(pg, k=PK): return json.loads(pg.evaluate("k=>localStorage.getItem(k)", k) or "null")
tabs = lambda ctx: two_tabs(ctx, "sara@example.com", "pass-a-123")
is_post = lambda m, path, q: m in ("POST", "PATCH") and path.endswith("/docs")
# storage events wait while window.__frozen is set, and all come at __thaw()
FREEZE = """(()=>{const o=window.addEventListener.bind(window),l=[];window.addEventListener=(t,f,x)=>o(t,t==='storage'?e=>{window.__frozen?l.push([f,e]):f(e)}:f,x);
  window.__thaw=()=>{window.__frozen=false;l.splice(0).forEach(([f,e])=>f(e))}})()"""

def slow_turn(ctx):
    """a slow line, not a frozen tab: the read takes 14 s and the write is on its way for 10 more"""
    sb.put(A, "tasks", "s1", T("قديم")); one, two = tabs(ctx); sb.hold = lambda m, path, q: m == "GET" and "id=in" in q
    upd(one, "s1", {"pri": "red"}); until(one, lambda: sb.held); upd(two, "s1", {"title": "من التاني"}); two.wait_for_timeout(1200)
    ctx.clock.fast_forward(14000); one.wait_for_timeout(200); get = sb.held; sb.held = []; sb.hold = None; [sb.handle(r) for r in get]
    sb.hold = lambda m, path, q: is_post(m, path, q) and not sb.held; until(one, lambda: sb.held)
    ok(len(sb.held) == 1, "setup: the first tab's write is on its way"); ctx.clock.fast_forward(10000); two.wait_for_timeout(1500)
    sb.release(); until(two, lambda: row("s1").get("title") == "من التاني", 4000); two.wait_for_timeout(500)
    ok(row("s1").get("pri") == "red" and row("s1").get("title") == "من التاني", "a slow save in one tab does not undo the other tab's: %s" % {k: row("s1").get(k) for k in ("pri", "title")})

def frozen_mid(ctx):
    """a tab is frozen between its read and its write, and wakes after the other one went ahead"""
    sb.put(A, "tasks", "s2", T("قديم")); one, two = tabs(ctx)
    one.evaluate("()=>{const o=db.rowsByIds.bind(db);db.rowsByIds=async(...a)=>{const r=await o(...a);await new Promise(k=>window.__go=k);return r}}")
    upd(one, "s2", {"pri": "red"}); one.wait_for_timeout(1200); upd(two, "s2", {"title": "من التاني"}); two.wait_for_timeout(1000)
    ctx.clock.fast_forward(91000); until(two, lambda: row("s2").get("title") == "من التاني")
    one.evaluate("__go()"); one.wait_for_timeout(1200)
    ok(row("s2").get("pri") == "red" and row("s2").get("title") == "من التاني", "a tab that wakes in the middle of a save does not write its old copy: %s" % {k: row("s2").get(k) for k in ("pri", "title")})

def refused(ctx):
    """a row too big in one tab is shortened in the other"""
    sb.max_row = 3000; one, two = tabs(ctx); put(one, "b1", T("طويل", notes="ك" * 4000)); until(one, lambda: "كبير" in pill(one))
    upd(two, "b1", {"notes": "قصير"}); until(two, lambda: row("b1")); one.wait_for_timeout(500)
    ok(row("b1").get("notes") == "قصير", "setup: it is saved from the second tab"); ok(until(one, lambda: "بيحفظ" not in pill(one)) and "كبير" not in pill(one), "the first tab no longer says it is too big: " + pill(one))
    two.close(); upd(one, "b1", {"title": "عنوان جديد"}); ok(until(one, lambda: row("b1").get("title") == "عنوان جديد", 4000), "and its next edit of that row is sent")

def relogin(ctx):
    """the session is over when the notebook opens, and an edit waits in a section this page does not open"""
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); pg.on("dialog", lambda d: d.accept())
    sb.offline = True; put(pg, "r1", {"v": 1}, "zzclosed"); pg.wait_for_timeout(200); pg.evaluate("location.href='about:blank'"); pg.wait_for_timeout(200)
    sb.offline = False; sb.expire_access(); sb.refresh.clear(); pg.goto(SITE); pg.wait_for_selector("#bt-login"); pg.wait_for_timeout(500)
    ctx.clock.fast_forward(20000); pg.wait_for_timeout(300)
    pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go")
    ok(until(pg, lambda: row("r1", "zzclosed")), "after signing in again, an edit waiting in a section that is not open is sent")
    ok(until(pg, lambda: "دخول" not in pill(pg), 4000), "and the pill no longer asks to sign in: " + pill(pg))

def old_page(ctx):
    """a tab still open on the version before this one stores its edits without keys, and keeps no list of what it sent"""
    sb.put(A, "tasks", "o1", T("قديم")); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); old = ctx.new_page()
    old.route(SITE + "blank", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>")); old.goto(SITE + "blank")
    q = lambda ops: old.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))", [PK, {"tasks": ops}])
    q([{"t": "update", "id": "o1", "d": {"title": "أول"}}]); pg.wait_for_timeout(300)
    ok(pg.evaluate("tasks.find(t=>t.id==='o1').title") == "أول", "setup: the new page shows the old page's edit")
    q([]); sb.put(A, "tasks", "o1", T("تاني")); pg.wait_for_timeout(300)      # the old page sent it, and a newer one after it
    ctx.clock.fast_forward(6000); pg.wait_for_timeout(1200)
    ok(row("o1").get("title") == "تاني", "an edit the old page already sent is not sent again over a newer one: " + row("o1").get("title"))

def crossed(ctx):
    """another tab stores a queue it read a moment earlier"""
    sb.put(A, "tasks", "c1", T("قديم")); one, two = tabs(ctx); upd(one, "c1", {"title": "اتبعت"}); one.wait_for_timeout(200); was = stored(one)
    until(one, lambda: row("c1").get("title") == "اتبعت"); one.wait_for_timeout(300); sb.put(A, "tasks", "c1", T("أحدث من الموبايل"))
    two.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))", [PK, was]); one.wait_for_timeout(300); ctx.clock.fast_forward(6000); one.wait_for_timeout(1200)
    ok(row("c1").get("title") == "أحدث من الموبايل", "an edit already sent that comes back in the stored queue is not sent again: " + row("c1").get("title"))
    # and one that such a write left out of the queue is put back
    sb.offline = True; put(one, "c2", T("مش هيضيع")); one.wait_for_timeout(200); two.evaluate("k=>localStorage.setItem(k,'{}')", PK); one.wait_for_timeout(300)
    ok([o["id"] for o in (stored(one) or {}).get("tasks", [])] == ["c2"], "an edit another tab wrote the queue without is put back: %s" % stored(one))
    upd(one, "c2", {"title": "أحدث"}); one.wait_for_timeout(200); last = stored(one)["tasks"][1:]
    two.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))", [PK, {"tasks": last}]); one.wait_for_timeout(300)
    ok([o["t"] for o in stored(one)["tasks"]] == ["set", "update"], "and in the order it was made: %s" % [o["t"] for o in stored(one)["tasks"]])

def logout_frozen(ctx):
    """a frozen tab holds another tab's edit; that one sends it and logs out"""
    ctx.add_init_script(FREEZE); sb.put(A, "tasks", "l1", T("قديم")); one, two = tabs(ctx)
    upd(one, "l1", {"title": "اتبعت"}); one.wait_for_timeout(250); two.evaluate("window.__frozen=true"); until(one, lambda: row("l1").get("title") == "اتبعت"); one.wait_for_timeout(300)
    one.click('[data-bt="account"]'); one.click('[data-bt="logout"]'); one.wait_for_selector("#bt-login"); sb.put(A, "tasks", "l1", T("أحدث من الموبايل"))
    two.evaluate("window.__thaw()"); two.wait_for_timeout(1500)
    ok(not any((stored(one) or {}).values()), "after a logout nothing that was sent is stored in the browser again: %s" % stored(one))
    login(one, "sara@example.com", "pass-a-123"); one.wait_for_timeout(1200); ok(row("l1").get("title") == "أحدث من الموبايل", "and nothing old is sent at the next login: " + row("l1").get("title"))

def many_sent(ctx):
    """a frozen tab wakes after the other one sent hundreds of edits more"""
    ctx.add_init_script(FREEZE); sb.put(A, "tasks", "m1", T("قديم")); one, two = tabs(ctx)
    upd(one, "m1", {"title": "اتبعت"}); one.wait_for_timeout(250); two.evaluate("window.__frozen=true"); until(one, lambda: row("m1").get("title") == "اتبعت")
    one.evaluate("for(let i=0;i<600;i++)db.collection('tasks').doc('m1').update({n:i})"); until(one, lambda: row("m1").get("n") == 599); one.wait_for_timeout(300)
    sb.put(A, "tasks", "m1", T("أحدث")); two.evaluate("window.__thaw()"); two.wait_for_timeout(300); ctx.clock.fast_forward(6000); two.wait_for_timeout(1200)
    ok(row("m1").get("title") == "أحدث", "an edit sent long ago is still known as sent: " + row("m1").get("title"))

def quiet_take(ctx):
    """a tab takes in the other tab's edit while saving its own, before the storage event comes, and the other tab is closed"""
    ctx.add_init_script(FREEZE); one, two = tabs(ctx); two.evaluate("window.__frozen=true"); one.evaluate("db.flushSoon=()=>{}")
    put(one, "q1", T("من تاب اتقفل")); put(two, "q2", {"text": "نوت", "createdAt": 1}, "notes"); one.close(); two.evaluate("window.__thaw()"); two.wait_for_timeout(1200)
    ctx.clock.fast_forward(6000); ok(until(two, lambda: row("q1"), 4000), "that edit is sent too")

def full_then_sent(ctx):
    """this tab's storage is full; another tab sends its edit with a newer one"""
    one, two = tabs(ctx); one.evaluate("window._f=db.flushSoon;db.flushSoon=()=>{}"); put(one, "f1", T("قديم")); one.wait_for_timeout(200)
    one.evaluate("()=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(a,b){if(String(a).startsWith('sbdb:'))throw new DOMException('full','QuotaExceededError');return o.call(this,a,b)}}")
    upd(one, "zz-none", {"a": 1}); upd(two, "f1", {"title": "جديد"}); until(two, lambda: row("f1").get("title") == "جديد"); one.wait_for_timeout(300)
    one.evaluate("delete db.flushSoon;db.flushAll()"); one.wait_for_timeout(1500)
    ok(row("f1").get("title") == "جديد", "a tab with a full storage does not send again what another tab sent: " + row("f1").get("title"))

def settled(ctx):
    one, two = tabs(ctx); put(one, "e1", T("خلص")); until(one, lambda: row("e1")); one.wait_for_timeout(500)
    ok(not two.evaluate("db.busy()") and "بيحفظ" not in pill(two), "the other tab knows at once that everything is saved: " + pill(two))

run_parts((slow_turn, frozen_mid, refused, relogin, old_page, crossed, logout_frozen, many_sent, quiet_take, full_then_sent, settled))
