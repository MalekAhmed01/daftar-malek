import sys
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
for sch in ["light","dark"]:
  with page(1280,820,scheme=sch,build=B) as pg:
    pg.tab("settings")
    ok(pg.locator("[data-theme-set]").count()==3,"3 options "+sch)
    ok(pg.evaluate("document.documentElement.getAttribute('data-theme')")is None,"auto no attr")
    bg=lambda:pg.evaluate("getComputedStyle(document.body).backgroundColor")
    a=bg(); pg.click("[data-theme-set=dark]"); d=bg(); pg.click("[data-theme-set=light]"); l=bg()
    ok(d!=l,f"dark {d} != light {l}"); ok(l==a or sch=="dark","light matches auto in light OS")
    pg.click("[data-theme-set=dark]"); pg.reload(); pg.wait_for_timeout(900)
    ok(pg.evaluate("document.documentElement.getAttribute('data-theme')")=="dark","persists after reload")
    pg.tab("settings")
    ok(pg.locator("[data-theme-set=dark][aria-pressed=true]").count()==1,"pressed state")
done()
