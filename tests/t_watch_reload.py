# 26 Dec: a reload (or the phone dropping the page) does not close the small player: it comes back where it was, not playing.
from watchmock import *
P = "#wv-player"
FLOAT = "typeof wvPid!=='undefined'&&document.querySelector('#wv-player.wv-float:not([hidden]) iframe.wv-frame')"
PLAYS = {"playVideo", "loadVideoById", "loadPlaylist"}
def play(pg, at=42):
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[0]}"); open_(pg, "w" + V[0])
    player(pg).evaluate("say({playerState:1,currentTime:%d})" % at); until(pg, "wvTime===%d" % at)
def reload(pg, ready="typeof watchList!=='undefined'&&watchList.length>0"):
    until(pg, "!db.busy||!db.busy()"); pg.reload(); until(pg, ready, 9000); pg.wait_for_timeout(500)
def waiting(pg, start):
    """the card is there, at the minute, and nothing was told to play"""
    ok(until(pg, FLOAT, 9000), "the small player is back")
    src = pg.evaluate("document.querySelector('#wv-player iframe.wv-frame')?.src||''")
    ok(f"start={start}" in src, f"at the same second: {src}")
    f = player(pg); pg.wait_for_timeout(300); heard = {n for n, a in f.evaluate("got")}
    ok(not heard & PLAYS, f"and it does not start by itself: {heard}")

for build in (None, SB_BUILD):
    print("==", "account" if build else "GitHub")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT)
        reload(pg); waiting(pg, 42)
        ok(pg.inner_text(P + " .wv-mini-title") == "One talk" and pg.evaluate("view") == "today", "with its name, on the page one was on")
        pg.evaluate("goView('notes')"); pg.wait_for_timeout(200); ok(pg.locator(P + ".wv-float").count() == 1, "and it goes on to the other pages")
        reload(pg); waiting(pg, 42)   # not played in between: still the same one
        pg.click(P + " [data-wv-shut]"); reload(pg); ok(not pg.is_visible(P) and frames(pg) == 0, "closed by hand, it stays closed")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        play(pg, 55); reload(pg, "typeof wvId!=='undefined'&&document.querySelector('#view .wv-slot')&&document.querySelector('#wv-player iframe.wv-frame')")
        ok(over_slot(pg), "on its own page it is in its place"); pg.evaluate("goView('today')")
        ok(until(pg, FLOAT), "and still follows to another page")
print("== a playlist")
with page(1280, 800) as pg:
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://www.youtube.com/playlist?list={PL}"); open_(pg, "l" + PL)
    player(pg).evaluate("say({playerState:1,playlistIndex:1,currentTime:30})"); until(pg, "wvTime===30&&wvIdx===1"); pg.evaluate("goView('today')"); until(pg, FLOAT)
    reload(pg); ok(until(pg, FLOAT, 9000), "the list is back")
    f = player(pg); pg.wait_for_timeout(300); got = f.evaluate("got"); cue = [a[0] for n, a in got if n == "cuePlaylist"]
    ok(cue and cue[0]["index"] == 1 and cue[0]["startSeconds"] == 30 and not {n for n, a in got} & PLAYS, f"at its video and second, waiting: {got}")
print("== opened, never played")
with page(1280, 800) as pg:
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[0]}"); open_(pg, "w" + V[0]); pg.evaluate("goView('today')")
    reload(pg); ok(not pg.is_visible(P) and frames(pg) == 0, "no player appears after a reload")
KEY = "JSON.parse(sessionStorage.getItem('wvOpen'))"
kept = lambda pg, js: pg.evaluate("j=>{const k=JSON.parse(sessionStorage.getItem('wvOpen'));(new Function('k',j))(k);sessionStorage.setItem('wvOpen',JSON.stringify(k));window.wvRemember=()=>{}}", js)
stored_pos = lambda pg, n: pg.evaluate("n=>db.collection('watch').doc('w%s').update({pos:n})" % V[0], n)
src = lambda pg: pg.evaluate("document.querySelector('#wv-player iframe.wv-frame')?.src||''")
for build in (None, SB_BUILD):
    print("== places that differ,", "account" if build else "GitHub")
    kw = {"build": build} if build else {}
    with page(1280, 800, **kw) as pg:
        play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT)
        # the last write never arrived: the store still has an older place that this tab knows
        stored_pos(pg, 0); until(pg, "watchList[0].pos===0&&!db.busy()"); kept(pg, "k.pos=42")
        reload(pg); until(pg, FLOAT, 9000); ok("start=42" in src(pg), "a write that did not arrive: the tab's place: " + src(pg))
    with page(1280, 800, **kw) as pg:
        play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT)
        stored_pos(pg, 300); until(pg, "watchList[0].pos===300&&!db.busy()"); kept(pg, "k.pos=42")
        reload(pg); until(pg, FLOAT, 9000); ok("start=300" in src(pg), "watched further on another device: the store's place: " + src(pg))
    with page(1280, 800, **kw) as pg:
        play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT)
        player(pg).evaluate("say({playerState:0,currentTime:600})"); until(pg, "watchList[0].pos===0&&!db.busy()")
        reload(pg); until(pg, FLOAT, 9000); ok("start=0" in src(pg), "played to the end, it starts over: " + src(pg))
    with page(1280, 800, **kw) as pg:
        play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT)
        kept(pg, "k.of='someone else'"); reload(pg); ok(frames(pg) == 0 and not pg.is_visible(P), "what another account left is not opened")
with page(1280, 800, build=SB_BUILD) as pg:
    play(pg); pg.evaluate("goView('today')"); until(pg, FLOAT); pg.evaluate("wvRemember()"); pg.evaluate("btWipeLocal()")
    ok(pg.evaluate("sessionStorage.getItem('wvOpen')") is None, "signing out removes it")
print("== still on its page, never played")
with page(1280, 800) as pg:
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[0]}"); open_(pg, "w" + V[0])
    reload(pg, "typeof wvId!=='undefined'&&document.querySelector('#wv-player iframe.wv-frame')"); pg.evaluate("goView('today')"); pg.wait_for_timeout(300)
    ok(not pg.is_visible(P) and frames(pg) == 0, "it does not follow")
done()
