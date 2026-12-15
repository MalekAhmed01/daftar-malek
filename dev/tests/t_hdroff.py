# 15 Dec (#93): on a 375–400px phone the offline/save-error text in the header («مش متصل، هيحاول تاني») pushed the ⋯ button,
# the only way to Settings, off the screen. Up to 440px the header now shows only the coloured dot; the text stays as the
# element's title and accessible name.
from harness import *
for w in (320,375,400,440):
    with page(w,800) as pg:
        pg.evaluate("setSync('err','مش متصل، هيحاول تاني')"); pg.wait_for_timeout(150)
        b=pg.locator("#hd-more").bounding_box()
        ok(b and b["x"]>=0 and b["x"]+b["width"]<=w,f"{w}px: ⋯ fully on screen while offline ({b})")
        ok(pg.get_attribute("#sync","aria-label")=="مش متصل، هيحاول تاني","%dpx: the status text is the dot's accessible name"%w)
with page(1280,800) as pg:
    pg.evaluate("setSync('err','مش متصل، هيحاول تاني')"); pg.wait_for_timeout(150)
    ok(pg.locator("#sync-t").is_visible(),"desktop still shows the status text")
done()
