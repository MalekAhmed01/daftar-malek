from harness import *
# #142: with the timer bar showing, the end of every page can still be scrolled above it (phone and computer),
# whatever height the bar is; on a phone the running bar is one row.
END="""()=>{window.scrollTo(0,1e6);const bar=document.getElementById('pomo').getBoundingClientRect();
  const low=[...document.querySelectorAll('#view *')].filter(e=>e.checkVisibility()&&!e.children.length&&e.getBoundingClientRect().height)
    .reduce((m,e)=>Math.max(m,e.getBoundingClientRect().bottom),0);
  return {low:Math.round(low),top:Math.round(bar.top),h:Math.round(bar.height)}}"""
VIEWS=["today","all","proj","week","settings","clients","notes","journal"]
def every_page(pg,label):
    for v in VIEWS:
        pg.tab(v)
        if pg.evaluate("document.getElementById('pomo').hidden"): continue
        r=pg.evaluate(END); ok(r["low"]<=r["top"],f"{label} {v}: the end of the page is above the bar {r}")
for w,h in ((360,740),(390,844),(1280,720)):
    with page(w,h) as pg:
        pg.evaluate("startPomo('d1018-3')"); pg.wait_for_timeout(300)
        r=pg.evaluate(END)
        if w<700: ok(r["h"]<=72,f"{w}: the running bar is one row ({r['h']}px)")
        every_page(pg,f"{w} running")
        # the finished bar has four buttons and is taller: the room follows it
        pg.tab("today"); pg.evaluate("()=>{pomo.doneAt=Date.now();savePomo();paintPomo()}"); pg.wait_for_timeout(300)
        every_page(pg,f"{w} finished")
        pg.tab("today"); pg.evaluate("()=>{pomo=null;savePomo();paintPomo()}"); pg.wait_for_timeout(300)
        pad=pg.evaluate("parseFloat(getComputedStyle(document.body).paddingBottom)")
        ok(pad==(84 if w<960 else 0),f"{w}: no timer, the page is as before ({pad}px)")
done()
