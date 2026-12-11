from harness import *
with page(1366,900) as pg:
    pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(300)
    ok(pg.is_visible("#ed-more"),"details are open from the start (no ⋯ needed)")
    pg.click("#ed-more-b"); pg.wait_for_timeout(150)
    ok(not pg.is_visible("#ed-more"),"⋯ hides them")
    pg.evaluate("closeEditor&&closeEditor()"); pg.evaluate("openEditor(tasks.find(t=>t.id==='s08')||tasks[1])"); pg.wait_for_timeout(300)
    ok(not pg.is_visible("#ed-more"),"the hidden choice is remembered on the next task")
    pg.click("#ed-more-b"); pg.wait_for_timeout(150)
    ok(pg.is_visible("#ed-more"),"⋯ shows them again")
    pg.screenshot(path=f"{S}/edmore.png")
done()
