# The volume (and mute) a person set stays: after a reload, and for the next thing played.
from watchmock import *
P = "#wv-player"
FLOAT = "typeof wvPid!=='undefined'&&document.querySelector('#wv-player.wv-float:not([hidden]) iframe.wv-frame')"

def open_one(pg, i=0):
    pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[i]}"); open_(pg, "w" + V[i])
def told(f, name): return [a[0] if a else None for n, a in f.evaluate("got") if n == name]
def reload(pg):
    until(pg, "!db.busy||!db.busy()"); pg.reload(); until(pg, FLOAT, 9000); return player(pg)

for build in (None, SB_BUILD):
    print("==", "account" if build else "GitHub")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        outside(pg); open_one(pg); f = player(pg)
        f.evaluate("say({playerState:1,currentTime:42})"); until(pg, "wvTime===42")
        ok(not told(f, "setVolume"), "nothing was set yet: the player keeps its own volume")
        pg.evaluate("const s=document.querySelector('#wv-vol');s.value=35;s.dispatchEvent(new Event('input',{bubbles:true}))")
        pg.evaluate("goView('today')"); until(pg, FLOAT)
        f = reload(pg)
        ok(until(pg, "wvVol===35"), "after a reload the volume is the one that was set")
        pg.wait_for_timeout(400); ok(told(f, "setVolume")[-1:] == [35], f"and the new player is told it: {f.evaluate('got')}")
        ok(f.evaluate("s.volume") == 35 and pg.evaluate("wvVol") == 35, "its first words (100) do not replace it")
        # changed on YouTube's own speaker, inside the frame
        f.evaluate("say({volume:60})"); until(pg, "wvVol===60"); f = reload(pg)
        ok(until(pg, "wvVol===60"), "a change made inside the player is kept too")
        f.evaluate("say({muted:true})"); until(pg, "wvMute===true"); f = reload(pg)
        pg.wait_for_timeout(500); ok(f.evaluate("s.muted") is True and pg.evaluate("wvMute") is True, "muted stays muted")
        pg.click(P + " [data-wv-do=mute]"); f = reload(pg)
        pg.wait_for_timeout(500); ok(f.evaluate("s.muted") is False and f.evaluate("s.volume") == 60, "and sound stays on, at its volume")
        # the next thing played starts with it
        open_one(pg, 1); f = player(pg); pg.wait_for_timeout(500)
        ok(f.evaluate("s.volume") == 60 and pg.evaluate("wvVol") == 60, "another video starts at the same volume")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        outside(pg); pg.evaluate("localStorage.setItem('wvSound','{\"v\":900,\"m\":\"x\"}')"); open_one(pg); f = player(pg); pg.wait_for_timeout(500)
        ok(not told(f, "setVolume") and pg.evaluate("wvVol") == 100, "a broken stored value is ignored")
done()
