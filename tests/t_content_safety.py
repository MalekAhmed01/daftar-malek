# Content section: nothing typed or stored may be lost (24 Dec 2026 review): undo after switching, a failed load,
# a stale open page, and closing the page right after typing.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until

V = {"a": {"title": "ألف", "status": "idea", "order": 0, "f": {}, "createdAt": 1},
     "b": {"title": "باء", "status": "idea", "order": 100, "f": {}, "createdAt": 2}}
S = {"a": {"blocks": [{"id": "a1", "t": "p", "x": "ألف واحد"}, {"id": "a2", "t": "p", "x": "ألف اتنين"}], "at": 1},
     "b": {"blocks": [{"id": "b1", "t": "p", "x": "باء واحد"}], "at": 1}}
CFG = {"templates": [{"id": "mine", "name": "قالبي", "blocks": [{"id": "m1", "t": "h", "x": "عنوان"}]},
                     {"id": "two", "name": "التاني", "blocks": [{"id": "m2", "t": "p", "x": "سطر"}]}],
       "defaultTemplate": "mine", "statuses": [{"id": "idea", "name": "فكرة"}, {"id": "mine-st", "name": "حالتي"}]}


def put(pg, name, data):
    pg.gh.put_text(f"data/{name}.json", json.dumps(data, ensure_ascii=False))


def setup(pg, cfg=None):
    put(pg, "videos", V)
    put(pg, "videoscripts", S)
    if cfg:
        put(pg, "config", {**pg.gh.load_json("config"), "content": cfg})
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=a]")


def script(pg, v):
    return [b["x"] for b in pg.gh.load_json("videoscripts").get(v, {}).get("blocks", [])]


def open_(pg, v):
    pg.evaluate(f"ctOpen('{v}')")
    pg.wait_for_selector("#ct-blocks [data-ctbk]")


def sent(pg):
    until(pg, "!db.busy()&&!ctSaveST&&!ctSaveVT", 9000)


def end_of(pg, bid):
    pg.evaluate(f"ctFocusAt('{bid}',null)")


# 1. «رجوع» after deleting a line restores it in the video it came from, not in the one open now
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    pg.evaluate("ctBlockDelete('a2')")
    open_(pg, "b")
    pg.click(".toast-undo")
    pg.wait_for_timeout(800)
    sent(pg)
    ok(script(pg, "b") == ["باء واحد"], f"undo leaves the other video alone: {script(pg, 'b')}")
    ok(script(pg, "a") == ["ألف واحد", "ألف اتنين"], f"undo brings the line back to its own video: {script(pg, 'a')}")

# 2. the same for «اتطبّق القالب»
with page(1440, 900) as pg:
    setup(pg, CFG)
    open_(pg, "a")
    pg.evaluate("document.querySelector('[data-cttplmenu]').click()")
    pg.click('[data-ctapply="mine"]')
    open_(pg, "b")
    pg.click(".toast-undo")
    pg.wait_for_timeout(800)
    sent(pg)
    ok(script(pg, "b") == ["باء واحد"], f"template undo leaves the other video alone: {script(pg, 'b')}")
    ok(script(pg, "a") == ["ألف واحد", "ألف اتنين"], f"template undo takes the template back out: {script(pg, 'a')}")

# 3. a failed load never shows an empty editor, and the stored script survives
with page(1440, 900) as pg:
    pg.gh.fail(500, "GET", r"data/videoscripts", times=1)
    setup(pg)
    pg.evaluate("ctOpen('b')")
    pg.wait_for_timeout(400)
    ok(pg.locator("#ct-blocks").count() == 0, "no editor for a script that did not load")
    ok(pg.locator("[data-ctretry]").count() == 1, "it says so and offers to try again")
    if pg.locator("[data-ctretry]").count():
        pg.click("[data-ctretry]")
    until(pg, "!!document.querySelector('#ct-blocks [data-ctbk]')", 9000)
    ok(pg.evaluate("(document.querySelector('#ct-blocks')||{}).textContent") == "باء واحد", "retry shows the real script")

# 4. «فيديو جديد» before the scripts arrived does not make the old ones look empty
with page(1440, 900) as pg:
    setup(pg)
    pg.gh.fail(path=r"data/videoscripts", method="GET", hang=True)
    pg.evaluate("ctCreateVideo('idea')")
    pg.wait_for_selector("#ct-blocks [data-ctbk]")
    ok(True, "the new video can be written straight away")
    pg.evaluate("ctOpen('b')")
    pg.wait_for_timeout(400)
    ok(pg.locator("#ct-blocks").count() == 0, "an old video waits for its real script")

# 4b. typing in a new video while the scripts have not arrived stays on screen
with page(1440, 900) as pg:
    setup(pg)
    pg.gh.fail(path=r"data/videoscripts", method="GET", hang=True)
    pg.evaluate("ctCreateVideo('idea')")
    pg.wait_for_selector("#ct-blocks [data-ctbk]")
    pg.click("#ct-blocks [data-ctbk]")
    pg.keyboard.type("hello")
    pg.wait_for_timeout(900)
    ok(pg.evaluate("document.querySelector('#ct-blocks').textContent") == "hello", "the words stay while the scripts load")

# 5. templates and settings are not replaced by the defaults when they did not load
with page(1440, 900) as pg:
    put(pg, "config", {**pg.gh.load_json("config"), "content": CFG})
    put(pg, "videos", V)
    put(pg, "videoscripts", S)
    pg.gh.fail(500, "GET", r"data/config", times=1)
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=a]")
    pg.evaluate("ctSaveConfig({...ctCfg()})")
    pg.wait_for_timeout(2500)
    sent(pg)
    c = pg.gh.load_json("config").get("content", {})
    ok([t["id"] for t in c.get("templates", [])] == ["mine", "two"] and len(c.get("statuses", [])) == 2, f"my templates and statuses are still there: {c}")

# 6. saving a template writes the templates only; deleting one and undoing does not revert later edits
with page(1440, 900) as pg:
    setup(pg, CFG)
    pg.evaluate("ctOpenTpl('two')")
    pg.click("[data-cttpldel]")
    pg.wait_for_selector(".toast-undo")
    pg.fill("#ct-tplname", "اسم جديد")
    pg.wait_for_timeout(900)
    pg.click(".toast-undo")
    pg.wait_for_timeout(900)
    sent(pg)
    c = pg.gh.load_json("config")["content"]
    ok([(t["id"], t["name"]) for t in c["templates"]] == [("mine", "اسم جديد"), ("two", "التاني")], f"undo re-adds only the deleted template: {c['templates']}")
    ok([s["id"] for s in c["statuses"]] == ["idea", "mine-st"], "statuses untouched")

# 7. a page that has not seen the other device's edit does not erase it: title and fields
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    put(pg, "videos", {**V, "a": {**V["a"], "title": "من الموبايل", "f": {"lesson": "درس"}}})
    pg.evaluate("document.querySelector('[data-ctaddf=ref]').click()")
    pg.fill("#ct-f-ref", "x.com")
    pg.wait_for_timeout(1200)
    sent(pg)
    a = pg.gh.load_json("videos")["a"]
    ok(a["title"] == "من الموبايل" and a["f"] == {"lesson": "درس", "ref": "x.com"}, f"only the edited field was written: {a['title']} {a['f']}")
    until(pg, "document.querySelector('#ct-title').value==='من الموبايل'")
    ok(pg.input_value("#ct-title") == "من الموبايل", "the open card shows the other device's title")

# 8. and the script
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    put(pg, "videoscripts", {**S, "a": {"blocks": S["a"]["blocks"] + [{"id": "a3", "t": "p", "x": "من الموبايل"}], "at": 2}})
    end_of(pg, "a1")
    pg.keyboard.type("!")
    pg.wait_for_timeout(1200)
    sent(pg)
    ok(script(pg, "a") == ["ألف واحد!", "ألف اتنين", "من الموبايل"], f"both edits are kept: {script(pg, 'a')}")
    ok(until(pg, "document.querySelector('#ct-blocks').textContent.includes('من الموبايل')"), "the open script shows the new line")
    ok(pg.evaluate("document.activeElement.id") == "ct-blocks", "the caret stays in the script")
    pg.keyboard.type("؟")
    pg.wait_for_timeout(900)
    sent(pg)
    ok(script(pg, "a")[0] == "ألف واحد!؟", f"typing goes on where it was: {script(pg, 'a')[0]}")

# 9. another video's script changing does not take the caret away
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    end_of(pg, "a1")
    put(pg, "videoscripts", {**S, "b": {"blocks": [{"id": "b1", "t": "p", "x": "اتغير"}], "at": 2}})
    pg.evaluate("db.poll()")
    until(pg, "vscripts.b.blocks[0].x==='اتغير'")
    ok(pg.evaluate("document.activeElement.id") == "ct-blocks", "another script changing keeps the caret")

# 9b. Ctrl+Z after the other device's line arrived does not remove it
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    put(pg, "videoscripts", {**S, "a": {"blocks": S["a"]["blocks"] + [{"id": "a3", "t": "p", "x": "من الموبايل"}], "at": 2}})
    end_of(pg, "a1")
    pg.keyboard.type("!")
    until(pg, "document.querySelector('#ct-blocks').textContent.includes('من الموبايل')")
    pg.evaluate("ctUndo(-1)")
    pg.wait_for_timeout(900)
    sent(pg)
    ok("من الموبايل" in script(pg, "a"), f"undo keeps the other device's line: {script(pg, 'a')}")

# 9c. moving a line does not bring back its old words; 9d. a video's first script is merged, not replaced
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    put(pg, "videoscripts", {**S, "a": {"blocks": [{"id": "a1", "t": "p", "x": "عدلته من الموبايل"}, S["a"]["blocks"][1]], "at": 2}})
    pg.evaluate("(()=>{const e=ctEd();e.blocks.push(e.blocks.shift());ctChanged(true);ctRenderBlocks(null)})()")
    sent(pg)
    ok(script(pg, "a") == ["ألف اتنين", "عدلته من الموبايل"], f"a move carries the newer words: {script(pg, 'a')}")
with page(1440, 900) as pg:
    setup(pg)
    put(pg, "videoscripts", {"a": S["a"]})
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=b]")
    open_(pg, "b")
    put(pg, "videoscripts", {"a": S["a"], "b": {"blocks": [{"id": "p1", "t": "p", "x": "أول سكريبت من الموبايل"}], "at": 2}})
    pg.click("#ct-blocks [data-ctbk]")
    pg.keyboard.type("من الكمبيوتر")
    pg.wait_for_timeout(1200)
    sent(pg)
    ok(sorted(script(pg, "b")) == sorted(["أول سكريبت من الموبايل", "من الكمبيوتر"]), f"both first scripts are kept: {script(pg, 'b')}")

# 10. moving, deleting and retyping lines are saved in order
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    pg.evaluate("(()=>{const e=ctEd();e.blocks.reverse();e.blocks.push({id:'n1',t:'h',x:'جديد',c:'green'});ctChanged(true);ctRenderBlocks(null)})()")
    sent(pg)
    ok(script(pg, "a") == ["ألف اتنين", "ألف واحد", "جديد"], f"reorder and add are saved: {script(pg, 'a')}")
    pg.evaluate("(()=>{const e=ctEd();e.blocks[2].t='p';delete e.blocks[2].c;e.blocks.splice(0,1);ctChanged(true);ctRenderBlocks(null)})()")
    sent(pg)
    ok(pg.evaluate("JSON.stringify(rowsMerge([{id:1},{id:2},{id:3}],[{id:2,_move:1},{id:1,_move:2}]).map(r=>r.id))") == "[3,2,1]", "several moves land in order")
    got = pg.evaluate("ctNormBlocks(vscripts.a.blocks)")
    ok([(b["x"], b["t"], b.get("c")) for b in got] == [("ألف واحد", "p", None), ("جديد", "p", None)], f"delete and type change are saved: {got}")

# 11. reload right after typing keeps the words; long typing is saved while it goes on
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    end_of(pg, "a1")
    pg.keyboard.type(" قبل القفل")
    pg.on("dialog", lambda d: d.accept())
    pg.reload()
    ok(until(pg, "typeof db!=='undefined'&&db&&!db.busy()", 9000), "page came back")
    pg.evaluate("goView('content')")
    pg.wait_for_timeout(1500)
    until(pg, "!db.busy()", 9000)
    ok(script(pg, "a")[0] == "ألف واحد قبل القفل", f"nothing lost on reload: {script(pg, 'a')[0]}")
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    end_of(pg, "a1")
    for _ in range(14):
        pg.keyboard.type("س")
        pg.wait_for_timeout(250)
    ok(pg.evaluate("vscripts.a.blocks[0].x.includes('س')"), "saved within a couple of seconds even without a pause")

# 12. a video deleted on another device is not made again by a field edit from a page that still has it open
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    pg.click("[data-ctaddf=note]")
    pg.wait_for_selector("#ct-f-note")
    sent(pg)
    put(pg, "videos", {"b": V["b"]})
    pg.click("#ct-f-note")
    pg.keyboard.type("x")
    sent(pg)
    pg.wait_for_timeout(1500)
    ok("a" not in pg.gh.load_json("videos"), f"a deleted video stays deleted ({list(pg.gh.load_json('videos'))})")
done()
