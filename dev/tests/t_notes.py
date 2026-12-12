from harness import *
with page(1000,800,"dark") as pg:
    pg.tab("notes"); pg.wait_for_timeout(200)
    pg.click("[data-kcopen=text]"); pg.fill("#n-text","راجع الـ subnetting تاني"); pg.click("[data-kcclose]"); pg.wait_for_timeout(300)
    ok("راجع الـ subnetting تاني" in pg.inner_text("#view"),"note added to open list")
    pg.screenshot(path=S+"/notes.png")
    c=pg.locator(".kcard",has_text="راجع الـ subnetting تاني"); c.hover(); c.locator("[data-ntask]").click(); pg.wait_for_timeout(100)
    ok(pg.input_value("#f-title")=="راجع الـ subnetting تاني","editor prefilled from note")
    pg.select_option("#f-area","study"); pg.click("#overlay button[type=submit]"); pg.wait_for_timeout(1500)
    t=[x for x in pg.gh.load_json("tasks").values() if x["title"]=="راجع الـ subnetting تاني"]
    n=[x for x in pg.gh.load_json("notes").values() if x["text"]=="راجع الـ subnetting تاني"][0]
    ok(t and t[0]["area"]=="study" and n["resolved"],"note became a task and went to the archive")
    pg.click('.knav [data-labfilter="__arch"]'); pg.wait_for_timeout(100)
    ok("اتعملت تاسك" in pg.inner_text("#view"),"shows it became a task")
    c=pg.locator(".kcard",has_text="راجع الـ subnetting تاني"); c.hover(); c.locator("[data-nreopen]").click(); pg.wait_for_timeout(1400)
    ok(not [x for x in pg.gh.load_json("notes").values() if x["text"]=="راجع الـ subnetting تاني"][0]["resolved"],"unarchive brings it back")
    pg.click('.knav [data-labfilter=""]'); pg.wait_for_timeout(100)
    c=pg.locator(".kcard",has_text="راجع الـ subnetting تاني"); c.hover(); c.locator("[data-nresolve]").click(); pg.wait_for_timeout(200); ok("اتأرشفت" in pg.inner_text("#toast"),"archive says so")
    pg.screenshot(path=S+"/notes2.png",full_page=True)
done()
