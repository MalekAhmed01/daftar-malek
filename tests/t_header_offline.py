# 15 Dec (#93): on a 375–400px phone the offline/save-error text in the header («مش متصل، هيحاول تاني») pushed the ⋯ button,
# the only way to Settings, off the screen. Up to 640px (440px until the light/dark button came, 26 Dec) the text is visually hidden (still read by screen readers), the error
# dot is a bigger «!» target, and the error is shown once as a toast.
from harness import *
MSG="مش متصل، هيحاول تاني"
for w in (320,375,400,440,441,480,600,640,768):
    with page(w,800) as pg:
        pg.evaluate(f"setSync('err','{MSG}')"); pg.wait_for_timeout(150)
        b=pg.locator("#hd-more").bounding_box()
        ok(b and b["x"]>=0 and b["x"]+b["width"]<=w,f"{w}px: ⋯ fully on screen while offline ({b})")
        ok(pg.locator("#sync").is_visible(),f"{w}px: the status is shown")
        ok(MSG in pg.inner_text("#sync"),f"{w}px: the status text is still there for screen readers")
        if w<=640:
            s=pg.locator("#sync").bounding_box()
            ok(s and s["width"]>=24 and s["height"]>=24,f"{w}px: the error dot is a big enough target ({s})")
            ok(MSG in pg.inner_text("#toast"),f"{w}px: the error is also shown as a toast")
            pg.evaluate("document.getElementById('toast').hidden=true"); pg.evaluate(f"setSync('err','{MSG}')")
            ok(pg.evaluate("document.getElementById('toast').hidden"),f"{w}px: the same error is not toasted again")
with page(1280,800) as pg:
    pg.evaluate(f"setSync('err','{MSG}')"); pg.wait_for_timeout(150)
    ok(pg.locator("#sync-t").is_visible(),"desktop still shows the status text")
    ok(MSG not in (pg.inner_text("#toast") if pg.locator("#toast").is_visible() else ""),"desktop: no extra toast")
done()
