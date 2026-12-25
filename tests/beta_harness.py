# Shared setup for the beta tests added after the Dec 2026 review (t_beta_session, t_beta_store, t_beta_roundtrip):
# the built beta page served against the fake Supabase (sb_mock.py). All names and data here are invented.
import fontmock
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, re, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open(os.environ.get("BETA_HTML", "../build/beta_full.html"), encoding="utf8").read()
LAST = re.findall(r'\{id:"([0-9a-z-]+)",items:\[', HTML)[-1]     # newest «اللي جد» release: an account that has seen it gets no card
SESS = "daftar-beta-session"
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def done(): print(len(fails), "failures")

sb = FakeSupabase(KEY)

def user(email, pw):
    """an account that already did the welcome and the tour, so a test starts on the Today page"""
    uid = sb.add_user(email, pw)
    sb.put(uid, "config", "app", {"name": "دفتر تجربة", "welcomed": True, "introDone": True, "seenRelease": LAST})
    return uid

def context(p, w=400, h=860):
    b = p.chromium.launch(); return b, device(b, w, h)

def device(b, w=400, h=860):
    """a browser with its own storage: a second one is another device of the same person"""
    ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": w, "height": h}, reduced_motion="reduce", accept_downloads=True); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    fontmock.install(ctx)
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    return ctx

def open_page(ctx):
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(700)
    return pg

# what the page was doing when it did not finish: a timeout alone does not say (it happens now and then on CI only)
STUCK = """()=>{const d=typeof db!=='undefined'&&db,b=document.getElementById('bt-go');return {
  loginShown:!!document.getElementById('bt-login'),button:b&&b.textContent,off:b&&b.disabled,message:(document.getElementById('bt-err')||{}).textContent,
  sync:(document.getElementById('sync-t')||{}).textContent,busy:!!d&&d.busy(),waiting:d&&Object.fromEntries(Object.entries(d.pending||{}).map(([k,v])=>[k,(v||[]).length])),
  files:d&&Object.fromEntries(Object.entries(d.files||{}).filter(([,f])=>!f.loaded||f.saving||f.stuck||f.retry).map(([k,f])=>[k,{loaded:!!f.loaded,saving:!!f.saving,stuck:!!f.stuck,retry:f.retry||0}]))}}"""

def loaded(pg):
    """wait until the notebook has its first copy of the tasks and nothing is waiting to be sent"""
    try: pg.wait_for_function("typeof db!=='undefined'&&db&&db.files&&db.files.tasks&&db.files.tasks.loaded&&!db.busy()", timeout=15000)
    except Exception as e: raise AssertionError("the notebook did not finish loading: " + json.dumps(pg.evaluate(STUCK), ensure_ascii=False)[:900] + " script errors: " + str(pg.errs)[:300]) from e
    pg.wait_for_timeout(300)

def login(pg, email, pw):
    pg.fill("#bt-email", email); pg.fill("#bt-pw", pw); pg.click("#bt-go"); loaded(pg)

def add_task(pg, title, wait=2300):
    pg.click("#qa-title"); pg.fill("#qa-title", title); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(wait)

def titles(uid, col="tasks"):
    return [v.get("title") for v in sb.rows_of(uid, col).values()]

# ---- for the tests of two tabs and of a server that does not answer (Dec 2026, #45 step 3)
TODAY = testclock.today().isoformat()
def T(title, **k): return {"title": title, "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1, "notes": "", **k}
def put(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).set(d)}", [col, id, d])
def upd(pg, id, d, col="tasks"): pg.evaluate("([c,i,d])=>{db.collection(c).doc(i).update(d)}", [col, id, d])
def pill(pg): return pg.inner_text("#sync-t")
def posts(): return sum(1 for m, path in sb.log if m in ("POST", "PATCH") and path.endswith("/docs"))
def until(pg, cond, ms=8000):
    """wait for a result instead of a fixed time"""
    for _ in range(ms // 100):
        if cond(): return True
        pg.wait_for_timeout(100)
    return bool(cond())
def two_tabs(ctx, email, pw):
    one = open_page(ctx); login(one, email, pw); two = open_page(ctx); loaded(two)
    for pg in (one, two): pg.on("dialog", lambda d: d.accept())
    return one, two
def run_parts(fns):
    """each part has a fresh browser and an empty account (only its settings stay); a crash fails that part only"""
    with sync_playwright() as p:
        for fn in fns:
            sb.refresh.clear(); sb.access.clear(); sb.offline = False; sb.max_row = sb.hold = sb.limit = None; sb.held = []; sb.fail_patch = set(); sb.refuse = set()
            sb.forced = []
            for k in [k for k in sb.docs if k[1] != "config" or k[2] == "eventlog"]: sb.drop(*k)
            b, ctx = context(p)
            try: fn(ctx)
            except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e).splitlines()[0][:200]))
            b.close()
    done()
