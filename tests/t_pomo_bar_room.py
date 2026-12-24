from harness import *
# #142: with the timer bar showing, the end of every page can still be scrolled above it (phone and computer),
# whatever height the bar is; on a phone the running bar is one row (the over-time question, with its two long buttons, may wrap).
# On a computer the side menus stay put and a short page gets no scroll; a control reached by keyboard is not under the bar.
END="""()=>{window.scrollTo(0,1e6);const bar=document.getElementById('pomo').getBoundingClientRect();
  const low=[...document.querySelectorAll('#view *')].filter(e=>{const r=e.getBoundingClientRect();return e.checkVisibility()&&!e.children.length&&r.height&&r.left<bar.right&&r.right>bar.left})
    .reduce((m,e)=>Math.max(m,e.getBoundingClientRect().bottom),0);
  const v=document.getElementById('view').getBoundingClientRect();return {view:v.left<bar.right&&v.right>bar.left?Math.round(v.bottom):0,low:Math.round(low),top:Math.round(bar.top),h:Math.round(bar.height)}}"""
VIEWS=["today","all","proj","week","settings","clients","notes","journal"]
def every_page(pg,label):
    for v in VIEWS:
        pg.tab(v)
        ok(not pg.evaluate("document.getElementById('pomo').hidden"),f"{label} {v}: the bar shows")
        r=pg.evaluate(END); ok(r["low"]<=r["top"] and r["view"]<=r["top"],f"{label} {v}: the end of the page is above the bar {r}")
for w,h in ((360,740),(390,844),(1280,720)):
    with page(w,h) as pg:
        pg.evaluate("startPomo('d1018-3')"); pg.wait_for_timeout(300)
        r=pg.evaluate(END)
        if w<700: ok(r["h"]<=72,f"{w}: the running bar is one row ({r['h']}px)")
        every_page(pg,f"{w} running")
        pg.tab("all"); pg.evaluate("window.scrollTo(0,0)"); under=0
        for i in range(60):
            pg.keyboard.press("Tab")
            under+=pg.evaluate("(()=>{const e=document.activeElement;if(!e.closest('#view'))return 0;const r=e.getBoundingClientRect(),b=document.getElementById('pomo').getBoundingClientRect();return r.bottom>b.top+1&&r.left<b.right&&r.right>b.left?1:0})()")
        ok(under==0,f"{w}: keyboard focus never lands under the bar ({under})")
        # the finished bar has four buttons and is taller: the room follows it
        pg.tab("today"); pg.evaluate("()=>{pomo.doneAt=Date.now();savePomo();paintPomo()}"); pg.wait_for_timeout(300)
        every_page(pg,f"{w} finished")
        pg.tab("today"); pg.evaluate("()=>{pomo=null;savePomo();paintPomo()}"); pg.wait_for_timeout(300)
        pad=pg.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)")
        ok(pad==(84 if w<960 else 0),f"{w}: no timer, the page is as before ({pad}px)")
# a computer: the bar takes no room away from the side menus, and a page that fit still fits
for w,h in ((1000,700),(1280,720)):
    with page(w,h) as pg:
        pg.tab("notes"); fits=pg.evaluate("document.documentElement.scrollHeight<=innerHeight")
        pg.evaluate("startPomo('d1018-3')"); pg.wait_for_timeout(300)
        if fits: ok(pg.evaluate("document.documentElement.scrollHeight<=innerHeight"),f"{w}: a short page gets no scroll from the bar")
        ok(fits,f"{w}: (the notes page fits without a timer)")
        # with the side list hidden the bar runs across the page again, and the page must end above it
        pg.click("header .s-menu"); pg.wait_for_timeout(200)
        for v in ("all","week","settings"):
            pg.tab(v); r=pg.evaluate(END); ok(0<r["low"]<=r["top"] and 0<r["view"]<=r["top"],f"{w} list hidden {v}: the end of the page is above the bar {r}")
        pg.click("header .s-menu"); pg.wait_for_timeout(200)
        pg.tab("all"); pg.evaluate("window.scrollTo(0,1e6)")
        rail=pg.evaluate("[document.getElementById('side').getBoundingClientRect().top,scrollY,document.documentElement.scrollHeight,document.querySelector('.maincol').offsetHeight,document.getElementById('pomo').offsetHeight,document.body.className]"); ok(round(rail[0])>=0,f"{w}: the side menu stays on screen at the end of a page {rail}")
done()
