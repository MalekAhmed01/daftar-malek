# 26 Dec, from our review of the watch page as pages (#243): everything on it can be seen and pressed on a phone, on its side, on a very wide screen and with the keyboard.
from watchmock import *

def big(pg):
    pg.set_viewport_size({"width": 2560, "height": 1300}); seed(pg); item(pg, 0); ok(pg.evaluate("ctZoom()") > 1 and over_slot(pg), "on a very wide screen the player is over its place: %s %s" % (box(pg, "#view .wv-slot"), box(pg, "#wv-player"))); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.wait_for_timeout(400); b = box(pg, "#view .wv-notes"); f = box(pg, "#wv-player.wv-float"); ok(b["y"] + b["height"] <= 1301 and f["x"] >= 0 and f["y"] >= 0 and f["x"] + f["width"] <= 2561 and f["y"] + f["height"] <= 1301, "and in the full screen the notes end on the screen, with the floating video inside it: %s %s" % (b, f)); t = box(pg, "#wv-player .wv-mini-title"); pg.mouse.move(t["x"] + 40, t["y"] + 20); pg.mouse.down(); pg.mouse.move(t["x"] + 640, t["y"] - 380, steps=6); pg.mouse.up(); g = box(pg, "#wv-player"); ok(abs(g["x"] - f["x"] - 600) < 8 and abs(g["y"] - f["y"] + 400) < 8, "and a drag there goes where the mouse goes: %s %s" % (f, g))

def windows(pg):
    seed(pg); go(pg, "list/c_a"); act = "document.activeElement.id"
    pg.locator(card(pg, W[0]) + " [data-wv-menu]").click(); pg.click(".pop [data-wv-ren]"); pg.wait_for_timeout(150); ok(pg.evaluate(act) == "wv-name", "renaming from a menu: the cursor is in the box: %s" % pg.evaluate(act)); pg.keyboard.type("اسم"); pg.keyboard.press("Enter"); ok(stored(pg, lambda: rows(pg)[W[0]]["title"] == "اسم"), "and what is typed is the name"); pg.wait_for_timeout(300); ok(pg.evaluate("document.activeElement.dataset.wvMenu") == W[0], "then the keyboard is on the same card: %s" % pg.evaluate("document.activeElement.outerHTML.slice(0,90)"))
    pg.locator("#view [data-wv-lmenu]").click(); pg.click(".pop [data-wv-lren]"); pg.wait_for_timeout(150); pg.keyboard.type("قائمتي"); pg.keyboard.press("Enter"); ok(stored(pg, lambda: rows(pg)["c_a"]["title"] == "قائمتي"), "a list too"); pg.wait_for_timeout(300); ok(pg.evaluate("document.activeElement.dataset.wvLmenu") == "c_a", "and its button has the focus")
    pg.focus("#view [data-wv-add]"); pg.keyboard.press("Enter"); pg.keyboard.type("https://youtu.be/" + YT); pg.keyboard.press("Enter"); stored(pg, lambda: "w" + YT in rows(pg)); pg.wait_for_timeout(500); ok(pg.evaluate("'wvAdd' in document.activeElement.dataset"), "after adding, the focus is on the add button")
    # a menu that is open does not stay over another page
    item(pg, 0); pg.click("#view .wv-tools [data-wv-menu]"); ok(pg.locator(".pop").count() == 1, "setup: a menu"); pg.evaluate("history.back()"); pg.wait_for_timeout(400); ok(pg.locator(".pop").count() == 0, "Back closes the menu")

def numbers(pg):
    seed(pg); go(pg, ""); ok("عرض الكل 2" in pg.inner_text("#view [data-wv-shelf=c_a]").replace("\n", " ") and pg.inner_text("#view .wv-tabs [data-wv-go='list/c_a'] small") == "2", "«show all» counts what its page shows: %r" % pg.inner_text("#view [data-wv-shelf=c_a] .wv-parth"))

def fits(w, h):
    with page(w, h, build=SB_BUILD) as pg:
        seed(pg, **{LID: {"kind": "list", "ref": PL, "ytId": V[0], "title": "قائمة", "list": "", "done": False, "pos": 0, "dur": 0, "addedAt": 5, "openedAt": 0}}); go(pg, "item/" + LID); f = player(pg); until(pg, "wvIds.length"); f.evaluate("say({playerState:1,playlistIndex:0,currentTime:754,duration:2706})"); until(pg, "document.querySelector('[data-wv-time]').textContent.includes('/')")
        bad = pg.evaluate("""()=>{const c=document.querySelector('#view .wv-ctl').getBoundingClientRect();return [...document.querySelectorAll('#view .wv-ctl button')].filter(b=>{const r=b.getBoundingClientRect();return r.right>c.right+1||r.left<c.left-1||r.width<%d}).map(b=>b.getAttribute('aria-label'))}""" % 38); ok(bad == [], f"{w}: every button of the player is in its row: {bad}")
        if w < 600:
            pg.evaluate("db.collection('tasks').doc('t9').set({title:'مهمة',area:'work',pri:'blue',status:'open',createdAt:1})"); until(pg, "tasks.some(t=>t.id==='t9')"); pg.evaluate("startPomo('t9')"); until(pg, "document.body.classList.contains('has-pomo')"); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.wait_for_timeout(500); n, p = box(pg, "#view .wv-notes"), box(pg, "#pomo"); ok(n["y"] + n["height"] <= p["y"] + 1 and p["y"] + p["height"] >= h - 1, f"{w}: in the full screen the timer is under the notes: {n} {p}")
            f.evaluate("say({currentTime:760})"); pg.evaluate("wvCol().doc('%s').update({title:'How to build a second brain in Obsidian for students of all ages'})" % LID); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(200); ok(pg.evaluate("getComputedStyle(document.querySelector('.wv-mini-title')).direction") == "ltr", "a long English name is read from its beginning")

def low():
    with page(844, 390, build=SB_BUILD) as pg:
        seed(pg); item(pg, 0); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.wait_for_timeout(400); b = box(pg, "#view .wv-box"); ok(b["height"] >= 100 and apart(b, box(pg, "#wv-player")) and over_slot(pg), "a phone on its side, full screen: there is room to write: %s" % b)
        pg.evaluate("()=>{wvUnfull()}"); pg.wait_for_timeout(500); pg.evaluate("r=>db.collection('watch').doc('%s').set(r)" % LID, {"kind": "list", "ref": PL, "ytId": V[0], "title": "قائمة", "list": "", "done": False, "pos": 0, "dur": 0, "addedAt": 5, "openedAt": 0}); until(pg, "watchList.length===4"); go(pg, "item/" + LID); player(pg).evaluate("say({playerState:1,playlistIndex:0,currentTime:754,duration:2706})"); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull"); pg.wait_for_timeout(400)
        out = pg.evaluate("[...document.querySelectorAll('#view .wv-ctl button')].filter(b=>b.getBoundingClientRect().bottom>innerHeight).map(b=>b.getAttribute('aria-label'))"); ok(out == [] and box(pg, "#view .wv-slot")["height"] >= 199 and over_slot(pg), "and every button of a list's player is on the screen: %s" % out)

run(big, windows, numbers, (fits, (390, 844)), (fits, (360, 740)), (fits, (1024, 768)), (low, ()))
