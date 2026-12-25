from harness import *
# 25 Dec 2026, six-section review: on a laptop the assistant button floated over things that are pressed («سجّل» in focus, the streaks in habits).
# It is in the header now, as on a phone, so at any scroll it is on top of nothing.
COVER = """()=>{const f=document.querySelector('#ai-fab').getBoundingClientRect(),hit=(a,b)=>a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom;
  return [...document.querySelectorAll('button,a,input,select,summary,td,th,h1')].filter(e=>e.id!=='ai-fab'&&!e.closest('#ai-fab,#ai-ov')&&e.offsetParent&&hit(e.getBoundingClientRect(),f)).map(e=>(e.id||e.className||e.tagName)+' '+(e.innerText||'').slice(0,20))}"""
VIEWS = ["today", "all", "week", "proj", "notes", "content", "journal", "clients", "focus", "routine", "habits", "money", "countdown", "files", "settings"]
for w, h in ((1280, 800), (1000, 700), (1600, 900)):
    with page(w, h) as pg:
        pg.evaluate("()=>{hbOn=true;cdnOn=true;mnyOn=true}")
        bad = {}
        for v in VIEWS:
            pg.tab(v)
            for part in (0, .5, 1):
                pg.evaluate("p=>scrollTo(0,(document.documentElement.scrollHeight-innerHeight)*p)", part); pg.wait_for_timeout(30)
                c = pg.evaluate(COVER)
                if c: bad[f"{v} {part}"] = c[:3]
        ok(not bad, f"{w}: the assistant button covers nothing on any page {bad}")
        pg.tab("today"); pg.evaluate("scrollTo(0,0)")
        ok(pg.evaluate("(()=>{const f=document.querySelector('#ai-fab').getBoundingClientRect(),h=document.querySelector('header').getBoundingClientRect();return f.top>=h.top-1&&f.bottom<=h.bottom+1&&f.width>=36})()"), f"{w}: it is in the header")
        pg.click("#ai-fab"); pg.wait_for_timeout(100)
        ok(pg.evaluate("(()=>{const p=document.querySelector('.ai-panel').getBoundingClientRect(),f=document.querySelector('#ai-fab').getBoundingClientRect();return p.top>=0&&p.bottom<=innerHeight&&(p.top>=f.bottom||p.right<=f.left||p.left>=f.right)})()"), f"{w}: the assistant opens on the screen, not over its button")
        pg.click("#ai-fab"); ok(pg.is_hidden("#ai-ov"), f"{w}: the same button closes it")
        # with the side panel open
        pg.evaluate("openEditor(tasks.find(t=>isOpen(t)))"); pg.wait_for_timeout(300)
        if pg.evaluate("document.body.classList.contains('dock-on')"):
            ok(pg.evaluate("(()=>{const f=document.querySelector('#ai-fab').getBoundingClientRect(),e=document.querySelector('#overlay .editor').getBoundingClientRect();return f.left>=e.right})()") and not pg.evaluate(COVER), f"{w}: side panel open: the button stays in the page's column")
# a timer running with the side list hidden: the panel stands above the bar and still leaves its button free, on a short window too
with page(1280, 640) as pg:
    pg.evaluate("startPomo(tasks.find(t=>isOpen(t)).id)"); pg.click("header .s-menu"); pg.wait_for_timeout(150); pg.click("#ai-fab"); pg.wait_for_timeout(100)
    r = pg.evaluate("(()=>{const q=s=>document.querySelector(s).getBoundingClientRect();return [q('#ai-fab').bottom,q('.ai-panel').top,q('.ai-panel').bottom,q('#pomo').top]})()")
    ok(r[1] >= r[0] and r[2] <= r[3], f"short window, timer bar: the assistant is between its button and the bar {r}")
done()
