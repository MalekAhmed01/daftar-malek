from harness import *
with page(1280,900) as pg:
    # #22: the side list has no folding sections any more; the page's own group arrows (اليوم ⌄) must still work (1 Nov)
    pg.click('#segs [data-nav="all"]'); pg.wait_for_timeout(250)
    f=pg.locator('main [data-fold]').first
    if f.count():
        before=f.get_attribute("aria-expanded"); f.click(); pg.wait_for_timeout(200)
        ok(pg.locator('main [data-fold]').first.get_attribute("aria-expanded")!=before,"a group arrow in the list still folds it")
    else: ok(False,"no group arrow found on the page")
done()
