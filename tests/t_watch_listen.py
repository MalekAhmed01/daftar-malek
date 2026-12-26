# 26 Dec: the watch page, second round: a pinned shelf, the list chosen when adding, YouTube playlists, a small player that goes
# on playing on the other pages, and Spotify links.
import base64
from harness import *

YT = "M7lc1UVf-VE"
V = ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"]
PL = "PLBCF2DAC6FFB574DE"
SP = "4uLU6hMCjMI75M1A2tKUQC"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGPwz44CIgYIBQAeEgRR3go1IgAAAABJRU5ErkJggg==")
# a player that keeps what it was told and says what the test asks it to say
FRAME = """<!doctype html><button style="width:100%;height:100%">player</button><script>
const q=new URLSearchParams(location.search),L=q.get('listType')?""" + json.dumps(V) + """:null;
window.got=[];window.s={currentTime:+q.get('start')||0,duration:600,playerState:-1};let idx=0;
window.say=o=>{Object.assign(s,o||{});if(L){if(o&&o.playlistIndex!=null)idx=o.playlistIndex;Object.assign(s,{playlist:L,playlistIndex:idx,videoData:{video_id:L[idx]}})}
  parent.postMessage(JSON.stringify({event:'infoDelivery',info:s}),'*')};
addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.event!=='command'){say();return}
  got.push([m.func,m.args]);const a=m.args[0];
  if(m.func==='seekTo')s.currentTime=a;if(m.func==='playVideo')s.playerState=1;if(m.func==='pauseVideo')s.playerState=2;
  if(m.func==='cuePlaylist'||m.func==='loadPlaylist'){idx=a.index;s.currentTime=a.startSeconds;s.playerState=m.func==='loadPlaylist'?1:5}
  say()})
</script>"""
SPFRAME = "<!doctype html><button style='width:100%;height:80px'>spotify</button>"
loads = []

def outside(pg):
    """YouTube and Spotify as the tests see them"""
    ctx = pg.context
    def yt_about(r):
        listed = "playlist" in r.request.url
        r.fulfill(status=200, headers={"access-control-allow-origin": "*"}, content_type="application/json",
                  body=json.dumps({"title": "A whole list" if listed else "One talk", "author_name": "A channel",
                                   "thumbnail_url": "https://i.ytimg.com/vi/%s/hqdefault.jpg" % V[0]}))
    ctx.route("https://www.youtube.com/oembed**", yt_about)
    ctx.route("https://open.spotify.com/oembed**", lambda r: r.fulfill(status=200, headers={"access-control-allow-origin": "*"},
              content_type="application/json", body=json.dumps({"title": "A <b>song</b>", "thumbnail_url": "https://image-cdn-fa.spotifycdn.com/image/ab12"})))
    for host in ("https://i.ytimg.com/**", "https://image-cdn-fa.spotifycdn.com/**"):
        ctx.route(host, lambda r: r.fulfill(status=200, content_type="image/png", body=PNG))
    ctx.route("https://www.youtube-nocookie.com/**", lambda r: (loads.append(r.request.url), r.fulfill(status=200, content_type="text/html", body=FRAME)))
    ctx.route("https://open.spotify.com/embed/**", lambda r: (loads.append(r.request.url), r.fulfill(status=200, content_type="text/html", body=SPFRAME)))

def stored(pg, js):
    for _ in range(80):
        if js(): return True
        pg.wait_for_timeout(150)
    return False
rows = lambda pg, c="watch": pg.gh.load_json(c)
frames = lambda pg: pg.evaluate("document.querySelectorAll('iframe.wv-frame').length")
def player(pg):
    """the frame of the player, once it listens"""
    for _ in range(80):
        for f in pg.frames:
            try:
                if "youtube-nocookie" in f.url and f.evaluate("window.got!==undefined"): return f
            except Exception: pass
        pg.wait_for_timeout(100)
    raise AssertionError("no player")
def add(pg, words, lst=None):
    if lst is not None: pg.fill("#wv-addlist", lst)
    pg.fill("#wv-url", words); pg.press("#wv-url", "Enter")
def card(pg, vid): return f"#view .wv-card:has([data-wv-open='{vid}'])"
def open_(pg, vid):
    pg.click(f"#view [data-wv-open='{vid}']")
    until(pg, "document.querySelector('#wv-player:not([hidden]) iframe.wv-frame')")
def box(pg, sel): return pg.locator(sel).first.bounding_box()
def apart(a, b): return a["x"] + a["width"] <= b["x"] + 1 or b["x"] + b["width"] <= a["x"] + 1 or a["y"] + a["height"] <= b["y"] + 1 or b["y"] + b["height"] <= a["y"] + 1
def over_slot(pg):
    return until(pg, """(()=>{const s=document.querySelector('#view .wv-slot'),p=document.querySelector('#wv-player');if(!s||!p||p.hidden)return false;
      const a=s.getBoundingClientRect(),b=p.getBoundingClientRect();return Math.abs(a.x-b.x)<2&&Math.abs(a.y-b.y)<2&&Math.abs(a.width-b.width)<2&&Math.abs(a.height-b.height)<2})()""")

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub", "- shelf, lists, playlists")
    loads.clear()
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')")
        until(pg, "document.querySelector('#view .wv-empty')")
        add(pg, "https://www.youtube.com/playlist?list=RDaaaaaaaaaaa https://www.youtube.com/playlist?list=WL")
        ok(pg.locator("#view .wv-err:visible").count() == 1 and pg.locator("#view .wv-card").count() == 0, "a mix or a private list cannot be played here: refused")
        add(pg, f"https://www.youtube.com/playlist?list={PL}&si=x https://youtube.com/embed/videoseries?list={PL}", "القرآن")
        lid = "l" + PL
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===1"), "a playlist's address adds one card")
        ok(stored(pg, lambda: rows(pg).get(lid, {}).get("title") == "A whole list"), "with the list's name: " + repr(rows(pg).get(lid)))
        row = rows(pg)[lid]
        ok(row.get("kind") == "list" and row.get("ref") == PL and row.get("ytId") == V[0] and row.get("list") == "القرآن", "kept as a list, with its picture, in the chosen list: " + repr(row))
        ok(pg.input_value("#wv-addlist") == "القرآن", "the chosen list stays for the next link")
        add(pg, f"https://youtu.be/{YT}", "")
        ok(stored(pg, lambda: rows(pg).get("w" + YT, {}).get("title") == "One talk") and rows(pg)["w" + YT].get("list") == "", "no list chosen: none")
        # the pinned shelf
        pg.click(card(pg, lid) + " [data-wv-pin]")
        ok(until(pg, f"document.querySelector('#view [data-wv-shelf=\"pin\"] [data-wv-open=\"{lid}\"]')"), "a pinned card goes to the pinned shelf")
        ok(pg.locator(f"#view [data-wv-open='{lid}']").count() == 1, "and is not listed twice")
        ok(pg.evaluate("document.querySelector('#view [data-wv-shelf]').dataset.wvShelf") == "pin", "the pinned shelf is first")
        ok(stored(pg, lambda: rows(pg)[lid].get("pin") is True), "and it is stored")
        pg.reload(); pg.wait_for_timeout(600); pg.evaluate("goView('watch')")
        ok(until(pg, f"document.querySelector('#view [data-wv-shelf=\"pin\"] [data-wv-open=\"{lid}\"]')", 8000), "it is there after opening the app again")
        # the playlist plays, and keeps the place: which video and which second
        open_(pg, lid)
        src = pg.get_attribute("#wv-player iframe", "src")
        ok(src.startswith("https://www.youtube-nocookie.com/embed?") and "listType=playlist" in src and "list=" + PL in src, "the whole list is in the player: " + src)
        f = player(pg)
        ok(until(pg, "wvVid==='%s'" % V[0]), "the video that is on is known")
        f.evaluate("say({playerState:1,playlistIndex:2,currentTime:50})"); f.evaluate("say({playerState:2})")
        ok(stored(pg, lambda: rows(pg)[lid].get("idx") == 2 and rows(pg)[lid].get("pos") == 50), "the video reached and its second are kept: " + repr(rows(pg)[lid]))
        until(pg, "document.querySelector('.mdx-box[data-md=\"w-text\"] .cm-content')")
        pg.click("#w-text"); pg.keyboard.press("ArrowLeft"); pg.keyboard.type("here")
        ok(pg.input_value("#w-text") == f"- [0:50](https://youtu.be/{V[2]}?list={PL}&t=50) here", "a minute in a list names the video: " + repr(pg.input_value("#w-text")))
        f.evaluate("say({playlistIndex:0,currentTime:5})")
        until(pg, "wvVid==='%s'" % V[0])
        pg.locator(".mdx-box[data-md='w-text'] .md-a").first.click()
        ok(stored(pg, lambda: ["loadPlaylist", [{"listType": "playlist", "list": PL, "index": 2, "startSeconds": 50}]] in f.evaluate("got")), "pressing it goes to that video of the list: " + repr(f.evaluate("got")[-4:]))
        pg.click("#view [data-wv-back]")
        ok(until(pg, "document.querySelector('#wv-player.wv-float')"), "leaving a list that plays keeps it on")
        pg.click("#wv-player [data-wv-shut]")
        ok(until(pg, "!document.querySelector('iframe.wv-frame')"), "closing takes the player away")
        open_(pg, lid)
        ok(stored(pg, lambda: any(g[0] == "cuePlaylist" and g[1][0].get("index") == 2 and g[1][0].get("startSeconds") >= 50 for g in player(pg).evaluate("got"))), "opening again cues the same video at the same second")

        print("==", "account" if build else "GitHub", "- the small player")
        pg.click("#view [data-wv-back]"); pg.wait_for_timeout(100)
        ok(frames(pg) == 0, "a video that was never played does not follow to the other pages")
        open_(pg, "w" + YT); f = player(pg); n = len(loads)
        ok(over_slot(pg), "on its page the player sits in its place")
        f.evaluate("say({playerState:1,currentTime:100})")
        until(pg, "wvTime===100")
        pg.evaluate("goView('today')")
        ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe.wv-frame')"), "a playing video stays on another page")
        ok(not pg.evaluate("!!document.querySelector('#view #wv-player')"), "outside the page's own area")
        b = box(pg, "#wv-player iframe")
        ok(b["width"] >= 200 and b["height"] >= 200, "at least 200 by 200: " + repr(b))
        ok(apart(box(pg, "#wv-player"), box(pg, "#side")) and apart(box(pg, "#wv-player"), box(pg, "#add-btn") if pg.locator("#add-btn:visible").count() else box(pg, "#side")), "on a computer it covers neither the side list nor the add button")
        pg.evaluate("goView('notes')"); pg.wait_for_timeout(150)
        ok(frames(pg) == 1 and len(loads) == n and f.evaluate("s.playerState") == 1, "moving between pages does not load it again")
        f.evaluate("say({currentTime:140});say({playerState:2})")
        ok(stored(pg, lambda: rows(pg)["w" + YT].get("pos") == 140), "the minute is kept from the small player too")
        ok(pg.locator("#wv-player.wv-float").count() == 1, "paused, it stays until closed")
        pg.click("#wv-player [data-wv-full]")
        ok(until(pg, "view==='watch'&&document.querySelector('#view #wv-root')") and over_slot(pg) and len(loads) == n, "its name goes back to the video, without loading it again")
        # repeat
        pg.click("#view [data-wv-loop]")
        ok(stored(pg, lambda: rows(pg)["w" + YT].get("loop") is True), "repeat is kept")
        f.evaluate("got.length=0;say({playerState:1,currentTime:600});say({playerState:0})")
        ok(stored(pg, lambda: ["seekTo", [0, True]] in f.evaluate("got") and ["playVideo", []] in f.evaluate("got")), "a repeated video starts over by itself")
        # one player at a time
        pg.evaluate("goView('today')"); pg.evaluate("goView('watch')"); pg.click("#view [data-wv-back]"); open_(pg, lid)
        ok(frames(pg) == 1 and "listType=playlist" in pg.get_attribute("#wv-player iframe", "src"), "opening another takes the one player")
        pg.click("#view [data-wv-back]")
        open_(pg, "w" + YT); f = player(pg); f.evaluate("say({playerState:1,currentTime:30})"); pg.evaluate("goView('today')")
        pg.click("#wv-player [data-wv-shut]")
        ok(frames(pg) == 0 and pg.evaluate("document.querySelector('#wv-player').hidden"), "the close button ends it")
        ok(stored(pg, lambda: rows(pg)["w" + YT].get("pos") == 30), "and the place is kept")
        # removed from the list while playing
        pg.evaluate("goView('watch')"); pg.click("#view [data-wv-back]"); open_(pg, "w" + YT); player(pg).evaluate("say({playerState:1})")
        pg.click("#view [data-wv-back]"); pg.click(card(pg, "w" + YT) + " [data-wv-del]")
        ok(until(pg, "!document.querySelector('iframe.wv-frame')"), "removing what is playing ends the player")

    print("==", "account" if build else "GitHub", "- Spotify")
    loads.clear()
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-empty')")
        add(pg, "https://spotify.link/abc")
        ok(pg.locator("#view .wv-err:visible").count() == 1 and "Spotify" in pg.inner_text("#view .wv-err"), "a short Spotify link: asks for the full one")
        add(pg, f"https://open.spotify.com/intl-ar/track/{SP}?si=1 https://open.spotify.com/track/{SP} https://open.spotify.com/album/{SP} "
                f"https://open.spotify.com/playlist/{SP} https://open.spotify.com/episode/{SP} https://open.spotify.com/show/{SP}")
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===5"), "track, album, playlist, episode and show; one card each")
        sid = "s_track_" + SP
        ok(stored(pg, lambda: rows(pg).get(sid, {}).get("title") == "A <b>song</b>"), "the name comes from Spotify")
        row = rows(pg)[sid]
        ok(row.get("kind") == "spotify" and row.get("ref") == "track/" + SP and row.get("thumb") == "https://image-cdn-fa.spotifycdn.com/image/ab12", "kept: " + repr(row))
        ok(until(pg, f"document.querySelector(\"#view [data-wv-open='{sid}'] b\").textContent==='A <b>song</b>'"), "shown as text")
        ok(until(pg, f"(()=>{{const i=document.querySelector(\"#view [data-wv-open='{sid}'] img\");return i&&i.naturalWidth>0}})()"), "with its picture, which the page's rules allow")
        open_(pg, sid)
        ok(pg.get_attribute("#wv-player iframe", "src") == f"https://open.spotify.com/embed/track/{SP}", "Spotify's own player")
        ok(until(pg, "document.querySelector('.mdx-box[data-md=\"w-text\"] .cm-content')") and pg.locator("#view [data-wv-stamp]").count() == 0, "notes, without a minute button")
        ok(pg.locator("#view [data-wv-loop]").count() == 0, "repeating is Spotify's own")
        pg.click("#w-text"); pg.keyboard.press("ArrowLeft"); pg.keyboard.type("words")
        ok(pg.input_value("#w-text") == "words", "and an arrow adds no minute")
        ok(stored(pg, lambda: rows(pg, "notes").get("n" + sid, {}).get("text") == "words"), "its note is an ordinary note")
        src = pg.content()
        ok(not re.search(r"<script[^>]+spotify", src) and "frame-src blob: https://www.youtube-nocookie.com https://open.spotify.com" in src, "no script of theirs, and their frame is allowed")
        pg.evaluate("goView('today')")
        ok(frames(pg) == 0, "an untouched Spotify player does not follow")
        pg.evaluate("goView('watch')"); pg.click("#view [data-wv-back]"); open_(pg, sid)
        pg.frame_locator("#wv-player iframe").locator("button").click()
        ok(until(pg, "wvUsed===true"), "a press inside Spotify's player is noticed")
        pg.evaluate("goView('today')")
        ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe')"), "then it goes on on the other pages")
        b = box(pg, "#wv-player iframe")
        ok(b["width"] >= 200 and b["height"] >= 200, "at least 200 by 200: " + repr(b))
        # a row that did not come from this page is not drawn
        pg.evaluate("watchCame({docs:[{id:'x1',data:()=>({kind:'spotify',ref:'track/../../evil'})},{id:'x2',data:()=>({kind:'list',ref:'a\"><img>'})},{id:'x3',data:()=>({kind:'other',ytId:'%s'})}]})" % YT)
        ok(pg.evaluate("watchList.length") == 0, "rows with a strange address are not used")
        if build:
            good = [{"ytId": YT}, {"kind": "list", "ref": PL, "ytId": ""}, {"kind": "spotify", "ref": "show/" + SP, "thumb": "https://i.scdn.co/image/a1", "pin": True, "idx": 0, "loop": False}]
            bad = [{}, {"kind": "list", "ref": "x y"}, {"kind": "spotify", "ref": "user/" + SP}, {"kind": "spotify", "ref": "show/" + SP, "thumb": "https://evil.example/a"}, {"kind": "nope", "ytId": YT}]
            ok(all(pg.evaluate("v=>BT_ROW.watch(v)", v) for v in good), "a downloaded file brings the new kinds back")
            ok(not any(pg.evaluate("v=>BT_ROW.watch(v)", v) for v in bad), "and refuses strange ones")

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub", "- what the review found")
    loads.clear()
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-empty')")
        lid, wid = "l" + PL, "w" + YT
        add(pg, f"https://www.youtube.com/watch?v={YT}&list={PL}")
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===1&&document.querySelector('#toast').textContent.includes('القائمة كاملة')"), "a video's address inside a list adds the video, and says how to add the list")
        add(pg, f"https://www.youtube.com/watch?list={PL}")
        ok(until(pg, f"document.querySelector(\"#view [data-wv-open='{lid}']\")"), "a watch address with a list and no video is the list")
        pg.focus(card(pg, wid) + " [data-wv-pin]"); pg.keyboard.press("Enter")
        ok(until(pg, f"document.querySelector('#view [data-wv-shelf=\"pin\"]')&&document.activeElement.dataset.wvPin==='{wid}'"), "pinning by keyboard keeps the focus on the button")
        ok(pg.evaluate("v=>WV_THUMB.test(v)", "https://mosaic.scdn.co/300/ab67616d"), "a playlist cover put together by Spotify is one of its pictures")
        # a playlist: its end, repeating it, a minute before it has answered
        open_(pg, lid); f = player(pg); until(pg, "wvVid!==''")
        f.evaluate("say({playerState:1,playlistIndex:1,currentTime:40})"); f.evaluate("say({playerState:2})")
        ok(stored(pg, lambda: rows(pg).get(lid, {}).get("idx") == 1), "the list place is kept")
        f.evaluate("say({playerState:0})"); pg.wait_for_timeout(500)
        ok(rows(pg)[lid].get("idx") == 1, "the end of a video in the middle of a list does not start the list over")
        f.evaluate("say({playerState:1,playlistIndex:2,currentTime:600});say({playerState:0})")
        ok(stored(pg, lambda: rows(pg)[lid].get("idx") == 0 and rows(pg)[lid].get("pos") == 0), "the end of the last one does")
        pg.click("#view [data-wv-loop]")
        ok(stored(pg, lambda: ["setLoop", [True]] in f.evaluate("got")), "a list is told to go round")
        pg.evaluate("wvIds=[];wvSeek(5,'zzzzzzzzzzz')")
        ok(until(pg, "document.querySelector('#toast').textContent.includes('تحميل')"), "a minute pressed before the list arrived: still loading, not «removed»")
        # switching from a playing one
        f.evaluate("say({playerState:1,currentTime:77,playlistIndex:0})"); until(pg, "wvTime===77")
        pg.click("#view [data-wv-back]"); n = len(loads); open_(pg, wid); pg.wait_for_timeout(700)
        ok(len(loads) == n + 1 and frames(pg) == 1, "another one is loaded once: %d" % (len(loads) - n))
        # done, removed elsewhere, removed and undone
        player(pg).evaluate("say({playerState:1,currentTime:10})"); until(pg, "wvTime===10")
        pg.click("#view [data-wv-done]")
        ok(until(pg, "!document.querySelector('iframe.wv-frame')&&!wvId"), "finishing ends the player")
        pg.evaluate(f"wvOpen('{wid}')"); pg.evaluate(f"(()=>{{wvSetDone();wvClose();wvOpen('{lid}')}})()"); pg.wait_for_timeout(600)
        ok(pg.evaluate("wvId") == lid and frames(pg) == 1, "a slow «finished» does not close what was opened meanwhile")
        pg.click("#view [data-wv-back]"); open_(pg, wid); player(pg).evaluate("say({playerState:1,currentTime:123})"); until(pg, "wvTime===123")
        pg.click("#view [data-wv-back]"); pg.click(card(pg, wid) + " [data-wv-del]"); until(pg, "!document.querySelector('iframe.wv-frame')")
        pg.click("#toast button")
        ok(stored(pg, lambda: rows(pg).get(wid, {}).get("pos") == 123), "undo brings back the place it had when removed: " + repr(rows(pg).get(wid)))
        open_(pg, wid); player(pg).evaluate("say({playerState:1})"); pg.click("#view [data-wv-back]")
        pg.evaluate("watchCame({docs:[]})")
        ok(frames(pg) == 0, "removed on another device: the player ends")
        if build:
            pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[1]}"); open_(pg, "w" + V[1]); player(pg).evaluate("say({playerState:1})")
            pg.evaluate("void sbLoginScreen()")
            ok(until(pg, "!document.querySelector('iframe.wv-frame')"), "the sign-in wall ends the player")

for w in (360, 390):
    print("== phone", w)
    loads.clear()
    with page(w, 800) as pg:
        outside(pg); pg.evaluate("goView('watch')")
        add(pg, f"https://youtu.be/{YT}"); until(pg, "document.querySelector('#view .wv-card')"); open_(pg, "w" + YT)
        ok(over_slot(pg) and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "the video's page does not scroll sideways")
        player(pg).evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9")
        on_top = "(()=>{const r=document.querySelector('#wv-player').getBoundingClientRect();return !!document.elementFromPoint(r.x+r.width/2,r.y+r.height-40).closest('#wv-player')})()"
        # a window over the page: the player stays in sight, and the window makes room for it
        pg.evaluate("openSearch()")
        ok(until(pg, "!document.querySelector('#search-ov').hidden&&document.querySelector('#wv-player.wv-float')") and until(pg, on_top), "over the video's own page, a window does not hide what plays")
        ok(apart(box(pg, "#wv-player"), box(pg, "#search-ov .s-box")), "nor is the window under the player")
        pg.keyboard.press("Escape")
        ok(over_slot(pg), "closed, the player is back in its place")
        pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        pg.evaluate("openEditor(null)")
        ok(until(pg, "!document.querySelector('#overlay').hidden") and until(pg, on_top), "a task's window does not hide it")
        pg.wait_for_timeout(200)
        ok(apart(box(pg, "#wv-player"), box(pg, "#editor button[type=submit]")), "and its Save button is clear")
        pg.keyboard.press("Escape")
        low = pg.evaluate("(()=>{const e=document.createElement('div');e.className='ct-pickbar';document.querySelector('#view').append(e);const b=parseFloat(getComputedStyle(e).bottom);e.remove();return innerHeight-b})()")
        ok(low <= box(pg, "#wv-player")["y"] + 1, "the content page's selection bar stays above it: %s %s" % (low, box(pg, "#wv-player")["y"]))

print("== phone")
loads.clear()
with page(390, 844) as pg:
    outside(pg); pg.evaluate("goView('watch')")
    add(pg, f"https://youtu.be/{YT}"); until(pg, "document.querySelector('#view .wv-card')"); open_(pg, "w" + YT)
    ok(over_slot(pg), "a phone: the player is in its place on the video's page")
    b = box(pg, "#wv-player iframe")
    ok(b["width"] >= 200 and b["height"] >= 200, "at least 200 by 200: " + repr(b))
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "nothing sticks out")
    player(pg).evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9")
    pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float:not([hidden])')")
    pg.evaluate("startPomo('')"); until(pg, "!document.querySelector('#pomo').hidden")
    pg.evaluate("toast('hello')")
    m = lambda: box(pg, "#wv-player")
    ok(until(pg, "(()=>{const a=document.querySelector('#wv-player').getBoundingClientRect(),b=document.querySelector('#pomo').getBoundingClientRect();return a.bottom<=b.top+1})()"), "above the running timer")
    ok(apart(m(), box(pg, "#tabs")) and apart(m(), box(pg, "#pomo")) and apart(m(), box(pg, "#toast")), "covers neither the bottom bar, the timer nor a message")
    b = box(pg, "#wv-player iframe")
    ok(m()["width"] <= 390 and b["height"] >= 200 and b["width"] >= 388, "fits the phone, its whole width: " + repr(b))
    pg.evaluate("scrollTo(0,1e6)")
    low = pg.evaluate("Math.max(...[...document.querySelectorAll('#view button,#view input,#view a')].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect().bottom))")
    ok(low <= m()["y"] + 1, "every button of the page can be scrolled clear of it: %s above %s" % (low, m()["y"]))
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "still nothing sticks out")
done()
