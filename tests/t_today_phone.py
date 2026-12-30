from harness import page, ok, done
# 1 Nov, Haidi's friend: a lighter «النهارده» on the phone (the laptop keeps the old look)
with page(390,844,"light") as pg:
    pg.tab("today"); pg.wait_for_timeout(300)
    ok(pg.locator(".counts .ts-act").evaluate("e=>getComputedStyle(e).display")=="none","phone: the two text links left the top")
    ok(pg.locator(".dprog .dp-ring").is_visible() and "/" in pg.locator(".dp-ring b").inner_text(),"phone: the progress is a ring with n/m")
    ok(not pg.locator("#open-settings").is_visible(),"phone: the gear is replaced by ⋯")
    # icons beside or instead of words
    ok(pg.locator("#view .task .tag-i svg").count()>0,"meta uses icons (clock / calendar)")
    pg.click("#hd-more"); pg.wait_for_timeout(150)
    items=pg.locator("#hd-menu button").all_inner_texts()
    ok(len(items)==3 and any("انسخ للورقة" in t for t in items) and any("الإعدادات" in t for t in items),"⋯ menu: notes, paper, settings: "+str(items))
    pg.click('#hd-menu [data-hdset]'); pg.wait_for_timeout(300)
    ok(pg.locator("#hd-menu").count()==0,"the menu closes after a choice")
    ok(pg.evaluate("navKey()")=="settings" or pg.locator("#view").inner_text().find("الإعدادات")>=0 or pg.evaluate("view")=="settings","«الإعدادات» in the menu opens the settings")
    pg.tab("today"); pg.wait_for_timeout(200)
    pg.click("#hd-more"); pg.click('#hd-menu [data-paper]'); pg.wait_for_timeout(250)
    ok(pg.locator("#paper-ov").is_visible(),"«انسخ للورقة» in the menu opens the paper plan")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    # routine: one pill, tap for the three
    ok(pg.locator(".rt-l").is_visible() and pg.locator(".rt:visible").count()==0,"routine: one pill, the three are hidden")
    pg.click(".rt-l"); pg.wait_for_timeout(150)
    ok(pg.locator(".rt:visible").count()==3,"routine: tapping the pill shows the three")
    pg.click(".rt-l"); pg.wait_for_timeout(100)
    # quick box: one line until you tap it
    ok(not pg.locator("#qa-areabtn").is_visible(),"quick box: the section button is hidden at rest")
    pg.click("#qa-title"); pg.wait_for_timeout(150)
    ok(pg.locator("#qa-areabtn").is_visible() and pg.locator("#qa-daybtn").is_visible(),"quick box: section and day show when you tap it")
    pg.fill("#qa-title","تاسك تجربة"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(400)
    ok(any("تاسك تجربة" in t for t in pg.evaluate("tasks.map(t=>t.title)")),"quick box: Enter still adds the task")
    # the Claude note dot on «المزيد»
    ok(pg.locator('#tabs [data-view="more"].has-dot').count()==1,"«المزيد» has a dot when Claude left a note")
    pg.screenshot(path="lighter_phone.png")
with page(1440,900,"light") as pg:
    pg.tab("today"); pg.wait_for_timeout(300)
    ok(not pg.locator("#hd-more").is_visible(),"laptop: no ⋯ in the header")
    ok(not pg.locator(".dp-ring").is_visible() and pg.locator(".dp-t").first.is_visible(),"laptop: the progress sentence stays")
    ok(pg.locator(".rt:visible").count()==3,"laptop: the routine shows its three")
done()
