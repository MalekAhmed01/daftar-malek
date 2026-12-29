# 27 Dec: the watch page on a phone: the video stays on the screen while typing, the bottom «+» adds a link there, and the small player has a way back.
from watchmock import *
from playwright.sync_api import Browser
_new = Browser.new_context
Browser.new_context = lambda self, **k: _new(self, **{**k, "has_touch": True, "is_mobile": True}) if k["viewport"]["width"] < 960 else _new(self, **k)

writing = "document.body.classList.contains('wv-writing')"
def seen(pg, sel):
    b = box(pg, sel); return b["y"] >= -1 and b["y"] + b["height"] <= pg.evaluate("innerHeight") + 1

def typing(w, h, kb):
    with page(w, h, build=SB_BUILD) as pg:
        seed(pg); f = item(pg, 0); f.evaluate("say({playerState:1,currentTime:240,duration:600})"); until(pg, "wvTime===240")
        ok(not pg.evaluate(writing), f"{w}: the page is as usual until something is typed")
        pg.click("#view .wv-box .cm-content"); pg.set_viewport_size({"width": w, "height": kb}); pg.keyboard.type("one\ntwo\nthree\nfour\nfive\nsix\nseven\neight")
        ok(until(pg, writing) and over_slot(pg), f"{w}: writing: the player is over its place")
        ok(seen(pg, "#view .wv-slot") and box(pg, "#view .wv-slot")["height"] >= 199, f"{w}: the whole video is on the screen with the keyboard open: {box(pg, '#view .wv-slot')}")
        b, v = box(pg, "#view .wv-box"), box(pg, "#view .wv-slot"); ok(b["y"] >= v["y"] + v["height"] - 1 and b["height"] >= 60 and b["y"] + b["height"] <= kb + 1, f"{w}: the writing is under the video, on the screen: {b}")
        pg.evaluate("scrollTo(0,9999)"); pg.wait_for_timeout(300); ok(seen(pg, "#view .wv-slot") and over_slot(pg), f"{w}: a scroll does not take it away")
        pg.locator("#view [data-wv-stamp]").tap(); pg.wait_for_timeout(300)
        ok(pg.evaluate(writing) and "[4:00]" in pg.input_value("#w-text"), f"{w}: «add the minute» is pressed while writing: {pg.input_value('#w-text')[-60:]!r}")
        done_ = pg.locator("#view [data-wv-written]"); r = done_.bounding_box(); ok(r["height"] >= 44 and r["width"] >= 44, f"{w}: «finish writing» is big enough for a finger: {r}")
        done_.tap(); pg.set_viewport_size({"width": w, "height": h})
        ok(until(pg, "!" + writing) and over_slot(pg) and pg.locator("#view .wv-title").is_visible() and not done_.is_visible(), f"{w}: «finish writing» brings the page back")
        pg.click("#view .wv-box .cm-content"); until(pg, writing); pg.evaluate("goView('today')"); ok(until(pg, "!" + writing), f"{w}: leaving the page ends it")

def desk():
    with page(1280, 800, build=SB_BUILD) as pg:
        seed(pg); item(pg, 0); pg.click("#view .wv-box .cm-content"); pg.wait_for_timeout(400)
        ok(not pg.evaluate(writing) and not pg.locator("#view [data-wv-written]").is_visible(), "a computer's page does not change while typing")

def plus():
    with page(390, 844, build=SB_BUILD) as pg:
        seed(pg); go(pg, ""); add_ = pg.locator("#tabs .tab-add")
        ok(add_.get_attribute("aria-label") == "إضافة رابط", "on the watch page the bottom «+» says it adds a link: %s" % add_.get_attribute("aria-label"))
        add_.tap(); ok(until(pg, "!document.querySelector('#wv-ov').hidden&&!!document.querySelector('#wv-url')"), "and opens the window of a link")
        ok(not pg.evaluate("capIsOpen()"), "not the window of a task"); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#wv-ov').hidden")
        go(pg, "list/c_a"); add_.tap(); until(pg, "!!document.querySelector('#wv-url')"); ok(pg.locator("#wv-ov [data-wv-pick='c_a'][aria-pressed=true]").count() == 1, "in a list, that list is chosen"); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#wv-ov').hidden")
        pg.evaluate("goView('today')"); ok(add_.get_attribute("aria-label") == "إضافة", "elsewhere its name is as before"); add_.tap(); ok(until(pg, "capIsOpen()"), "and it adds a task")

def back(w, h):
    with page(w, h, build=SB_BUILD) as pg:
        seed(pg); f = item(pg, 0); f.evaluate("say({playerState:1,currentTime:9,duration:600})"); until(pg, "wvTime===9"); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        b = pg.locator("#wv-player .wv-mini-back"); ok(b.count() == 1 and b.is_visible() and b.get_attribute("aria-label") == "العودة إلى صفحة الفيديو" and b.locator("svg").count() == 1, f"{w}: the small player has a drawn button back")
        if not b.count(): return
        r = b.bounding_box(); ok(r["width"] >= 40 and r["height"] >= 44, f"{w}: big enough to press: {r}")
        b.click(); ok(until(pg, "location.hash==='#/watch/item/%s'" % W[0]) and over_slot(pg), f"{w}: it goes back to the video")

# found by the full review
SPK = "s_track_" + SP
active = "document.activeElement&&!!document.activeElement.closest('#view .wv-box')"
def start(pg, kb=460, **more):
    seed(pg, **more); f = item(pg, 0); f.evaluate("say({playerState:1,currentTime:240,duration:600})"); until(pg, "wvTime===240")
def type_(pg, words, kb=460):
    pg.click("#view .wv-box .cm-content"); pg.set_viewport_size({"width": 390, "height": kb}); pg.keyboard.type(words); until(pg, writing); pg.wait_for_timeout(300)
def done_tap(pg):
    pg.locator("#view [data-wv-written]").tap(); pg.set_viewport_size({"width": 390, "height": 844}); until(pg, "!" + writing); pg.wait_for_timeout(300)
LINES = "\n".join("line%d" % i for i in range(14))

def stays():
    with page(390, 844, build=SB_BUILD) as pg:
        start(pg); type_(pg, LINES)
        ok(box(pg, "#view .wv-box .md-bar")["y"] >= box(pg, "#view .wv-box")["y"] - 2, "the writing's buttons stay in sight after many lines: %s" % box(pg, "#view .wv-box .md-bar"))
        pg.locator("#wv-player iframe").tap(); pg.wait_for_timeout(400); ok(pg.evaluate(writing), "a press on the video keeps the writing page")
        pg.click("#view .wv-box .cm-content"); pg.locator("#view .wv-bar h2").tap(); pg.wait_for_timeout(400); ok(pg.evaluate(writing) and pg.evaluate(active), "a press beside a button keeps the keyboard")
        pg.evaluate("wvDead=true;wvQuiet(true)"); ok(pg.locator("#view .wv-noans").is_visible(), "a player that does not answer is said while writing too")
        pg.evaluate("wvQuiet(false)"); pg.evaluate("document.activeElement.blur()"); ok(until(pg, "!" + writing), "the keyboard put away by its own key ends it")

def put_away():
    with page(390, 844, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("scrollTo(0,300)"); at = pg.evaluate("scrollY"); type_(pg, "one")
        pg.set_viewport_size({"width": 390, "height": 844}); ok(until(pg, "!" + writing), "the screen back at its height (Android's Back closes the keyboard) ends it")
        ok(not pg.evaluate(active), "and the box lets go, so a press starts again")
        pg.evaluate("scrollTo(0,300)"); at = pg.evaluate("scrollY"); pg.evaluate("document.querySelector('#view .wv-box .cm-content').focus({preventScroll:true})"); until(pg, writing); done_tap(pg)
        ok(at > 0 and abs(pg.evaluate("scrollY") - at) < 3, "the page is where it was: %s %s" % (at, pg.evaluate("scrollY")))
        type_(pg, "two"); pg.set_viewport_size({"width": 844, "height": 300}); ok(until(pg, "!" + writing), "turned on its side, the page is as usual")

def small():
    with page(390, 844, build=SB_BUILD) as pg:
        start(pg); type_(pg, "one", 310); b = box(pg, "#view .wv-box"); ok(b["height"] >= 30 and b["y"] + b["height"] <= 311, "a very low screen still shows the line being written: %s" % b)

def iphone():
    with page(390, 844, build=SB_BUILD) as pg:
        start(pg); pg.click("#view .wv-box .cm-content"); until(pg, writing)
        pg.evaluate("()=>{const v=visualViewport;Object.defineProperty(v,'height',{configurable:true,get:()=>420});Object.defineProperty(v,'offsetTop',{configurable:true,get:()=>90});v.dispatchEvent(new Event('resize'))}"); pg.wait_for_timeout(300)
        one = box(pg, "#view .wv-one"); ok(abs(one["y"] - 90) < 2 and abs(one["height"] - 420) < 2 and over_slot(pg), "a keyboard that covers the page without shortening it: the writing is in what is seen: %s" % one)

def spotify():
    with page(390, 844, build=SB_BUILD) as pg:
        seed(pg, **{SPK: {"kind": "spotify", "ref": "track/" + SP, "title": "mix", "list": "", "done": False, "pos": 0, "dur": 0, "addedAt": 4, "openedAt": 0}})
        go(pg, "item/" + SPK); until(pg, "document.querySelector('#view .wv-box .cm-content')"); pg.click("#view .wv-box .cm-content"); pg.wait_for_timeout(300)
        ok(not pg.evaluate(writing), "Spotify's page does not change while typing")
        pg.evaluate("document.activeElement.blur();wvUsed=true;goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        ok(pg.locator("#wv-player .wv-mini-back").is_visible(), "Spotify's small player has the button back too")

def narrow():
    with page(1280, 800, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.evaluate("wvWide(10)"); pg.wait_for_timeout(200)
        t = box(pg, "#wv-player .wv-mini-title"); ok(t["width"] >= 44, "at its narrowest the small player still has a name to drag it by: %s" % t)

# 27 Dec, Malek on a laptop: the bar is all buttons, so there was nowhere left to hold the card by
def anywhere():
    with page(1280, 800, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(300)
        a = box(pg, "#wv-player"); b = box(pg, "#wv-player [data-wv-do=play]"); x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2; before = len(told(pg))
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 100, y - 100, steps=5); pg.mouse.move(x + 200, y - 200, steps=5); pg.mouse.up(); pg.wait_for_timeout(300)
        c = box(pg, "#wv-player"); ok(abs(c["x"] - a["x"] - 200) < 8 and abs(c["y"] - a["y"] + 200) < 8, "the card is dragged by a button too: %s %s" % (a, c))
        ok(len(told(pg)) == before, "and the drag does not press it: %s" % told(pg)[before:])
        pg.click("#wv-player [data-wv-do=play]"); pg.wait_for_timeout(300); ok(len(told(pg)) == before + 1, "a press still presses: %s" % told(pg)[before:])

# 27 Dec, Malek on a laptop: too crowded above the video. The controls stand beside it
def rail():
    with page(1280, 800, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(300)
        for w in (10, 356, 500, 720):
            pg.evaluate("w=>wvWide(w)", w); pg.wait_for_timeout(200); f = box(pg, "#wv-player iframe")
            ok(abs(f["width"] / f["height"] - 16 / 9) < .02, f"{w}: the video is 16 by 9: {f}")
            side = [box(pg, "#wv-player " + s) for s in ("[data-wv-full].wv-mini-back", "[data-wv-do=play]", "[data-wv-do=mute]")]
            ok(all(apart(b, f) and b["x"] + b["width"] <= f["x"] + 1 and b["y"] >= f["y"] - 1 and b["y"] + b["height"] <= f["y"] + f["height"] + 1 for b in side), f"{w}: back, play and sound are beside the video: {side} {f}")
            ok(f["width"] >= 200 and f["height"] >= 199, f"{w}: the video is at least 200 by 200: {f}")
            t = box(pg, "#wv-player .wv-mini-title"); ok(t["width"] >= box(pg, "#wv-player")["width"] - 80, f"{w}: the top holds only the name and the close button: {t}")
    with page(390, 844, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(300)
        b, f = box(pg, "#wv-player [data-wv-do=play]"), box(pg, "#wv-player iframe"); ok(b["y"] + b["height"] <= f["y"] + 1 and f["width"] >= 388, f"a phone keeps its bar above a full-width video: {b} {f}")

def rail_timer():
    """the timer, the full screen and a window over it: the video is never under 200 high"""
    with page(1280, 800, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("db.collection('tasks').doc('t9').set({title:'مهمة',area:'work',pri:'blue',status:'open',createdAt:1})"); until(pg, "tasks.some(t=>t.id==='t9')"); pg.evaluate("startPomo('t9')"); until(pg, "document.body.classList.contains('has-pomo')")
        pg.evaluate("document.documentElement.requestFullscreen=undefined"); pg.click("#view [data-wv-lay=full]"); until(pg, "document.body.classList.contains('wv-afloat')"); pg.evaluate("openSearch()"); pg.wait_for_timeout(400); f = box(pg, "#wv-player iframe"); ok(f["height"] >= 199 and abs(f["width"] / f["height"] - 16 / 9) < .02, "a window over the full screen with the timer on: %s" % f)

def cursor_up():
    """moving up past the top of the box: the line is under the row of buttons, not behind it"""
    with touch(390, 844) as pg:
        start(pg); pg.evaluate("()=>{const t=document.querySelector('#w-text');t.value=Array.from({length:60},(_,i)=>'سطر '+i).join('\\n');t.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.locator("#view .wv-box .cm-content").click(); until(pg, "wvTyping"); pg.set_viewport_size({"width": 390, "height": 460}); pg.wait_for_timeout(400)
        pg.keyboard.press("ControlOrMeta+End"); pg.wait_for_timeout(200)
        for _ in range(25): pg.keyboard.press("ArrowUp")
        pg.wait_for_timeout(200); r = pg.evaluate("(()=>{const l=document.querySelector('#view .wv-box .cm-activeLine')||getSelection().anchorNode.parentElement.closest('.cm-line');return [l.getBoundingClientRect().top,document.querySelector('#view .wv-box .md-bar').getBoundingClientRect().bottom]})()"); ok(r[0] >= r[1] - 2, "the line with the cursor is seen: %s" % r)

def no_size():
    with page(1280, 800, build=SB_BUILD) as pg:
        start(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        ok(pg.locator("#wv-player [data-wv-size]").count() == 0, "no size button: the edges do that")

run((typing, (390, 844, 460)), (typing, (360, 740, 400)), (desk, ()), (plus, ()), (back, (390, 844)), (back, (1280, 800)), (stays, ()), (put_away, ()), (small, ()), (iphone, ()), (spotify, ()), (narrow, ()), (anywhere, ()), (rail, ()), (rail_timer, ()), (cursor_up, ()), (no_size, ()))
