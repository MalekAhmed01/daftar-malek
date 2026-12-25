from harness import *
def notes(pg): return pg.gh.load_json("notes")
with page(1100,900) as pg:
    pg.tab("notes"); pg.wait_for_timeout(150)
    ok(pg.locator("#kc .kc-open").count()==1,"«اكتب نوت…» bar")
    # text note with title, colour, label, pin
    pg.click("[data-kcopen=text]"); pg.fill("#kc-title","مصاريف الشهر"); pg.fill("#n-text","اشتراك الأدوبي\nالنت")
    pg.click('#kc [data-kmenu^="color|kc"]'); pg.click('[data-kcolor="kc|sand"]')
    pg.click('#kc [data-kmenu^="label|kc"]'); pg.fill('#kc [data-labnew="new"]',"مالي"); pg.press('#kc [data-labnew="new"]',"Enter"); pg.wait_for_timeout(100)
    pg.click("[data-kcpin]"); pg.wait_for_timeout(100)
    ok(pg.input_value("#kc-title")=="مصاريف الشهر" and "الأدوبي" in pg.input_value("#n-text"),"typing survives the menus")
    pg.click("[data-kcclose]"); pg.wait_for_timeout(1400)
    n=[v for v in notes(pg).values() if v.get("title")=="مصاريف الشهر"]
    ok(n and n[0]["color"]=="sand" and n[0]["labels"]==["مالي"] and n[0]["pinned"] is True and n[0]["text"]=="اشتراك الأدوبي\nالنت","saved: title, text, colour, label, pin")
    ok("مثبتة" in pg.inner_text("#view"),"pinned group")
    # checklist note, closed by clicking outside
    pg.click("[data-kcopen=list]"); pg.fill("#kc-title","مشتريات")
    for it in ["لبن","عيش","جبنة"]: pg.fill('[data-klnew="kc"]',it); pg.press('[data-klnew="kc"]',"Enter")
    pg.click('[data-klcb="kc|1"]'); pg.wait_for_timeout(100)
    pg.mouse.click(1050,880); pg.wait_for_timeout(1400)
    n=[v for v in notes(pg).values() if v.get("title")=="مشتريات"]
    ok(n and [i["t"] for i in n[0]["items"]]==["لبن","عيش","جبنة"] and [i["done"] for i in n[0]["items"]]==[False,True,False],"checklist saved by clicking outside: "+str(n and n[0].get("items")))
    nid=[k for k,v in notes(pg).items() if v.get("title")=="مشتريات"][0]
    ok("1 عنصر متعلّم" in pg.inner_text(f'.kcard[data-nid="{nid}"]'),"card shows ticked count")
    pg.click(f'.kcard[data-nid="{nid}"] [data-kcheck]>>nth=0'); pg.wait_for_timeout(1400)
    ok(notes(pg)[nid]["items"][0]["done"] is True,"tick from the card")
    pg.screenshot(path=S+"/keep2.png")
    # open in the window, edit, close with Esc
    pg.click(f'.kcard[data-nid="{nid}"] .k-title'); pg.wait_for_timeout(150)
    ok(pg.locator("#kmodal").is_visible() and pg.input_value("#km-title")=="مشتريات","card opens in the window")
    pg.fill("#km-title","مشتريات البيت"); pg.fill('[data-klnew="km"]',"زيت"); pg.press('[data-klnew="km"]',"Enter")
    pg.screenshot(path=S+"/keep2_modal.png")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(1400)
    v=notes(pg)[nid]; ok(v["title"]=="مشتريات البيت" and v["items"][-1]["t"]=="زيت" and v.get("editedAt"),"window edits saved on Esc")
    # more menu: copy, checkboxes off, area, delete
    c=pg.locator(f'.kcard[data-nid="{nid}"]'); c.hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-kmenu^="more|"]')
    ok(pg.locator(".k-menu").is_visible(),"⋮ menu"); pg.click(f'[data-kcopy="{nid}"]'); pg.wait_for_timeout(1400)
    ok(sum(1 for v in notes(pg).values() if v.get("title")=="مشتريات البيت")==2,"make a copy")
    c.hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-kmenu^="more|"]'); pg.click(f'[data-ktoggle="{nid}"]'); pg.wait_for_timeout(1400)
    v=notes(pg)[nid]; ok(not v.get("items") and "زيت" in v["text"],"checkboxes off → text")
    c.hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-kmenu^="more|"]'); pg.select_option(f'[data-karea="{nid}"]',"personal"); pg.wait_for_timeout(1400)
    ok(notes(pg)[nid]["area"]=="personal","section from the menu")
    # archive + archive page
    pg.keyboard.press("Escape"); c.hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-nresolve]'); pg.wait_for_timeout(1400)
    ok(notes(pg)[nid]["resolved"] is True,"archive")
    pg.click('.knav [data-labfilter="__arch"]'); pg.wait_for_timeout(150)
    ok(pg.locator(f'.kcard[data-nid="{nid}"]').count()==1 and pg.locator("#kc").count()==0,"archive page")
    pg.locator(f'.kcard[data-nid="{nid}"]').hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-nreopen]'); pg.wait_for_timeout(1400)
    ok(notes(pg)[nid]["resolved"] is False,"unarchive")
    pg.click('.knav [data-labfilter=""]'); pg.wait_for_timeout(150)
    # make it a task
    pg.locator(f'.kcard[data-nid="{nid}"]').hover(); pg.click(f'.kcard[data-nid="{nid}"] [data-ntask]'); pg.wait_for_timeout(150)
    ok(pg.locator("#overlay").is_visible() and "مشتريات البيت" in pg.input_value("#f-title"),"اعملها تاسك uses the title"); pg.click("#ed-cancel")
    pg.evaluate("document.documentElement.dataset.theme='dark'"); pg.wait_for_timeout(100); pg.screenshot(path=S+"/keep2_dark.png")
    pg.click('.kcard .k-title>>nth=0'); pg.wait_for_timeout(150); pg.screenshot(path=S+"/keep2_modal_dark.png")
with page(390,844) as pg:
    pg.tab("notes"); pg.evaluate("for(let i=0;i<5;i++)notesCol.doc('m'+i).set({text:'نوت رقم '+i+(i%2?'\\nسطر تاني\\nوسطر تالت':''),color:['','sand','mint','','fog'][i],area:'',review:false,resolved:false,by:'malek',d:today(),createdAt:Date.now()-i*1000})"); pg.wait_for_timeout(400)
    pg.click("[data-klayout]"); pg.wait_for_timeout(200)
    ok(pg.locator("[data-kgrid=rest] .kcol").count()==2,"phone grid: 2 columns")
    pg.screenshot(path=S+"/keep2_m.png")
done()
