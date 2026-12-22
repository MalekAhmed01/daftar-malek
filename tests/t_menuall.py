from harness import *
import sys
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
for w in (1280,390):
  with page(w,844,build=B) as pg:
    pg.tab("settings")
    n=pg.locator("[data-mn]").count(); ok(n==7,"7 section switches "+str(n))
    ok(pg.locator(f"[data-nav=notes]").count()>=1,"notes in menu at start")
    pg.locator("[data-mn=notes]").uncheck(); pg.wait_for_timeout(200)
    ok(pg.locator("[data-nav=notes]").count()==0,"notes gone from menu")
    pg.locator("[data-mn=notes]").check(); pg.wait_for_timeout(200)
    ok(pg.locator("[data-nav=notes]").count()>=1,"notes back")
    pg.tab("focus"); pg.locator("[data-mn=focus]").count()
    pg.tab("settings"); pg.locator("[data-mn=journal]").uncheck(); pg.wait_for_timeout(150)
    pg.tab("journal"); ok(pg.evaluate("view")!="journal","hidden section redirects to a normal page")
    pg.locator("[data-mn=journal]").count()
done()
