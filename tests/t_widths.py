from harness import *
# nothing sticks out sideways at any width, and big screens scale up
VIEWS=["today","all","proj","notes","focus","week","analytics","watch","clients","settings"]
for w in [320,375,768,1024,1440,1920,2560]:
    with page(w,900) as pg:
        bad=[]
        for v in VIEWS:
            pg.tab(v); pg.wait_for_timeout(100)
            if pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth+1"):bad.append(v)
        pg.evaluate("goView('analytics');anTab='month';render()"); pg.wait_for_timeout(100)
        if pg.evaluate("document.documentElement.scrollWidth>document.documentElement.clientWidth+1"):bad.append("30 days")
        ok(not bad,f"{w}px: no sideways scroll {bad}")
        z=pg.evaluate("parseFloat(getComputedStyle(document.documentElement).zoom)||1")
        ok((z==1) if w<2400 else (z>1),f"{w}px: zoom {z}")
done()
