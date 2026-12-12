from harness import *
with page(1100,850) as pg:
    # the name at the top goes to today
    pg.tab("all"); pg.click("#rail .rl-home"); pg.wait_for_timeout(150)
    ok(pg.evaluate("view")=="today","«دفتر مالك» opens today")
    pg.evaluate("notes.push({id:'nx1',text:'راجع اختبار',by:'claude',resolved:false,d:today(),createdAt:Date.now()});render()")
    ok("نوتس (" in pg.inner_text("#counts") and "كلود كاتبلك" not in pg.inner_text("#counts"),"«نوتس (n)» instead of «كلود كاتبلك نوت»")
    # search from the side list
    pg.click('header .s-title'); pg.wait_for_timeout(150)
    ok(pg.locator("#search-ov").is_visible() and pg.evaluate("document.activeElement.id")=="s-q","search opens with the box focused")
    pg.fill("#s-q","إنترفيو"); pg.wait_for_timeout(100)
    ok("فيديو المقابلة لزيتونة" in pg.inner_text("#s-res"),"Arabic match is loose (إ = ا)")
    pg.screenshot(path=S+"/search.png")
    pg.fill("#s-q","زيتونة"); pg.wait_for_timeout(100); r=pg.inner_text("#s-res")
    ok("التسكات" in r and "العملاء" in r,"groups: tasks and clients")
    pg.fill("#s-q","زززز"); pg.wait_for_timeout(100); ok("مفيش حاجة" in pg.inner_text("#s-res"),"empty result says so")
    pg.fill("#s-q","الانترفيو لزيتونة"); pg.press("#s-q","Enter"); pg.wait_for_timeout(200)
    ok(pg.locator("#search-ov").is_hidden() and pg.locator("#overlay").is_visible() and pg.input_value("#f-title")=="فيديو المقابلة لزيتونة","Enter opens the first task")
    pg.click("#ed-close"); pg.wait_for_timeout(100)
    # shortcuts
    pg.keyboard.press("Control+k"); pg.wait_for_timeout(100); ok(pg.locator("#search-ov").is_visible(),"Ctrl+K opens")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(100); ok(pg.locator("#search-ov").is_hidden(),"Esc closes")
    pg.locator("body").click(position={"x":5,"y":5}); pg.keyboard.press("/"); pg.wait_for_timeout(100); ok(pg.locator("#search-ov").is_visible(),"/ opens")
    pg.fill("#s-q","زيتونة"); pg.wait_for_timeout(80); pg.keyboard.press("ArrowDown"); ok(pg.evaluate("!!document.activeElement.dataset.sr"),"arrows move into the results")
    pg.keyboard.press("Escape")
    # journal hit
    pg.evaluate("journal['2026-10-20']={d:'2026-10-20',text:'النهارده اتعلمت subnetting كويس',at:Date.now()}")
    pg.keyboard.press("Control+k"); pg.fill("#s-q","subnetting"); pg.wait_for_timeout(100)
    pg.click('[data-sr="journal:2026-10-20"]'); pg.wait_for_timeout(200)
    ok(pg.evaluate("notesMode")=="journal" and pg.evaluate("jDay")=="2026-10-20" and "subnetting" in pg.input_value("#j-text"),"journal hit opens that day")
    pg.set_viewport_size({"width":1100,"height":850}); pg.evaluate("setWide(false)"); pg.wait_for_timeout(150)
    pg.screenshot(path=S+"/search_rail.png")
with page(390,844) as pg:
    ok(pg.locator("header .s-open").is_visible(),"phone: magnifier in the header")
    pg.click("header .s-open"); pg.fill("#s-q","زيتونة"); pg.wait_for_timeout(100)
    pg.screenshot(path=S+"/search_m.png")
    ok(pg.locator("#s-res [data-sr]").count()>2,"phone: results")
done()
