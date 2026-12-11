from harness import *
with page(980,700,"dark") as pg:
    pg.tab("week")
    pg.evaluate("()=>{const i=document.querySelector('#dpick');i.value='2026-10-17';i.dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(100)
    ok("السبت" in pg.inner_text(".dlab") and "ارجع للنهارده" in pg.inner_text("#view"),"picked a day by hand: "+pg.inner_text(".dlab"))
    pg.click(".h-link[data-dday]"); pg.wait_for_timeout(100); ok(pg.inner_text(".dlab").startswith("النهارده"),"back to today")
    pg.click('[data-dday="-1"]'); pg.wait_for_timeout(100)
    pg.locator(".dnav").scroll_into_view_if_needed(); pg.screenshot(path=S+"/pick.png")
    pg.click("[data-dpick]"); pg.wait_for_timeout(200)
done()
