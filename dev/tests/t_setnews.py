import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
# 22 Dec 2026: findings from the full review of #113 (settings page in groups, «جديد في دفترك» for every account).
# 1. an open news card is not rebuilt when another setting is saved: keyboard focus on «تمام» stays there
# 2. closing the card never moves the account's mark back (an older page must not undo a newer page's «read»)
# 3. «كل الجديد» lands on the news group in Settings and puts the keyboard there
# 4. the card is a labelled region, not a live status that re-reads the whole list
# 5. the settings helpers escape the names they put into HTML (CLAUDE.md: everything that reaches HTML goes through esc())
# 6. «عدّل الأهداف» goes to the goals group like the index does (focus on it, marked in the index)
# 7. on a touch screen the index buttons are at least 44px high

# --- 1, 4
with page(1280, 900, news=None) as pg:
    until(pg, "!!document.getElementById('news')", 8000)
    pg.evaluate("window._n=document.getElementById('news')"); pg.focus("#news-ok")
    pg.evaluate("db.collection('config').doc('menu').set({hidden:[]})"); pg.wait_for_timeout(2500)
    ok(pg.evaluate("window._n.isConnected"), "another setting saved: the open card is the same card")
    ok(pg.evaluate("document.activeElement&&document.activeElement.id") == "news-ok", "another setting saved: focus stays on «تمام»")
    role = pg.evaluate("[document.getElementById('news').getAttribute('role'),document.getElementById('news').getAttribute('aria-labelledby')]")
    ok(role[0] == "region" and role[1] and pg.evaluate("!!document.getElementById(%r)" % role[1]), "the card is a region named by its heading: %s" % role)

# --- 2
with page(1280, 900) as pg:
    # a newer page (another device) already wrote a later mark; this page then gets «تمام» pressed (e.g. a card left open)
    pg.evaluate("db.collection('config').doc('app').update({seenRelease:'2099-01-01'})")
    until(pg, "newsSeen==='2099-01-01'", 8000); pg.wait_for_timeout(1500)
    pg.evaluate("newsRead()"); pg.wait_for_timeout(2500)
    v = (pg.gh.load_json("config").get("app") or {}).get("seenRelease")
    ok(v == "2099-01-01", "a newer mark from another page is not moved back by «تمام» here: " + str(v))

# --- 3
with page(1280, 900, news=None) as pg:
    until(pg, "!!document.getElementById('news')", 8000)
    pg.click("#news-all"); pg.wait_for_timeout(900)
    ok(pg.evaluate("view") == "settings", "«كل الجديد» opens Settings")
    ok(pg.evaluate("!!(document.activeElement&&document.activeElement.closest('[data-setsec=news]'))"), "«كل الجديد» puts the keyboard on the news group")
    ok(pg.evaluate("document.querySelector('[data-setgo=news]').getAttribute('aria-current')") == "true", "«كل الجديد»: the index marks the news group")

# --- 5
with page(1280, 900) as pg:
    h = pg.evaluate("setRow('<i>اسم</i>','وصف','<b>x</b>')+setSec('k','<i>n</i>','<i>عنوان</i>','').html+setSwitch('<i>س</i>','','',true)")
    ok("<i>" not in h and "&lt;i&gt;" in h, "names and titles are escaped: " + h[:160])
    ok("<b>x</b>" in h, "the control itself is still HTML")

# --- 6
with page(1280, 900) as pg:
    pg.evaluate("goals=[{id:'g1',on:'area:study',h:3}];goView('focus')"); pg.wait_for_timeout(500)
    if pg.locator("[data-goto-goals]").count():
        pg.locator("[data-goto-goals]").first.click(); pg.wait_for_timeout(900)
        ok(pg.evaluate("!!(document.activeElement&&document.activeElement.closest('[data-setsec=goals]'))"), "«عدّل الأهداف» puts the keyboard on the goals group")
        ok(pg.evaluate("document.querySelector('[data-setgo=goals]').getAttribute('aria-current')") == "true", "«عدّل الأهداف»: the index marks the goals group")
    else:
        ok(False, "the focus page shows «عدّل الأهداف»")

# --- 7
with page(400, 900) as pg:
    cdp = pg.context.new_cdp_session(pg); cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(400)
    ok(pg.evaluate("matchMedia('(pointer:coarse)').matches"), "touch emulation is on")
    hs = pg.evaluate("[...document.querySelectorAll('.set-nav button')].map(b=>Math.round(b.getBoundingClientRect().height))")
    ok(hs and min(hs) >= 44, "touch: index buttons are at least 44px: %s" % hs[:4])
done()
