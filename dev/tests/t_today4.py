from harness import *
for (w,h,tag) in [(1280,900,"d"),(390,844,"m")]:
  with page(w,h,motion="no-preference") as pg:
    pg.screenshot(path=f"{S}/t4_{tag}.png")
    y=pg.evaluate("Math.round(document.querySelector('.task').getBoundingClientRect().top)")
    print(tag,"first task y",y)
    if tag=="d":
        pg.click("#qa-pri"); pg.wait_for_timeout(150); pg.screenshot(path=f"{S}/t4_primenu.png")
        pg.click('[data-qapri="red"]'); pg.wait_for_timeout(100)
        pg.fill("#qa-title","تسليم فيديو هدى بكره"); pg.wait_for_timeout(100)
        ok(pg.inner_text("#qa-daylbl")=="بكره","day read from text live")
        pg.click("#qa-daybtn"); pg.wait_for_timeout(150); pg.screenshot(path=f"{S}/t4_daymenu.png"); pg.keyboard.press("Escape")
        pg.press("#qa-title","Enter"); pg.wait_for_timeout(400)
        t=[x for x in pg.evaluate("tasks") if x["title"]=="تسليم فيديو هدى"]
        ok(t and t[0]["pri"]=="red" and t[0]["planDate"]==pg.evaluate("plusDays(1)"),"saved red for tomorrow: "+str(t[:1]))
        pg.hover(".task >> nth=0"); pg.click(".task >> nth=0 >> [data-rowmenu]"); pg.wait_for_timeout(150); pg.screenshot(path=f"{S}/t4_rowmenu.png")
        pg.keyboard.press("Escape")
        pg.tab("upcoming"); pg.wait_for_timeout(200); ok("تسليم فيديو هدى" in pg.inner_text("#view"),"shows in الجاي"); pg.screenshot(path=f"{S}/t4_up.png")
done()
