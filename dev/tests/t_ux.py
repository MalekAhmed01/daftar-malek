from harness import *
with page(390,844) as pg:
    ok(pg.is_hidden("#add-btn") and pg.is_visible("#qa-title"),"today: no toolbar, quick box inside tasks")
    ok(not pg.evaluate("document.documentElement.scrollWidth>innerWidth"),"no sideways scroll")
    w=pg.evaluate("[...document.querySelectorAll('#tabs button')].every(b=>b.getBoundingClientRect().right<=innerWidth&&b.getBoundingClientRect().left>=0)"); ok(w,"all six tabs visible on phone")
    pg.wait_for_timeout(2200); ok(pg.is_hidden("#sync"),"«اتحفظ» hides after a moment")
    pg.fill("#qa-title","فيديو بداية الجديد"); pg.click("[data-qamore]"); pg.wait_for_timeout(100)
    ok(pg.input_value("#f-title")=="فيديو بداية الجديد" and pg.input_value("#f-client")=="بداية","تفاصيل opens editor with the text and client")
    pg.click("#ed-cancel"); pg.evaluate("document.querySelector('[data-paper]').click()"); pg.wait_for_timeout(100); ok(pg.is_visible("#paper-ov"),"انسخ للورقة from tasks header")
    pg.keyboard.press("Escape")
    pg.tab("all"); ok(pg.is_visible("#quick-add"),"quick add on التسكات")
done()
