from harness import *
for (w,h,tag) in [(1280,900,"d"),(390,844,"m")]:
  with page(w,h) as pg:
    pg.screenshot(path=f"{S}/sh_{tag}_today.png")
    if tag=="d":
        ok(pg.locator("#rail .rl").count()>=2 and pg.is_visible('#side [data-nav="area:study"]'),"rail (logo + settings) + the lists with the sections open")
        pg.click('#side [data-nav="area:study"]'); pg.wait_for_timeout(200)
        ok(pg.inner_text("#view-title")=="مذاكرة","area list opens from the side")
        pg.screenshot(path=f"{S}/sh_d_area.png")
        pg.click('#side [data-nav="upcoming"]'); pg.wait_for_timeout(200); pg.screenshot(path=f"{S}/sh_d_up.png")
        pg.click('#side [data-nav="focus"]'); pg.wait_for_timeout(200)
        ok(pg.evaluate("view")=="focus" and pg.is_visible('#side [data-nav="focus"][aria-current="page"]'),"rail: the lists stay on every page (30 Oct), «تركيز» marked")
        pg.click('#rail [data-nav="today"]'); pg.wait_for_timeout(200)
        pg.click("header .s-menu"); pg.wait_for_timeout(150); ok(pg.is_hidden("#side"),"☰ hides the lists")
        pg.click("header .s-menu"); pg.wait_for_timeout(150); ok(pg.is_visible("#side"),"☰ shows them again")
        pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(200)
        ok("dock-on" in pg.evaluate("document.body.className") and pg.evaluate("document.querySelector('#overlay .editor').getBoundingClientRect().left")<5,"the task opens in the side panel")
        pg.fill("#f-title","فيديو المقابلة التجريبي ٢"); pg.evaluate("openEditor(tasks.find(t=>t.id==='s08')||tasks.find(t=>t.id!=='d1018-3'&&!t.parentId))"); pg.wait_for_timeout(1500)
        ok(pg.gh.load_json("tasks")["d1018-3"]["title"]=="فيديو المقابلة التجريبي ٢","switching tasks saves the one being edited")
    else:
        pg.click('#tabs button[data-view="more"]'); pg.wait_for_timeout(300)
        ok(pg.is_visible("#side"),"more opens the sheet"); pg.screenshot(path=f"{S}/sh_m_more.png")
        pg.click('[data-nav="clients"]'); pg.wait_for_timeout(200)
        ok(not pg.is_visible("#side") and pg.inner_text("#view-title")=="العملاء","sheet closes and goes")
done()
