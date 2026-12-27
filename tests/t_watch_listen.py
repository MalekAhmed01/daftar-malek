# 26 Dec: the watch page, second round: a pinned shelf, the list chosen when adding, YouTube playlists, a small player that goes
# on playing on the other pages, and Spotify links.
from watchmock import *

def rename(pg, name):
    pg.click("#view #wv-root [data-wv-menu]"); pg.click(".pop [data-wv-ren]"); pg.fill("#wv-name", name); pg.press("#wv-name", "Enter")

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub", "- shelf, lists, playlists")
    loads.clear()
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')")
        until(pg, "document.querySelector('#view .wv-empty')")
        add(pg, "https://www.youtube.com/playlist?list=RDaaaaaaaaaaa https://www.youtube.com/playlist?list=WL")
        ok(pg.locator("#wv-ov .wv-err:visible").count() == 1 and pg.locator("#view .wv-card").count() == 0, "a mix or a private list cannot be played here: refused")
        add(pg, f"https://www.youtube.com/playlist?list={PL}&si=x https://youtube.com/embed/videoseries?list={PL}", "القرآن")
        lid = "l" + PL
        ok(until(pg, "document.querySelectorAll('#view .wv-card').length===1"), "a playlist's address adds one card")
        ok(stored(pg, lambda: rows(pg).get(lid, {}).get("title") == "A whole list"), "with the list's name: " + repr(rows(pg).get(lid)))
        row = rows(pg)[lid]
        ok(row.get("kind") == "list" and row.get("ref") == PL and row.get("ytId") == V[0] and rows(pg).get(row.get("list"), {}).get("title") == "القرآن", "kept as a list, with its picture, in the chosen list: " + repr(row))
        pg.click("#view [data-wv-add]")
        ok(pg.locator("#wv-ov [data-wv-pick][aria-pressed=true]").inner_text() == "القرآن", "the chosen list stays for the next link")
        add(pg, f"https://youtu.be/{YT}", "")
        ok(stored(pg, lambda: rows(pg).get("w" + YT, {}).get("title") == "One talk") and rows(pg)["w" + YT].get("list") == "", "no list chosen: none")
        # the pinned shelf
        menu(pg, lid, "pin")
        ok(until(pg, f"document.querySelector('#view [data-wv-shelf=\"pin\"] [data-wv-open=\"{lid}\"]')"), "a pinned card goes to the pinned shelf")
        ok(pg.locator(f"#view .wv-card [data-wv-open='{lid}']").count() == 0 and pg.locator(f"#view [data-wv-shelf=pin] [data-wv-menu='{lid}']").count() == 1, "not shown twice, and its menu is beside it")
        pg.evaluate("wvGo('list/'+watchList.find(v=>v.id==='%s').list)" % lid)
        ok(until(pg, f"document.querySelector(\"#view .wv-card [data-wv-open='{lid}']\")"), "it stays in its own list"); pg.evaluate("wvGo('')")
        ok(pg.evaluate("document.querySelector('#view [data-wv-shelf]').dataset.wvShelf") == "pin", "the pinned shelf is first")
        ok(stored(pg, lambda: rows(pg)[lid].get("pin") is True), "and it is stored")
        pg.reload(); pg.wait_for_timeout(600); pg.evaluate("goView('watch')")
        ok(until(pg, f"document.querySelector('#view [data-wv-shelf=\"pin\"] [data-wv-open=\"{lid}\"]')", 8000), "it is there after opening the app again")
        # the playlist plays, and keeps the place: which video and which second
        pg.click(f"#view [data-wv-shelf=pin] [data-wv-open='{lid}']"); until(pg, "document.querySelector('#wv-player:not([hidden]) iframe.wv-frame')")
        src = pg.get_attribute("#wv-player iframe", "src")
        ok(src.startswith("https://www.youtube.com/embed?") and "listType=playlist" in src and "list=" + PL in src, "the whole list is in the player: " + src)
        f = player(pg)
        ok(until(pg, "wvVid==='%s'" % V[0]), "the video that is on is known")
        f.evaluate("say({playerState:1,playlistIndex:2,currentTime:50})"); f.evaluate("say({playerState:2})")
        ok(stored(pg, lambda: rows(pg)[lid].get("idx") == 2 and rows(pg)[lid].get("pos") == 50), "the video reached and its second are kept: " + repr(rows(pg)[lid]))
        until(pg, "document.querySelector('.mdx-box[data-md=\"w-text\"] .cm-content')")
        pg.click("#w-text"); pg.keyboard.press("Control+ArrowLeft"); pg.keyboard.type("here")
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
        pg.evaluate("goView('watch')"); open_(pg, "w" + YT); f = player(pg); n = len(loads)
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
        pg.evaluate("goView('today')"); pg.evaluate("goView('watch')"); open_(pg, lid)
        ok(frames(pg) == 1 and "listType=playlist" in pg.get_attribute("#wv-player iframe", "src"), "opening another takes the one player")
        pg.evaluate("goView('watch')")
        open_(pg, "w" + YT); f = player(pg); f.evaluate("say({playerState:1,currentTime:30})"); pg.evaluate("goView('today')")
        pg.click("#wv-player [data-wv-shut]")
        ok(frames(pg) == 0 and pg.evaluate("document.querySelector('#wv-player').hidden"), "the close button ends it")
        ok(stored(pg, lambda: rows(pg)["w" + YT].get("pos") == 30), "and the place is kept")
        # removed from the list while playing
        pg.evaluate("goView('watch')"); open_(pg, "w" + YT); player(pg).evaluate("say({playerState:1})")
        pg.evaluate("goView('watch')"); menu(pg, "w" + YT, "del")
        ok(until(pg, "!document.querySelector('iframe.wv-frame')"), "removing what is playing ends the player")

    print("==", "account" if build else "GitHub", "- Spotify")
    loads.clear()
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-empty')")
        add(pg, "https://spotify.link/abc")
        ok(pg.locator("#wv-ov .wv-err:visible").count() == 1 and "Spotify" in pg.inner_text("#wv-ov .wv-err"), "a short Spotify link: asks for the full one")
        add(pg, f"https://open.spotify.com/intl-ar/track/{SP}?si=1 https://open.spotify.com/track/{SP} https://open.spotify.com/album/{SP} "
                f"https://open.spotify.com/playlist/{SP} https://open.spotify.com/episode/{SP} https://open.spotify.com/show/{SP}")
        until(pg, "watchList.length===5"); pg.evaluate("goView('watch:list/none')")   # the first page shows four of a list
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
        pg.click("#w-text"); pg.keyboard.press("Control+ArrowLeft"); pg.keyboard.type("words")
        ok(pg.input_value("#w-text") == "words", "and an arrow adds no minute")
        ok(stored(pg, lambda: rows(pg, "notes").get("n" + sid, {}).get("text") == "words"), "its note is an ordinary note")
        src = pg.content()
        ok(not re.search(r"<script[^>]+spotify", src) and "frame-src blob: https://www.youtube.com https://open.spotify.com" in src, "no script of theirs, and their frame is allowed")
        pg.evaluate("goView('today')")
        ok(frames(pg) == 0, "an untouched Spotify player does not follow")
        pg.evaluate("goView('watch')"); open_(pg, sid)
        pg.frame_locator("#wv-player iframe").locator("button").click()
        ok(until(pg, "wvUsed===true"), "a press inside Spotify's player is noticed")
        pg.evaluate("goView('today')")
        ok(until(pg, "document.querySelector('#wv-player.wv-float:not([hidden]) iframe')"), "then it goes on on the other pages")
        b, p = box(pg, "#wv-player iframe"), box(pg, "#wv-player")
        # 200 by 200 is YouTube's rule; Spotify draws 152 there, and a taller box is an empty strip under it
        ok(b["width"] >= 200 and abs(b["height"] - 152) < 1 and p["y"] + p["height"] - b["y"] - b["height"] < 3, "Spotify's own small height, nothing empty under it: " + repr(b))
        # a private playlist plays for its owner, but Spotify gives no name or picture for it
        pg.evaluate("goView('watch')"); pg.click("#view [data-wv-add]")
        ok(pg.evaluate("getComputedStyle(document.querySelector('#wv-url')).direction") == "rtl", "the empty box's Arabic hint reads right to left")
        add(pg, "https://open.spotify.com/playlist/" + PRIVATE); xid = "s_playlist_" + PRIVATE
        ok(until(pg, f"document.querySelector(\"#view [data-wv-open='{xid}'] .wv-th svg\")"), "no picture: a sign in its place, not an empty box")
        open_(pg, xid); rename(pg, "My <i>list</i>")
        ok(stored(pg, lambda: rows(pg).get(xid, {}).get("title") == "My <i>list</i>"), "a name can be written for it")
        ok(until(pg, "document.querySelector('#view .wv-title').textContent==='My <i>list</i>'"), "and shows as text")
        pg.evaluate(f"wvName('{sid}',{{kind:'spotify',ref:'track/{SP}'}})"); pg.evaluate("goView('watch')"); open_(pg, sid)
        rename(pg, "Mine"); stored(pg, lambda: rows(pg)[sid].get("title") == "Mine")
        pg.evaluate(f"wvName('{sid}',{{kind:'spotify',ref:'track/{SP}'}})"); pg.wait_for_timeout(500)
        ok(rows(pg)[sid].get("title") == "Mine", "a name that comes late does not replace the written one")
        # a row that did not come from this page is not drawn
        pg.evaluate("watchCame({docs:[{id:'x1',data:()=>({kind:'spotify',ref:'track/../../evil'})},{id:'x2',data:()=>({kind:'list',ref:'a\"><img>'})},{id:'x3',data:()=>({kind:'other',ytId:'%s'})}]})" % YT)
        ok(pg.evaluate("watchList.length") == 0, "rows with a strange address are not used")
        if build:
            good = [{"kind": "shelf", "title": "A list", "order": 3, "addedAt": 3}, {"ytId": YT}, {"kind": "list", "ref": PL, "ytId": ""}, {"kind": "spotify", "ref": "show/" + SP, "thumb": "https://i.scdn.co/image/a1", "pin": True, "idx": 0, "loop": False}]
            bad = [{}, {"kind": "shelf", "title": ""}, {"kind": "shelf", "title": 5}, {"kind": "list", "ref": "x y"}, {"kind": "spotify", "ref": "user/" + SP}, {"kind": "spotify", "ref": "show/" + SP, "thumb": "https://evil.example/a"}, {"kind": "nope", "ytId": YT}]
            ok(all(pg.evaluate("v=>BT_ROW.watch(v)", v) for v in good), "a downloaded file brings the new kinds back")
            ok(not any(pg.evaluate("v=>BT_ROW.watch(v)", v) for v in bad), "and refuses strange ones")
done()
