# Content section, the ways people really move in it (24 Dec 2026, review of #178): a drop beside a short column, a still finger near the edge,
# Back with a menu open, keyboard above the card, an honest saved label, search order.
from harness import SELECT_ALL, TO_END  # noqa: F401
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until

STS = ["idea"] * 6 + ["script", "film", "film", "edit", "post", "done", "done"]


def seed(pg, long=0, videos=None, scripts=None):
    v = videos or {f"v{i}": {"title": f"فكرة تجريبية رقم {i+1}", "status": s, "order": i * 100, "f": {}, "createdAt": 1700000000000 + i} for i, s in enumerate(STS)}
    sc = scripts or {i: {"blocks": [{"id": f"b{k}", "t": "p", "x": f"سطر تجريبي رقم {k+1} فيه كلام كفاية"} for k in range(long or 1)], "at": 1} for i in v}
    pg.gh.put_text("data/videos.json", json.dumps(v, ensure_ascii=False))
    pg.gh.put_text("data/videoscripts.json", json.dumps(sc, ensure_ascii=False))
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=v0]")
    pg.wait_for_timeout(500)   # the section's entry animation


def box(pg, sel):
    return pg.locator(sel).first.bounding_box()


def status(pg, v):
    return pg.evaluate(f"videos.find(x=>x.id==='{v}').status")


FINGER = """async([wait,to])=>{const c=document.querySelector('[data-vid=v7]'),br=document.querySelector('.ct-board');c.scrollIntoView({block:'center',inline:'center'});await new Promise(r=>setTimeout(r,100));
  br.scrollLeft-=0;const b=c.getBoundingClientRect(),x=innerWidth-24,o={bubbles:true,cancelable:true,pointerType:'touch',pointerId:7,button:0,isPrimary:true};
  br.scrollLeft+=b.right-x-12;await new Promise(r=>setTimeout(r,60));const q=c.getBoundingClientRect(),y=q.y+20,a=br.scrollLeft;
  c.querySelector('.ct-t').dispatchEvent(new PointerEvent('pointerdown',{...o,clientX:x,clientY:y}));await new Promise(r=>setTimeout(r,wait));
  if(to)document.dispatchEvent(new PointerEvent('pointermove',{...o,clientX:x+to,clientY:y}));await new Promise(r=>setTimeout(r,to?400:0));
  const z=br.scrollLeft;document.dispatchEvent(new PointerEvent('pointerup',{...o,clientX:x+to,clientY:y}));return [Math.round(z-a),q.left<x&&q.right>x]}"""

# 1. below a short column, or in the gap beside it, the drop goes where «سيبه هنا» shows; outside the board nothing shows and nothing moves
with page(1440, 900) as pg:
    seed(pg)
    for name, spot in [("below the column", lambda c: (c["x"] + c["width"] / 2, c["y"] + c["height"] + 160)), ("in the gap", lambda c: (c["x"] - 4, c["y"] + 40))]:
        b, c = box(pg, "[data-vid=v0]"), box(pg, "[data-ctcol=edit]")
        pg.mouse.move(b["x"] + 60, b["y"] + 20)
        pg.mouse.down()
        pg.mouse.move(c["x"] + 60, c["y"] + 60, steps=8)
        pg.mouse.move(*spot(c), steps=4)
        slot = pg.evaluate("(()=>{const s=document.querySelector('.ct-slot');return s?s.closest('.ct-col').dataset.ctcol:''})()")
        pg.mouse.up()
        ok(slot == "edit" and until(pg, f"videos.find(x=>x.id==='v0').status==='{slot}'", 2000), f"{name}: it lands where the place shows ({slot} / {status(pg, 'v0')})")
        pg.evaluate("ctMoveVideo('v0','idea')")
        pg.wait_for_timeout(450)   # a click right after a drag is ignored for 350 ms
    b, c = box(pg, "[data-vid=v0]"), box(pg, "[data-ctcol=edit]")
    pg.mouse.move(b["x"] + 60, b["y"] + 20)
    pg.mouse.down()
    pg.mouse.move(c["x"] + 60, c["y"] + 60, steps=8)
    pg.mouse.move(c["x"] + 60, 20, steps=4)
    ok(pg.locator(".ct-slot").count() == 0, "above the board no place is shown")
    pg.mouse.up()
    ok(status(pg, "v0") == "idea", "and nothing moves")

# 2. a long press near the edge without moving: the board stays, the card keeps its stage; moving there scrolls
with page(390, 844) as pg:
    seed(pg)
    moved, held = pg.evaluate(FINGER, [1100, 0])
    ok(held and moved == 0 and status(pg, "v7") == "film", f"a still finger moves nothing ({moved}, {status(pg, 'v7')}, on the card: {held})")
    pg.wait_for_timeout(450)
    moved, held = pg.evaluate(FINGER, [500, 14])
    ok(held and moved > 60, f"a moving one at the edge scrolls ({moved})")

# 3. Back with a menu open closes the menu, the next Back closes the card; a moved table row keeps the table's place; the caret stays
with page(390, 844) as pg:
    seed(pg)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector(".ct-modal")
    pg.wait_for_timeout(300)
    pg.click("[data-ctselstatus]")
    pg.wait_for_selector(".ct-pop")
    pg.evaluate("history.back()")
    ok(until(pg, "!document.querySelector('.ct-pop')") and pg.locator(".ct-modal").count() == 1, "Back closes the menu first")
    pg.wait_for_timeout(200)
    pg.evaluate("history.back()")
    ok(until(pg, "!document.querySelector('.ct-modal')") and pg.evaluate("view") == "content", f"then the card, and stays in the section ({pg.evaluate('view')})")
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector("#ct-title")
    pg.click("#ct-title")
    pg.keyboard.press(TO_END)
    pg.evaluate("ctPaintDetail()")
    pg.keyboard.type("Z")
    ok(pg.input_value("#ct-title").endswith("Z"), f"a repaint keeps the caret in the title: {pg.input_value('#ct-title')}")
    pg.click("[data-ctclose]")
    pg.click("[data-ctview=table]")
    pg.evaluate("document.querySelector('.ct-tbl-wrap').scrollLeft=-400")
    a = pg.evaluate("document.querySelector('.ct-tbl-wrap').scrollLeft")
    pg.evaluate("ctMoveVideo('v1','done')")
    ok(until(pg, "videos.find(x=>x.id==='v1').status==='done'") and a < -100 and pg.evaluate("document.querySelector('.ct-tbl-wrap').scrollLeft") == a, "the table stays where it was")

# 4. a window above the full card keeps the keyboard; the line being edited is not under the sticky bar; one Tab stop for all the lines
with page(1100, 800) as pg:
    seed(pg, long=60)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector("#ct-blocks [data-ctbk=b59]")
    pg.evaluate("ctFocusAt('b50',0)")
    pg.evaluate("ctFocusAt('b20',0)")
    r = pg.evaluate("[document.querySelector('[data-ctbk=b20]').getBoundingClientRect().top,document.querySelector('.ct-dtop').getBoundingClientRect().bottom]")
    ok(r[0] >= r[1] - 1, f"the line is below the bar ({round(r[0])} / {round(r[1])})")
    n = pg.evaluate("[...document.querySelectorAll('#ct-blocks [data-ctgrip]')].filter(g=>g.tabIndex===0).map(g=>g.dataset.ctgrip)")
    ok(n == ["b20"], f"Tab reaches the menu of the line you are in, not {len(n)} of them")
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "تجريبية")
    until(pg, "!!document.querySelector('[data-sr]')")
    pg.keyboard.press("Tab")
    ok(pg.evaluate("!!document.activeElement.closest('#search-ov')"), "Tab in the search goes to its results, not to the card behind")
    pg.evaluate("closeSearch();ctClose()")
    pg.wait_for_timeout(300)   # closing a window goes one step back, which puts the page's old scroll back
    pg.evaluate("document.querySelector('#view').style.paddingBottom='1500px';scrollTo(0,300)")
    side = "Math.round(document.querySelector('#side').getBoundingClientRect().top)"
    a = pg.evaluate(side)
    pg.evaluate("ctOpen('v0')")
    pg.mouse.move(20, 400)
    pg.mouse.wheel(0, 400)
    pg.wait_for_timeout(300)
    ok(pg.evaluate(side) == a and pg.evaluate("scrollY") == 300, f"on a scrolled page the side list stays, and the page behind does not scroll ({a} / {pg.evaluate(side)}, {pg.evaluate('scrollY')})")

# 5. offline: a card that was only opened is not «waiting», an edited one is
with page(1440, 900) as pg:
    seed(pg)
    pg.evaluate("ctEnsureScripts()")
    until(pg, "vscriptsLoaded&&!db.busy()")
    pg.gh.offline = True
    pg.context.set_offline(True)
    pg.evaluate("ctOpen('v0')")
    pg.wait_for_selector("#ct-saved")
    ok("اتحفظ" in pg.inner_text("#ct-saved"), f"nothing waits: {pg.inner_text('#ct-saved')}")
    pg.evaluate("ctFocusAt('b0',null)")
    pg.keyboard.type("!")
    ok(until(pg, "/محفوظ هنا/.test(document.querySelector('#ct-saved').textContent)"), f"an edit waits here: {pg.inner_text('#ct-saved')}")

# 6. a task made at «Idea» and finished at «Scripting» is the same job: the next stage is still offered; a task of an earlier job is not
with page(1440, 900) as pg:
    seed(pg)
    pg.evaluate("ctOnTaskDone({videoId:'v6',videoStatus:'idea',title:'t'})")
    ok(pg.evaluate("!document.querySelector('#ct-ask').hidden"), "the script task moves the video on")
    pg.evaluate("ctAskClose();ctOnTaskDone({videoId:'v7',videoStatus:'idea',title:'t'})")
    ok(pg.evaluate("document.querySelector('#ct-ask').hidden"), "an old job does not")

# 7. search: a title comes before words inside scripts, and it says when the scripts are not in yet
with page(1440, 900) as pg:
    vs = {f"v{i}": {"title": f"فكرة {i}", "status": "idea", "order": i, "f": {}, "createdAt": 1} for i in range(9)}
    vs["z"] = {"title": "برتقال", "status": "idea", "order": 99, "f": {}, "createdAt": 1}
    seed(pg, videos=vs, scripts={i: {"blocks": [{"id": "x", "t": "p", "x": "كلام عن برتقال"}], "at": 1} for i in vs if i != "z"})
    pg.gh.fail(500, "GET", r"data/videoscripts", times=None)
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "عن برتقال")
    ok(until(pg, "/نصوص الفيديوهات/.test(document.querySelector('#s-res').textContent)"), f"it does not say «nothing» yet: {pg.inner_text('#s-res')}")
    pg.gh.rules.clear()
    pg.evaluate("db.resume()")
    ok(until(pg, "document.querySelectorAll('[data-sr^=\"video:\"]').length===8", 9000), "the scripts arrive and are searched")
    pg.fill("#s-q", "برتقال")
    ok(pg.evaluate("document.querySelector('[data-sr^=\"video:\"]').dataset.sr") == "video:z", "the title is first")

# 8. «إعادة المحاولة» on a section that did not load says it is loading, then shows the board
with page(1440, 900) as pg:
    seed(pg)
    pg.gh.fail(500, "GET", r"data/videos\.json", times=None)
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-ctretry]")
    pg.gh.rules.clear()
    pg.gh.fail(path=r"data/videos\.json", method="GET", hang=True)
    pg.click("[data-ctretry]")
    ok(pg.locator("[data-ctretry]").count() == 0 and "بيحمّل" in pg.inner_text("#view"), "the press is answered")
    pg.gh.rules.clear()
    pg.evaluate("db.load('videos')")
    ok(until(pg, "!!document.querySelector('.ct-board')", 9000), "and the board comes")

done()
