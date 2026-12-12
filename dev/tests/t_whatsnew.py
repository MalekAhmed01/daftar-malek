# 30 Nov 2026: «اللي جد» card in the friends beta. After an update, an account that already finished the first-run tour sees ONE card
# listing what changed, once; a brand-new account gets the tour and no card (it is remembered as seen). Remembered in config/app.seenRelease.
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open(os.environ.get("BETA_HTML", "../beta_full.html"), encoding="utf8").read()
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)

sb = FakeSupabase(KEY)
OLD = sb.add_user("old@example.com", "pass-old-1")      # finished the tour long ago, never saw a release card
NEW = sb.add_user("new@example.com", "pass-new-1")      # first time ever
sb.docs[(OLD, "config", "app")] = {"name": "دفتر قديم", "welcomed": True, "introDone": True}

def ctx_page(p):
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": 400, "height": 860}, reduced_motion="reduce"); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body='@font-face{font-family:"Readex Pro";src:url("https://fonts.gstatic.com/r.ttf")}'))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/ttf", body=open(f"{S}/fonts/ReadexPro.ttf", "rb").read()))
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    return b, pg

def login(pg, email, pw):
    pg.goto(SITE); pg.wait_for_timeout(700)
    pg.fill("#bt-email", email); pg.fill("#bt-pw", pw); pg.click("#bt-go"); pg.wait_for_timeout(1500)

with sync_playwright() as p:
    # ---------- existing account: sees the card once
    b, pg = ctx_page(p)
    login(pg, "old@example.com", "pass-old-1")
    ok(pg.is_visible("#bt-new"), "existing account: the «what's new» card appears")
    txt = pg.inner_text("#bt-new") if pg.locator("#bt-new").count() else ""
    ok(pg.locator("#bt-new li").count() >= 1 and "تمام" in txt, "the card lists changes and has a «تمام» button")
    ok(not any(ch in txt for ch in "✦✓↳→←•") and not any(0x1F300 <= ord(ch) <= 0x1FAFF for ch in txt), "no emoji or decorative symbols in the card text")
    ok(pg.locator("#tour").count() == 0, "no tour on top of it")
    pg.screenshot(path="beta_whatsnew.png")
    pg.click("#bt-new-ok"); pg.wait_for_timeout(1800)
    latest = pg.evaluate("BT_RELEASES[BT_RELEASES.length-1].id")
    ok(pg.locator("#bt-new").count() == 0, "«تمام» closes it")
    ok(sb.rows_of(OLD, "config")["app"].get("seenRelease") == latest and sb.rows_of(OLD, "config")["app"].get("welcomed") is True, "remembered in the account (seenRelease), the rest of config/app kept")
    pg.reload(); pg.wait_for_timeout(1800)
    ok(pg.locator("#bt-new").count() == 0, "after reload it does not come back")
    # a newer release appears later: only the NEW items are shown
    pg.evaluate("BT_RELEASES.push({id:'2099-01-01',items:['تعديل جديد جداً']});btWhatsNew('%s')" % latest); pg.wait_for_timeout(300)
    t2 = pg.inner_text("#bt-new")
    ok("تعديل جديد جداً" in t2 and pg.locator("#bt-new li").count() == 1, "a later release shows only what is newer than the last seen one")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    ok(pg.locator("#bt-new").count() == 0, "Escape closes it")
    # each account chooses for itself whether «المحتوى» is in its menu; it is saved in that account only
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(300)
    pg.uncheck("#mn-content"); pg.wait_for_timeout(2500)
    ok(sb.rows_of(OLD, "config").get("menu", {}).get("hidden") == ["content"] and "menu" not in sb.rows_of(NEW, "config"), "beta: hiding «المحتوى» is saved in this account's config/menu only")
    ok(pg.locator('[data-nav="content"]').count() == 0, "beta: «المحتوى» is gone from this account's menu")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()

    # ---------- brand-new account: tour, no card, and the release is marked as seen
    b, pg = ctx_page(p)
    login(pg, "new@example.com", "pass-new-1")
    pg.fill("#wl-name", "نور"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(2200)
    ok(pg.locator("#bt-new").count() == 0, "new account: no «what's new» card during the welcome")
    pg.wait_for_timeout(500)
    ok(pg.evaluate("[...menuHide].sort().join(',')") == "journal,week", "new account starts with a smaller menu (week + journal hidden): " + pg.evaluate("[...menuHide].join(',')"))
    ok(pg.locator('[data-nav="week"]').count() == 0 and pg.locator('[data-nav="journal"]').count() == 0, "new account: those two are not in the menu")
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    pg.click(".tour-next"); pg.wait_for_timeout(1800)
    latest = pg.evaluate("BT_RELEASES[BT_RELEASES.length-1].id")
    app = sb.rows_of(NEW, "config").get("app", {})
    ok(app.get("introDone") is True and app.get("seenRelease") == latest, "new account: tour done and the current release counts as seen " + json.dumps(app, ensure_ascii=False))
    pg.reload(); pg.wait_for_timeout(1800)
    ok(pg.locator("#bt-new").count() == 0, "new account: still no card after reload")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
print(len(fails), "failures")
