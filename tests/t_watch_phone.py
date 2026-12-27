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

run((typing, (390, 844, 460)), (typing, (360, 740, 400)), (desk, ()), (plus, ()), (back, (390, 844)), (back, (1280, 800)))
