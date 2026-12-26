# 26 Dec: the small player is a floating card: moved anywhere by its bar, made larger or smaller, and it stays there.
from watchmock import *
P = "#wv-player"
SEEN = "(()=>{const r=document.querySelector('#wv-player').getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()"
def play(pg):
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[0]}"); open_(pg, "w" + V[0])
    player(pg).evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9"); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
def drag(pg, x, y, dx, dy):
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + dx / 2, y + dy / 2, steps=4); pg.mouse.move(x + dx, y + dy, steps=4); pg.mouse.up(); pg.wait_for_timeout(100)
near = lambda a, b, by=3: abs(a - b) <= by

for build in (None, SB_BUILD):
    print("==", "account" if build else "GitHub")
    with page(1280, 800, **({"build": build} if build else {})) as pg:
        loads = []; pg.on("request", lambda r: "/embed" in r.url and loads.append(r.url))
        play(pg); n = len(loads); a = box(pg, P); t = box(pg, P + " .wv-mini-title"); tx, ty = t["x"] + t["width"] / 2, t["y"] + 20
        drag(pg, tx, ty, 400, -300); b = box(pg, P)
        ok(near(b["x"], a["x"] + 400) and near(b["y"], a["y"] - 300), f"dragged by its bar: {a} {b}")
        ok(pg.evaluate("view") == "today" and len(loads) == n, "a drag is not a press on the name, and does not load the video again")
        # over the video itself the mouse belongs to the frame: moving fast must not lose the card
        t = box(pg, P + " .wv-mini-title"); pg.mouse.move(t["x"] + 50, t["y"] + 20); pg.mouse.down(); pg.mouse.move(t["x"] + 50, t["y"] + 220); pg.mouse.move(t["x"] - 50, t["y"] + 120); pg.mouse.up()
        c = box(pg, P); ok(near(c["x"], b["x"] - 100) and near(c["y"], b["y"] + 100), "a fast move over the video keeps hold of it")
        pg.evaluate("goView('notes')"); pg.wait_for_timeout(100); d = box(pg, P); ok(near(d["x"], c["x"]) and near(d["y"], c["y"]), "it stays there on the other pages")
        t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 50, t["y"] + 20, 3000, -3000); ok(pg.evaluate(SEEN), "never outside the window")
        pg.set_viewport_size({"width": 1000, "height": 620}); pg.wait_for_timeout(150); ok(pg.evaluate(SEEN), "nor when the window gets smaller"); pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(150)
        pg.evaluate("goView('today')"); until(pg, "/dock-on|k-docked/.test(document.body.className)"); pg.wait_for_timeout(200)
        t = box(pg, P + " .wv-mini-title"); x = box(pg, P)["x"]; drag(pg, t["x"] + 50, t["y"] + 20, 60 - x, 100); ok(near(box(pg, P)["x"], 60), "over the side panel too, when it is put there"); drag(pg, box(pg, P)["x"] + 250, box(pg, P)["y"] + 20, x - 60, -100)
        # size: from any edge or corner, outside the frame
        t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 50, t["y"] + 20, -400, 200); b = box(pg, P)
        drag(pg, b["x"] + b["width"] + 4, b["y"] + 100, 160, 0); c = box(pg, P); f = box(pg, P + " iframe")
        ok(near(c["width"], b["width"] + 160) and near(c["x"], b["x"]) and near(f["width"] / f["height"], 16 / 9, .05), f"wider from its right edge, in the shape of the video: {b} {c} {f}")
        drag(pg, c["x"] - 5, c["y"] + c["height"] + 5, 100, 0); d = box(pg, P); ok(near(d["width"], c["width"] - 100) and near(d["x"] + d["width"], c["x"] + c["width"]) and near(d["y"], c["y"]), "narrower from the lower left corner, the opposite one stays")
        drag(pg, d["x"] - 4, d["y"] + 100, 900, 0); f = box(pg, P + " iframe"); ok(f["width"] >= 200 and f["height"] >= 200, f"never under YouTube's 200 by 200: {f}")
        t = box(pg, P + " .wv-mini-title"); drag(pg, box(pg, P)["x"] - 4, box(pg, P)["y"] + 100, -3000, 0); ok(pg.evaluate(SEEN), "nor larger than the window")
        ok(pg.evaluate("[...document.querySelectorAll('#wv-player .wv-edge')].every(e=>{const a=e.getBoundingClientRect(),b=document.querySelector('#wv-player iframe').getBoundingClientRect();return a.right<=b.left+1||a.left>=b.right-1||a.bottom<=b.top+1||a.top>=b.bottom-1})"), "nothing lies over the video (YouTube's rules)")
        # a button and the keyboard do the same
        w = box(pg, P)["width"]; pg.click(P + " [data-wv-size]"); w2 = box(pg, P)["width"]; pg.click(P + " [data-wv-size]"); w3 = box(pg, P)["width"]; ok(len({round(w), round(w2), round(w3)}) == 3, f"a button goes through the sizes: {w} {w2} {w3}")
        pg.evaluate("wvSeat={fx:.5,up:.5,w:356};wvPlace()"); b = box(pg, P); pg.focus(P + " .wv-mini-title"); pg.keyboard.press("ArrowUp"); pg.keyboard.press("ArrowLeft"); c = box(pg, P); ok(c["x"] < b["x"] and c["y"] < b["y"], "the arrows move it")
        # a message is still seen, and a window over the page has it in its corner
        pg.evaluate("wvSeat={fx:.5,up:0,w:600};wvPlace();toast('hello')"); ok(apart(box(pg, P), box(pg, "#toast")), "at the bottom, messages go above it")
        pg.evaluate("wvSeat={fx:.5,up:.5,w:600};wvPlace();openSearch()"); until(pg, "!document.querySelector('#search-ov').hidden"); pg.wait_for_timeout(200); ok(apart(box(pg, P), box(pg, "#search-ov .s-box")), "a window that opens is not under it"); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
        ok(box(pg, P)["width"] > 590, "and then it goes back to its place and size"); pg.click(P + " .wv-mini-title"); ok(over_slot(pg), "on its page it is in its place")
        # remembered
        pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 50, t["y"] + 20, 40, -50); s = pg.evaluate("Object.entries(localStorage).find(e=>e[0].endsWith('wvSeat'))?.[1]")
        ok(pg.evaluate("(()=>{const a=JSON.stringify(wvSeat);wvSeat=null;wvSeat=wvSeatRead();return JSON.stringify(wvSeat)===a&&a.includes('fx')})()") and s, "kept for next time: %s %s" % (s, pg.evaluate("JSON.stringify(wvSeat)")))
        ok(pg.evaluate("['nope','null','{\"fx\":9,\"up\":\"x\",\"w\":-4}'].every(s=>{const k=Object.keys(localStorage).find(k=>k.endsWith('wvSeat'));localStorage.setItem(k,s);const b=wvSeatRead();return b.fx>=0&&b.fx<=1&&b.up>=0&&b.up<=1&&(!b.w||b.w>=280)})"), "a damaged one is ignored")
print("== phone")
with page(390, 800) as pg:
    play(pg); a = box(pg, P); t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 60, t["y"] + 20, 30, -200); b = box(pg, P)
    ok(near(b["y"], a["y"] - 200) and b["x"] == 0 and near(b["width"], 390), f"on a phone it moves up and down, at the whole width: {a} {b}")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "nothing sticks out"); drag(pg, t["x"] + 60, b["y"] + 20, 0, 900); ok(near(box(pg, P)["y"], a["y"]), "and back down above the tabs")
# the whole screen (26 Dec): the writing fills it and the video floats over the writing. A narrow or low screen keeps the two apart
print("== full screen")
FULL = "document.body.classList.contains('wv-full')"
with page(1280, 800) as pg:
    loads = []; pg.on("request", lambda r: "/embed" in r.url and loads.append(r.url))
    pg.evaluate("document.documentElement.requestFullscreen=undefined")
    play(pg); pg.evaluate("goView('watch:item/w%s')" % V[0]); over_slot(pg); n = len(loads)
    pg.click("[data-wv-lay=full]"); until(pg, FULL); pg.wait_for_timeout(250)
    ok(pg.locator(P + ".wv-float").count() == 1 and len(loads) == n, "the video becomes the floating card, without loading again")
    notes, card, ctl = box(pg, "#view .wv-notes"), box(pg, P), box(pg, "#view .wv-ctl")
    ok(notes["height"] > 600 and notes["width"] > 1200, f"the writing fills the screen: {notes}")
    ok(card["width"] >= 500 and apart(card, ctl) and card["y"] + card["height"] <= 800, f"the card is large enough and covers no control: {card} {ctl}")
    ok(not pg.is_visible(P + " [data-wv-shut]"), "no closing it on its own page")
    f = box(pg, P + " iframe"); ok(pg.evaluate("([x,y])=>document.elementFromPoint(x,y)===document.querySelector('#wv-player iframe')", [f["x"] + f["width"] / 2, f["y"] + f["height"] / 2]), "nothing lies over the video")
    t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 50, t["y"] + 20, 300, -250); c = box(pg, P); ok(near(c["x"], card["x"] + 300) and near(c["y"], card["y"] - 250), f"dragged over the writing: {card} {c}")
    w = box(pg, "#view .wv-box .cm-content"); pg.mouse.click(w["x"] + w["width"] - 40, w["y"] + 12); pg.keyboard.type("note"); ok(pg.evaluate("document.querySelector('#w-text').value") == "note", "and the writing goes on under it")
    pg.click("[data-wv-unfull]"); ok(until(pg, "!" + FULL) and over_slot(pg) and len(loads) == n, "leaving puts it back in its place")
    pg.click("[data-wv-lay=full]"); until(pg, FULL); pg.set_viewport_size({"width": 844, "height": 390}); pg.wait_for_timeout(300)
    ok(over_slot(pg) and pg.locator(P + ".wv-float").count() == 0, "a low screen: beside each other, as before")
    pg.set_viewport_size({"width": 390, "height": 800}); pg.wait_for_timeout(300); ok(over_slot(pg), "a phone: the video above, the writing under it")
    pg.set_viewport_size({"width": 1280, "height": 800}); pg.wait_for_timeout(300); ok(pg.locator(P + ".wv-float").count() == 1, "wide again: floating again")
# where it was put does not cover what is opened over the page, and holds on a very wide screen (the page is drawn larger there)
print("== menu, sideways, very wide")
with page(390, 844, build=SB_BUILD) as pg:
    play(pg); pg.evaluate("wvSeat={fx:0,up:.6,w:0};wvPlace()"); pg.wait_for_timeout(200); up = box(pg, P)["y"]; pg.evaluate("openSide()"); pg.wait_for_timeout(500)
    hid = pg.evaluate("[...document.querySelectorAll('#side .nv')].filter(e=>e.offsetParent).filter(e=>{e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !(t&&t.closest('#side'))}).map(e=>e.textContent)"); ok(hid == [], "moved up on a phone, every section of the menu can still be pressed: %s" % hid)
    pg.evaluate("closeSide()"); pg.wait_for_timeout(300); ok(near(box(pg, P)["y"], up), "and then it goes back to where it was put")
with page(844, 390, build=SB_BUILD) as pg:
    pg.evaluate("wvSeat={fx:.5,up:.9,w:700}"); play(pg); pg.wait_for_timeout(400); b, f = box(pg, P), box(pg, P + " iframe"); ok(b["y"] >= 0 and b["x"] < 20 and b["width"] <= 372 and f["height"] >= 199 and apart(b, box(pg, "#qa-title")), "a phone on its side has it beside the page, whatever was chosen: %s %s" % (b, f))
with page(2560, 1300, build=SB_BUILD) as pg:
    play(pg); pg.wait_for_timeout(300); t = box(pg, P + " .wv-mini-title"); a = box(pg, P); drag(pg, t["x"] + 60, t["y"] + 20, 400, -300); b = box(pg, P); ok(near(b["x"], a["x"] + 400, 4) and near(b["y"], a["y"] - 300, 4), "2560: it goes where it is dragged: %s %s" % (a, b)); t = box(pg, P + " .wv-mini-title"); drag(pg, t["x"] + 60, t["y"] + 20, 3000, -3000); ok(pg.evaluate(SEEN), "2560: and never outside the window: %s" % box(pg, P))
    w = box(pg, P)["width"]; pg.evaluate("wvDragTo(300,400)"); pg.click(P + " [data-wv-size]"); ok(box(pg, P)["width"] > w + 100, "2560: its button makes it larger")
done()
