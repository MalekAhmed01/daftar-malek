# 25 Dec, Malek: a content card must not tilt while dragged, the others slide to make room, the drop settles.
import json
from harness import page, ok, done, until

def seed(pg):
    v = {f"v{i}": {"title": f"فكرة تجريبية رقم {i+1}", "status": "idea", "order": i * 100, "f": {}, "createdAt": 1700000000000 + i} for i in range(5)}
    pg.gh.put_text("data/videos.json", json.dumps(v, ensure_ascii=False))
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload(); pg.wait_for_function("typeof db!=='undefined'&&db"); pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=v0]"); pg.wait_for_timeout(600)
sliding = lambda i: f"(()=>{{const c=document.querySelector('[data-vid={i}]');return !!(c&&c._fa&&c._fa.playState==='running')}})()"
order = "videos.filter(v=>v.status==='idea').sort((a,b)=>a.order-b.order).map(v=>v.id).join()"

for motion in ["no-preference", "reduce"]:
    with page(1440, 900, motion=motion) as pg:
        seed(pg); box = lambda i: pg.locator(f"[data-vid={i}]").bounding_box()
        a, c = box("v0"), box("v2"); x, y = a["x"] + a["width"] / 2, a["y"] + a["height"] - 6
        pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + 20, y + 5, steps=4)
        m = pg.evaluate("getComputedStyle(document.querySelector('.ct-lift')).transform")
        v = [float(s) for s in m[m.index("(") + 1:-1].split(",")]
        ok(v[1] == 0 and v[2] == 0, "the dragged card stays straight: " + m)
        pg.mouse.move(x, c["y"] + c["height"] * .9)
        slid = pg.evaluate(sliding("v1"))
        ok(slid == (motion == "no-preference"), f"{motion}: the others {'slide' if motion != 'reduce' else 'move at once'}")
        pg.wait_for_timeout(350); pg.mouse.move(x + 40, c["y"] + c["height"] * .9 + 3); pg.mouse.up()
        if motion == "no-preference": ok(until(pg, sliding("v0"), 1000), "the dropped card settles into its place")
        pg.wait_for_timeout(500)
        ok(pg.evaluate(order) == "v1,v2,v0,v3,v4", "dropped after the third: " + pg.evaluate(order))
        ok(pg.locator(".ct-lift,.ct-slot,.ct-settle").count() == 0, "nothing left behind")
done()
