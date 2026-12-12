from harness import *
import time
with page(420,900) as pg:
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200)
    v=pg.inner_text("#view"); ok("الأقسام وأنواعها" in v and "الروتين الثابت" in v and "المحذوفات" in v and "التايمر" in v,"settings page sections")
    pg.screenshot(path=S+"/set1.png",full_page=True)
    # rename area + kind, hide a kind, add routine item
    pg.fill('[data-sname="3"]',"مشاريعي"); pg.fill('[data-skind="content|3"]',"إلهام")
    pg.click('[data-shide="study:cyber"]'); pg.click('[data-srtadd]'); pg.keyboard.type("الجيم")
    pg.keyboard.press("Tab"); pg.wait_for_timeout(1500)
    cfg=pg.gh.load_json("config"); print(cfg.get("areas",{}).get("names",{}).get("side"), cfg.get("routine"))
    ok(cfg["areas"]["names"]["side"]=="مشاريعي" and any(i["t"]=="الجيم" for i in cfg["routine"]["items"]),"saved to config")
    pg.tab("today"); pg.click(".rt-l"); pg.wait_for_timeout(120); ok("الجيم" in pg.inner_text("#view"),"routine shows new item (after tapping the routine pill on the phone)")
    pg.tab("all"); pg.evaluate("openEditor(null)"); pg.select_option("#f-area","study"); pg.dispatch_event("#f-area","change")
    print("KHIDE",pg.evaluate("[...KHIDE]"),pg.inner_text("#f-kind")); ok("سايبر" not in pg.inner_text("#f-kind"),"hidden kind not offered"); pg.click("#ed-cancel")
    pg.tab("all"); ok("مشاريعي" in pg.inner_text("#view"),"renamed section shows")
    # timer settings in settings page
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(100); pg.fill("#ps-brk","7"); pg.dispatch_event("#ps-brk","change"); pg.wait_for_timeout(1400)
    ok(pg.gh.load_json("settings")["pomo"]["brk"]==7,"timer settings work from settings page")
    # trash
    pg.tab("all"); pg.click('[data-edit="s04"]'); (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); pg.click("#ed-delete"); pg.click("#ed-delete"); pg.wait_for_timeout(1500)
    ok("s04" not in pg.gh.load_json("tasks") and any(x["id"]=="s04" for x in pg.gh.load_json("trash").values()),"delete moves to trash")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(200); ok("قائمة 10 عملاء" in pg.inner_text("#view"),"trash listed in settings")
    pg.click("[data-restore]"); pg.wait_for_timeout(1600)
    ok("s04" in pg.gh.load_json("tasks") and not pg.gh.load_json("trash"),"restore brings it back")
    # notes trash
    pg.tab("notes"); pg.locator(".kcard").first.click(); pg.wait_for_timeout(150); pg.locator('#kmodal [data-kmenu^="more|"]').click(); pg.locator("[data-ndel]").first.click(); pg.locator("[data-ndel]").first.click(); pg.wait_for_timeout(1500)
    ok(any(x["kind"]=="note" for x in pg.gh.load_json("trash").values()),"note delete goes to trash")
    ok(pg.locator("#kmodal").is_hidden(),"deleting from the note window closes it")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.screenshot(path=S+"/set2.png",full_page=True)
# purge after a week
import json
with page() as pg:
    pg.gh.put_text("data/trash.json",json.dumps({"xold":{"kind":"task","id":"zz","data":{"title":"قديم"},"subs":[],"title":"قديم","deletedAt":int(time.time()*1000)-8*864e5},
        "xnew":{"kind":"task","id":"zy","data":{"title":"جديد"},"subs":[],"title":"جديد","deletedAt":int(time.time()*1000)-2*864e5}},ensure_ascii=False))
    pg.reload(); pg.wait_for_timeout(2200)
    tr=pg.gh.load_json("trash"); ok("xold" not in tr and "xnew" in tr,"older than a week is gone by itself, newer kept")
done()
