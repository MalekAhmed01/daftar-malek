from harness import *
with page(980,700,"dark") as pg:
    pg.tab("week")
    pg.evaluate("()=>{const i=document.querySelector('#dpick');i.value='2026-10-17';i.dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(100)
    ok("السبت" in pg.inner_text(".dlab") and "ارجع للنهارده" in pg.inner_text("#view"),"picked a day by hand: "+pg.inner_text(".dlab"))
    pg.click(".h-link[data-dday]"); pg.wait_for_timeout(100); ok(pg.inner_text(".dlab").startswith("النهارده"),"back to today")
    pg.click('[data-dday="-1"]'); pg.wait_for_timeout(100)
    pg.locator(".dnav").scroll_into_view_if_needed(); pg.screenshot(path=S+"/pick.png")
    # «‹ ›» are mirrored in right-to-left text and pointed inwards: the day before is on the right and must point right, the day after left
    r=pg.eval_on_selector_all(".dnav>[data-dday]","""b=>b.map(x=>{const p=x.querySelector('svg path');if(!p)return 'no drawn arrow';const m=p.getScreenCTM(),n=p.getTotalLength(),X=t=>p.getPointAtLength(n*t).matrixTransform(m).x;return X(.5)>X(0)?'right':'left'})"""); ok(r==["right","left"],"the day arrows point outwards %s"%r)
    pg.click("[data-dpick]"); pg.wait_for_timeout(200)
done()
