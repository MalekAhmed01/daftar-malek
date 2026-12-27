# 26 Dec, from the full review of the floating player, the writing full screen and the listening lists.
from watchmock import *
from playwright.sync_api import Browser
P = "#wv-player"; FULL = "document.body.classList.contains('wv-full')"
def hit(pg, a, b):   # do the two boxes on the screen touch?
    return pg.evaluate("([a,b])=>{const x=document.querySelector(a).getBoundingClientRect(),y=document.querySelector(b).getBoundingClientRect();return x.width>0&&y.width>0&&x.left<y.right&&y.left<x.right&&x.top<y.bottom&&y.top<x.bottom}", [a, b])
def play(pg):
    outside(pg); pg.evaluate("goView('watch')"); add(pg, f"https://youtu.be/{V[0]}"); open_(pg, "w" + V[0])
    player(pg).evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9"); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
def seat(pg, **s):
    pg.evaluate("s=>{wvSeat={fx:0,up:0,w:0,...s};wvPlace()}", s); pg.wait_for_timeout(150)
def clear(pg, what):
    pg.evaluate("toast('a message long enough to reach across the screen, with undo',()=>{})"); pg.wait_for_timeout(150)
    ok(not hit(pg, "#toast", P) and pg.evaluate("(()=>{const r=document.querySelector('#toast').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight})()"), "a message is never over the video: " + what)
def phone(w=390, h=844):
    new = Browser.new_context
    Browser.new_context = lambda self, **k: new(self, **{**k, "has_touch": True, "is_mobile": True})
    try: return page(w, h)
    finally: pass

print("== laptop")
with page(1280, 800) as pg:
    pg.evaluate("document.documentElement.requestFullscreen=undefined"); play(pg)
    for up in (0, .1, .14, .5, 1): seat(pg, fx=.5, up=up, moved=True); clear(pg, f"up {up}")
    t = box(pg, P + " .wv-mini-title"); pg.mouse.move(t["x"] + 40, t["y"] + 20); pg.mouse.down(); pg.mouse.move(-500, 2000, steps=5); pg.mouse.up(); pg.wait_for_timeout(150)
    ok(box(pg, P)["x"] <= 20, "put in the far corner it stays there, beside the side panel or not: %s" % box(pg, P))
    seat(pg, fx=.7, up=.3, w=720, moved=True); pg.set_viewport_size({"width": 700, "height": 800}); pg.wait_for_timeout(200)
    pg.evaluate("(()=>{const r=document.querySelector('#wv-player').getBoundingClientRect();wvDragTo(r.left,r.top-30)})()"); ok(abs(pg.evaluate("wvSeat.fx") - .7) < .01, "a move up where there is no room sideways keeps the sideways place")
    pg.set_viewport_size({"width": 1280, "height": 800}); seat(pg)
    print("== full screen")
    pg.evaluate("goView('watch:item/w%s')" % V[0]); over_slot(pg); pg.click("[data-wv-lay=full]"); until(pg, FULL); pg.wait_for_timeout(300); clear(pg, "full screen")
    pg.click("#view .wv-box .cm-content", position={"x": 600, "y": 12})
    for i in range(40): pg.keyboard.type("line %d left to right, long enough to run under the card on the left side of the screen, more and more words" % i); pg.keyboard.press("Enter")
    pg.keyboard.type("the last words"); pg.wait_for_timeout(300)
    ok(pg.evaluate("(()=>{const r=getSelection().getRangeAt(0).getBoundingClientRect(),c=document.querySelector('#wv-player').getBoundingClientRect();return r.height>0&&!(r.left<c.right&&r.right>c.left&&r.top<c.bottom&&r.bottom>c.top)})()"), "what is being typed is not under the video")
    pg.evaluate("document.querySelector('#view .wv-noans').hidden=false"); pg.wait_for_timeout(250); ok(not hit(pg, P, "#view .wv-ctl"), "the «no answer» line does not push the controls under the card")
for w, h in ((844, 390), (667, 375)):
    print("== phone on its side", w)
    with phone(w, h) as pg:
        play(pg); f = box(pg, P + " iframe"); ok(f["width"] >= 200 and f["height"] >= 200, f"at least 200 by 200: {f}")
        seat(pg, fx=.4, up=.4, moved=True); t = box(pg, P + " .wv-mini-title"); pg.mouse.move(t["x"] + 30, t["y"] + 20); pg.mouse.down(); pg.mouse.move(t["x"] + 200, t["y"] - 100, steps=4); pg.mouse.up()
        ok(pg.evaluate("wvSeat.fx===.4&&wvSeat.up===.4"), "it cannot be dragged there, and the saved place is left alone"); clear(pg, "phone on its side")
print("== phone")
with phone() as pg:
    play(pg)
    for up in (.05, .2, .6): seat(pg, up=up, moved=True); clear(pg, f"phone, up {up}")
    seat(pg, up=.3, moved=True); pg.click("#tabs [data-view=more]"); pg.wait_for_timeout(350); ok(not hit(pg, P, "#side"), "the sections sheet is not under the video"); pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.evaluate("startPomo('')"); until(pg, "!document.querySelector('#pomo').hidden"); seat(pg, up=.18, moved=True)
    ok(pg.evaluate("document.body.classList.contains('has-wvmini')"), "held down by the timer, the page still makes room for it")
print("== listening")
with page(1280, 800) as pg:
    outside(pg); pg.evaluate("goView('watch')"); pg.click("#view [data-wv-newlist]"); pg.fill("#wv-name", "Study"); pg.click("#wv-ov [type=submit]"); until(pg, "wvLists.length===1&&wvList")
    pg.evaluate("goView('watch')"); pg.click("#view [data-wv-newlist]"); pg.fill("#wv-name", "Study"); pg.click("#wv-ov [data-wv-kind=listen]"); pg.click("#wv-ov [type=submit]"); pg.wait_for_timeout(300)
    ok(pg.is_visible("#wv-ov .wv-err") and pg.evaluate("wvLists.length===1"), "a listening list with the name of a watching one: said, not silently dropped"); pg.keyboard.press("Escape")
    pg.context.unroute("https://www.youtube.com/embed**"); pg.context.route("https://www.youtube.com/embed**", lambda r: (loads.append(1), r.fulfill(status=200, content_type="text/html", body="<p>nothing</p>")))
    pg.evaluate("goView('watch')"); pg.click("#view [data-wv-newlist]"); pg.fill("#wv-name", "Hear"); pg.click("#wv-ov [data-wv-kind=listen]"); pg.click("#wv-ov [type=submit]"); until(pg, "wvLists.length===2&&wvList")
    add(pg, f"https://youtu.be/{V[1]}"); until(pg, "watchList.length===1"); pg.evaluate("goView('watch')"); pg.evaluate("wvWait=500"); del loads[:]
    pg.click("#view .wv-hplay"); ok(until(pg, "!document.querySelector('#toast').hidden&&document.querySelector('#toast').textContent.includes('YouTube')"), "YouTube does not answer a one-press play: said")
    pg.click("#view .wv-hplay"); ok(stored(pg, lambda: len(loads) == 2), "and a second press tries again: %d" % len(loads))
done()
