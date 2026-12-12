from harness import *
with page(390,844,"dark") as pg:
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(200)
    ok("شغال" in pg.locator('[data-pomo]').first.inner_text(),"running task's row button says شغال")
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(150); ok(pg.evaluate("!!pomo.pausedAt"),"row button pauses the running task")
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(150); ok(pg.evaluate("!pomo.pausedAt"),"and resumes")
    pg.click("#pomo [data-pomo-skip]"); pg.wait_for_timeout(200)
    ok(pg.evaluate("pomo")is None and "أقل من دقيقة" in pg.inner_text("#toast"),"under a minute: clears with honest message")
    pg.locator('[data-pomo]').first.dispatch_event('click'); pg.wait_for_timeout(100); pg.evaluate("()=>{pomo.start-=5*60000;savePomo()}")
    pg.locator('[data-pomo]').nth(1).dispatch_event('click'); pg.wait_for_timeout(1300)
    ok("اتسجل 5 د" in pg.inner_text("#toast"),"switching task logs the old one out loud: "+pg.inner_text("#toast"))
    pg.screenshot(path=S+"/pomo2.png")
done()
