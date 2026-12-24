# Content section, two devices and an old copy (24 Dec 2026, review of #177): where a merged line lands, words typed in a line that is gone,
# the order of what waits, and an offline copy that does not have everything.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import page, ok, done, until
from content_kit import V, S, CFG, put, setup, script, open_, sent, end_of

# 1. a line typed on an old page lands beside the line it was typed after, also when another device added lines above
P = lambda i, x: {"id": i, "t": "p", "x": x}
FIVE = [P(f"l{i}", f"سطر {i}") for i in range(5)]
with page(1440, 900) as pg:
    setup(pg)
    put(pg, "videoscripts", {**S, "a": {"blocks": FIVE, "at": 1}})
    pg.evaluate("db.poll()")
    until(pg, "vscripts.a&&vscripts.a.blocks.length===5")
    open_(pg, "a")
    put(pg, "videoscripts", {**S, "a": {"blocks": [P(f"m{i}", f"فوق {i}") for i in range(3)] + FIVE, "at": 2}})
    end_of(pg, "l4")
    pg.keyboard.press("Enter")
    pg.keyboard.type("بعد الأخير")
    pg.wait_for_timeout(900)
    sent(pg)
    ok(script(pg, "a") == [f"فوق {i}" for i in range(3)] + [f"سطر {i}" for i in range(5)] + ["بعد الأخير"], f"the new line stays after its line: {script(pg, 'a')}")

# 2. the changes between two scripts, put on the first one, always give the second one; on another device's version nothing is lost or doubled
with page(1440, 900) as pg:
    bad = pg.evaluate("""()=>{let s=7;const R=n=>(s=(s*16807)%2147483647,Math.floor(s/2147483647*n));let k=0;const ids=l=>l.map(x=>x.id);
      const mix=(l,n)=>{l=l.map(x=>({...x}));while(n--){const r=R(4);if(!r||!l.length)l.splice(R(l.length+1),0,{id:"n"+(++k),t:"p",x:"t"+k});else if(r===1)l.splice(R(l.length),1);
        else if(r===2){const [x]=l.splice(R(l.length),1);l.splice(R(l.length+1),0,x)}else l[R(l.length)].x="e"+(++k)}return l};
      const out={same:0,twice:0,lost:0};
      for(let i=0;i<3000;i++){const base=Array.from({length:R(9)},(_,j)=>({id:"b"+j,t:"p",x:"x"+j})),now=mix(base,R(7)),their=mix(base,R(5)),ch=ctRowChanges(base,now);
        if(JSON.stringify(ctNormBlocks(rowsMerge(base,ch)))!==JSON.stringify(now))out.same++;
        const got=ids(rowsMerge(their,ch));if(new Set(got).size!==got.length)out.twice++;
        const old=ids(base);if([...now,...their].some(x=>!old.includes(x.id)&&!got.includes(x.id))||now.some(x=>(base.find(b=>b.id===x.id)||x).x!==x.x&&!got.includes(x.id)))out.lost++}
      return out}""")
    ok(bad == {"same": 0, "twice": 0, "lost": 0}, f"3000 random pairs of edits: {bad}")

# 3. words typed in a line that another device removed meanwhile are kept
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    put(pg, "videoscripts", {**S, "a": {"blocks": [S["a"]["blocks"][0]], "at": 2}})
    end_of(pg, "a2")
    pg.keyboard.type(" وكلام جديد كتير")
    pg.wait_for_timeout(900)
    sent(pg)
    ok(script(pg, "a") == ["ألف واحد", "ألف اتنين وكلام جديد كتير"], f"the typed line is still there: {script(pg, 'a')}")
    ok("وكلام جديد كتير" in pg.locator("#ct-blocks").inner_text(), "and still on screen")

# 4. what waits is sent in the order it was made, also after a reload: the last title wins, a deleted video leaves no script behind
with page(1440, 900) as pg:
    setup(pg)
    open_(pg, "a")
    pg.on("dialog", lambda d: d.accept())
    pg.gh.offline = True
    pg.evaluate("(()=>{ctVDraft.title='أول';ctVDraft.f.lesson='درس';ctSaveVideo(true)})()")
    pg.wait_for_timeout(20)
    pg.evaluate("(()=>{ctVDraft.title='أخير';ctSaveVideo(true)})()")
    open_(pg, "b")
    end_of(pg, "b1")
    pg.keyboard.type("!")
    until(pg, "(db.pending.videoscripts||[]).length>0")
    pg.evaluate("ctDeleteVideo('b')")
    until(pg, "!videos.some(v=>v.id==='b')")
    pg.reload()
    pg.gh.offline = False
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    until(pg, "db.files.videos&&db.files.videos.fresh&&!db.busy()", 12000)
    a = pg.gh.load_json("videos")["a"]
    ok(a["title"] == "أخير" and a["f"].get("lesson") == "درس", f"the last title is the one stored: {a['title']} {a['f']}")
    ok(until(pg, "!db.busy()") and "b" not in pg.gh.load_json("videoscripts"), "the deleted video's script does not come back")

# 5. another setting saved while the settings did not load does not make the default templates look like the real ones
with page(1440, 900) as pg:
    put(pg, "config", {**pg.gh.load_json("config"), "content": CFG})
    put(pg, "videos", V)
    put(pg, "videoscripts", S)
    pg.gh.fail(500, "GET", r"data/config", times=None)
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=a]")
    pg.evaluate("db.collection('config').doc('menu').update({zz:1})")
    ok(pg.evaluate("ctCfgReady||db.files.config.loaded") is False, "the settings are still not loaded")
    pg.gh.rules.clear()
    pg.evaluate("db.resume()")
    pg.evaluate("ctSaveConfig({...ctCfg()})")
    until(pg, "db.files.config.fresh&&!db.busy()", 12000)
    c = pg.gh.load_json("config")
    ok([t["id"] for t in c["content"]["templates"]] == ["mine", "two"] and c["menu"]["zz"] == 1, f"my templates stay, the other setting is saved: {c['content']['templates']}")

# 6. a script that is not in this device's offline copy is not an empty one: no editor, and deleting its video waits for it
with page(1440, 900) as pg:
    setup(pg)
    pg.evaluate("ctEnsureScripts()")
    until(pg, "vscriptsLoaded")
    n = pg.evaluate("(()=>{let n=0;for(const k of Object.keys(localStorage))if(/gh-cache$/.test(k)){const c=JSON.parse(localStorage[k]);if(c.videoscripts&&c.videoscripts.docs.b){delete c.videoscripts.docs.b;c.videoscripts.sha='old';localStorage[k]=JSON.stringify(c);n++}}return n})()")
    pg.gh.fail(500, "GET", r"data/videoscripts", times=None)
    pg.reload()
    pg.wait_for_function("typeof db!=='undefined'&&db")
    pg.evaluate("goView('content')")
    pg.wait_for_selector("[data-vid=b]")
    pg.evaluate("ctOpen('b')")
    ok(n == 1 and until(pg, "vscriptsLoaded&&!!document.querySelector('[data-ctretry]')") and pg.locator("#ct-blocks").count() == 0, "an old copy without this script: no empty page to type in")
    pg.evaluate("ctDeleteVideo('b')")
    ok("b" in pg.gh.load_json("videos") and pg.evaluate("videos.some(v=>v.id==='b')"), "the video is not deleted without its script")
    pg.gh.rules.clear()
    pg.evaluate("ctOpen('b')")
    pg.click("[data-ctretry]")
    ok(until(pg, "(document.querySelector('#ct-blocks')||{}).textContent==='باء واحد'", 9000), "«إعادة المحاولة» brings it")

# 7. an old script (sections) that another device converted meanwhile is not written twice
with page(1440, 900) as pg:
    setup(pg)
    put(pg, "videoscripts", {**S, "a": {"s": {"hook": "افتتاح", "value": "قيمة"}, "at": 1}})
    pg.evaluate("db.poll()")
    until(pg, "vscripts.a&&!vscripts.a.blocks")
    open_(pg, "a")
    n = pg.evaluate("ctEd().blocks.length")
    pg.evaluate("(()=>{ctEd().blocks[0].x+='!';ctChanged(false)})()")
    put(pg, "videoscripts", {**S, "a": {"blocks": [P(f"c{i}", x) for i, x in enumerate(["Hook", "افتتاح", "Value", "قيمة"])], "at": 2}})
    pg.evaluate("db.fetch('videoscripts')")
    until(pg, "vscripts.a&&vscripts.a.blocks")
    sent(pg)
    ok(len(script(pg, "a")) == n, f"written once: {script(pg, 'a')}")

# 8. a script whose lines have number ids (an import) can still be edited
with page(1440, 900) as pg:
    setup(pg)
    put(pg, "videoscripts", {**S, "a": {"blocks": [{"id": 1, "t": "p", "x": "سطر"}, {"id": 2, "t": "p", "x": "تاني"}], "at": 1}})
    pg.evaluate("db.poll()")
    until(pg, "vscripts.a&&vscripts.a.blocks[0].id===1")
    open_(pg, "a")
    end_of(pg, "1")
    pg.keyboard.type("!")
    pg.wait_for_timeout(900)
    sent(pg)
    ok(script(pg, "a") == ["سطر!", "تاني"], f"the edit is saved: {script(pg, 'a')}")

# 9. the scripts arriving while the title is being typed do not take the caret away
with page(1440, 900) as pg:
    setup(pg)
    pg.gh.fail(500, "GET", r"data/videoscripts", times=1)
    pg.evaluate("ctOpen('a')")
    until(pg, "vscriptsErr")
    pg.click("#ct-title")
    pg.keyboard.press("End")
    pg.keyboard.type("1")
    ok(until(pg, "!!document.querySelector('#ct-blocks')", 9000), "the script arrives by itself")
    pg.keyboard.type("2")
    ok(pg.input_value("#ct-title") == "ألف12", f"typing goes on in the title: {pg.input_value('#ct-title')}")

done()
