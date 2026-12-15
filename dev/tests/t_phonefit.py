# 15 Dec (#99): on 320–400px phones project names were cut to 1–6 letters (nowrap + ellipsis next to the counter, the next
# step and «افتح»), the file viewer squeezed the file name to a letter, and the money tables' headers ran together.
# Below 600px the name gets its own line (up to two lines), and the table cells keep their spacing and scroll sideways.
from harness import *
init=open(S+"/fsmock.js").read()
for w in (320,400):
    with page(w,800,init=init) as pg:
        pg.tab("proj"); pg.wait_for_timeout(300)
        r=pg.evaluate("[...document.querySelectorAll('.pj-bh')].map(b=>{const t=b.querySelector('.pj-t');return [t.textContent.trim(),t.scrollWidth<=t.clientWidth+1&&t.scrollHeight<=t.clientHeight+1,Math.round(100*t.clientWidth/b.clientWidth)]})")
        ok(r and all(x[1] for x in r),f"{w}px: every project name is shown whole: {r}")
        ok(r and all(x[2]>=60 for x in r),f"{w}px: a project name gets most of the row width")
        pg.tab("money"); pg.wait_for_timeout(300)
        th=pg.evaluate("[...document.querySelectorAll('.mny-t th')].map(e=>[e.textContent.trim(),e.scrollWidth<=e.clientWidth+1,parseFloat(getComputedStyle(e).paddingInlineStart)])")
        ok(th and all(x[1] for x in th),f"{w}px: money table headers are not cut")
        ok(th and all(x[2]>=6 for x in th),f"{w}px: money table headers keep space between them")
        ok(pg.evaluate("[...document.querySelectorAll('.mny-t')].every(t=>getComputedStyle(t.parentElement).overflowX==='auto')"),f"{w}px: money tables scroll inside their box")
        pg.tab("files"); pg.wait_for_timeout(200)
        pg.set_input_files("#f-up2",[S+"/sample.md"]); until(pg,"document.querySelectorAll('.frow2').length>0")
        pg.click('.fr-main:has-text("sample") >> nth=0'); pg.wait_for_selector(".rd-t b")
        ok(pg.evaluate("(b=>b.scrollWidth<=b.clientWidth+1)(document.querySelector('.rd-t b'))"),f"{w}px: the open file's name is shown whole")
        b=pg.locator("[data-fback]").bounding_box(); ok(b and b["x"]>=0 and b["x"]+b["width"]<=w,f"{w}px: «‹ الملفات» stays on screen")
done()
