# 26 Dec: what the full review and the UI/UX review of the watch pages found.
from watchmock import *
from playwright.sync_api import Browser
W1, W2, W3 = ("w" + v for v in V)
CARDS = "document.querySelectorAll('#view .wv-card').length"
def seed(pg, lists, n, **more):
    pg.evaluate("""async([L,n,more])=>{for(let i=0;i<L;i++)await wvCol().doc('c_'+i).set({kind:'shelf',title:'List '+i,order:i+1,addedAt:i+1});
      for(let i=0;i<n;i++){const y='vvvvvvvvv'+String(i).padStart(2,'0');await wvCol().doc('w'+y).set({ytId:y,title:'Video '+i,channel:'',list:'c_0',done:false,pos:0,dur:600,addedAt:1000-i,openedAt:0,...more})}}""", [lists, n, more])
    until(pg, f"watchList.length==={n}&&wvLists.length==={lists}")
vid = lambda i: "wvvvvvvvvv%02d" % i
hash_ = lambda pg: pg.evaluate("location.hash")
FULL = "document.body.classList.contains('wv-full')"

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub", "- coming back")
    with page(1280, 800, **kw) as pg:
        outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-empty')")
        pg.evaluate("goView('today');goView('watch')"); ok(pg.locator("#view>.wv").count() == 1, "leaving and coming back with nothing changed: the page itself, not the one that was open")
        seed(pg, 3, 30); pg.wait_for_timeout(300)
        pg.evaluate("goView('watch:list/c_0')"); until(pg, CARDS + "===20"); pg.evaluate("goView('notes')"); pg.go_back()
        ok(until(pg, "location.hash==='#/watch/list/c_0'&&" + CARDS + "===20"), "Back from another section too")
        # the place, the search and the tab are there again
        pg.evaluate("scrollTo(0,700)"); pg.wait_for_timeout(100); pg.locator(f"#view [data-wv-open='{vid(18)}']").evaluate("e=>e.click()"); until(pg, "document.querySelector('#wv-root')"); pg.go_back()
        until(pg, CARDS + "===20"); pg.wait_for_timeout(250); ok(abs(pg.evaluate("scrollY") - 700) < 5, "Back returns to the place in the list: %s" % pg.evaluate("scrollY"))
        pg.fill("#wv-q", "Video 2"); until(pg, CARDS + "===11"); open_(pg, vid(21)); pg.go_back()
        ok(until(pg, "document.querySelector('#wv-q')?.value==='Video 2'&&" + CARDS + "===11"), "and to the search")
        pg.click("#view [data-wv-view=cols]"); pg.click("#view .wv-tabs [data-wv-go='list/c_0']"); ok(pg.input_value("#wv-q") == "", "a press on the list starts it afresh"); pg.evaluate("wvSetView('cards')")
        # typing in the search is never redrawn under the keyboard
        pg.evaluate("window.box=document.querySelector('#wv-q')"); pg.fill("#wv-q", "Video 1"); until(pg, CARDS + "===11")
        ok(pg.evaluate("box===document.querySelector('#wv-q')"), "the search box is not drawn again while typing: a phone's keyboard composes in it")
        pg.fill("#wv-q", "")
        # a menu does not stay over another page
        pg.go_back(); until(pg, "location.hash!=='#/watch/list/c_0'||true"); pg.evaluate("goView('watch:list/c_0')"); pg.locator("#view [data-wv-menu]").first.click(); pg.go_back(); pg.wait_for_timeout(200)
        ok(pg.locator(".pop").count() == 0, "Back closes an open menu")
        # finishing and removing from the item's page: Back afterwards is not a dead step
        pg.evaluate("goView('watch')"); pg.click("#view .wv-tiles [data-wv-go='list/c_0']"); open_(pg, vid(0)); pg.click("#wv-root [data-wv-done]")
        ok(until(pg, "location.hash==='#/watch/list/c_0'&&!wvId"), "finishing returns to the list"); pg.wait_for_timeout(150); pg.go_back(); ok(until(pg, "location.hash==='#/watch'"), "and Back then goes to the page before it")
        pg.evaluate("goView('watch:list/c_0')"); pg.click("#view [data-wv-tab=done]"); until(pg, CARDS + "===1"); open_(pg, vid(0)); pg.go_back()
        ok(until(pg, "document.querySelector('#view [data-wv-tab=done]')?.getAttribute('aria-pressed')==='true'&&" + CARDS + "===1"), "Back returns to the finished tab")
        pg.evaluate("goView('watch')")
        ok(pg.inner_text("#view .wv-tiles [data-wv-go='list/c_0'] small") == "29", "the count is of what is left")
        pg.fill("#wv-q", "Video 0"); ok(until(pg, "document.querySelector('#view .wv-card small')?.textContent.includes('انتهيت')"), "a finished one says so in a search"); pg.fill("#wv-q", "")
        # the browser's tab
        pg.evaluate(f"goView('watch:item/{vid(1)}')"); pg.evaluate(f"wvCol().doc('{vid(1)}').update({{title:'Renamed'}})"); ok(until(pg, "document.title.startsWith('Renamed')"), "a new name reaches the browser's tab")
        # order survives two equal numbers
        pg.evaluate("Promise.all(['c_0','c_1','c_2'].map(i=>wvCol().doc(i).update({order:5})))"); until(pg, "wvLists.every(l=>l.order===5)")
        pg.evaluate("wvListMove('c_2',-1)"); ok(until(pg, "wvLists.map(l=>l.id).join()==='c_0,c_2,c_1'"), "lists that ended with one number can still be moved")
        ok(stored(pg, lambda: (lambda o: None not in o and o[0] < o[1] < o[2])([rows(pg).get(k, {}).get("order") for k in ("c_0", "c_2", "c_1")])), "and stored in that order")

        print("==", "account" if build else "GitHub", "- full screen, playing, adding")
        pg.evaluate("document.documentElement.requestFullscreen=undefined")
        pg.evaluate("goView('watch:list/c_0')"); open_(pg, vid(2)); pg.click("[data-wv-lay=full]"); until(pg, FULL)
        pg.focus("[data-wv-next]"); pg.keyboard.press("Enter"); until(pg, f"wvId==='{vid(3)}'")
        ok(pg.evaluate("document.activeElement.hasAttribute('data-wv-next')"), "next keeps the focus on its button")
        pg.click("[data-wv-unfull]"); ok(until(pg, f"!{FULL}&&wvId==='{vid(3)}'&&location.hash==='#/watch/item/{vid(3)}'"), "next in full screen, then leaving it: the same video on its page: " + hash_(pg))
        pg.wait_for_timeout(150); pg.go_back(); ok(until(pg, "location.hash==='#/watch/list/c_0'"), "and Back goes to the list: " + hash_(pg))
        open_(pg, vid(2)); pg.click("[data-wv-lay=full]"); until(pg, FULL); pg.evaluate("document.querySelector('#paper-ov').hidden=false"); pg.keyboard.press("Escape"); pg.wait_for_timeout(250)
        ok(pg.evaluate(FULL), "Escape closes only the window above the full screen"); pg.keyboard.press("Escape"); ok(until(pg, "!" + FULL), "and then leaves it, without the browser's own full screen")
        # playing by itself only when asked
        pg.evaluate(f"wvOpen('{vid(4)}',true);wvOpen('{vid(5)}')"); g = player(pg); pg.wait_for_timeout(500); ok(["playVideo", []] not in g.evaluate("got"), "an ordinary opening after a pinned one does not play by itself")
        g.evaluate("say({playerState:1})"); pg.click("#wv-root [data-wv-pin]"); ok(until(pg, "document.querySelector('#wv-root [data-wv-pin]').getAttribute('aria-pressed')==='true'&&document.activeElement.hasAttribute('data-wv-pin')"), "pinning on the page keeps the focus")
        pg.evaluate("openSearch()"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.click("#wv-player [data-wv-shut]"); pg.keyboard.press("Escape"); until(pg, "document.querySelector('#search-ov').hidden"); pg.wait_for_timeout(200)
        pg.click(".wv-ctl [data-wv-do=play]"); ok(until(pg, "document.querySelector('iframe.wv-frame')") and stored(pg, lambda: ["playVideo", []] in player(pg).evaluate("got")), "a player that was closed over its own page starts again from the play button")
        # adding what is there, and refused saves
        pg.evaluate("goView('watch:list/c_1')"); add(pg, f"https://youtu.be/{vid(6)[1:]}")
        ok(stored(pg, lambda: rows(pg).get(vid(6), {}).get("list") == "c_1") and "List 1" in pg.inner_text("#toast"), "a link that is there already moves to the chosen list, and says so"); pg.click("#toast button"); ok(stored(pg, lambda: rows(pg).get(vid(6), {}).get("list") == "c_0"), "with undo")
        pg.evaluate("()=>{const c=wvCol;window.realCol=c;wvCol=()=>({doc:id=>({...c().doc(id),create:()=>Promise.reject(new Error('no')),set:()=>Promise.reject(new Error('no')),update:()=>Promise.reject(new Error('no'))})})}")
        add(pg, f"https://youtu.be/{YT}"); pg.wait_for_timeout(400)
        ok(pg.locator("#wv-ov .wv-err:visible").count() == 1 and YT in pg.input_value("#wv-url") and "تمت" not in pg.inner_text("#toast"), "a refused save: the window stays, with the link and the reason, and nothing says «added»")
        pg.evaluate("wvCol=realCol"); pg.press("#wv-url", "Enter"); ok(stored(pg, lambda: "w" + YT in rows(pg)) and until(pg, "document.querySelector('#wv-ov').hidden"), "trying again works")
        pg.evaluate("goView('watch')"); open_(pg, vid(1)) if pg.locator(f"#view [data-wv-open='{vid(1)}']").count() else pg.evaluate(f"wvOpen('{vid(1)}')")
        until(pg, "document.querySelector('.mdx-box[data-md=\"w-text\"] .cm-content')"); pg.click("#w-text"); pg.keyboard.type("precious")
        pg.evaluate("()=>{const c=db.collection.bind(db);window.realC=c;db.collection=n=>n==='notes'?{doc:()=>({patch:()=>Promise.reject(new Error('no'))})}:c(n)}"); pg.evaluate("goView('today')"); pg.wait_for_timeout(200)
        pg.evaluate("db.collection=realC"); pg.evaluate(f"goView('watch:item/{vid(1)}')"); ok(until(pg, "document.querySelector('#w-text')?.value==='precious'"), "words the store refused are there on coming back")
        pg.evaluate("goView('today')"); ok(stored(pg, lambda: rows(pg, "notes").get("n" + vid(1), {}).get("text") == "precious"), "and are saved then")
        # a player that never answers
        pg.context.unroute("https://www.youtube.com/embed**"); pg.context.route("https://www.youtube.com/embed**", lambda r: r.fulfill(status=200, content_type="text/html", body="<p>nothing</p>"))
        pg.evaluate("wvWait=600"); pg.evaluate(f"goView('watch:item/{vid(9)}')"); ok(until(pg, "document.querySelector('#view .wv-noans:not([hidden]) [data-wv-retry]')"), "YouTube does not answer: said, with a way to try again")

def touch(w, h):
    new = Browser.new_context
    Browser.new_context = lambda self, **k: new(self, **{**k, "has_touch": True, "is_mobile": True})
    return page(w, h)
SMALL = "[...document.querySelectorAll('#view button,#view input:not([type=file]),#wv-player button,.pop button')].filter(e=>e.offsetParent&&!e.closest('.mdx-box')).map(e=>[e.getAttribute('aria-label')||e.textContent.trim(),e.getBoundingClientRect()]).filter(([,r])=>r.width&&(r.width<43.5||r.height<43.5)).map(([n,r])=>n+' '+Math.round(r.width)+'x'+Math.round(r.height))"
print("== phone, touch")
with touch(390, 844) as pg:
    pg.evaluate("document.documentElement.requestFullscreen=undefined")   # as on an iPhone; the test also changes the window's size
    outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-empty')"); seed(pg, 9, 6)
    pg.evaluate("wvSetView('cols')"); pg.evaluate("goView('watch:list/c_7')"); until(pg, "wvList==='c_7'&&document.querySelector('#view .wv-tabs [aria-pressed=true]')")
    inside = lambda s: pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return r.left>=-1&&r.right<=innerWidth+1}", s)
    ok(inside("#view .wv-tabs [aria-pressed=true]"), "the open list is in sight in the row of lists"); ok(inside("#view [data-wv-newlist]"), "so is «new list»")
    pg.click("[data-wv-lmenu]"); ok(pg.evaluate(SMALL) == [], "a finger's size: " + str(pg.evaluate(SMALL))); pg.keyboard.press("Escape")
    pg.evaluate("goView('watch:list/c_0')"); until(pg, "document.querySelector('#view [data-wv-sort]')"); ok(pg.evaluate(SMALL) == [], "the order and channel buttons too: " + str(pg.evaluate(SMALL)))
    pg.evaluate("wvCol().doc('l" + PL + "').set({kind:'list',ref:'" + PL + "',ytId:'',title:'A list',list:'c_0',addedAt:5,openedAt:0,done:false})"); until(pg, "watchList.length===7")
    pg.evaluate("wvOpen('l" + PL + "')"); player(pg).evaluate("say({playerState:1,currentTime:3723,duration:7800})"); until(pg, "wvTime===3723")
    for where in ("page", "full"):
        if where == "full": pg.click("[data-wv-lay=full]"); until(pg, FULL)
        out = pg.evaluate("(()=>{const b=document.querySelector('.wv-ctl').getBoundingClientRect();return [...document.querySelectorAll('.wv-ctl button,.wv-time')].filter(e=>{const r=e.getBoundingClientRect();return r.left<b.left-1||r.right>b.right+1||r.bottom>b.bottom+1}).length})()")
        ok(out == 0 and pg.evaluate(SMALL) == [], f"{where}: a playlist's controls all fit, at a finger's size: {out} {pg.evaluate(SMALL)}")
    for w, h, least in ((844, 390, 80), (390, 480, 60)):
        pg.set_viewport_size({"width": w, "height": h}); pg.wait_for_timeout(300)
        b, s = box(pg, "#view .wv-box"), box(pg, "#view .wv-slot"); seen = min(b["y"] + b["height"], h) - b["y"]
        ok(seen >= least and s["height"] >= 199 and s["width"] >= 200 and over_slot(pg), f"{w}x{h}: room to write, the video in sight: {seen} {s}")
done()
