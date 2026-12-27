# The volume (and mute) a person set stays: after a reload, and for the next thing played.
from watchmock import *
P = "#wv-player"
FLOAT = "typeof wvPid!=='undefined'&&document.querySelector('#wv-player.wv-float:not([hidden]) iframe.wv-frame')"

def open_one(pg, i=0):
    pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[i]}"); open_(pg, "w" + V[i])
def told(f, name): return [a[0] if a else None for n, a in f.evaluate("got") if n == name]
def wait(f, js): f.wait_for_function(js, timeout=9000)
def heard(f, name): wait(f, "got.some(g=>g[0]==='%s')" % name)
def reload(pg):
    """the new player, once it was told the sound"""
    until(pg, "!db.busy||!db.busy()"); pg.reload(); until(pg, FLOAT, 9000); f = player(pg)
    wait(f, "got.some(g=>g[0]==='mute'||g[0]==='unMute')"); return f
def keep(pg, key, text): pg.evaluate("a=>localStorage.setItem(a[0],a[1])", [key, text])

for build in (None, SB_BUILD):
    print("==", "account" if build else "GitHub")
    KEY = ("beta:" if build else "test:") + "wvSound"   # as each build names its keys
    kw = {"build": build} if build else {}
    with page(1280, 800, **kw) as pg:
        outside(pg); open_one(pg); f = player(pg)
        f.evaluate("say({playerState:1,currentTime:42})"); until(pg, "wvTime===42")
        ok(not told(f, "setVolume"), "nothing was set yet: the player keeps its own volume")
        pg.evaluate("const s=document.querySelector('#wv-vol');s.value=35;s.dispatchEvent(new Event('input',{bubbles:true}))")
        pg.evaluate("goView('today')"); until(pg, FLOAT)
        f = reload(pg)
        ok(told(f, "setVolume")[-1:] == [35], f"after a reload the new player is told it: {f.evaluate('got')}")
        ok(f.evaluate("s.volume") == 35 and pg.evaluate("wvVol") == 35, "and its first words (100) do not replace it")
        # changed on YouTube's own speaker, inside the frame
        f.evaluate("say({volume:60})"); ok(until(pg, "wvVol===60"), "a change made inside the player is taken")
        f = reload(pg); wait(f, "s.volume===60"); ok(pg.evaluate("wvVol") == 60, "and kept")
        f.evaluate("say({muted:true})"); until(pg, "wvMute===true"); f = reload(pg)
        wait(f, "s.muted===true"); ok(pg.evaluate("wvMute") is True, "muted stays muted")
        pg.click(P + " [data-wv-do=mute]"); f = reload(pg)
        wait(f, "s.muted===false&&s.volume===60"); ok(pg.evaluate("wvMute") is False, "and sound stays on, at its volume")
        # the next thing played starts with it
        open_one(pg, 1); f = player(pg); wait(f, "s.volume===60"); ok(pg.evaluate("wvVol") == 60, "another video starts at the same volume")
        # the arrows of the keyboard
        f.evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9")   # played: it follows to other pages
        pg.evaluate("document.activeElement&&document.activeElement.blur()"); pg.keyboard.press("ArrowDown")
        ok(until(pg, "wvVol===55"), "the arrow turns it down")
        pg.evaluate("goView('today')"); until(pg, FLOAT); f = reload(pg); wait(f, "s.volume===55"); ok(True, "and that is kept too")
        # a player that never says the value back (a phone): the next change made on it still counts
        f.evaluate("localStorage.deaf=1"); f = reload(pg); ok(f.evaluate("s.volume") == 100, "this player cannot be set")
        f.evaluate("say({muted:true})"); ok(until(pg, "wvMute===true"), "muted on its own speaker")
        ok(pg.evaluate("wvVol") == 55, "its unchanged volume does not replace the one that was set")
        ok(pg.evaluate("k=>localStorage.getItem(k)", KEY) == '{"v":55,"m":true}', "and the mute is kept")
    with page(1280, 800, **kw) as pg:
        outside(pg); open_one(pg); player(pg)
        keep(pg, KEY, '{"v":20,"m":false}')   # set in another tab
        open_one(pg, 1); f = player(pg); wait(f, "s.volume===20"); ok(until(pg, "wvVol===20"), "what another tab set is used for the next one")
    with page(1280, 800, **kw) as pg:
        outside(pg); keep(pg, KEY, '{"v":900,"m":"x"}'); pg.reload(); until(pg, "typeof watchList!=='undefined'&&typeof goView==='function'", 9000)
        open_one(pg); f = player(pg); f.evaluate("say({playerState:1,currentTime:5})"); until(pg, "wvTime===5")
        ok(not told(f, "setVolume") and pg.evaluate("wvVol") == 100, "a broken stored value is ignored")
done()
