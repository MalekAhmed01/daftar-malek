from harness import *
with page(1100,1000) as pg:
    pg.click('[data-nav="settings"]'); pg.wait_for_timeout(200)
    names=lambda: pg.evaluate("setDraft.list.map(x=>x[1])")
    n0=names()
    pg.click('[data-sadown="0"]'); pg.wait_for_timeout(700)
    ok(names()[:2]==[n0[1],n0[0]],"↓ moves")
    ok(pg.evaluate("AREAS.map(a=>a[1])")[:2]==[n0[1],n0[0]],"↓ saved to AREAS")
    pg.click('[data-saup="1"]'); pg.wait_for_timeout(700)
    ok(pg.evaluate("AREAS.map(a=>a[1])")[:2]==n0[:2],"↑ saved")
    pg.drag_to if False else None
    pg.locator('[data-ardrag="3"]').drag_to(pg.locator('[data-ari="0"]')); pg.wait_for_timeout(700)
    ok(names()[0]==n0[3],"drag to top: "+str(names()))
    pg.fill('[data-skind="study|1"]',"سايبر سيكيوريتي"); pg.press('[data-skind="study|1"]',"Tab"); pg.wait_for_timeout(700)
    ok(pg.evaluate("KINDS.study.find(k=>k[0]==='cyber')[1]")=="سايبر سيكيوريتي","kind rename")
    pg.click('[data-shide="study:edit"]'); pg.wait_for_timeout(700)
    ok(pg.evaluate("KHIDE.has('study:edit')"),"hide kind")
    pg.click("[data-saadd]"); pg.wait_for_timeout(700)
    ok(pg.evaluate("AREAS.length")==len(n0)+1,"add section")
    pg.screenshot(path=S+"/secs.png",full_page=False)
with page(390,900) as pg:
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/secs_m.png")
done()
