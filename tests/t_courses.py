from harness import *
# the «التسكات» view shows only the first 6 rows of a long area list; open every «عرض N كمان» so the row under test is on the page
def more(pg):
    while pg.locator('[data-more][aria-expanded="false"]').count(): pg.locator('[data-more][aria-expanded="false"]').first.click(); pg.wait_for_timeout(100)
with page(420,900) as pg:
    pg.tab("all"); pg.evaluate("openEditor(null)"); pg.fill("#f-title","كورس سايبر سيكيوريتي"); pg.select_option("#f-area","study"); pg.dispatch_event("#f-area","change"); pg.check("#f-course"); pg.click("#overlay button[type=submit]"); pg.wait_for_timeout(300); more(pg)
    id=[x["id"] for x in pg.evaluate("tasks") if x["title"]=="كورس سايبر سيكيوريتي"][0]
    pg.click(f'[data-expand="c:{id}"]'); pg.wait_for_timeout(100)
    pg.fill(f"#chname2-{id}","أساسيات الشبكات"); pg.fill(f"#chles-{id}","OSI Model\nTCP/IP\nSubnetting"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    pg.fill(f"#chles-{id}","4"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    ok(pg.locator(".c-ch").count()==2 and pg.locator(".c-l").count()==7,"chapters added: named lessons and a count")
    ok("الجاي: OSI Model" in " ".join(pg.inner_text("#view").split()),"row shows the next lesson")
    pg.locator(".c-l").nth(0).click(); pg.wait_for_timeout(150)
    ok("الجاي: TCP/IP" in " ".join(pg.inner_text("#view").split()) and "14%" in pg.inner_text(".c-head"),"tick moves «next» and the percent")
    ch=pg.evaluate(f"tasks.find(t=>t.id==='{id}').course.chapters[0].id")
    pg.click(f'[data-chedit="{id}|{ch}"]'); pg.wait_for_timeout(100)
    pg.fill(f'[data-chname="{id}|{ch}"]',"الشبكات"); pg.keyboard.press("Tab"); pg.wait_for_timeout(150)
    lid=pg.evaluate(f"tasks.find(t=>t.id==='{id}').course.chapters[0].lessons[2].id")
    pg.fill(f'[data-lesname="{id}|{ch}|{lid}"]',"Subnetting بالتفصيل"); pg.keyboard.press("Tab"); pg.wait_for_timeout(150)
    pg.fill(f'[data-lesadd2="{id}|{ch}"] input',"VLANs"); pg.press(f'[data-lesadd2="{id}|{ch}"] input',"Enter"); pg.wait_for_timeout(150)
    c=pg.evaluate(f"tasks.find(t=>t.id==='{id}').course")
    ok(c["chapters"][0]["t"]=="الشبكات" and c["chapters"][0]["lessons"][2]["t"]=="Subnetting بالتفصيل" and c["chapters"][0]["lessons"][3]["t"]=="VLANs","edit: rename chapter, rename lesson, add lesson")
    pg.locator(".c-ch").first.scroll_into_view_if_needed(); pg.screenshot(path=S+"/course2.png")
    pg.click(f'[data-chedit="{id}|{ch}"]'); pg.wait_for_timeout(100); pg.locator(".course2").scroll_into_view_if_needed(); pg.screenshot(path=S+"/course2b.png")
done()
