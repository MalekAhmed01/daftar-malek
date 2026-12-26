# The content archive, found by its review: a card opened from the list, keys, open sub-tasks, scripts that did not load.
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


arch = {**V, "v2": {**V["v2"], "arch": {"at": 1700000000000, "reason": ""}}}

# 1. typing in a card opened from the archive keeps the list
with page(1440, 900) as pg:
    setup(pg, arch)
    pg.click("[data-ctarchview='1']")
    pg.click("[data-ctaopen=v2]")
    pg.wait_for_selector("#ct-title")
    pg.click("#ct-title")
    pg.keyboard.type("x")
    pg.wait_for_timeout(2500)
    ok(pg.locator("#ct-arch-list [data-ctarow=v2]").count() == 1 and pg.locator(".ct-board").count() == 0, "the archive list stays")

# 2. the sheet over an open card keeps the keys
with page(1000, 800) as pg:
    setup(pg)
    pg.click("[data-vid=v1] .ct-t")
    pg.wait_for_selector(".ct-modal [data-ctarch]") if pg.locator(".ct-modal [data-ctarch]").count() else pg.wait_for_selector(".ct-modal")
    pg.click(".ct-modal [data-ctarch]")
    pg.focus("#ct-arch-why")
    ins = []
    for _ in range(5):
        pg.keyboard.press("Tab")
        ins.append(pg.evaluate("!!document.activeElement.closest('#ct-arch')"))
    ok(all(ins), f"Tab stays in the sheet {ins}")
    pg.focus("#ct-arch-why")
    pg.keyboard.press("Escape")
    ok(until(pg, "document.querySelector('#ct-arch').hidden", 2000), "Esc closes the sheet")
    ok(pg.evaluate("ctOpenId") == "v1", "and not the card behind it")

# 3. «تحديد» works by keyboard
with page(1440, 900) as pg:
    setup(pg)
    pg.click("[data-ctpick]")
    pg.focus(".ct-board [data-vid=v0] .ct-t")
    pg.keyboard.press("Enter")
    ok(pg.evaluate("!ctOpenId&&ctPick.has('v0')"), "Enter selects")
    pg.keyboard.press(" ")
    ok(pg.evaluate("!ctOpenId&&!ctPick.has('v0')"), "Space takes it off again")

# 4. dropping the open task drops its open sub-tasks too, and undo brings both back
with page(1440, 900) as pg:
    setup(pg)
    pg.evaluate("ctAddToToday('v0')")
    until(pg, "tasks.some(t=>t.videoId==='v0')")
    pg.evaluate("db.collection('tasks').doc('sub1').set({title:'فرعية',status:'open',area:'work',createdAt:Date.now(),parentId:tasks.find(t=>t.videoId==='v0').id})")
    until(pg, "tasks.some(t=>t.id==='sub1')")
    archive(pg, "v0")
    sent(pg)
    ok(pg.evaluate("(()=>{const s=tasks.find(t=>t.id==='sub1');return s.status==='done'&&s.dropped===true&&!s.doneDate})()"), "the sub-task is dropped with it")
    pg.click(".toast-undo")
    sent(pg)
    ok(pg.evaluate("tasks.find(t=>t.id==='sub1').status") == "open", "undo brings it back")

# 5. another device archives the video whose title is being typed
with page(1440, 900) as pg:
    setup(pg)
    pg.click("[data-vid=v1] .ct-t")
    pg.wait_for_selector("#ct-title")
    pg.click("#ct-title")
    pg.gh.put_text("data/videos.json", json.dumps({**V, "v1": {**V["v1"], "arch": {"at": 1700000000000, "reason": ""}}}, ensure_ascii=False))
    pg.keyboard.type("x")
    ok(until(pg, "!!document.querySelector('#ct-panel .ct-notice')", 9000), "the card says it is archived")
    ok(pg.evaluate("document.activeElement.id") == "ct-title", "and typing goes on")

# 6. the archive search does not say «nothing» about scripts it could not read
with page(1440, 900) as pg:
    pg.gh.fail(500, "GET", r"data/videoscripts\.json", times=99)
    setup(pg, {**V, "v1": {**V["v1"], "arch": {"at": 1700000000000, "reason": ""}}})
    pg.click("[data-ctarchview='1']")
    pg.fill("#ct-arch-q", "الإضاءة")
    ok(until(pg, "/نصوص الفيديوهات/.test(document.querySelector('#ct-arch-list').textContent)", 8000), "it says the scripts are not searched")
done()
