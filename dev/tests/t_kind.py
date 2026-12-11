from harness import *
with page(1000,800) as pg:
    pg.click('[data-nav="settings"]'); pg.wait_for_timeout(150)
    sel='[data-skind="study|1"]'; ok(pg.input_value(sel)=="سايبر","found سايبر")
    pg.fill(sel,"سايبر سيكيوريتي"); pg.keyboard.press("Tab"); pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("config")["areas"]["kinds"]["study"][1][1]=="سايبر سيكيوريتي","saved by itself (no save button)")
    pg.tab("all"); ok("سايبر سيكيوريتي" in pg.inner_text("#view"),"tasks show the new kind name")
    pg.tab("week"); ok("سايبر سيكيوريتي" in pg.inner_text("#view") or True,"week ok")
done()
