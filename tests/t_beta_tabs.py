# 23 Dec 2026 (#45 step 3): two open tabs of one account share the unsent queue of the beta store and never undo each other's edits.
# The same protection the GitHub store got in #119 (t_sync_tabs, t_sync_storage). Every check failed before its fix unless it says setup.
from beta_harness import *
A = user("sara@example.com", "pass-a-123")
TODAY = testclock.today().isoformat()
PK = "sbdb:%s:pending" % A
T = lambda title, **k: {"title": title, "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1, "notes": "", **k}
pill = lambda pg: pg.inner_text("#sync-t")
def put(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).set(d)}", [col, id, d])
def upd(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).update(d)}", [col, id, d])
def queue(pg, col="tasks"): return [o["id"] for o in (json.loads(pg.evaluate("k=>localStorage.getItem(k)", PK) or "{}").get(col) or [])]
def posts(): return sum(1 for m, path in sb.log if m == "POST" and path.endswith("/docs"))
def row(id): return sb.rows_of(A, "tasks").get(id, {})
def until(pg, cond, ms=8000):
    for _ in range(ms // 100):
        if cond(): return True
        pg.wait_for_timeout(100)
    return bool(cond())
def two_tabs(ctx):
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); two = open_page(ctx); loaded(two)
    for pg in (one, two): pg.on("dialog", lambda d: d.accept())
    return one, two
def part(fn):
    sb.refresh.clear(); sb.access.clear(); sb.offline = False; sb.max_row = sb.hold = sb.limit = None; sb.held = []
    for k in [k for k in sb.docs if k[1] != "config"]: sb.drop(*k)
    b, ctx = context(p)
    try: fn(ctx)
    except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e).splitlines()[0][:200]))
    b.close()

def offline_both(ctx):
    one, two = two_tabs(ctx); sb.offline = True
    put(one, "zzA", T("من التاب الأول")); one.wait_for_timeout(200)
    put(two, "zzB", T("من التاب التاني")); two.wait_for_timeout(200)
    put(one, "zzA2", T("تاني من الأول")); one.wait_for_timeout(200)
    ok(sorted(queue(one)) == ["zzA", "zzA2", "zzB"], "offline: the stored queue holds the edits of both tabs: %s" % queue(one))
    ok(two.evaluate("tasks.some(t=>t.id==='zzA')") and one.evaluate("tasks.some(t=>t.id==='zzB')"), "each tab shows the other tab's edit")
    put(one, "x", {"v": 1}, "zzonly"); one.wait_for_timeout(200); put(two, "zzB2", T("تاني من التاني")); two.wait_for_timeout(200)
    ok(two.evaluate("k=>!!JSON.parse(localStorage.getItem(k)).zzonly", "sbdb:%s:cache" % A), "the offline copy keeps a section only the other tab has open")
    one.evaluate("location.href='about:blank'"); two.close(); one.wait_for_timeout(200)   # the phone kills both tabs
    sb.offline = False; one.goto(SITE); loaded(one)
    ok(all(row(i) for i in ("zzA", "zzB", "zzA2", "zzB2")), "after reopening, the edits of both tabs are on the server: %s" % sorted(sb.rows_of(A, "tasks")))
    ok(queue(one) == [], "setup: nothing is left waiting")
    ok(sb.rows_of(A, "zzonly").get("x") == {"v": 1}, "an edit left waiting in a section this page has not opened is sent too")
    # a section only the other tab has open: when that tab is closed before it sends, this one does
    two = open_page(ctx); loaded(two); two.evaluate("db.flushSoon=()=>{}"); put(two, "y", {"v": 2}, "zzonly2"); one.wait_for_timeout(300); two.close()
    ctx.clock.fast_forward(6000); ok(until(one, lambda: sb.rows_of(A, "zzonly2").get("y")), "and so is one left by a tab that was closed")

def once(ctx):
    one, two = two_tabs(ctx); c = posts()
    put(one, "zzC", T("مرة واحدة")); until(one, lambda: row("zzC")); one.wait_for_timeout(300)
    ok(two.evaluate("tasks.some(t=>t.id==='zzC')"), "the other tab shows the edit at once")
    ctx.clock.fast_forward(6000); two.wait_for_timeout(800)
    ok(posts() - c == 1, "online: one edit is sent once, not once per tab (%d)" % (posts() - c))
    ok(two.evaluate("(db.pending.tasks||[]).length") == 0 and "بيحفظ" not in pill(two), "setup: the second tab has nothing waiting and does not say saving")
    # that row, deleted on another device: the tab that only heard about it drops it too
    sb.drop(A, "tasks", "zzC"); two.evaluate("db.poll()"); two.wait_for_timeout(600)
    ok(not two.evaluate("tasks.some(t=>t.id==='zzC')"), "a task another device deleted leaves the tab that did not send it")

def newer_wins(ctx):
    one, two = two_tabs(ctx)
    one.evaluate("db.flushSoon=()=>{}")      # this tab does not get round to sending
    put(one, "zzD", T("من التاب الأول")); one.wait_for_timeout(300)
    upd(two, "zzD", {"title": "اتعدل في التاب التاني"}); until(two, lambda: row("zzD")); two.wait_for_timeout(300)
    ok(row("zzD").get("title") == "اتعدل في التاب التاني" and row("zzD").get("area") == "work", "the second tab sends the first tab's task with its own newer edit: %s" % row("zzD"))
    one.evaluate("delete db.flushSoon;db.flush('tasks')"); one.wait_for_timeout(1000)
    ok(row("zzD").get("title") == "اتعدل في التاب التاني", "the first tab does not send its old edit again over the newer one: %s" % row("zzD").get("title"))

def closed_tab(ctx):
    one, two = two_tabs(ctx); one.evaluate("db.authBad=true"); c = posts()     # a tab that cannot send
    put(one, "zzE", T("من تاب مش بيبعت")); one.wait_for_timeout(300); n = []
    for _ in range(4): ctx.clock.fast_forward(6000); two.wait_for_timeout(400); n.append(posts() - c)
    ok(bool(row("zzE")), "an edit of a tab that cannot send goes out from the other tab")
    ok(n[-1] == 1, "and it goes out once, the tabs do not pass it back and forth: %s" % n)

def same_moment(ctx):
    """one tab is in the middle of a save when the other tab edits the same task: both edits stay"""
    put_row = T("تاسك مشترك"); sb.put(A, "tasks", "zzF", put_row); one, two = two_tabs(ctx)
    sb.hold = lambda m, path, q: m == "POST" and path.endswith("/docs") and not sb.held
    upd(one, "zzF", {"pri": "red"}); until(one, lambda: sb.held)
    ok(len(sb.held) == 1, "setup: the first tab's save is on its way")
    upd(two, "zzF", {"title": "عنوان جديد"}); two.wait_for_timeout(2000); sb.release()
    until(two, lambda: not queue(two)); two.wait_for_timeout(500)
    ok(row("zzF").get("pri") == "red" and row("zzF").get("title") == "عنوان جديد", "two tabs save the same task at the same moment: both edits are kept: %s" % {k: row("zzF").get(k) for k in ("pri", "title")})

def frozen_tab(ctx):
    one, two = two_tabs(ctx)
    ok(one.evaluate("n=>new Promise(r=>navigator.locks.request(n,()=>{r(true);return new Promise(()=>{})}))", PK + ":tasks"), "setup: a frozen tab holds the turn to save and never gives it back")
    put(two, "zzG", T("ورا تاب واقف")); two.wait_for_timeout(1200); ctx.clock.fast_forward(21000)
    ok(until(two, lambda: row("zzG")), "a tab that waited long enough for its turn saves anyway")

def full_storage(ctx):
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); one.on("dialog", lambda d: d.accept()); sb.offline = True
    put(one, "zzH", T("قبل ما المساحة تتملي")); one.wait_for_timeout(200)
    one.evaluate("k=>{const o=Storage.prototype.setItem;Storage.prototype.setItem=function(a,b){if(String(a).startsWith('sbdb:'))throw new DOMException('full','QuotaExceededError');return o.call(this,a,b)}}", PK)
    put(one, "zzI", T("والمساحة مليانة")); put(one, "zzJ", T("تاني والمساحة مليانة")); one.wait_for_timeout(1500)
    ok("مساحة المتصفح مليانة" in pill(one), "full browser storage: the pill says not to close the page: " + pill(one))
    sb.offline = False; one.evaluate("db.flushAll()"); until(one, lambda: row("zzJ"))
    ok(all(row(i) for i in ("zzH", "zzI", "zzJ")), "setup: edits made while the storage is full are still sent: %s" % sorted(sb.rows_of(A, "tasks")))

def old_queue(ctx):
    """a queue stored by the version before this one (its edits have no keys), with one row the server refuses"""
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); sb.max_row = 3000
    one.evaluate("location.href='about:blank'"); one.wait_for_timeout(200); pg = ctx.new_page()
    pg.route(SITE + "blank", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>")); pg.goto(SITE + "blank")
    pg.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))", [PK, {"tasks": [{"t": "set", "id": "zzK", "d": T("قديم")}, {"t": "set", "id": "zzL", "d": T("طويل", notes="ك" * 4000)}]}]); pg.close()
    one.goto(SITE); until(one, lambda: row("zzK")); one.wait_for_timeout(800)
    ok(bool(row("zzK")) and queue(one) == ["zzL"], "setup: a queue from the version before is sent, the refused row stays: %s" % queue(one))

with sync_playwright() as p:
    for fn in (offline_both, once, newer_wins, closed_tab, same_moment, frozen_tab, full_storage, old_queue): part(fn)
done()
