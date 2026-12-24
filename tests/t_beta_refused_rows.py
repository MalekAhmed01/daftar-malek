# 22 Dec 2026 (#11): second review round of the beta store. Every check failed before its fix unless it says setup.
#  1. an import made while Settings is open is not overwritten by the next settings edit
#  2. a sign-in in another tab does not put an edit that tab already sent back in the queue (it would undo a newer one)
#  3. only a row over the limit is called too big; another refusal is an ordinary failure, without a request per row
#  4. export works while a row is too big, and the file holds that row too
#  5. the red pill gives the real reason; 6. no login screen over the "account deleted" page
#  7. every timer value is a number; 8. a task saved during a full read does not vanish
from beta_harness import *
A = user("sara@example.com", "pass-a-123"); B = user("omar@example.com", "pass-b-456")
XSS = '<img src=x onerror="window.__xss=1">'
TODAY = testclock.today().isoformat()
stored = lambda pg: json.loads(pg.evaluate("localStorage.getItem('%s')" % SESS) or "null")
pill = lambda pg: pg.inner_text("#sync-t")
def part(fn):
    sb.refresh.clear(); sb.access.clear(); sb.offline = sb.fail_post = sb.fail_logout = False; sb.max_row = None
    b, ctx = context(p, *getattr(fn, "size", (400, 860)))
    try: fn(ctx)
    except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e).splitlines()[0][:200]))
    b.close()
def account(pg): pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
def put(pg, col, id, d): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).set(d)}", [col, id, d])

def posts(): return sum(1 for m, path in sb.log if m in ("POST", "PATCH") and path.endswith("/docs"))

def import_in_settings(ctx):
    pg = open_page(ctx); login(pg, "omar@example.com", "pass-b-456"); pg.evaluate("goView('settings')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("!!setDraft"), "setup: Settings is open")
    d = {"config": {"areas": {"list": [["work", "شغل من الملف"], ["study", "مذاكرة"]], "names": {"work": "شغل من الملف", "study": "مذاكرة"}, "kinds": {}, "hidden": []}, "routine": {"items": [{"id": "r1", "t": "روتين من الملف"}]}}}
    open("beta_imp_r2.json", "w", encoding="utf8").write(json.dumps({"data": d}, ensure_ascii=False))
    account(pg); pg.set_input_files("#bt-imp", "beta_imp_r2.json"); pg.wait_for_timeout(2500); os.remove("beta_imp_r2.json")
    pg.click('[data-bt="close-acc"]'); r = pg.evaluate("[setDraft&&setDraft.list[0][1],setDraft&&setDraft.routine.map(i=>i.t).join()]")
    ok(r == ["شغل من الملف", "روتين من الملف"], "Settings shows the imported sections and routine: %s" % r)

def signin_elsewhere(ctx):
    one = open_page(ctx); login(one, "sara@example.com", "pass-a-123"); one.on("dialog", lambda d: d.dismiss())
    k = "sbdb:%s:pending" % A
    one.evaluate("db.pending.tasks=[{t:'update',id:'x1',d:{pri:'red'}}];db.authBad=true")
    two = ctx.new_page(); two.goto(SITE); two.wait_for_timeout(700)
    two.evaluate("k=>{localStorage.removeItem(k);const s=JSON.parse(localStorage.getItem('%s'));s.user={id:'other',email:'o@example.com'};s.access_token='zz';localStorage.setItem('%s',JSON.stringify(s))}" % (SESS, SESS), k)
    one.wait_for_timeout(800)
    ok(one.evaluate("k=>localStorage.getItem(k)", k) is None, "a sign-in in another tab: the sent edit is not put back in the queue")

def other_400(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); sb.bad_400 = True; c = posts()
    pg.evaluate("for(let i=0;i<8;i++)db.collection('notes').doc('nx'+i).set({text:'نوت',createdAt:i})"); pg.wait_for_timeout(1800)
    ok("كبير" not in pill(pg) and "مش متصل" in pill(pg), "another kind of refusal is not called too big: " + pill(pg))
    ok(posts() - c <= 2, "and does not send a request per row: %d" % (posts() - c)); sb.bad_400 = False; pg.wait_for_timeout(9000)
    ok("nx7" in sb.rows_of(A, "notes"), "it is tried again by itself")

def export_big(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123"); sb.max_row = 3000
    put(pg, "notes", "nbig", {"title": "نوت طويلة", "text": "ك" * 4000, "createdAt": 1}); pg.wait_for_timeout(2500)
    pg.evaluate("window._t='';const o=toast;toast=function(m,...r){_t=m;return o(m,...r)};db.lastErr=''"); pg.click("#sync"); pg.wait_for_timeout(200)
    ok("كبير" in pg.evaluate("_t"), "the red pill says what is too big: " + pg.evaluate("_t"))
    account(pg)
    with pg.expect_download(timeout=5000) as dl: pg.click('[data-bt="export"]')
    j = json.load(open(dl.value.path(), encoding="utf8"))
    ok(len(j["data"].get("notes", {}).get("nbig", {}).get("text", "")) == 4000, "export works, and the file holds the row that is not saved yet")
    pg.evaluate("sbOther=true;db.pending={};db.files.notes.bad={};setSync('err',db.why())"); pg.evaluate("document.querySelector('#sync').click()"); pg.wait_for_timeout(200)
    ok("حساب تاني" in pg.evaluate("_t"), "the red pill says another account is open: " + pg.evaluate("_t"))

def wiped(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    pg.evaluate("btWipeLocal();document.body.innerHTML='<p>تم</p>';db.poll()"); pg.wait_for_timeout(1500)
    ok(pg.locator("#bt-login").count() == 0, "account deleted: no login screen over the last page")

def timer(ctx):
    sb.put(A, "settings", "pomo", {"focus": "25x", "vol": XSS, "extra": XSS, "auto": True}); pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    r = pg.evaluate("[pset.focus,pset.vol,'extra' in pset,pset.auto]"); ok(r == [25, 80, False, True], "timer settings: numbers and switches only: %s" % r); sb.drop(A, "settings", "pomo")

def full_read(ctx):
    pg = open_page(ctx); login(pg, "sara@example.com", "pass-a-123")
    pg.evaluate("(()=>{const o=db.rows;let once=true;db.rows=async function(n,l){const r=await o.call(this,n,l);if(!l&&n==='tasks'&&once){once=false;await new Promise(r=>setTimeout(r,2500))}return r};window._p=db.fetch('tasks')})()"); pg.wait_for_timeout(200)
    add_task(pg, "تاسك وقت القراية", 1600); pg.evaluate("_p"); ok(pg.evaluate("tasks.some(t=>t.title==='تاسك وقت القراية')"), "a task saved during a full read does not vanish")

with sync_playwright() as p:
    for fn in (import_in_settings, signin_elsewhere, other_400, export_big, wiped, timer, full_read): part(fn)
done()
