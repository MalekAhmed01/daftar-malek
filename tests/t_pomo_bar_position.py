from harness import *
# 3 Dec: timer bar must stop at the side panel edge, and the assistant button (in the header since 25 Dec) is never on it
def rects(pg):
    return pg.evaluate("""()=>{const r=e=>{const b=document.querySelector(e).getBoundingClientRect();return {l:b.left,r:b.right,t:b.top,b:b.bottom}};
      return {bar:r('#pomo'),fab:r('#ai-fab'),ed:r('#overlay .editor')}}""")
def inter(a,b): return a["l"]<b["r"] and b["l"]<a["r"] and a["t"]<b["b"] and b["t"]<a["b"]
for w in (1366,1600):
    with page(w,900,"dark") as pg:
        pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(250)
        pg.locator('.task .title, .task .t-title, .task').first.click(); pg.wait_for_timeout(500)
        ok(pg.evaluate("document.body.classList.contains('dock-on')"),f"{w}: side panel open")
        R=rects(pg)
        ok(R["bar"]["l"]>=R["ed"]["r"]-1,f"{w}: bar starts at panel edge (bar {R['bar']['l']:.0f}, panel {R['ed']['r']:.0f})")
        ok(not inter(R["bar"],R["fab"]),f"{w}: assistant button not on the bar {R['fab']} {R['bar']}")
        pg.screenshot(path=S+f"/barfix_{w}.png")
        # dragged width
        pg.evaluate("dockW=520;dockApply()"); pg.wait_for_timeout(200)
        R=rects(pg); ok(R["bar"]["l"]>=R["ed"]["r"]-1,f"{w}: follows dragged panel width")
        # panel closed: full width bar
        pg.evaluate("document.body.classList.remove('dock-on')"); pg.wait_for_timeout(100)
        ok(pg.evaluate("(()=>{const b=document.querySelector('#pomo').getBoundingClientRect(),s=document.querySelector('#side').getBoundingClientRect();return Math.abs(b.left-s.left)<=2&&Math.abs(b.right-s.right)<=2})()"),f"{w}: no panel, the bar stays in the side list")
done()
