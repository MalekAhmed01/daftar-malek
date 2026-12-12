from harness import *
with page(1280,900) as pg:
    # sidebar sections fold and the choice is remembered
    ok(pg.is_visible('#side [data-nav="area:study"]'),"areas shown at first")
    pg.click('#side [data-sidefold="areas"]'); pg.wait_for_timeout(150)
    ok(not pg.is_visible('#side [data-nav="area:study"]'),"areas fold from their title")
    ok(pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>k.endsWith('sideFold')))).areas")==True,"the fold is remembered")
    pg.click('#side [data-sidefold="areas"]'); pg.wait_for_timeout(150)
    ok(pg.is_visible('#side [data-nav="area:study"]'),"areas open again")
    pg.click('#side [data-sidefold="more"]'); pg.wait_for_timeout(150)
    ok(not pg.is_visible('#side [data-nav="week"]'),"the bottom section folds too")
    # regression (1 Nov): the page's own group arrows (النهارده ⌄) must still work
    pg.click('#side [data-nav="all"]'); pg.wait_for_timeout(250)
    f=pg.locator('main [data-fold]').first
    if f.count():
        before=f.get_attribute("aria-expanded"); f.click(); pg.wait_for_timeout(200)
        ok(pg.locator('main [data-fold]').first.get_attribute("aria-expanded")!=before,"a group arrow in the list still folds it")
    else: ok(False,"no group arrow found on the page")
done()
