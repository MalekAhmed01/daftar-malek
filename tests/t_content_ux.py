# Content section, use and look (24 Dec 2026): drag, scrolling, back, the table's row menu, saved state, search.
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


# 1. the held card stays under the pointer on a wide screen too (the page is zoomed from 2400px)
for w, h in [(1440, 900), (2560, 1300)]:
    with page(w, h, motion="no-preference") as pg:
        seed(pg)
        b = box(pg, "[data-vid=v0]")
        x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] - 6
        pg.mouse.move(x, y)
        pg.mouse.down()
        pg.mouse.move(x - 10, y + 3, steps=3)
        r = pg.evaluate("(()=>{const c=document.querySelector('.ct-lift'),s=c.style.transform;c.style.transform=s.replace(/rotate.*/,'');const r=c.getBoundingClientRect();c.style.transform=s;return [r.left,r.top,r.width]})()")
        d = [r[0] - (x - 10 - b["width"] / 2), r[1] - (y + 3 - (b["height"] - 6)), r[2] - b["width"]]
        ok(all(abs(n) < 3 for n in d), f"{w}: card stays in the hand {[round(n) for n in d]}")
        pg.keyboard.press("Escape")
        pg.mouse.up()

# 2. the open script is fully on screen and its scroll does not move the page
for w, h in [(1440, 900), (1280, 720), (2560, 1300), (1100, 800), (390, 844)]:
    with page(w, h) as pg:
        seed(pg, 8, long=60)
        pg.click("[data-vid=v0] .ct-t")
        pg.wait_for_selector("#ct-blocks [data-ctbk=b59]")
        sel = "#ct-panel" if w >= 1280 else ".ct-modal"
        r = box(pg, sel)
        ok(r["y"] >= -1 and r["y"] + r["height"] <= h + 1, f"{w}: the card fits the screen {round(r['y'])}..{round(r['y']+r['height'])} of {h}")
        pg.mouse.move(r["x"] + r["width"] / 2, min(r["y"] + r["height"] / 2, h / 2))
        for _ in range(30):
            pg.mouse.wheel(0, 600)
            pg.wait_for_timeout(30)
        pg.wait_for_timeout(300)
        ok(pg.evaluate("scrollY") == 0, f"{w}: the page behind did not move ({pg.evaluate('scrollY')})")
        last = box(pg, "[data-ctbk=b59]")
        ok(last["y"] + last["height"] <= h, f"{w}: the last line can be read")
        c = box(pg, sel + " [data-ctclose]")
        ok(c["y"] >= 0 and c["y"] < h, f"{w}: the close button stays ({round(c['y'])})")
        if w < 1280:
            s = pg.evaluate("document.querySelector('.ct-modal').scrollTop")
            pg.evaluate("render()")
            ok(pg.evaluate("document.querySelector('.ct-modal').scrollTop") == s, f"{w}: a repaint keeps the place")
            pg.set_viewport_size({"width": w, "height": h - 300})
            pg.wait_for_timeout(400)
            ok(pg.evaluate("document.querySelector('.ct-modal').scrollTop") > s - 50, f"{w}: the keyboard opening keeps the place")

# 3. drop outside a column = nothing moves; near the edge the board scrolls
with page(1440, 900) as pg:
    seed(pg)
    b, e = box(pg, "[data-vid=v13]"), box(pg, "[data-ctcol=done]")
    pg.mouse.move(b["x"] + 80, b["y"] + 20)
    pg.mouse.down()
    pg.mouse.move(e["x"] + 60, e["y"] + 60, steps=10)
    pg.mouse.move(e["x"] + 60, 20, steps=10)
    pg.mouse.up()
    pg.wait_for_timeout(400)
    ok(status(pg, "v13") == "film", f"released outside the board: stays ({status(pg,'v13')})")
with page(390, 844) as pg:
    seed(pg, 3)
    moved = pg.evaluate("""async()=>{const c=document.querySelector('[data-vid=v0]'),br=document.querySelector('.ct-board');c.scrollIntoView({block:'center',inline:'nearest'});
      const b=c.getBoundingClientRect(),a=br.scrollLeft,o={bubbles:true,cancelable:true,pointerType:'touch',pointerId:7,button:0,isPrimary:true};
      c.dispatchEvent(new PointerEvent('pointerdown',{...o,clientX:b.x+40,clientY:b.y+20}));await new Promise(r=>setTimeout(r,500));
      document.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:6,clientY:b.y+20}));await new Promise(r=>setTimeout(r,900));
      const z=br.scrollLeft;document.dispatchEvent(new PointerEvent('pointercancel',o));return z-a}""")
    ok(moved < -100, f"holding a card at the edge scrolls to the next columns ({moved})")

# 4. the board keeps its place; Back closes the card and stays in the section
with page(390, 844) as pg:
    seed(pg)
    pg.evaluate("document.querySelector('[data-vid=v17]').scrollIntoView({inline:'center',block:'center'})")
    a = pg.evaluate("document.querySelector('.ct-board').scrollLeft")
    pg.click("[data-vid=v17] .ct-t")
    pg.wait_for_selector(".ct-modal")
    ok(pg.evaluate("document.activeElement&&!!document.activeElement.closest('.ct-modal')"), "focus moves into the card")
    pg.evaluate("history.back()")
    ok(until(pg, "!document.querySelector('.ct-modal')"), "Back closes the card")
    ok(pg.evaluate("view") == "content", "and stays in the content section")
    ok(abs(pg.evaluate("(document.querySelector('.ct-board')||{scrollLeft:9999}).scrollLeft") - a) < 3, "the board is where it was")
with page(1280, 800) as pg:
    seed(pg)
    pg.click("[data-vid=v18] .ct-t")
    pg.wait_for_selector("#ct-panel")
    ok(pg.evaluate("(()=>{const c=document.querySelector('[data-vid=v18]').getBoundingClientRect(),b=document.querySelector('.ct-board').getBoundingClientRect();return c.left>=b.left-1&&c.right<=b.right+1})()"), "the opened card is still visible beside the panel")

# 5. table rows have the same menu; a column with hidden cards keeps the drop place
with page(1440, 900) as pg:
    seed(pg)
    pg.click("[data-ctview=table]")
    ok(pg.locator(".ct-tbl [data-ctmove]").count() == 19, "each table row has its menu")
    pg.click(".ct-tbl [data-ctmove=v0]")
    ok(pg.locator("[data-ctmoveto='v0|done']").count() == 1, "with the same choices")
    pg.click("[data-ctmoveto='v0|done']")
    ok(until(pg, "videos.find(x=>x.id==='v0').status==='done'"), "and it moves the video")
with page(1440, 900) as pg:
    seed(pg, 20)
    got = pg.evaluate("""()=>{const col=document.querySelector('[data-ctcol=idea] .ct-col-list'),last=[...col.querySelectorAll('.ct-card')].pop();
      return ctDropOrder('idea','v20',last.dataset.vid,null)}""")
    ok(700 < got < 800, f"dropped after the 8th card goes before the 9th ({got})")

# 6. «اتحفظ» is not said while the edit can only wait here; triple-click keeps the next line; an old task does not offer a wrong stage
with page(1440, 900) as pg:
    seed(pg, 3, long=3)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector("#ct-blocks [data-ctbk=b0]")
    pg.click("[data-ctbk=b0]", click_count=3)
    pg.keyboard.type("Q")
    ok(pg.evaluate("[...document.querySelectorAll('#ct-blocks [data-ctbk]')].length") == 3, "triple-click and type replaces one line only")
    pg.wait_for_timeout(1500)
    pg.gh.offline = True
    pg.keyboard.type("!")
    ok(until(pg, "/على هذا الجهاز/.test(document.querySelector('#ct-saved').textContent)", 6000), "offline says it is waiting, not saved")
    pg.gh.offline = False
    pg.evaluate("ctOnTaskDone({videoId:'v1',videoStatus:'script',title:'t'})")
    ok(pg.evaluate("document.querySelector('#ct-ask').hidden"), "a task of an old stage asks nothing")

# 7. search finds videos by title and by what is written in the script
with page(1440, 900) as pg:
    seed(pg, 3, long=3)
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "رقم 2")
    ok(until(pg, "!!document.querySelector('[data-sr=\"video:v1\"]')"), "a video is found by its title")
    pg.fill("#s-q", "يلف على")
    ok(until(pg, "!!document.querySelector('[data-sr=\"video:v0\"]')", 6000), "and by its script")
    pg.click('[data-sr="video:v0"]')
    ok(until(pg, "view==='content'&&ctOpenId==='v0'"), "pressing it opens the video")

# 8. a failed load of the videos is not an empty board
with page(1440, 900) as pg:
    pg.gh.fail(500, "GET", r"data/videos\.json", times=1)
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_timeout(300)
    ok(pg.locator(".ct-col").count() == 0 and pg.locator("[data-ctretry]").count() == 1, "it says the content did not load")
done()
