from harness import *
with page(420,900) as pg:
    pg.fill("#qa-title","تسليم فيديو النخلة التاني"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(300)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="تسليم فيديو النخلة التاني"][0]
    ok(t["client"]=="النخلة","quick add picks client from text")
    pg.tab("clients"); v=pg.inner_text("#view")
    ok(v.index("النخلة")<v.index("مفيش ليهم شغل مفتوح"),"client with open work is on top")
    ok(v.count("بالقطعة: كل تاسك لوحده")==0,"no repeated sentence")
    pg.screenshot(path=S+"/cl1.png",full_page=True)
    pg.click('[data-fold="cl-idle-open"]'); pg.wait_for_timeout(100)
    ok(pg.locator("[data-clopen]").count()>=2,"idle clients as short lines")
    # edit -> package
    pg.click('[data-cledit="الواحة"]'); pg.click('[data-clmode="package"]'); pg.fill("#cl-target","10"); pg.click('[data-clsave2] button[type=submit]'); pg.wait_for_timeout(1400)
    c=[x for x in pg.gh.load_json("clients").values() if x["name"]=="الواحة"][0]; ok(c["mode"]=="package" and c["target"]==10,"package via تعديل")
    # rename
    pg.click('[data-cledit="الواحة"]'); pg.fill("#cl-name","Oasis"); pg.click('[data-clsave2] button[type=submit]'); pg.wait_for_timeout(1500)
    ts=pg.gh.load_json("tasks"); ok(not any(x.get("client")=="الواحة" for x in ts.values()) and sum(x.get("client")=="Oasis" for x in ts.values())==3,"rename fixes every task")
    ok(any(x["name"]=="Oasis" and x.get("target")==10 for x in pg.gh.load_json("clients").values()),"package kept after rename")
    # nopkg checkbox
    pg.click("text=مراجعة فيديوهات الواحة مع الفريق"); pg.wait_for_timeout(100)
    (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); ok(pg.is_visible("#f-nopkg"),"package client task shows 'not counted' box")
    pg.check("#f-nopkg"); pg.click("#ed-close"); pg.wait_for_timeout(1300)
    ok(pg.gh.load_json("tasks")["s01"]["noPkg"] is True,"saved noPkg")
    pg.screenshot(path=S+"/cl2.png",full_page=True)
done()
