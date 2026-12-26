# 26 Dec, from our review of the movable small player: it stays where it was put, and nothing needed ends up under it: windows, the side panel, messages, the end
# of a page, and the end of the notes on the full screen.
from watchmock import *
P = "#wv-player"; near = lambda a, b, by=4: abs(a - b) <= by
def drag(pg, dx, dy, x=None, y=None):
    t = box(pg, P + " .wv-mini-title"); x = t["x"] + t["width"] / 2 if x is None else x; y = t["y"] + 20 if y is None else y
    pg.mouse.move(x, y); pg.mouse.down(); pg.mouse.move(x + dx / 2, y + dy / 2, steps=4); pg.mouse.move(x + dx, y + dy, steps=4); pg.mouse.up(); pg.wait_for_timeout(120)
def play(pg, i=0, where="today"):
    seed(pg); pg.evaluate("""()=>Promise.all([db.collection('tasks').doc('m').set({title:'مهمة',area:'work',pri:'blue',status:'open',planDate:today(),createdAt:1,notes:'كلام'}),
      ...['a','b','c'].map(k=>db.collection('tasks').doc('s'+k).set({title:'خطوة '+k,area:'work',pri:'blue',status:'open',parentId:'m',createdAt:1}))])"""); until(pg, "tasks.some(t=>t.id==='sc')")
    f = item(pg, i); f.evaluate("say({playerState:1,currentTime:9})"); until(pg, "wvTime===9")
    if where: pg.evaluate("v=>goView(v)", where); until(pg, "document.querySelector('#wv-player.wv-float')"); pg.wait_for_timeout(200)
    return f
seat = lambda pg, fx, up, w=0: (pg.evaluate("s=>{wvSeat=s;wvPlace()}", {"fx": fx, "up": up, "w": w, "moved": bool(fx or up)}), pg.wait_for_timeout(150))

def side_panel(pg):
    play(pg); drag(pg, 380, -200); a = box(pg, P); pg.evaluate("openEditor(tasks.find(t=>t.id==='m'))"); pg.wait_for_timeout(400); ok(pg.evaluate("document.body.classList.contains('dock-on')&&!document.querySelector('#overlay').hidden"), "setup: a task beside the list"); b = box(pg, P); ok(near(a["x"], b["x"]) and near(a["y"], b["y"]), "a task in the side panel does not move it: %s %s" % (a, b)); drag(pg, 40, 60); c = box(pg, P); ok(near(c["x"], b["x"] + 40) and near(c["y"], b["y"] + 60), "and it can still be dragged: %s" % c)
    seat(pg, 0, 0); a = box(pg, P); pg.click(P + " [data-wv-size]"); pg.wait_for_timeout(150); b = box(pg, P); ok(b["width"] > a["width"] + 50 and near(a["x"], b["x"]), "made larger in its first place, it stays beside the panel: %s %s" % (a, b))

def windows(pg):
    play(pg); seat(pg, .5, .5); pg.evaluate("openResolve('m')"); pg.wait_for_timeout(300); ok(apart(box(pg, P), box(pg, "#resolve-ov .editor")), "the window of open steps is not under it: %s %s" % (box(pg, P), box(pg, "#resolve-ov .editor"))); pg.evaluate("closeResolve()"); seat(pg, .5, .9); pg.evaluate("capOpen()"); pg.wait_for_timeout(300); ok(apart(box(pg, P), box(pg, "#cap-back .cap")), "the add window is not over the video: %s %s" % (box(pg, P), box(pg, "#cap-back .cap"))); pg.evaluate("capClose()")

def on_phone(w, h, timer):
    with page(w, h, build=SB_BUILD) as pg:
        play(pg)
        if timer: pg.evaluate("startPomo('m')"); until(pg, "document.body.classList.contains('has-pomo')"); pg.wait_for_timeout(400)
        a = box(pg, P); drag(pg, 12, 0); b = box(pg, P); ok(near(a["y"], b["y"]) and pg.evaluate("document.body.classList.contains('has-wvmini')"), f"{w}x{h}: a drag sideways moves nothing, and the page keeps its room: {a} {b} {pg.evaluate('wvSeat')}")
        pg.evaluate("toast('رسالة')"); pg.wait_for_timeout(300); ok(apart(box(pg, P), box(pg, "#toast")), f"{w}x{h}: a message is above it"); drag(pg, 0, -30); pg.evaluate("toast('رسالة')"); pg.wait_for_timeout(300); ok(near(box(pg, P)["y"], b["y"] - 30) and apart(box(pg, P), box(pg, "#toast")), f"{w}x{h}: also when it is a little higher: {box(pg, P)} {box(pg, '#toast')}")
        drag(pg, 0, -60); pg.evaluate("toast('رسالة')"); pg.wait_for_timeout(300); ok(apart(box(pg, P), box(pg, "#toast")), f"{w}x{h}: and higher: {box(pg, P)} {box(pg, '#toast')}")

def messages():
    with page(1920, 1080, build=SB_BUILD) as pg:
        play(pg); seat(pg, .5, 0); bad = []
        for up in (0, 20, 55, 65, 100, 160):
            seat(pg, .5, 0); 
            if up: drag(pg, 0, -up)
            pg.evaluate("toast('رسالة')"); pg.wait_for_timeout(200)
            if not apart(box(pg, P), box(pg, "#toast")): bad.append((up, box(pg, P)["y"], box(pg, "#toast")["y"]))
        ok(bad == [], "a message is never over it, however high it is: %s" % bad)

def two_fingers(pg):
    play(pg); t = box(pg, P + " .wv-mini-title"); x, y = t["x"] + 40, t["y"] + 20
    pg.evaluate("""([x,y])=>{const b=document.querySelector('#wv-player .wv-mini-title'),p=document.querySelector('#wv-player');p.setPointerCapture=()=>{};const s=(n,id,x,y)=>b.dispatchEvent(new PointerEvent(n,{bubbles:true,cancelable:true,pointerId:id,button:0,clientX:x,clientY:y,pointerType:'touch',buttons:n==='pointerup'?0:1}));
      s('pointerdown',1,x,y);s('pointermove',1,x+30,y-30);s('pointermove',1,x+60,y-60);s('pointerdown',2,x,y);s('pointerup',1,x+60,y-60);s('pointerup',2,x,y)}""", [x, y]); pg.wait_for_timeout(100); ok(not pg.evaluate("document.body.classList.contains('wv-held')") and pg.evaluate("wvHold") is None, "a second finger on the bar leaves nothing held")

def full(w, h, timer=False):
    with page(w, h, build=SB_BUILD) as pg:
        play(pg, where=None)
        if timer: pg.evaluate("startPomo('m')"); until(pg, "document.body.classList.contains('has-pomo')"); pg.wait_for_timeout(300)
        pg.evaluate("t=>db.collection('notes').doc('n'+wvId).set({title:'',text:t,createdAt:1})", "\n".join("A line of words that is written from the left, number %d" % i for i in range(60))); until(pg, "document.querySelector('#w-text')?.value.length>500"); pg.evaluate("document.documentElement.requestFullscreen=undefined"); pg.click("#view [data-wv-lay=full]"); until(pg, "wvFull&&document.body.classList.contains('wv-afloat')"); pg.wait_for_timeout(400)
        pg.evaluate("()=>{const b=document.querySelector('.wv-box'),s=[b,...b.querySelectorAll('*')].filter(e=>e.scrollHeight>e.clientHeight+5&&/auto|scroll/.test(getComputedStyle(e).overflowY));s.forEach(e=>e.scrollTop=1e6)}"); pg.wait_for_timeout(200); last = pg.locator("#view .wv-box .cm-line").last.bounding_box(); ok(last["y"] + last["height"] <= box(pg, P)["y"] + 1, f"{w}x{h}: the last line can be scrolled above the video: {last} {box(pg, P)}")
        s = pg.evaluate("(()=>{const b=document.querySelector('.wv-box');return [b.scrollWidth,b.clientWidth]})()"); ok(s[0] <= s[1], f"{w}x{h}: the notes do not slide sideways: {s}")
        pg.locator("#view .wv-box .cm-line").last.click(position={"x": 5, "y": 5}); pg.keyboard.press("ControlOrMeta+End"); pg.keyboard.press("Enter"); pg.keyboard.type("x"); pg.wait_for_timeout(200); c = pg.evaluate("(()=>{const r=getSelection().getRangeAt(0).getBoundingClientRect();return r.bottom})()"); ok(c <= box(pg, P)["y"] + 1, f"{w}x{h}: and what is typed at the end is seen: {c}")
        pg.evaluate("toast('رسالة')"); pg.wait_for_timeout(200); ok(apart(box(pg, P), box(pg, "#toast")), f"{w}x{h}: a message is not over the video: {box(pg, P)} {box(pg, '#toast')}")
        seat(pg, 0, 0, 3000); b = box(pg, P); ok(b["y"] >= 0, f"{w}x{h}: at its largest its bar is still on the screen: {b}"); seat(pg, 0, 0)
        pg.evaluate("openEditor(tasks.find(t=>t.id==='m'))"); pg.wait_for_timeout(300); hid = pg.evaluate("""()=>{const p=document.querySelector('#wv-player').getBoundingClientRect(),bad=[];for(const e of document.querySelectorAll('#editor button,#editor input')){if(!e.offsetParent)continue;e.scrollIntoView({block:'nearest'});const r=e.getBoundingClientRect();if(r.width&&r.bottom>p.top+1&&r.top<p.bottom&&r.left<p.right-1&&r.right>p.left)bad.push(e.id||e.textContent.slice(0,15))}return bad}"""); ok(hid == [], f"{w}x{h}: a task's window over it keeps every button clear of it: {hid}")

run(side_panel, windows, two_fingers, (messages, ()), (on_phone, (390, 844, True)), (on_phone, (360, 640, False)), (full, (1280, 720)), (full, (1366, 768, True)))
