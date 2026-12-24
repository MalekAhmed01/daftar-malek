# Content section: found by the review of the use-and-look change: drop, table width, Back, another device, search.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until


def seed(pg, n=12, long=0, extra=None):
    sts = ["idea"] * n + ["script", "film", "film", "edit", "post", "done", "done"]
    v = {f"v{i}": {"title": f"فكرة تجريبية رقم {i+1}", "status": s, "order": i * 100, "f": {}, "createdAt": 1700000000000 + i} for i, s in enumerate(sts)}
    sc = {"v0": {"blocks": [{"id": f"b{k}", "t": "p", "x": f"سطر تجريبي رقم {k+1} فيه كلام كفاية عشان يلف على أكتر من سطر"} for k in range(long)], "at": 1}} if long else {}
    pg.gh.put_text("data/videos.json", json.dumps(v, ensure_ascii=False))
    pg.gh.put_text("data/videoscripts.json", json.dumps(sc, ensure_ascii=False))
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=v0]")
    pg.wait_for_timeout(600)   # the section's entry animation


def box(pg, sel):
    return pg.locator(sel).first.bounding_box()


def status(pg, v):
    return pg.evaluate(f"videos.find(x=>x.id==='{v}').status")


# 9. a card let go below a short column goes into it; above the board it stays
with page(1440, 900) as pg:
    seed(pg, 3)
    b, c = box(pg, "[data-vid=v0]"), box(pg, "[data-ctcol=script]")
    pg.mouse.move(b["x"] + 80, b["y"] + 20)
    pg.mouse.down()
    pg.mouse.move(c["x"] + 60, c["y"] + c["height"] + 150, steps=15)
    ok(pg.evaluate("!!document.querySelector('[data-ctcol=script] .ct-slot')"), "the place is shown in that column")
    pg.mouse.up()
    ok(until(pg, "videos.find(x=>x.id==='v0').status==='script'", 4000), f"let go below a short column ({status(pg,'v0')})")

# 10. the table does not widen the page
for w in [390, 820]:
    with page(w, 844) as pg:
        seed(pg, 3)
        pg.click("[data-ctview=table]")
        pg.wait_for_timeout(500)
        sw = pg.evaluate("document.documentElement.scrollWidth")
        ok(sw <= w, f"{w}: the page stays as wide as the screen ({sw})")

# 11. phone: Back closes a menu inside the card, the next Back closes the card
with page(390, 844) as pg:
    seed(pg, 3)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector(".ct-modal")
    pg.click(".ct-modal [data-ctselstatus]")
    pg.wait_for_selector("[data-ctmoveto]")
    pg.evaluate("history.back()")
    ok(until(pg, "!document.querySelector('[data-ctmoveto]')"), "Back closes the menu")
    pg.wait_for_timeout(300)
    ok(pg.locator(".ct-modal").count() == 1, "the card stays")
    pg.evaluate("history.back()")
    ok(until(pg, "!document.querySelector('.ct-modal')", 3000), "the next Back closes the card")
    ok(pg.evaluate("view") == "content", f"and stays in the content section ({pg.evaluate('view')})")

# 12. the other device moves the open video while the title is being typed
with page(1440, 900) as pg:
    seed(pg, 3, long=3)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector("#ct-blocks [data-ctbk=b0]")
    pg.click("#ct-title")
    v = pg.gh.load_json("videos")
    v["v0"]["status"] = "edit"
    pg.gh.put_text("data/videos.json", json.dumps(v, ensure_ascii=False))
    pg.keyboard.type("x")
    ok(until(pg, "/To Edit/.test(document.querySelector('#ct-panel [data-ctselstatus]').textContent)", 9000), "the card shows the new status")
    ok(pg.evaluate("document.activeElement.id") == "ct-title", "and typing goes on")

# 13. search does not say «nothing» about scripts it could not read
with page(1440, 900) as pg:
    seed(pg, 3, long=3)
    pg.gh.fail(500, "GET", r"data/videoscripts\.json", times=99)
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "يلف على")
    ok(until(pg, "/نصوص الفيديوهات/.test(document.querySelector('#s-res').textContent)", 8000), "it says the scripts are not searched")
done()
