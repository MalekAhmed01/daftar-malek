# The people, the browsers and the helpers of the shared clients' tests (t_shared_clients.py, t_shared_work.py, t_shared_review.py). Everybody here is invented.
import testclock, fontmock
import json, re, sys, uuid
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
from shared_mock import FakeShared
SITE, BETA = "https://malekahmed01.github.io/daftar-malek/test/", "https://malekahmed01.github.io/daftar-malek/beta/"
def built(name):
    """the built page; it asks for news every half second instead of every 4, so the tests do not wait"""
    s = open("../build/" + name, encoding="utf8").read(); assert s.count("SH_POLL=4000") == 1; return s.replace("SH_POLL=4000", "SH_POLL=500")
HTML, BETA_HTML = built("stage_full.html"), built("beta_full.html")
LAST = re.findall(r'\{id:"([0-9a-z-]+)",items:\[', HTML)[-1]   # the «what is new» card counts as read
PW = "synthetic-pass-1"
fails = []
TRACE = []   # "tab:status:request" of the scenario that runs
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def until(pg, js, arg=None, ms=12000):
    try: pg.wait_for_function(js, arg=arg, timeout=ms); return True
    except Exception: return False
sees = lambda pg, t, **k: until(pg, "t=>document.getElementById('view').innerText.includes(t)", t, **k)
gone = lambda pg, t: until(pg, "t=>!document.getElementById('view').innerText.includes(t)", t)
toast = lambda pg, t: until(pg, "t=>document.getElementById('toast').innerText.includes(t)", t)
named = lambda t: re.compile("^" + re.escape(t) + "(: .*)?$", re.S)   # a button of a row says which row after its own word: «تمت: مراجعة النصوص»
btn = lambda pg, name, within="#view": pg.locator(within).get_by_role("button", name=named(name))
new = lambda: str(uuid.uuid4())
def wait_db(pg, f, ms=8000):
    for _ in range(ms // 100):
        if f(): return True
        pg.wait_for_timeout(100)
    return False
mail = lambda who: who + "@example.invalid"

class World:
    """Nour owns a space and has a notebook on GitHub; Tarek has only an account; Sara has an account and nothing to do with them."""
    def __init__(self, p, space=True, joined=True):
        self.b = p.chromium.launch(); self.sb = FakeShared(); self.db = self.sb.db; self.pages = []
        self.nour, self.tarek, self.sara = (self.sb.add_user(mail(n), PW) for n in ("nour", "tarek", "sara"))
        if space: self.sp = new(); self.db.rpc(self.nour, "project_save", p_id=self.sp, p_name="عملاء الفيديو", p_my_name="نور")
        if space and joined: self.db.rpc(self.tarek, "project_invite_accept", p_token=self.token(), p_name="طارق")
    def token(self): return self.db.rpc(self.nour, "project_invite_create", p_project=self.sp)["token"]
    def client(self, name, uid=None): c = new(); self.db.rpc(uid or self.nour, "project_save", p_id=c, p_name=name, p_parent=self.sp); return c
    def clients(self): return [r["name"] for r in self.db.admin("select name from public.projects where parent_id is not null order by created_at, id")["rows"]]
    def browser(self, notebook=False, w=400, h=900, scheme="light", site=SITE, html=HTML):
        ctx = self.b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce", timezone_id=testclock.TZ); testclock.install(ctx)
        ctx.route("https://*.supabase.co/**", self.sb.handle); ctx.route(site + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)); fontmock.install(ctx)
        ctx.site = site; ctx.gh = None
        if notebook:
            ctx.gh = FakeGitHub(); ctx.gh.seed({"config": {"app": {"seenRelease": LAST}}, "tasks": {"t1": {"title": "مهمة خاصة", "area": "work", "pri": "blue", "status": "open", "client": "عميل خاص", "planDate": testclock.today().isoformat(), "createdAt": 1, "notes": ""}}})
            ctx.route("https://api.github.com/**", ctx.gh.handle)
            ctx.add_init_script("if(!localStorage.getItem('gh-cfg'))localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))")
        return ctx
    def tab(self, ctx, at=""):
        pg = ctx.new_page(); n = len(self.pages); pg.on("response", lambda r: TRACE.append("%d:%s:%s" % (n, r.status, r.url.split("/")[-1][:22])) if ("/auth/" in r.url or "/rpc/" in r.url) else None); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e))); self.pages.append(pg)
        pg.goto(ctx.site + at); return pg
    def open(self, who, at="#/shared", **k):
        """someone who is signed in, on the shared clients"""
        pg = self.tab(self.browser(**k), at); login(pg, who); return pg
    def end(self, name):
        errs = [e for pg in self.pages for e in pg.errs]; ok(errs == [], "%s: no script errors %s" % (name, errs[:3])); self.b.close(); self.db.close()
def login(pg, who, pw=PW): pg.wait_for_selector("#sh-email"); pg.fill("#sh-email", mail(who)); pg.fill("#sh-pw", pw); pg.locator("#sh-login button[type=submit]").click()

def run(*fns):
    """every part, or the ones named on the command line; a part that breaks does not stop the next"""
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    with sync_playwright() as p:
        for fn in fns:
            if only and fn.__name__ not in only: continue
            TRACE.clear(); before = len(fails)
            try: fn(p)
            except Exception as e: ok(False, "%s: crashed: %s" % (fn.__name__, str(e)[:1500]))
            if len(fails) > before: ok(False, "%s: asked %s" % (fn.__name__, " ".join(x for x in TRACE if "project_state" not in x)[-600:]))
    print(len(fails), "failures")
