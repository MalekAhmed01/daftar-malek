import sys
sys.path.insert(0,".")
from harness import *
with page(1440,900) as pg:
    ok(pg.is_visible('#rail [data-nav="settings"]') and not pg.is_visible('#rail [data-nav="focus"]'),"rail: only logo and settings while the lists show")
    ok(not pg.is_visible("#dock-tgl"),"the pop-up/panel button is gone from the header")
    ok(not pg.is_visible('#rail [data-aiopen]') and pg.is_visible("#ai-fab"),"assistant: only the floating star")
    pg.click('header .s-menu >> nth=0'); pg.wait_for_timeout(200)
    ok(pg.is_visible('#rail [data-nav="focus"]'),"rail shows the places when the lists are hidden")
    pg.click('header .s-menu >> nth=0'); pg.wait_for_timeout(200)
    pg.evaluate("openEditor(tasks.find(t=>t.status==='open'&&!t.parentId&&!t.repeat&&!subsOf(t.id).length&&!t.course))"); pg.wait_for_timeout(300)
    ok(not pg.is_visible("#rep-field") and pg.is_visible("#ed-rep-add"),"no repeat row on a normal task, only the link")
    pg.click("#ed-rep-add"); pg.wait_for_timeout(150)
    ok(pg.is_visible("#rep-field") and not pg.is_visible("#ed-rep-add"),"the link opens the days")
    pg.screenshot(path=f"{S}/g12_rep_open.png")
    pg.evaluate("openEditor(tasks.find(t=>t.status==='open'&&!t.parentId&&!t.repeat&&!subsOf(t.id).length&&!t.course))"); pg.wait_for_timeout(300)
    ok(not pg.is_visible("#rep-field"),"closed again on the next task")
    pg.screenshot(path=f"{S}/g12_panel.png")
done()
