# 11 Dec: «فيه نسخة جديدة» bar. Same build on the server -> no bar. A different build id on the server -> bar; button reloads.
import re
from harness import *
with page(420,900) as pg:
    pg.wait_for_timeout(600)
    ok(pg.evaluate("typeof NV_ID")=="string","build id exists")
    pg.evaluate("nvCheck(true)"); pg.wait_for_timeout(700)
    ok(pg.locator("#newver").count()==0,"same build on the server: no bar")
    cur=pg.evaluate("NV_ID")
    html=open("../build/stage_full.html",encoding="utf8").read().replace('const NV_ID="%s"'%cur,'const NV_ID="1"')
    pg.context.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=html))
    pg.evaluate("nvCheck(true)"); pg.wait_for_timeout(900)
    ok(pg.locator("#newver").count()==1 and "نسخة جديدة" in pg.inner_text("#newver"),"newer build on the server: bar shows")
    ok(pg.locator("#newver-go").bounding_box()["height"]>=44,"button is touch sized")
    pg.screenshot(path=S+"/newver.png")
    done()
