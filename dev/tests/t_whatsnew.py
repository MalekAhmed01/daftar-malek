# 30 Nov 2026: «اللي جد» card in the friends beta. After an update, an account that already finished the first-run tour sees ONE card
# listing what changed, once; a brand-new account gets the tour and no card (it is remembered as seen). Remembered in config/app.seenRelease.
# 22 Dec 2026: the card is now a notification every notebook gets (not only the beta): it does not block the page, and Settings keeps the
# whole list. The code moved from patch_beta.py to src/js/26_news.js, so NEWS/newsShow/#bt-new became NEWS/newsShow/#news.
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
    ok(pg.is_visible("#news"), "existing account: the «what's new» card appears")
    txt = pg.inner_text("#news") if pg.locator("#news").count() else ""
    ok(pg.locator("#news li").count() >= 1 and "تمام" in txt, "the card lists changes and has a «تمام» button")
    ok(not any(ch in txt for ch in "✦✓↳→←•") and not any(0x1F300 <= ord(ch) <= 0x1FAFF for ch in txt), "no emoji or decorative symbols in the card text")
    ok(pg.locator("#tour").count() == 0, "no tour on top of it")
    ok(pg.evaluate("(()=>{const r=document.getElementById('news').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight})()"), "phone: the whole card is on screen")
    pg.evaluate("goView('all')"); pg.wait_for_timeout(200)
    ok(pg.evaluate("view") == "all" and pg.evaluate("(()=>{const e=document.elementFromPoint(200,120);return !e.closest('#news,.welcome')})()"), "the page behind it can still be used")
    pg.click("#news-ok"); pg.wait_for_timeout(1800)
    latest = pg.evaluate("NEWS[NEWS.length-1].id")
    ok(pg.locator("#news").count() == 0, "«تمام» closes it")
    ok(sb.rows_of(OLD, "config")["app"].get("seenRelease") == latest and sb.rows_of(OLD, "config")["app"].get("welcomed") is True, "remembered in the account (seenRelease), the rest of config/app kept")
    pg.reload(); pg.wait_for_timeout(1800)
    ok(pg.locator("#news").count() == 0, "after reload it does not come back")
    # a newer release appears later: only the NEW items are shown
    pg.evaluate("NEWS.push({id:'2099-01-01',items:['تعديل جديد جداً']});newsShow('%s')" % latest); pg.wait_for_timeout(300)
    t2 = pg.inner_text("#news")
    ok("تعديل جديد جداً" in t2 and pg.locator("#news li").count() == 1, "a later release shows only what is newer than the last seen one")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    ok(pg.locator("#news").count() == 0, "Escape closes it")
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
    ok(pg.locator("#news").count() == 0, "new account: no «what's new» card during the welcome")
    pg.wait_for_timeout(500)
    ok(pg.evaluate("[...menuHide].sort().join(',')") == "journal,week", "new account starts with a smaller menu (week + journal hidden): " + pg.evaluate("[...menuHide].join(',')"))
    ok(pg.locator('[data-nav="week"]').count() == 0 and pg.locator('[data-nav="journal"]').count() == 0, "new account: those two are not in the menu")
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    pg.click(".tour-next"); pg.wait_for_timeout(1800)
    latest = pg.evaluate("NEWS[NEWS.length-1].id")
    app = sb.rows_of(NEW, "config").get("app", {})
    ok(app.get("introDone") is True and app.get("seenRelease") == latest, "new account: tour done and the current release counts as seen " + json.dumps(app, ensure_ascii=False))
    pg.reload(); pg.wait_for_timeout(1800)
    ok(pg.locator("#news").count() == 0, "new account: still no card after reload")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()

# ---------- Malek's own notebook (GitHub storage) gets the same notification
import re, datetime
from harness import page, until
import harness
with page(1280, 900, news=None) as pg:
    ok(until(pg, "document.getElementById('news')"), "own notebook: the card appears too")
    n = pg.evaluate("new Set(NEWS.map(r=>r.id.slice(0,10))).size"); latest = pg.evaluate("NEWS[NEWS.length-1].id")
    pg.click("#news-all"); pg.wait_for_timeout(300)
    ok(pg.evaluate("view") == "settings" and pg.locator("#news").count() == 0, "«كل الجديد» opens Settings and closes the card")
    ok(pg.locator("[data-setsec=news] .news-rel").count() == n, "Settings lists every day that had news")
    ok(until(pg, "!db.busy()"), "saved"); pg.wait_for_timeout(300)
    ok(pg.gh.load_json("config")["app"]["seenRelease"] == latest, "remembered in the notebook's data, so every device knows")
    pg.reload(); pg.wait_for_timeout(1500)
    ok(pg.locator("#news").count() == 0, "own notebook: it does not come back")
with page(1280, 900, news=None) as pg:
    until(pg, "document.getElementById('news')")
    pg.evaluate("newsBoot({exists:true,data:()=>({seenRelease:NEWS[NEWS.length-1].id})})")
    ok(pg.locator("#news").count() == 0, "read on another device: the open card goes away here")
    # this device still runs an older page than the one that marked the news as read: nothing to show, and the mark is not moved back
    pg.evaluate("newsShow('2098-01-01')")
    ok(pg.locator("#news").count() == 0, "an account that has read a newer release sees no card on an old page")
    # markup in a release text stays text
    pg.evaluate("NEWS.push({id:'2099-01-01',items:['<img src=x onerror=window.__x=1>']});newsShow(NEWS[NEWS.length-2].id)")
    ok(pg.locator("#news li img").count() == 0 and "<img" in pg.inner_text("#news"), "release text is escaped")
fails += harness.fails

# ---------- the rule: a change users notice is announced. The newest day in CHANGELOG.md needs a release of that day or later
# (a day with nothing to tell users says <!-- no-news --> under its heading).
log = open(f"{S}/../../CHANGELOG.md", encoding="utf8").read()
days = [(m[0], m[1]) for m in re.findall(r"^## (\d{4}-\d\d-\d\d)\n(.*?)(?=^## |\Z)", log, re.S | re.M) if "<!-- no-news -->" not in m[1]]
ids = re.findall(r'\{id:"([^"]+)"', open(f"{S}/../src/js/26_news.js", encoding="utf8").read())
ok(ids == sorted(set(ids)) and all(re.fullmatch(r"\d{4}-\d\d-\d\d[a-z]?", i) for i in ids), "release ids are dates, in order, no repeats")
ok(ids[-1][:10] >= max(d for d, _ in days), "the newest CHANGELOG day (%s) is announced in 26_news.js (last release %s)" % (max(d for d, _ in days), ids[-1]))
print(len(fails), "failures")
