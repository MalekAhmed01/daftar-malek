# 26 Dec, from our review of #243: the one player of the watch page. Windows, the menu and the reader make room for it, the place survives a changed playlist and
# another device, it comes back after it was closed over its own page, and the keyboard reaches it.
from watchmock import *
WID = "w" + YT; LID = "l" + PL
def play(pg, vid=YT, at=9):
    outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view [data-wv-add]')"); add(pg, f"https://youtu.be/{vid}"); until(pg, f"document.querySelector(\"#view [data-wv-open='w{vid}']\")"); open_(pg, "w" + vid); player(pg).evaluate("t=>say({playerState:1,currentTime:t})", at); until(pg, f"wvTime==={at}")
top = lambda pg: box(pg, "#wv-player")["y"]
def row(pg, vid): return rows(pg).get(vid, {})
def place(pg, vid): return {k: row(pg, vid).get(k) for k in ("pos", "idx", "vid")}

def windows(w):
    with page(w, 800, build=SB_BUILD) as pg:
        pg.evaluate("Promise.all([db.collection('notes').doc('n1').set({title:'ن',text:Array.from({length:90},(_,i)=>'سطر '+i).join('\\n'),createdAt:1}),db.collection('tasks').doc('t1').set({title:'مهمة',area:'work',pri:'blue',status:'open',planDate:today(),createdAt:1,client:'ع',notes:'كلام',due:plusDays(3)})])"); play(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        pg.evaluate("kOpen('n1')"); pg.wait_for_timeout(500); k = box(pg, "#kmodal .kmod"); ok(k["y"] + k["height"] <= top(pg) + 1, f"{w}: a note ends above the player: {k['y'] + k['height']} {top(pg)}")
        pg.locator("#kmodal [data-kmenu^='more']").first.click(); pg.wait_for_timeout(200); m = box(pg, "#kmodal .k-pop"); ok(m["y"] >= 0 and apart(m, box(pg, "#wv-player")), f"{w}: and its menu can be pressed: {m}"); pg.keyboard.press("Escape"); pg.evaluate("kClose()")
        pg.evaluate("openEditor(tasks.find(t=>t.id==='t1'))"); pg.wait_for_timeout(400); low = pg.evaluate("""()=>{const l=[...document.querySelectorAll('#editor input,#editor select,#editor textarea,#editor button')].filter(e=>e.offsetParent);let bad=[];const p=document.querySelector('#wv-player').getBoundingClientRect();
          for(const e of l){e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();if(r.width&&r.bottom>p.top+1&&r.top<p.bottom&&r.left<p.right&&r.right>p.left)bad.push(e.id||e.textContent.slice(0,20))}return bad}"""); ok(low == [], f"{w}: every field of a task can be brought clear of it: {low}"); pg.evaluate("closeEditor()")
        pg.evaluate("()=>{const b=document.querySelector('#bkread');b.innerHTML='<div class=\"t-in\" style=\"height:100%\"></div>';b.hidden=false}"); pg.wait_for_timeout(200); r = box(pg, "#bkread .t-in"); ok(r["y"] + r["height"] <= top(pg) + 1, f"{w}: the book reader too: {r}"); pg.evaluate("()=>{const b=document.querySelector('#bkread');b.innerHTML='';b.hidden=true}")
        if w < 900:
            pg.evaluate("openSide()"); pg.wait_for_timeout(500); hid = pg.evaluate("""()=>[...document.querySelectorAll('#side .nv')].filter(e=>e.offsetParent).filter(e=>{e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return !(t&&t.closest('#side'))}).map(e=>e.textContent)"""); ok(hid == [], f"{w}: every section of the menu can be pressed: {hid}"); pg.evaluate("closeSide()")
            pg.evaluate("goView('watch')"); pg.evaluate(f"wvOpen('{WID}')"); over_slot(pg); pg.evaluate("()=>{aiOpen=true;paintAi()}"); ok(until(pg, "document.querySelector('#wv-player.wv-float')"), f"{w}: the assistant does not hide what plays"); pg.evaluate("()=>{aiOpen=false;paintAi()}"); over_slot(pg)
            pg.evaluate("capOpen()"); pg.wait_for_timeout(300); ok(pg.evaluate("document.querySelector('#wv-player').classList.contains('wv-inpage')"), f"{w}: the add sheet leaves it at the top of its page"); pg.evaluate("capClose()")

def sideways():
    for h, w in ((390, 844), (360, 800)):
        with page(w, h) as pg:
            play(pg); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(500); p = box(pg, "#wv-player"); ok(p["y"] >= 0 and p["width"] <= 372 and apart(p, box(pg, "#qa-title")) and apart(p, box(pg, "#tabs")), f"{w}x{h}: the page is beside the player: {p} {box(pg, '#qa-title')}"); pg.evaluate("openSearch()"); pg.wait_for_timeout(300); s = box(pg, "#search-ov input"); ok(apart(p, s) and s["y"] + s["height"] < h - 77, f"{w}x{h}: a window can be used: {s}")

def changed_list():
    for now, want in ((["nnnnnnnnnnn"] + V, (2, 600)), ([V[0], V[2]], (1, 0))):
        with page(1280, 800, build=SB_BUILD) as pg:
            outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view [data-wv-add]')"); add(pg, f"https://www.youtube.com/playlist?list={PL}"); until(pg, f"document.querySelector(\"#view [data-wv-open='{LID}']\")"); open_(pg, LID); f = player(pg); until(pg, "wvVid!==''"); f.evaluate("say({playerState:1,playlistIndex:1,currentTime:600});say({playerState:2})"); stored(pg, lambda: row(pg, LID).get("pos") == 600); ok(place(pg, LID) == {"pos": 600, "idx": 1, "vid": V[1]}, "the place in a list knows its video: %s" % place(pg, LID))
            pg.click("#view [data-wv-back]"); pg.evaluate("wvStop()"); pg.context.unroute("https://www.youtube.com/embed**"); pg.context.route("https://www.youtube.com/embed**", lambda r: r.fulfill(status=200, content_type="text/html", body=FRAME.replace(json.dumps(V), json.dumps(now)))); open_(pg, LID); f = player(pg); pg.wait_for_timeout(900)
            cue = [a[0] for n, a in f.evaluate("got") if n == "cuePlaylist"]; ok(cue and (cue[-1]["index"], cue[-1]["startSeconds"]) == want, "the list changed (%s): it goes on at the right video, or at the start of the next one: %s" % (len(now), cue[-1:]))
            f.evaluate("say({playerState:1,playlistIndex:%d,currentTime:%d})" % (want[0], want[1] + 40)); f.evaluate("say({playerState:2})"); ok(stored(pg, lambda: row(pg, LID).get("vid") == now[want[0]]), "and that is what is stored: %s" % place(pg, LID))

def other_device():
    with page(1280, 800, build=SB_BUILD) as pg:
        play(pg, at=300); player(pg).evaluate("say({playerState:2})"); stored(pg, lambda: row(pg, WID).get("pos") == 300); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')")
        pg.gh.sb.put(pg.gh.uid, "watch", WID, {**row(pg, WID), "pos": 2400}); pg.evaluate("db.load('watch')"); ok(until(pg, "wvTime===2400"), "paused here, watched on the phone: the player takes the newer place: %s" % pg.evaluate("wvTime")); got = [n for n, a in player(pg).evaluate("got")]; ok("seekTo" in got and got[-1] == "pauseVideo", "and stays paused: %s" % got)
        player(pg).evaluate("()=>{s.currentTime=2400}"); pg.evaluate("()=>{wvWait=2400;wvHeard({currentTime:300,playerState:2})}"); ok(pg.evaluate("wvTime") == 2400, "an old message that was on its way changes nothing: %s" % pg.evaluate("wvTime"))
        player(pg).evaluate("say({playerState:1,currentTime:2431})"); player(pg).evaluate("say({playerState:2})"); ok(stored(pg, lambda: row(pg, WID).get("pos") == 2431), "the old place is not stored over it: %s" % row(pg, WID)["pos"])
        player(pg).evaluate("say({playerState:1,currentTime:2440})"); until(pg, "wvTime===2440"); pg.gh.sb.put(pg.gh.uid, "watch", WID, {**row(pg, WID), "pos": 5}); pg.evaluate("db.load('watch')"); pg.wait_for_timeout(700); ok(pg.evaluate("wvTime") == 2440, "while it plays, nothing jumps")

def closed_and_back():
    with page(1280, 800, build=SB_BUILD) as pg:
        play(pg); player(pg).evaluate("say({playerState:2})"); pg.evaluate("openSearch()"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.click("#wv-player [data-wv-shut]"); ok(pg.evaluate("document.activeElement!==document.body"), "closing it does not lose the keyboard's place"); pg.keyboard.press("Escape"); ok(over_slot(pg) and frames(pg) == 1, "closed over its own page: the page has a player again")
        # a minute before the list has loaded keeps the place
        pg.evaluate("db.collection('watch').doc('%s').set({kind:'list',ref:'%s',ytId:'%s',title:'l',list:'',done:false,pos:70,idx:2,vid:'%s',dur:0,addedAt:1,openedAt:0})" % (LID, PL, V[0], V[2])); until(pg, "watchList.some(v=>v.kind==='list')"); pg.evaluate(f"wvOpen('{LID}')"); pg.evaluate("()=>{wvIds=[];wvSeek(5,'%s')}" % V[0]); ok("تحميل" in pg.inner_text("#toast"), "setup: pressed too early"); f = player(pg); pg.wait_for_timeout(700); ok([a[0]["index"] for n, a in f.evaluate("got") if n == "cuePlaylist"][-1:] == [2], "a minute pressed too early does not forget the place in the list")
        # its title, from under a window
        pg.evaluate("wvGo('')"); open_(pg, WID); player(pg).evaluate("say({playerState:1,currentTime:20})"); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.evaluate("openEditor(null)"); pg.wait_for_timeout(200); pg.click("#wv-player [data-wv-full]"); ok(over_slot(pg) and pg.evaluate("document.querySelector('#overlay').hidden"), "its title goes back to its page, and the window over it closes")
        pg.wait_for_timeout(500); ok(pg.evaluate("location.hash") == "#/watch/item/" + WID, "the address is of this page: %s" % pg.evaluate("location.hash"))
        pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.evaluate("openEditor(null)"); pg.wait_for_timeout(200); pg.fill("#f-title", "words"); pg.click("#wv-player [data-wv-full]"); pg.wait_for_timeout(200); ok(pg.is_visible("#f-title") and pg.input_value("#f-title") == "words" and pg.evaluate("view") == "today" and "المهمة" in pg.inner_text("#toast"), "a task that is not saved stays open: %s" % pg.inner_text("#toast"))

def back_steps():
    """a page opened from a window takes that window's step: the address is the page's, and one «back» returns"""
    with page(390, 844, build=SB_BUILD) as pg:
        pg.evaluate("db.collection('notes').doc('n1').set({title:'ملاحظة',text:'كلام',createdAt:1})"); until(pg, "notes.length"); pg.evaluate("goView('today')"); pg.wait_for_timeout(300)
        pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.evaluate("()=>{closeSearch();goView('focus')}"); pg.wait_for_timeout(500); ok(pg.evaluate("location.hash+view") == "#/focusfocus", "from the search to a page: %s" % pg.evaluate("location.hash+view")); pg.go_back(); pg.wait_for_timeout(400); ok(pg.evaluate("location.hash+view") == "#/todaytoday", "one «back» returns: %s" % pg.evaluate("location.hash+view"))
        pg.evaluate("openSearch()"); pg.wait_for_timeout(300); pg.evaluate("()=>{closeSearch();goView('notes');kOpen('n1')}"); pg.wait_for_timeout(500); pg.go_back(); pg.wait_for_timeout(500); ok(pg.evaluate("document.querySelector('#kmodal').hidden&&location.hash+view") == "#/notesnotes", "from the search to a note: «back» closes the note first: %s" % pg.evaluate("location.hash+view")); pg.go_back(); pg.wait_for_timeout(400); ok(pg.evaluate("location.hash+view") == "#/todaytoday", "and then returns: %s" % pg.evaluate("location.hash+view"))

def keyboard():
    with page(1500, 850, build=SB_BUILD) as pg:
        play(pg); pg.focus("#view [data-wv-back]"); pg.keyboard.press("Tab"); ok(pg.evaluate("document.activeElement.dataset.wvSkip") == "1" and pg.locator("#view [data-wv-skip]").is_visible(), "after «back», the keyboard finds the way to the player"); pg.keyboard.press("Enter"); ok(pg.evaluate("document.activeElement===wvFrame()"), "and goes into it")
        a = box(pg, "#view .wv-slot"); pg.evaluate("document.querySelector('[data-lists],#lists-btn,.lists-btn')?.click()"); pg.evaluate("()=>{document.body.classList.toggle('lists-on');paintShell()}"); pg.wait_for_timeout(600); ok(over_slot(pg), "the side list shown or hidden: the player is in its place: %s %s" % (box(pg, "#view .wv-slot"), box(pg, "#wv-player")))
        pg.click("#view [data-wv-back]"); player(pg).evaluate("say({playerState:1,currentTime:50})"); until(pg, "wvTime===50"); add(pg, f"https://youtu.be/{V[1]}", "دروس"); until(pg, "document.querySelectorAll('#view .wv-card').length===2")
        for sel in (f"[data-wv-open='w{V[1]}']", f"[data-wv-menu='w{V[1]}']", "[data-wv-go^='list/']"): pg.focus("#view " + sel); pg.evaluate("()=>{wvPosAt=0}"); t = pg.evaluate("wvTime") + 10; player(pg).evaluate("t=>say({playerState:1,currentTime:t})", t); stored(pg, lambda: row(pg, WID).get("pos") == t); pg.wait_for_timeout(300); ok(pg.evaluate("s=>document.activeElement.matches(s)", sel), "the place is stored while it plays: the keyboard stays on %s" % sel)

only = sys.argv[1:]
for f, a in ((windows, (360,)), (windows, (390,)), (windows, (1280,)), (sideways, ()), (changed_list, ()), (other_device, ()), (closed_and_back, ()), (back_steps, ()), (keyboard, ())):
    if only and f.__name__ not in only: continue
    try: f(*a)
    except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e)[:260]))
done()
