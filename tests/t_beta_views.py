# A brand new beta account is EMPTY. Visit every screen, phone and laptop, light and dark: no script errors, no «undefined»/«NaN», nothing wider than the screen.
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, sys
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open("../build/beta_full.html", encoding="utf8").read()
SHOT = "--shots" in sys.argv
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
BAD = ["undefined", "NaN", "[object", "null"]

def run(p, w, h, scheme):
    sb = FakeSupabase(KEY); sb.add_user("new@example.com", "pw-123456")
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce"); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body=""))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.abort())
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(500)
    pg.fill("#bt-email", "new@example.com"); pg.fill("#bt-pw", "pw-123456"); pg.click("#bt-go"); pg.wait_for_timeout(900)
    pg.fill("#wl-name", "تجربة"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(600)
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    tag = f"{w}-{scheme}"
    keys = pg.evaluate("[...document.querySelectorAll('#side .nv[data-nav], #tabs [data-view]')].map(e=>e.dataset.nav||e.dataset.view)")
    keys = list(dict.fromkeys(keys + ["today", "upcoming", "all", "area:work", "clients", "proj", "journal", "files", "settings"]))
    for k in keys:
        try:
            if k == "settings": pg.evaluate("document.getElementById('open-settings').click()")
            else: pg.evaluate(f"goView({k!r})")
        except Exception as e:
            ok(False, f"{tag} {k}: could not open ({str(e)[:80]})"); continue
        pg.wait_for_timeout(350)
        txt = pg.inner_text("#view") if pg.locator("#view").count() else ""
        bad = [x for x in BAD if x in txt]
        over = pg.evaluate("document.documentElement.scrollWidth>innerWidth+1")
        ok(not bad and not over and len(txt.strip()) > 0, f"{tag} {k}: shows something sensible" + (f" BAD={bad}" if bad else "") + (" OVERFLOW" if over else ""))
        if SHOT: pg.screenshot(path=f"bv_{tag}_{k.replace(':','_')}.png")
    pg.evaluate("menuHide=new Set();goView('notes')"); pg.wait_for_timeout(200)
    segs = pg.evaluate("[...document.querySelectorAll('#segs button')].map(b=>b.dataset.nav)")
    ok(segs == ["notes", "journal", "files"], f"{tag}: accounts have the library (#45), so the notes switch has three: {segs}")
    ok(errs == [], f"{tag}: no script errors {errs}")
    b.close()

with sync_playwright() as p:
    for w, h in ((390, 844), (1366, 800)):
        for scheme in ("light", "dark"):
            run(p, w, h, scheme)
print(len(fails), "failures")
