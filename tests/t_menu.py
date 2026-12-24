# 30 Nov 2026: each person can hide the «المحتوى» section from the menu (Settings). It is shown by default. Hiding never deletes data.
# Saved per account in config/menu = {hidden:["content"]}.
from harness import *
import json

VID = {"v1": {"title": "فيديو للاختبار", "status": "idea", "order": 100, "f": {}, "createdAt": 1700000001000, "updatedAt": 1700000001000}}
SCR = {"v1": {"blocks": [{"id": "b1", "t": "p", "x": "نص السكريبت"}], "at": 1700000001000}}

def seed(pg):
    pg.gh.put_text("data/videos.json", json.dumps(VID, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.gh.put_text("data/videoscripts.json", json.dumps(SCR, ensure_ascii=False, indent=1) + "\n", "seed")
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(900)

with page(1366, 860) as pg:
    seed(pg)
    ok(pg.locator('[data-nav="content"]').count() >= 1, "default: «المحتوى» is in the menu")
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(250)
    ok(pg.locator("#mn-content").count() == 1 and pg.is_checked("#mn-content"), "Settings has the option, ticked by default")
    ok("بتفضل محفوظة" in pg.inner_text("#view"), "Settings says the videos and scripts stay saved")
    pg.uncheck("#mn-content"); pg.wait_for_timeout(2200)
    ok(pg.locator('[data-nav="content"]').count() == 0, "unticked: «المحتوى» is gone from the menu")
    pg.evaluate("goView('all')"); pg.wait_for_timeout(250)
    ok(pg.locator('#chips [data-area="content"]').count() >= 1, "the task section named «محتوى» is NOT affected")
    ok(pg.gh.load_json("config").get("menu", {}).get("hidden") == ["content"], "saved in config/menu: " + str(pg.gh.load_json("config").get("menu")))
    ok(pg.gh.load_json("videos") == VID and pg.gh.load_json("videoscripts") == SCR, "videos and scripts are untouched")
    pg.reload(); pg.wait_for_timeout(1000)
    ok(pg.locator('[data-nav="content"]').count() == 0, "after reload it is still hidden")
    pg.evaluate("location.hash='#/content'"); pg.wait_for_timeout(300); pg.reload(); pg.wait_for_timeout(900)
    ok(pg.evaluate("view") != "content", "opening the content address while hidden goes to a normal page, view=" + str(pg.evaluate("view")))
    pg.evaluate("goView('content')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("view") != "content", "goView('content') while hidden does not open it")
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(250); pg.check("#mn-content"); pg.wait_for_timeout(2200)
    ok(pg.locator('[data-nav="content"]').count() >= 1, "ticked again: back in the menu")
    pg.evaluate("goView('content')"); pg.wait_for_timeout(500)
    ok(pg.evaluate("view") == "content" and "فيديو للاختبار" in pg.inner_text("#view"), "the board opens and still has the video")
    ok(pg.gh.load_json("config").get("menu", {}).get("hidden") == [], "saved: nothing hidden")

with page(390, 844) as pg:
    seed(pg)
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(250); pg.uncheck("#mn-content"); pg.wait_for_timeout(2200)
    pg.evaluate("goView('more')"); pg.wait_for_timeout(300)
    ok(pg.locator('[data-nav="content"]').count() == 0, "phone: the «المزيد» list has no «المحتوى» when hidden")
done()
