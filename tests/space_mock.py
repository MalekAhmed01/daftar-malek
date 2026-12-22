"""The shared space's backend for browser tests: the sign-in of sb_mock.py, and the space_* functions on the real schema (space_db.py)."""
import datetime, json, uuid
from urllib.parse import urlsplit
import testclock
from sb_mock import FakeSupabase, CORS
from space_db import SpaceDB
SITE = "https://space.example.test/"
URL, KEY = "https://example-project.supabase.co", "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"   # build_space.py's placeholders

class FakeSpace(FakeSupabase):
    def __init__(self, key=KEY):
        super().__init__(key); self.db = SpaceDB(); self.calls = []; self.fail = {}   # fail: {function: status, "lost" = done, but the answer never arrives, or "drop" = never arrived}
    def add_user(self, email, password):
        uid = super().add_user(email, password); self.db.user(email, uid); return uid
    def handle(self, route):
        req = route.request; path = urlsplit(req.url).path
        if self.offline or req.method == "OPTIONS" or not path.startswith("/rest/v1/rpc/space_"): return super().handle(route)
        def out(status, body): route.fulfill(status=status, headers={**CORS, "content-type": "application/json"}, body=json.dumps(body))
        fn = path.rsplit("/", 1)[1]; self.calls.append(fn); bearer = (req.headers.get("authorization") or "").replace("Bearer ", "")
        if req.headers.get("apikey") != self.key: return out(401, {"message": "No API key"})
        if bearer and bearer not in self.access: return out(401, {"message": "JWT expired"})
        f = self.fail.get(fn)
        if f == "drop": self.fail.pop(fn); return route.abort("connectionreset")
        if isinstance(f, int): return out(f, {"message": "boom"})
        st, body = self.db.ask(op="rpc", uid=self.access.get(bearer), fn=fn, args=json.loads(req.post_data or "{}"))
        if f == "lost": self.fail.pop(fn); return route.abort("connectionreset")
        out(st, body)

def person(chrome, sb, html, w=1280, h=900, scheme="light", init="", **kw):
    """One person's browser on the page. pg.errs = script errors and refusals by the page's policy; pg.asked = every address it asked for."""
    ctx = chrome.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce", timezone_id=testclock.TZ, **kw)
    testclock.install(ctx); ctx.route("https://example-project.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html))
    if init: ctx.add_init_script(init)
    return tab(ctx)
def tab(ctx):
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.on("console", lambda m: pg.errs.append(m.text) if "Content Security Policy" in m.text or "Refused to" in m.text else None)
    pg.asked = []; pg.on("request", lambda r: pg.asked.append(r.url)); return pg

def until(pg, js, arg=None, timeout=9000):
    # always a function: the page's policy forbids eval, which a plain expression would need
    try: pg.wait_for_function(js if "=>" in js.split("(")[0] or js.startswith("()") else "()=>" + js, arg=arg, timeout=timeout); return True
    except Exception: return False
sees = lambda pg, t, **k: until(pg, "t=>document.getElementById('app').innerText.includes(t)", t, **k)
gone = lambda pg, t: until(pg, "t=>!document.getElementById('app').innerText.includes(t)", t)
toast = lambda pg, t: until(pg, "t=>document.getElementById('toast').innerText.includes(t)", t)
def btn(pg, name, within="body", exact=True): return pg.locator(within).get_by_role("button", name=name, exact=exact)
def row(pg, title): return pg.locator(".item").filter(has=pg.locator("b", has_text=title))

PW = "synthetic-pass-1"
class Pair:
    """A space that is already going, for the tests of what goes wrong: Nour owns it, Tarek is in it, Sara has an account elsewhere.
    Rows are written straight through the database's own functions; the browsers are for what the test is about."""
    def __init__(self, chrome, html):
        self.chrome, self.html, self.sb = chrome, html, FakeSpace(); self.db = self.sb.db
        self.nour, self.tarek, self.sara = (self.sb.add_user(f"{m}@example.invalid", PW) for m in ("nour", "tarek", "sara"))
        self.sp = self.space("شغل الفيديوهات"); self.join(self.tarek, "طارق"); self.me, self.him = (self.db.rpc(u, "space_state", p_space=self.sp)["me"] for u in (self.nour, self.tarek))
    def space(self, name): i = new(); self.db.rpc(self.nour, "space_create", p_id=i, p_name=name, p_my_name="نور"); return i
    def token(self): return self.db.rpc(self.nour, "space_invite_create", p_space=self.sp)["token"]
    def join(self, uid, name): self.db.rpc(uid, "space_invite_accept", p_token=self.token(), p_name=name)
    def client(self, name, sp=None): c = new(); self.db.rpc(self.nour, "space_client_save", p_space=sp or self.sp, p_id=c, p_name=name); return c
    def deal(self, c, uid=None, start=-10, end=20, count=3, **k): d = new(); self.db.rpc(uid or self.nour, "space_deal_save", p_space=self.sp, p_client=c, p_id=d, p_count=count, p_starts=day(start), p_ends=day(end), **k); return d
    def video(self, c, title, who=None, uid=None, due=None): i = new(); self.db.rpc(uid or self.nour, "space_item_save", p_space=self.sp, p_client=c, p_id=i, p_kind="video", p_title=title, p_assignees=who or [self.me], p_due=due); return i
    def move(self, i, a, b, uid=None): self.db.rpc(uid or self.nour, "space_item_stage", p_space=self.sp, p_id=i, p_from=a, p_to=b)
    def titles(self, c): return [r["title"] for r in self.db.admin(f"select title from public.space_items where client_id='{c}' order by created_at")["rows"]]
    def current(self, c): return self.db.admin(f"select d.count, d.version, d.terms, p.price::text from public.space_deals d join public.space_prices p on p.deal_id=d.id where client_id='{c}' and archived_at is null")["rows"][0]
    def login(self, pg, who="nour"): pg.fill("[name=email]", f"{who}@example.invalid"); pg.fill("[name=pw]", PW); btn(pg, "ادخل").click()
    def open(self, who="nour", at="#/", **k): pg = person(self.chrome, self.sb, self.html, **k); pg.goto(SITE + at); pg.wait_for_selector("[name=email]"); self.login(pg, who); pg.wait_for_selector("#tabs, #deal"); return pg
def go(pg, h, sel="#deal"): pg.evaluate("h=>{location.hash=h}", h); pg.wait_for_selector(sel)
val = lambda pg, s: pg.input_value(s) if pg.locator(s).count() else None
new = lambda: str(uuid.uuid4())
day = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()
