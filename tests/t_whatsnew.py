# 30 Nov 2026: «اللي جد» card in the friends beta. After an update, an account that already finished the first-run tour sees ONE card
# listing what changed, once; a brand-new account gets the tour and no card (it is remembered as seen). Remembered in config/app.seenRelease.
# 22 Dec 2026: the card is now a notification every notebook gets (not only the beta): it does not block the page, and Settings keeps the
# whole list. The code moved from patch_beta.py to src/js/26_news.js, so NEWS/newsShow/#bt-new became NEWS/newsShow/#news.
import fontmock
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
import re, harness
from harness import page, until
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open(os.environ.get("BETA_HTML", "../build/beta_full.html"), encoding="utf8").read()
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
    fontmock.install(ctx)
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
    ok(until(pg, "document.getElementById('news')") and pg.is_visible("#news"), "existing account: the «what's new» card appears")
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
    pg.reload(); pg.wait_for_timeout(2600)
    ok(pg.locator("#news").count() == 0, "after reload it does not come back")
    # a newer release appears later: only the NEW items are shown
    pg.evaluate("NEWS.push({id:'2099-01-01',items:['تعديل جديد جداً']});newsShow('%s')" % latest); pg.wait_for_timeout(300)
    t2 = pg.inner_text("#news")
    ok("تعديل جديد جداً" in t2 and pg.locator("#news li").count() == 1, "a later release shows only what is newer than the last seen one")
    pg.focus("#news-ok"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    ok(pg.locator("#news").count() == 0, "Escape closes it when the keyboard is in it")
    # each account chooses for itself whether «المحتوى» is in its menu; it is saved in that account only
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(300)
    pg.uncheck("#mn-content"); pg.wait_for_timeout(2500)
    ok(sb.rows_of(OLD, "config").get("menu", {}).get("hidden") == ["content"] and "menu" not in sb.rows_of(NEW, "config"), "beta: hiding «المحتوى» is saved in this account's config/menu only")
    ok(pg.locator('[data-nav="content"]').count() == 0, "beta: «المحتوى» is gone from this account's menu")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()

    # ---------- the same account on a second device whose saved copy is older than the «read» mark
    b, pg = ctx_page(p)
    sb.docs[(OLD, "config", "app")].pop("seenRelease")
    login(pg, "old@example.com", "pass-old-1")
    ok(until(pg, "document.getElementById('news')"), "second device: unread, the card is there")
    sb.docs[(OLD, "config", "app")]["seenRelease"] = latest      # read on the phone meanwhile
    pg.reload()
    ok(until(pg, "newsSeen==='%s'" % latest), "second device: the mark arrives")
    pg.wait_for_timeout(1500)
    ok(pg.locator("#news").count() == 0, "second device: news read on the phone is not shown again")
    b.close()

    # ---------- brand-new account: tour, no card, and the release is marked as seen
    b, pg = ctx_page(p)
    login(pg, "new@example.com", "pass-new-1")
    pg.fill("#wl-name", "نور"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(2200)
    ok(pg.locator("#news").count() == 0, "new account: no «what's new» card during the welcome")
    pg.wait_for_timeout(500)
    ok(pg.evaluate("[...menuHide].sort().join(',')") == "journal", "new account starts with a smaller menu (the journal hidden): " + pg.evaluate("[...menuHide].join(',')"))
    ok(pg.locator('[data-nav="analytics"]').count() == 1 and pg.locator('[data-nav="journal"]').count() == 0, "new account: the journal is not in the menu, the analytics page with its week tab is")
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    pg.click(".tour-next"); pg.wait_for_timeout(1800)
    latest = pg.evaluate("NEWS[NEWS.length-1].id")
    app = sb.rows_of(NEW, "config").get("app", {})
    ok(app.get("introDone") is True and app.get("seenRelease") == latest, "new account: tour done and the current release counts as seen " + json.dumps(app, ensure_ascii=False))
    pg.reload(); pg.wait_for_timeout(2600)
    ok(pg.locator("#news").count() == 0, "new account: still no card after reload")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()

# ---------- Malek's own notebook (GitHub storage) gets the same notification
with page(1280, 900, news=None) as pg:
    ok(until(pg, "document.getElementById('news')"), "own notebook: the card appears too")
    n = pg.evaluate("new Set(NEWS.map(r=>r.id.slice(0,10))).size"); latest = pg.evaluate("NEWS[NEWS.length-1].id")
    pg.click("#news-all"); pg.wait_for_timeout(300)
    ok(pg.evaluate("view") == "settings" and pg.locator("#news").count() == 0, "«كل الجديد» opens Settings and closes the card")
    ok(pg.locator("[data-setsec=news] .news-rel").count() == n, "Settings lists every day that had news")
    ok(until(pg, "!db.busy()"), "saved"); pg.wait_for_timeout(300)
    ok(pg.gh.load_json("config")["app"]["seenRelease"] == latest, "remembered in the notebook's data, so every device knows")
    pg.reload(); pg.wait_for_timeout(2600)
    ok(pg.locator("#news").count() == 0, "own notebook: it does not come back")
with page(1280, 900, news=None) as pg:
    until(pg, "document.getElementById('news')")
    pg.evaluate("newsBoot({exists:true,data:()=>({seenRelease:NEWS[NEWS.length-1].id})})")
    ok(pg.locator("#news").count() == 0, "read on another device: the open card goes away here")
    # this device still runs an older page than the one that marked the news as read: nothing to show, and the mark is not moved back
    pg.evaluate("newsShow('2098-01-01')")
    ok(pg.evaluate("db.busy()") == False, "and nothing is written, so the mark is not moved back")
    ok(pg.locator("#news").count() == 0, "an account that has read a newer release sees no card on an old page")
    # markup in a release text stays text
    pg.evaluate("NEWS.push({id:'2099-01-01',items:['<img src=x onerror=window.__x=1>']});newsShow(NEWS[NEWS.length-2].id)")
    ok(pg.locator("#news li img").count() == 0 and "<img" in pg.inner_text("#news"), "release text is escaped")
fails += harness.fails

# ---------- it never sits on what you are using, and closing something else does not count as reading it
hit = "(q=>{const e=[...document.querySelectorAll(q)].filter(x=>x.offsetParent);return e.length&&e.every(x=>{const r=x.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !t||!t.closest('#news')})})"
for w, h in ((400, 860), (1280, 900)):
    with page(w, h, news=None) as pg:
        n0 = len(harness.fails); until(pg, "document.getElementById('news')"); tid = pg.evaluate("tasks.find(t=>isOpen(t)&&!t.parentId).id")
        pg.evaluate("openEditor(tasks.find(t=>t.id==='%s'))" % tid); pg.wait_for_timeout(300)
        ok(pg.evaluate(hit + "('#editor button')"), "%d: the task's own buttons are not under the card" % w)
        pg.evaluate("document.activeElement.blur()"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
        ok(pg.locator("#news").count() == 1, "%d: Escape for the task window leaves the news unread" % w)
        pg.evaluate("startPomo('%s')" % tid); pg.wait_for_timeout(400)
        ok(pg.evaluate(hit + "('#pomo button')"), "%d: the running timer's buttons are not under the card" % w)
        if w == 400:
            pg.click('#tabs button:last-child'); pg.wait_for_timeout(400)
            ok(pg.evaluate("document.body.classList.contains('side-open')") and pg.evaluate(hit + "('#side .nv')"), "phone: «المزيد» opens over the card")
fails += [x for x in harness.fails if x not in fails]

# ---------- two changes announced for the same days: the one that lands later is seen too, although its id sorts before the newest one
with page(1280, 900, news=None) as pg:
    until(pg, "document.getElementById('news')"); pg.evaluate("NEWS.splice(0,NEWS.length,...['2026-12-21','2026-12-22c','2026-12-22g'].map(id=>({id,items:['خبر '+id]})))")   # its own short list
    pg.click("#news-ok"); until(pg, "!db.busy()")
    app = pg.gh.load_json("config")["app"]
    ok(app["seenRelease"] == pg.evaluate("newsLast()") and app.get("seenNews", [])[-1:] == [app["seenRelease"]], "the account keeps which releases it has read")
    late = "2026-12-22z-late"; pg.evaluate("id=>{NEWS.push({id:'2099-01-01',items:['اللي نزل الأول']});newsRead();NEWS.splice(NEWS.length-1,0,{id,items:['اللي نزل بعده']})}", late); until(pg, "!db.busy()")
    app = pg.gh.load_json("config")["app"]; pg.evaluate("a=>newsBoot({exists:true,data:()=>a})", app); pg.evaluate("newsShow(newsSeen,newsIds)")
    ok("اللي نزل بعده" in pg.inner_text("#news") and pg.locator("#news li").count() == 1, "a release that landed late is shown, and only that one")
    pg.click("#news-ok"); until(pg, "!db.busy()"); app = pg.gh.load_json("config")["app"]
    ok(late in app["seenNews"] and app["seenRelease"] == "2099-01-01", "read: it does not come back, and the mark does not move back")
    ok(pg.evaluate("a=>newsFresh(a.seenRelease,a.seenNews).length", app) == 0 and pg.evaluate("newsFresh('2099-01-01').length") == 0 and pg.evaluate("newsFresh('2026-12-22c').length") == pg.evaluate("NEWS.filter(r=>r.id>'2026-12-22c').length"), "an account from before this list keeps its old mark")

# ---------- the rule: a change users notice is announced. Every file in changes/ has a «## news» part, or says «no news: why» (build.py checks
# the shape). The releases before 23 Dec 2026 are written in the script file itself.
ids = re.findall(r'\{id:"([^"]+)"', open(f"{S}/../src/js/26_news.js", encoding="utf8").read())
ok(ids == sorted(set(ids)) and all(re.fullmatch(r"\d{4}-\d\d-\d\d[a-z]?", i) for i in ids) and ids[-1] == "2026-12-22g", "the old releases are as they were; new ones go in changes/")
live = re.findall(r'\{id:"([^"]+)"', open(f"{S}/../build/stage.html", encoding="utf8").read().split("const NEWS=[")[1].split("\n];")[0])
ok(live == sorted(set(live)), "release ids in the built page are in order, no repeats %s" % live[-3:])
print(len(fails), "failures")
