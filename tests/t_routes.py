from harness import *
with page(390,844) as pg:
    pg.tab("today"); ok(pg.evaluate("location.hash")=="#/today","today has its address")
    pg.tab("area:work"); ok(pg.evaluate("location.hash")=="#/area/work","a section has its address")
    ok("الكل" in pg.title() and pg.get_attribute('#chips [data-area="work"]',"aria-pressed")=="true","a section is a filter under «الكل»: "+pg.title())
    pg.tab("notes"); pg.tab("proj"); ok(pg.evaluate("location.hash")=="#/projects","projects")
    pg.go_back(); pg.wait_for_timeout(250); ok(pg.evaluate("view")=="notes" and pg.evaluate("location.hash")=="#/notes","back goes to the page before")
    pg.go_back(); pg.wait_for_timeout(250); ok(pg.evaluate("view")=="all" and pg.evaluate("areaFilter")=="work","back again: the section")
    pg.go_forward(); pg.wait_for_timeout(250); ok(pg.evaluate("view")=="notes","forward works")
    # back closes a window first
    pg.tab("today"); pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(200)
    ok(pg.locator("#overlay").is_visible(),"task window open")
    pg.go_back(); pg.wait_for_timeout(300)
    ok(pg.locator("#overlay").is_hidden() and pg.evaluate("view")=="today","back closes the task window and stays on the page")
    pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(150); pg.click("#ed-close"); pg.wait_for_timeout(300)
    ok(pg.evaluate("view")=="today" and pg.evaluate("location.hash")=="#/today","closing the window normally doesn't move the page")
    pg.go_back(); pg.wait_for_timeout(300); ok(pg.evaluate("view")=="notes","and back after that still goes to the page before")
    # refresh keeps the page; a link opens it
    pg.tab("week"); pg.reload(); pg.wait_for_timeout(900); ok(pg.evaluate("view")=="analytics","refresh stays on the page")
    pg.goto(SITE+"#/clients"); pg.wait_for_timeout(900); ok(pg.evaluate("view")=="clients","a link opens that page")
    pg.goto(SITE+"#/nothing-here"); pg.wait_for_timeout(900); ok(pg.evaluate("view")!="nothing-here","a wrong address doesn't break anything")
done()
