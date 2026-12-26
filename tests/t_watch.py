# 26 Dec: the watch page: YouTube videos kept in the notebook, played in the page, with notes tied to the minute and pictures.
import base64
from harness import *

YT = "M7lc1UVf-VE"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGPwz44CIgYIBQAeEgRR3go1IgAAAABJRU5ErkJggg==")
FRAME = "<!doctype html><script>let t=+new URLSearchParams(location.search).get('start')||0;addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.event==='command'&&m.func==='seekTo')t=m.args[0];" \
        "parent.postMessage(JSON.stringify({event:'infoDelivery',info:{currentTime:t,duration:1344}}),'*')})</script>"
DROP = """([sel,b64,name])=>{const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0)),dt=new DataTransfer();dt.items.add(new File([bytes],name,{type:'image/png'}));
  document.querySelector(sel).dispatchEvent(new DragEvent('drop',{bubbles:true,cancelable:true,dataTransfer:dt}))}"""

sys.path.insert(0, os.path.join(S, "..", "scripts"))
import sb_backup
assert hasattr(sb_backup, "github_files")
got = sb_backup.named({("notes", "n1"): {"text": "a ![](file:files/pics/abc1.jpg) b"}, ("journal", "d"): {"text": "![x](file:files/pics/abc2.jpg)"},
                       ("trash", "t1"): {"item": {"text": "![](file:files/pics/abc3.jpg)"}}, ("tasks", "t"): {"title": "![](file:files/pics/no.jpg)"}})
ok(sorted(got) == ["files/pics/abc1.jpg", "files/pics/abc2.jpg", "files/pics/abc3.jpg"], "the backup knows the pictures of notes, the journal and the bin: " + str(sorted(got)))

import tempfile
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + "/files/pics"); open(d + "/files/pics/abc1.jpg", "wb").write(b"jpg")
    found, bad, loose, _ = sb_backup.github_files({("notes", "n1"): {"text": "![](file:files/pics/abc1.jpg)"}}, d)
    ok("files/pics/abc1.jpg" in found and not loose and not bad, "the move to an account takes the pictures of notes: %s %s" % (sorted(found), loose))

def outside(pg):
    """YouTube as the tests see it: a title, a thumbnail and a player that answers where it is"""
    ctx = pg.context
    ctx.route("https://www.youtube.com/oembed**", lambda r: r.fulfill(status=200, headers={"access-control-allow-origin": "*"},
              content_type="application/json", body=json.dumps({"title": "Talk <b>one</b>", "author_name": "A channel"})))
    ctx.route("https://i.ytimg.com/**", lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    ctx.route("https://www.youtube.com/embed/**", lambda r: r.fulfill(status=200, content_type="text/html", body=FRAME))

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(1280, 800, **kw) as pg:
        outside(pg)
        rows = lambda c: pg.gh.load_json(c)
        pg.evaluate("goView('watch')")
        ok(pg.evaluate("view") == "watch" and "المشاهدة" in pg.inner_text("#view-title"), "the page opens under its name")
        ok(until(pg, "location.hash==='#/watch'"), "it has its own address")
        ok(until(pg, "document.querySelector('#view .wv-empty')"), "nothing yet, with the first step")
        pg.click("#view [data-wv-add]"); pg.fill("#wv-url", "https://example.com/x"); pg.press("#wv-url", "Enter")
        ok(pg.locator("#wv-ov .wv-err:visible").count() == 1 and pg.input_value("#wv-url") == "https://example.com/x", "not YouTube: said under the box, the words stay")
        pg.fill("#wv-url", f"https://youtu.be/{YT}?t=90 https://www.youtube.com/watch?v={YT}"); pg.press("#wv-url", "Enter")
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===1"), "two addresses of one video add one card")
        ok(until(pg, "document.querySelector('#wv-ov').hidden"), "the window closes after adding")
        ok(until(pg, "document.querySelector('#view .wv-card b').textContent==='Talk <b>one</b>'"), "the title comes from YouTube, shown as text")
        def stored(js):
            for _ in range(80):
                if js(): return True
                pg.wait_for_timeout(150)
            return False
        ok(stored(lambda: rows("watch").get("w" + YT, {}).get("pos") == 90), "the address's time is where it starts")
        pg.locator("#view .wv-card [data-wv-open]").first.click()
        ok(until(pg, "document.querySelector('#wv-player iframe.wv-frame')"), "the video plays in the page")
        src = pg.get_attribute("#wv-player iframe.wv-frame", "src")
        ok(src.startswith(f"https://www.youtube.com/embed/{YT}?") and "enablejsapi=1" in src and "start=90" in src, "from YouTube's ordinary address, which knows a Premium account: " + src)
        ok(until(pg, "document.querySelector('.mdx-box[data-md=\"w-text\"] .cm-content')"), "the notes are the app's Markdown editor")
        # a note is plain words; Ctrl or ⌘ with an arrow on an empty line brings the minute (the arrow alone only moves, t_keys.py)
        pg.click("#w-text"); pg.keyboard.type("general thought")
        ok(pg.input_value("#w-text") == "general thought", "typing adds no minute by itself: " + repr(pg.input_value("#w-text")))
        pg.keyboard.press("Enter"); pg.keyboard.press("Control+ArrowLeft"); pg.keyboard.type("فكرة أولى")
        v = pg.input_value("#w-text"); stamp = f"- [1:30](https://youtu.be/{YT}?t=90) "
        ok(v == "general thought\n" + stamp + "فكرة أولى", "Ctrl with the left arrow on an empty line adds the minute: " + repr(v))
        ok(pg.evaluate("getComputedStyle([...document.querySelectorAll('.mdx-box[data-md=\"w-text\"] .cm-line')].pop()).direction") == "rtl", "an Arabic line with a minute stays right to left")
        pg.keyboard.press("Enter"); pg.keyboard.press("Control+ArrowRight"); pg.keyboard.type("second")
        ok(pg.input_value("#w-text").endswith("\n" + stamp + "second"), "the right arrow too, after a list's point: " + repr(pg.input_value("#w-text")))
        v = pg.input_value("#w-text"); pg.keyboard.press("ArrowLeft"); pg.keyboard.press("ArrowRight")
        ok(pg.input_value("#w-text") == v, "arrows inside words only move")
        pg.keyboard.press("Enter"); pg.keyboard.press("Enter"); pg.click("#view [data-wv-stamp]"); pg.keyboard.type("from the button")
        ok(pg.input_value("#w-text").endswith("\n" + stamp + "from the button"), "a phone has a button: " + repr(pg.input_value("#w-text")))
        v = pg.input_value("#w-text")
        stored(lambda: rows("notes").get("nw" + YT, {}).get("text") == v)
        note = rows("notes").get("nw" + YT, {})
        ok(note.get("text") == v and note.get("title") == "Talk <b>one</b>" and note.get("editedAt"), "they are one ordinary note: " + repr(note)[:200])
        # pressing a minute goes there
        pg.evaluate("wvSeek(30)"); pg.locator(".mdx-box[data-md='w-text'] .md-a").first.click()
        ok(until(pg, "Math.round(wvTime)===90"), "a press on the minute goes back to it")
        # a picture dropped on the notes
        pg.evaluate(DROP, [".mdx-box[data-md='w-text'] .cm-content", base64.b64encode(PNG).decode(), "shot.png"])
        ok(until(pg, "/!\\[\\]\\(file:files\\/pics\\/[a-z0-9]+\\.jpg\\)/.test(document.querySelector('#w-text').value)", 8000), "a dropped picture is written into the notes")
        ok(until(pg, "(()=>{const i=document.querySelector('.mdx-box[data-md=\"w-text\"] img.md-pic');return !!i&&i.naturalWidth>0})()", 8000), "and shown there")
        pg.evaluate(DROP, ["#view .wv-title", base64.b64encode(PNG).decode(), "beside.png"])
        ok(pg.evaluate("view") == "watch" and until(pg, "(document.querySelector('#w-text').value.match(/file:files/g)||[]).length===1"), "a picture dropped beside the notes stays in the page")
        # the player's word about the place
        say = lambda t, state: pg.evaluate("([t,s])=>wvHeard({currentTime:t,duration:600,playerState:s})", [t, state])
        pg.evaluate("wvStarted=false"); say(0, 5); ok(pg.evaluate("wvTime") != 0, "a player that has not started does not move the place to 0")
        say(200, 1); say(200, 2); ok(stored(lambda: rows("watch")["w" + YT].get("pos") == 200), "the minute reached is kept")
        say(600, 0); ok(stored(lambda: rows("watch")["w" + YT].get("pos") == 0), "a video watched to the end starts over")
        # leaving saves, coming back finds it
        before = pg.input_value("#w-text")
        pg.click("#view [data-wv-back]")
        ok(stored(lambda: rows("notes").get("nw" + YT, {}).get("text") == before), "leaving saves what was typed")
        pg.locator("#view .wv-card [data-wv-open]").first.click()
        ok(until(pg, "document.querySelector('#w-text')&&document.querySelector('#w-text').value.length>0") and pg.input_value("#w-text") == before, "and it is there again")
        pg.click("#view [data-wv-done]")
        ok(until(pg, "!wvId"), "finishing goes back")
        pg.click("#view [data-wv-go='list/none']"); pg.click("#view [data-wv-tab='done']")
        ok(until(pg, "document.querySelector('#view .wv-card')"), "finished videos have their own place in the list")
        ok(stored(lambda: rows("watch")["w" + YT].get("done") is True), "and it is stored")
        pg.click("#view .wv-card [data-wv-menu]"); pg.click(".pop [data-wv-del]")
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===0"), "removing takes the card away")
        ok("nw" + YT in rows("notes"), "its notes stay in Notes")
        pg.click("#toast button")
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===1"), "undo brings it back")

with page(390, 844) as pg:
    outside(pg); pg.evaluate("goView('watch')")
    pg.click("#view [data-wv-add]"); pg.fill("#wv-url", f"https://youtu.be/{YT}"); pg.press("#wv-url", "Enter")
    until(pg, "document.querySelector('#view .wv-card')"); pg.locator("#view .wv-card [data-wv-open]").first.click()
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "a phone: nothing sticks out")
done()
