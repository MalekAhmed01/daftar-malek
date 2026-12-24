# The content archive (24 Dec 2026): arch = {at, reason} on the same video. Hidden while working, never deleted by itself.
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until

V = {f"v{i}": {"title": f"فكرة تجريبية {i}", "status": "idea" if i < 4 else "script", "order": i * 100, "f": {"type": "خبرة مونتاج"}, "createdAt": 1700000000000 + i} for i in range(6)}
S = {"v1": {"blocks": [{"id": "a", "t": "p", "x": "كلام الإضاءة التجريبي"}], "at": 1}}


def setup(pg, videos=V):
    pg.gh.put_text("data/videos.json", json.dumps(videos, ensure_ascii=False))
    pg.gh.put_text("data/videoscripts.json", json.dumps(S, ensure_ascii=False))
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector(".ct-board")
    pg.wait_for_timeout(600)


def vid(pg, i):
    return pg.gh.load_json("videos")[i]


def sent(pg):
    pg.wait_for_timeout(900)
    until(pg, "!db.busy()", 9000)


def card(pg, i):
    return pg.locator(f".ct-board [data-vid={i}]").count()


def archive(pg, i, reason=""):
    pg.click(f"[data-ctmove={i}]")
    pg.click(f"[data-ctarch='{i}']")
    if reason:
        pg.fill("#ct-arch-why", reason)
    pg.click("[data-ctarchok]")


for w, h in [(1440, 900), (390, 844)]:
    with page(w, h) as pg:
        setup(pg)
        ok(card(pg, "v1") == 1, f"{w}: a video without arch shows as before")
        archive(pg, "v1", "اتقالت كتير")
        sent(pg)
        a = vid(pg, "v1")
        ok(a.get("arch", {}).get("reason") == "اتقالت كتير" and a["arch"].get("at") and a["status"] == "idea" and a["f"] == V["v1"]["f"], f"{w}: only arch is added: {a}")
        ok(card(pg, "v1") == 0, f"{w}: gone from the board")
        ok(pg.locator("[data-ctcol=idea] .ct-cnt").inner_text() == "3", f"{w}: and from the count")
        ok(pg.gh.load_json("videoscripts")["v1"]["blocks"] == S["v1"]["blocks"], f"{w}: the script is untouched")
        ok("الأرشيف (1)" in pg.locator("[data-ctarchview]").inner_text(), f"{w}: the archive button counts it")
        pg.click(".toast-undo")
        sent(pg)
        ok(not vid(pg, "v1").get("arch") and card(pg, "v1") == 1, f"{w}: «رجوع» on the message brings it back")
        archive(pg, "v1", "اتقالت كتير")
        pg.click("[data-ctarchview]")
        row = pg.locator("[data-ctarow=v1]")
        ok("فكرة تجريبية 1" in row.inner_text() and "خبرة مونتاج" in row.inner_text() and "اتقالت كتير" in row.inner_text(), f"{w}: the list shows title, type and reason")
        pg.fill("#ct-arch-q", "الإضاءة")
        ok(until(pg, "!!document.querySelector('[data-ctarow=v1]')"), f"{w}: found by its script")
        pg.fill("#ct-arch-q", "لا يوجد")
        ok(pg.locator("[data-ctarow]").count() == 0, f"{w}: search narrows")
        pg.fill("#ct-arch-q", "")
        pg.click("[data-ctarow=v1] .ct-arow-main")
        pg.wait_for_selector("#ct-blocks [data-ctbk]")
        ok("الإضاءة" in pg.locator("#ct-blocks").inner_text(), f"{w}: pressing it opens the script")
        pg.click("[data-ctclose]")
        pg.click("[data-ctarow=v1] [data-ctunarch]")
        sent(pg)
        b = vid(pg, "v1")
        ok(not b.get("arch") and b["status"] == "idea" and b["f"] == V["v1"]["f"], f"{w}: «استرجاع» restores it as it was")

# old archived videos stay: the weekly trash cleaning does not touch them; table and search
with page(1440, 900) as pg:
    old = {"at": int(time.time() * 1000) - 60 * 864e5, "reason": ""}
    setup(pg, {**V, "v2": {**V["v2"], "arch": old}})
    pg.wait_for_timeout(1500)
    ok("v2" in pg.gh.load_json("videos") and pg.evaluate("videos.some(v=>v.id==='v2')"), "two months later it is still there")
    pg.click("[data-ctview=table]")
    ok(pg.locator(".ct-tbl tr[data-vid=v2]").count() == 0, "not in the table")
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "تجريبية 2")
    ok(until(pg, "/في الأرشيف/.test((document.querySelector('[data-sr=\"video:v2\"]')||{}).textContent||'')"), "search finds it and says it is archived")

# many at once, with the open task question
for w, h, answer in [(1440, 900, "drop"), (390, 844, "keep")]:
    with page(w, h) as pg:
        setup(pg)
        pg.evaluate("ctAddToToday('v0')")
        until(pg, "tasks.some(t=>t.videoId==='v0')")
        pg.click("[data-ctpick]")
        pg.click(".ct-board [data-vid=v0] .ct-t")
        pg.click(".ct-board [data-vid=v2] .ct-t")
        ok(pg.locator(".ct-pickbar").inner_text().count("2") == 1 and pg.evaluate("!ctOpenId"), f"{w}: tapping selects, it does not open")
        pg.click("[data-ctpickarch]")
        ok(pg.locator("[data-ctarchtask]").count() == 2, f"{w}: asks about the open task")
        pg.click(f"[data-ctarchtask={answer}]")
        pg.click("[data-ctarchok]")
        sent(pg)
        t = pg.evaluate("tasks.find(t=>t.videoId==='v0')")
        ok(bool(vid(pg, "v0").get("arch")) and bool(vid(pg, "v2").get("arch")) and not vid(pg, "v3").get("arch"), f"{w}: both archived, only them")
        if answer == "drop":
            ok(t["status"] == "done" and t.get("dropped") is True and not t.get("doneDate"), f"{w}: the task is dropped, not done: {t}")
            pg.click(".toast-undo")
            sent(pg)
            t = pg.evaluate("tasks.find(t=>t.videoId==='v0')")
            ok(t["status"] == "open" and not t.get("dropped") and not vid(pg, "v0").get("arch") and not vid(pg, "v2").get("arch"), f"{w}: «رجوع» returns videos and task")
        else:
            ok(t["status"] == "open", f"{w}: the task stays open")
done()
