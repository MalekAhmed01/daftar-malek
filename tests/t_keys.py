# The keyboard across the app: the video's keys, «Escape» and «back», the «/» of an Arabic keyboard, and where the cursor is after a window closes.
from watchmock import *

W0 = W[0]
playing = lambda pg: pg.evaluate("wvOn")
def press(pg, k):
    """the key, and what the player was told because of it"""
    f = player(pg); n = len(f.evaluate("got")); pg.keyboard.press(k); pg.wait_for_timeout(250); return [a for a, _ in f.evaluate("got")][n:]
def at(pg):
    """on the page of a video that was opened by a press on its card, as a person does"""
    seed(pg); pg.evaluate("goView('watch')"); until(pg, f"document.querySelector(\"#view .wv-card [data-wv-open='{W0}']\")")
    open_(pg, W0); until(pg, "document.querySelector('#view .wv-box .cm-content')"); player(pg); until(pg, "wvLive")
FOCUS = "(()=>{const a=document.activeElement;return a===document.body?'body':a.id||a.className||a.tagName})()"

def video_keys(pg):
    at(pg)
    y = pg.evaluate("scrollY")
    ok(press(pg, "Space") == ["playVideo"], "space plays, right after the video was opened"); ok(pg.evaluate("scrollY") == y, "and the page does not scroll")
    ok(press(pg, "Space") == ["pauseVideo"], "space again pauses")
    ok(press(pg, "k") == ["playVideo"], "K plays"); ok(press(pg, "k") == ["pauseVideo"], "and pauses")
    ok(press(pg, "ArrowRight") == ["seekTo"] and pg.evaluate("wvTime") == 10, "the right arrow goes 10 seconds on")
    ok(press(pg, "ArrowLeft") == ["seekTo"] and pg.evaluate("wvTime") == 0, "the left arrow goes 10 seconds back")
    ok(press(pg, "m") == ["mute"], "M mutes"); ok(press(pg, "m") == ["unMute"], "and brings the sound back")
    ok(press(pg, "ArrowDown") == ["setVolume"] and pg.evaluate("wvVol") == 95, "the down arrow lowers the sound: %s" % pg.evaluate("wvVol")); ok(pg.input_value("#wv-vol") == "95" and pg.evaluate("scrollY") == y, "the slider shows it, and the page does not scroll")
    ok(press(pg, "ArrowUp") == ["setVolume"] and pg.evaluate("wvVol") == 100, "the up arrow raises it"); press(pg, "ArrowUp"); ok(pg.evaluate("wvVol") == 100, "and not past the top")
    press(pg, "m"); ok(press(pg, "ArrowUp") == ["unMute", "setVolume"] and not pg.evaluate("wvMute"), "the up arrow brings back a muted sound")
    pg.keyboard.press("f"); ok(until(pg, "wvFull"), "F opens the full screen"); pg.wait_for_timeout(400); ok(press(pg, "Space") == ["playVideo"], "space works there too"); pg.keyboard.press("f"); ok(until(pg, "!wvFull"), "F again leaves it")

def after_the_mouse(pg):
    at(pg)
    pg.click("#view [data-wv-do=fwd]"); pg.wait_for_timeout(300); ok(press(pg, "Space") == ["playVideo"], "after a press with the mouse, space plays: it does not press that button again")
    pg.click("#view [data-wv-pin]"); pg.wait_for_timeout(400); was = rows(pg)[W0].get("pin"); ok(press(pg, "Space") == ["pauseVideo"] and rows(pg)[W0].get("pin") == was, "the same after «pin»: it stays pinned")
    pg.focus("#view [data-wv-do=fwd]"); pg.keyboard.press("Shift+Tab"); pg.keyboard.press("Tab"); ok(press(pg, "Space") == ["seekTo"], "a button reached with Tab is still pressed by space")

def writing(pg):
    at(pg); pg.click("#view .wv-box .cm-content"); K = pg.keyboard
    n = press(pg, "Space") + press(pg, "k") + press(pg, "m") + press(pg, "f") + press(pg, "ArrowLeft"); ok(n == [] and not pg.evaluate("wvFull"), "while writing, the keys are letters: %s" % n)
    ok(pg.evaluate("document.querySelector('#w-text').value") == " kmf", "and are written: %r" % pg.evaluate("document.querySelector('#w-text').value"))
    before = pg.evaluate("document.querySelector('#w-text').value")
    ok(press(pg, "Control+Enter") == ["playVideo"], "Ctrl+Enter plays while writing"); ok(press(pg, "Meta+Enter") == ["pauseVideo"], "⌘+Enter pauses")
    ok(pg.evaluate("document.querySelector('#w-text').value") == before, "and writes no line")
    K.press("Escape"); ok(pg.evaluate(FOCUS) == "body" and pg.evaluate("wvId") == W0, "«Escape» leaves the writing box first: %s" % pg.evaluate(FOCUS))
    K.press("Escape"); ok(until(pg, "location.hash==='#/watch/list/c_a'"), "and then goes back to the video's list: %s" % hash_(pg))

def minutes(pg):
    at(pg); ta = lambda: pg.evaluate("document.querySelector('#w-text').value"); K = pg.keyboard
    pg.evaluate("()=>{wvTime=30}"); pg.click("#view .wv-box .cm-content"); K.type("one"); K.press("Enter"); K.press("Enter"); K.type("two"); K.press("ArrowUp")
    was = ta(); K.press("ArrowRight"); K.press("ArrowUp"); K.press("ArrowDown"); K.press("ArrowLeft"); pg.wait_for_timeout(200); ok(ta() == was, "moving through an empty line writes nothing: %r" % ta())
    pg.evaluate("()=>{const t=document.querySelector('#w-text');t.value='';t.setSelectionRange(0,0)}"); pg.click("#view .wv-box .cm-content")
    K.press("Control+ArrowRight"); ok("[0:30]" in ta(), "Ctrl with an arrow on an empty line writes the minute: %r" % ta())
    pg.evaluate("()=>{const t=document.querySelector('#w-text');t.value='';t.setSelectionRange(0,0)}"); K.press("Meta+ArrowLeft"); ok("[0:30]" in ta(), "and ⌘ with an arrow: %r" % ta())
    ok("Ctrl" in pg.inner_text("#view .wv-hint"), "the hint says so")

def small_player(pg):
    at(pg); press(pg, "Space"); player(pg).evaluate("say({playerState:1,currentTime:40})"); pg.evaluate("goView('today')"); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(300)
    ok(press(pg, "k") == ["pauseVideo"], "K works on another page"); ok(press(pg, "k") == ["playVideo"], "both ways")
    ok(press(pg, "Space") == [] and press(pg, "ArrowRight") == [] and press(pg, "m") == [], "space, the arrows and M stay the page's there")
    pg.fill("#qa-title", ""); pg.focus("#qa-title"); ok(press(pg, "k") == [], "K in a box is a letter")
    pg.evaluate("document.activeElement.blur();openSearch()"); pg.wait_for_timeout(300); pg.evaluate("document.activeElement.blur()"); ok(press(pg, "k") == [], "and nothing while a window is open")

def the_video_itself(pg):
    at(pg); pg.locator("#wv-player iframe.wv-frame").click(); pg.wait_for_timeout(700)
    ok(pg.evaluate("document.activeElement!==wvFrame()"), "after a press on the video the keyboard comes back to the page: %s" % pg.evaluate(FOCUS))
    ok(press(pg, "Space") == ["playVideo"], "and space plays")
    pg.focus("#view [data-wv-back]"); pg.keyboard.press("Tab"); pg.keyboard.press("Enter"); pg.wait_for_timeout(700)
    ok(pg.evaluate("document.activeElement===wvFrame()"), "«skip to the player» with the keyboard still goes into it, and stays")

def escape_back(pg):
    at(pg); pg.click("#view [data-wv-rates]"); pg.keyboard.press("Escape"); ok(pg.evaluate("!menuEl&&wvId!==''"), "«Escape» closes a menu first, and the page stays")
    pg.keyboard.press("Escape"); ok(until(pg, "location.hash==='#/watch/list/c_a'"), "with nothing open it goes back from the video: %s" % hash_(pg))
    pg.wait_for_timeout(300); pg.keyboard.press("Escape"); ok(hash_(pg) == "#/watch/list/c_a", "and no further")

def slash(pg):
    pg.evaluate("goView('today')"); pg.wait_for_timeout(300); pg.evaluate("document.activeElement.blur();document.dispatchEvent(new KeyboardEvent('keydown',{key:'ظ',code:'Slash',bubbles:true}))")
    ok(until(pg, "!document.querySelector('#search-ov').hidden", 2000), "«/» opens the search on an Arabic keyboard")

def back_menu(pg):
    seed(pg); pg.evaluate("goView('today')"); pg.wait_for_timeout(300); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view .wv-card')")
    pg.locator("#view .wv-card [data-wv-menu]").first.click(); pg.go_back(); pg.wait_for_timeout(600)
    ok(pg.evaluate("!menuEl&&view==='watch'&&location.hash==='#/watch'"), "«back» closes the menu and stays: %s" % pg.evaluate("[!!menuEl,view,location.hash]"))
    pg.go_back(); ok(until(pg, "view==='today'"), "the next «back» leaves the page: %s" % pg.evaluate("view"))

def back_sheet(w, h):
    with page(w, h, build=SB_BUILD) as pg:
        pg.evaluate("goView('today')"); pg.wait_for_timeout(300); pg.evaluate("goView('notes')"); pg.wait_for_timeout(300); pg.evaluate("openSide()"); pg.wait_for_timeout(400); pg.go_back(); pg.wait_for_timeout(700)
        got = pg.evaluate("[document.body.classList.contains('side-open'),view,location.hash]"); ok(got == [False, "notes", "#/notes"], "phone: «back» closes the sections sheet and stays: %s" % got)

def many(pg):
    pg.evaluate("fdOpen=true")   # only five show on «اليوم»; a long list needs the line with the others open
    pg.evaluate("Promise.all(Array.from({length:60},(_,i)=>db.collection('tasks').doc('t'+i).set({title:'مهمة '+i,area:'work',pri:'blue',status:'open',planDate:today(),createdAt:i+1})))"); pg.evaluate("goView('today')"); until(pg, "document.querySelectorAll('#view .task').length>=60")
def place(pg):
    many(pg); pg.wait_for_timeout(600); pg.evaluate("scrollTo(0,900)"); pg.wait_for_timeout(200); pg.evaluate("goView('habits')"); pg.wait_for_timeout(400); ok(pg.evaluate("scrollY") == 0, "a page that is opened starts at its top")
    pg.go_back(); pg.wait_for_timeout(700); ok(abs(pg.evaluate("scrollY") - 900) <= 2, "«back» returns to the place in a long list: %s" % pg.evaluate("scrollY"))

def focus_back(pg):
    many(pg); pg.wait_for_timeout(400)
    pg.focus("#view .task [data-rowmenu]"); key = pg.evaluate("document.activeElement.dataset.rowmenu"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200); pg.locator(".pop button", has_text="التفاصيل").click(); until(pg, "!document.querySelector('#overlay').hidden"); pg.wait_for_timeout(300)
    pg.keyboard.press("Escape"); ok(until(pg, f"document.activeElement.dataset.rowmenu==='{key}'", 2000), "after a task closes, the keyboard is where it was: %s" % pg.evaluate(FOCUS))
    pg.focus("#view .task [data-rowmenu]"); pg.keyboard.press("Control+k"); until(pg, "!document.querySelector('#search-ov').hidden"); pg.evaluate("render()"); pg.wait_for_timeout(200); pg.keyboard.press("Escape")
    ok(until(pg, f"document.activeElement.dataset.rowmenu==='{key}'", 2000), "and after the search: %s" % pg.evaluate(FOCUS))

def review(pg):
    """from the review: a press of a key just before the video, a held key, other popovers, the news card, a reload"""
    at(pg); press(pg, "k"); press(pg, "k"); pg.locator("#wv-player iframe.wv-frame").click(); pg.wait_for_timeout(700)
    ok(pg.evaluate("document.activeElement!==wvFrame()"), "a key pressed a moment before does not leave the keyboard in the video")
    pg.click("#view .wv-box .cm-content"); f = player(pg); n = len(f.evaluate("got")); K = pg.keyboard; K.down("Control"); K.down("Enter"); K.down("Enter"); K.up("Enter"); K.up("Control"); pg.wait_for_timeout(300)
    ok(len(f.evaluate("got")) - n == 1, "Ctrl+Enter held down plays once: %s" % f.evaluate("got")[n:])
    pg.evaluate("document.activeElement.blur();const d=document.createElement('div');d.className='ct-pop';d.textContent='x';document.body.append(d)"); ok(press(pg, "k") == [], "K does nothing under an open popover"); pg.evaluate("document.querySelector('.ct-pop').remove()")
    pg.evaluate("const d=document.createElement('div');d.id='news';d.innerHTML='<button>x</button>';document.body.append(d);d.firstChild.focus()"); pg.keyboard.press("Escape"); pg.wait_for_timeout(300); ok(pg.evaluate("wvId") == W0, "«Escape» in the news card does not leave the video")
    pg.evaluate("dispatchEvent(new Event('pagehide'))"); pg.evaluate("goView('today')"); pg.evaluate("dispatchEvent(new Event('pagehide'))"); ok(pg.evaluate("history.scrollRestoration") == "auto", "a reload keeps the place, as before")

def spotify(pg):
    outside(pg); pg.evaluate("goView('watch')"); until(pg, "document.querySelector('#view [data-wv-add]')"); add(pg, f"https://open.spotify.com/track/{SP}"); until(pg, "document.querySelector('#view .wv-card')"); pg.locator("#view .wv-card [data-wv-open]").first.click(); until(pg, "document.querySelector('#view [data-wv-pin]')")
    pin = lambda: any(v.get("pin") for v in rows(pg).values())
    pg.click("#view [data-wv-pin]"); ok(stored(pg, lambda: pin()), "setup: pinned"); pg.wait_for_timeout(300); pg.keyboard.press("Space"); ok(stored(pg, lambda: not pin()), "a Spotify page takes no space: it still presses the button that has the cursor")

def back_first(w, h):
    """the app was just opened: there is no page before this one"""
    with page(w, h, build=SB_BUILD) as pg:
        pg.wait_for_timeout(500); pg.evaluate("openSide()"); pg.wait_for_timeout(400); pg.go_back(); pg.wait_for_timeout(700)
        ok(pg.evaluate("typeof view!=='undefined'&&!document.body.classList.contains('side-open')"), "phone, first page: «back» closes the sheet and does not leave the app")

def back_in_window(pg):
    many(pg); pg.wait_for_timeout(400); pg.evaluate("openEditor(tasks[0])"); pg.wait_for_timeout(500); pg.evaluate("openMenu(document.querySelector('#ed-delete'),'<button>x</button>')"); pg.wait_for_timeout(200); pg.go_back(); pg.wait_for_timeout(600)
    ok(pg.evaluate("!menuEl&&!document.querySelector('#overlay').hidden"), "a menu inside a window: «back» closes the menu only"); pg.go_back(); pg.wait_for_timeout(600); ok(pg.evaluate("document.querySelector('#overlay').hidden&&view==='today'"), "and then the window")

def header_menu(w, h):
    with page(w, h, build=SB_BUILD) as pg:
        many(pg); pg.wait_for_timeout(400); pg.evaluate("goView('today')"); pg.focus("#hd-more"); pg.keyboard.press("Enter"); pg.wait_for_timeout(200); pg.focus("#hd-menu [data-paper]"); pg.keyboard.press("Enter"); until(pg, "!document.querySelector('#paper-ov').hidden"); pg.wait_for_timeout(300); pg.keyboard.press("Escape"); pg.wait_for_timeout(400)
        ok(pg.evaluate("document.activeElement.id") == "hd-more", "a window opened from the header's menu gives the cursor back to its button: %s" % pg.evaluate(FOCUS))

run(video_keys, after_the_mouse, writing, minutes, small_player, the_video_itself, escape_back, slash, back_menu, (back_sheet, (390, 844)), place, focus_back, review, spotify, (back_first, (390, 844)), back_in_window, (header_menu, (390, 844)))
