# The content archive, the rest of the review of #180 (25 Dec 2026): any text as a reason, a phone's bottom bar, «المزيد», Back, filters, undo.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until

V = {f"v{i}": {"title": f"فكرة تجريبية {i}", "status": "idea" if i < 8 else "script", "order": i * 100, "f": {}, "createdAt": 1700000000000 + i} for i in range(10)}
AT = {"at": 1700000000000, "reason": ""}


def setup(pg, videos=V):
    pg.gh.put_text("data/videos.json", json.dumps(videos, ensure_ascii=False))
    pg.gh.put_text("data/videoscripts.json", json.dumps({i: {"blocks": [{"id": "a", "t": "p", "x": "سطر"}], "at": 1} for i in videos}, ensure_ascii=False))
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector(".ct-board")
    pg.wait_for_timeout(500)   # the section's entry animation


# 1. any text can be the reason: «$» signs are only text, and the title is not touched
with page(1440, 900) as pg:
    why = """غالي "300$" و$& onfocus=window.__ran=1 و$' x=1"""
    setup(pg, {**V, "v0": {**V["v0"], "arch": {**AT, "reason": why}}})
    pg.evaluate("ctOpen('v0')")
    pg.wait_for_selector(".ct-notice")
    ok(why in pg.inner_text(".ct-notice") and pg.locator(".ct-notice [data-ctunarch]").count() == 1, f"the reason is shown as written: {pg.inner_text('.ct-notice')[:120]}")
    ok(pg.input_value("#ct-title") == "فكرة تجريبية 0" and pg.locator("#ct-title").count() == 1, f"the title is the title: {pg.input_value('#ct-title')[:60]}")

    pg.focus("#ct-title")
    ok(pg.evaluate("window.__ran===undefined&&!document.querySelector('#ct-title').hasAttribute('onfocus')"), "and nothing in it runs")

# 2. phone: «أرشفة» of the selection is above the bottom bar, and «المزيد» does not break the selection
with page(390, 844) as pg:
    setup(pg)
    pg.click("[data-ctpick]")
    pg.click(".ct-board [data-vid=v0] .ct-t")
    pg.click(".ct-board [data-vid=v1] .ct-t")
    pg.evaluate("scrollTo(0,0)")
    top = pg.evaluate("(()=>{const r=document.querySelector('[data-ctpickarch]').getBoundingClientRect(),e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return e?(e.closest('[data-ctpickarch]')?'':e.closest('[id]').id):'off'})()")
    ok(top == "", f"the button can be pressed (covered by: {top})")
    pg.evaluate("goView('more')")
    pg.evaluate("closeSide()")
    pg.wait_for_timeout(300)
    pg.evaluate("document.querySelector('[data-ctpickarch]').click()")
    ok(pg.evaluate("!!ctArchAsk&&ctArchAsk.ids.length===2"), "after «المزيد» the two are still selected")

with page(1366, 800) as pg:
    setup(pg)
    pg.click("[data-ctpick]")
    pg.click(".ct-board [data-vid=v0] .ct-t")
    pg.click(".ct-pickbar [data-ctpick]", timeout=5000)
    ok(pg.evaluate("ctPick===null"), "laptop: «إلغاء» is not under the assistant's button")

# 3. phone: Back on the sheet closes the sheet only
with page(390, 844) as pg:
    setup(pg)
    pg.click("[data-vid=v0] .ct-t")
    pg.wait_for_selector(".ct-modal [data-ctarch]")
    pg.wait_for_timeout(300)
    pg.click(".ct-modal [data-ctarch]")
    pg.wait_for_selector("#ct-arch-why")
    pg.evaluate("history.back()")
    ok(until(pg, "document.querySelector('#ct-arch').hidden", 3000) and pg.evaluate("ctOpenId==='v0'&&!ctArchAsk"), "Back closes the sheet, the card stays")
    pg.wait_for_timeout(300)
    pg.evaluate("history.back()")
    ok(until(pg, "!ctOpenId", 3000) and pg.evaluate("view") == "content", "the next one closes the card")

# 4. a card that a filter hides is not archived with the others; archived ideas come last in search
with page(1440, 900) as pg:
    setup(pg, {**{f"o{i}": {**V["v0"], "title": f"فكرة قديمة {i}", "arch": AT} for i in range(9)}, **V})
    pg.evaluate("openSearch()")
    pg.fill("#s-q", "فكرة")
    ok(until(pg, "document.querySelectorAll('[data-sr^=\"video:\"]').length===8") and pg.evaluate("[...document.querySelectorAll('[data-sr^=\"video:\"]')].every(b=>/video:v/.test(b.dataset.sr))"), "search shows the live ideas first")
    pg.evaluate("closeSearch()")
    pg.click("[data-ctpick]")
    pg.click(".ct-board [data-vid=v0] .ct-t")
    pg.click(".ct-board [data-vid=v8] .ct-t")
    pg.evaluate("ctFStatus='script';render()")
    ok("1" in pg.inner_text(".ct-pickbar span"), f"only what is on screen counts: {pg.inner_text('.ct-pickbar span')}")
    pg.click("[data-ctpickarch]")
    ok(pg.evaluate("JSON.stringify(ctArchAsk.ids)") == '["v8"]', "and only that is archived")

# 5. «رجوع» puts the task back as it was; pressing «المحتوى» again leaves the archive
with page(1440, 900) as pg:
    setup(pg)
    pg.evaluate("ctAddToToday('v0')")
    until(pg, "tasks.some(t=>t.videoId==='v0')")
    pg.evaluate("write(tasks.find(t=>t.videoId==='v0').id,{closeNote:'ملاحظة قديمة'})")
    until(pg, "tasks.find(t=>t.videoId==='v0').closeNote==='ملاحظة قديمة'")
    pg.click("[data-ctmove=v0]")
    pg.click("[data-ctarch=v0]")
    pg.click("[data-ctarchok]")
    until(pg, "tasks.find(t=>t.videoId==='v0').status==='done'")
    pg.click(".toast-undo")
    ok(until(pg, "tasks.find(t=>t.videoId==='v0').status==='open'") and pg.evaluate("tasks.find(t=>t.videoId==='v0').closeNote") == "ملاحظة قديمة", "the task's own note is back")
    pg.click("[data-ctarchview='1']")
    pg.wait_for_selector("#ct-arch-list")
    pg.evaluate("goView('content')")
    ok(until(pg, "!!document.querySelector('.ct-board')", 2000), "the section's button goes back to the board")

done()
