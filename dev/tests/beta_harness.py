# Shared setup for the beta tests added after the Dec 2026 review (t_beta_session, t_beta_store, t_beta_roundtrip):
# the built beta page served against the fake Supabase (sb_mock.py). All names and data here are invented.
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, re, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open(os.environ.get("BETA_HTML", "../beta_full.html"), encoding="utf8").read()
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
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": w, "height": h}, reduced_motion="reduce", accept_downloads=True); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body='@font-face{font-family:"Readex Pro";src:url("https://fonts.gstatic.com/r.ttf")}'))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/ttf", body=open(f"{S}/fonts/ReadexPro.ttf", "rb").read()))
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    return b, ctx

def open_page(ctx):
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(700)
    return pg

def loaded(pg):
    """wait until the notebook has its first copy of the tasks and nothing is waiting to be sent"""
    pg.wait_for_function("typeof db!=='undefined'&&db&&db.files&&db.files.tasks&&db.files.tasks.loaded&&!db.busy()", timeout=15000)
    pg.wait_for_timeout(300)

def login(pg, email, pw):
    pg.fill("#bt-email", email); pg.fill("#bt-pw", pw); pg.click("#bt-go"); loaded(pg)

def add_task(pg, title, wait=2300):
    pg.click("#qa-title"); pg.fill("#qa-title", title); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(wait)

def titles(uid, col="tasks"):
    return [v.get("title") for v in sb.rows_of(uid, col).values()]
