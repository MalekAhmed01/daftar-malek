from harness import *
with page(1100,900) as pg:
    pg.context.grant_permissions(["clipboard-read","clipboard-write"])
    ok(pg.locator('#side [data-nav="team"]').count()==0,"no team yet: not in the side list")
    pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(100)
    ok(pg.locator("#who-field").is_hidden(),"no team: no «مع مين»"); pg.click("#ed-close")
    pg.tab("clients"); pg.click('.tm-hint [data-nav="team"]'); pg.wait_for_timeout(150)
    pg.fill("#tm-new-name","أحمد"); pg.fill("#tm-new-sheet","https://docs.google.com/spreadsheets/d/abc/edit"); pg.click("#tm-new button[type=submit]"); pg.wait_for_timeout(300)
    pg.click("[data-tmnew]"); pg.fill("#tm-new-name","كريم"); pg.click("#tm-new button[type=submit]"); pg.wait_for_timeout(1400)
    tm=pg.gh.load_json("config")["team"]["people"]
    ok([p["name"] for p in tm]==["أحمد","كريم"] and tm[0]["sheet"].endswith("/edit"),"people saved: "+str(tm))
    ok(pg.locator('#side [data-nav="team"]').count()==1,"«الفريق» in the side list")
    mo=tm[0]["id"]
    # assign from the task window
    pg.evaluate("openEditor(tasks.find(t=>t.id==='d1018-3'))"); pg.wait_for_timeout(100)
    (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); ok(pg.locator("#who-field").is_visible(),"«مع مين» shows"); pg.select_option("#f-who",mo); pg.click("#ed-close"); pg.wait_for_timeout(1400)
    ok(pg.gh.load_json("tasks")["d1018-3"].get("assignee")==mo,"assigned")
    pg.tab("today"); ok("مع أحمد" in pg.inner_text("#view"),"row says «مع أحمد»")
    # quick add on the card
    pg.tab("team"); pg.fill(f'[data-tmadd="{mo}"] input',"ريل تجريبي 12"); pg.press(f'[data-tmadd="{mo}"] input',"Enter"); pg.wait_for_timeout(1400)
    t=[x for x in pg.gh.load_json("tasks").values() if x["title"]=="ريل تجريبي 12"]
    ok(t and t[0]["assignee"]==mo and t[0]["area"]=="work","card adds a video for him")
    v=pg.inner_text("#view"); ok("فيديو المقابلة التجريبي" in v and "ريل تجريبي 12" in v and "2 مفتوح" in v,"card lists his open videos")
    pg.click(f'[data-tmcopy="{mo}"]'); pg.wait_for_timeout(300)
    clip=pg.evaluate("navigator.clipboard.readText()"); rows=clip.split("\n")
    ok(len(rows)==2 and all(len(r.split("\t"))==13 for r in rows) and rows[0].split("\t")[0]=="فيديو المقابلة التجريبي" and rows[0].split("\t")[9]=="In Progress","copied rows in the sheet's 13 columns")
    pg.screenshot(path=S+"/team.png",full_page=True)
    # edit, then remove
    hz=tm[1]["id"]; pg.click(f'[data-tmedit="{hz}"]'); pg.fill(f"#tm-name-{hz}","كريم م"); pg.click(f'[data-tmsave="{hz}"] button[type=submit]'); pg.wait_for_timeout(1400)
    ok(pg.gh.load_json("config")["team"]["people"][1]["name"]=="كريم م","rename")
    pg.click(f'[data-tmedit="{mo}"]'); pg.click(f'[data-tmdel="{mo}"]'); pg.click(f'[data-tmdel="{mo}"]'); pg.wait_for_timeout(1600)
    ok(len(pg.gh.load_json("config")["team"]["people"])==1 and pg.gh.load_json("tasks")["d1018-3"].get("assignee")=="","remove: his tasks stay, unassigned")
with page(390,844) as pg:
    pg.evaluate("db.collection('config').doc('team').set({people:[{id:'p1',name:'أحمد',sheet:'https://x'}]})"); pg.wait_for_timeout(300)
    pg.evaluate("write('d1018-3',{assignee:'p1'})"); pg.wait_for_timeout(200); pg.tab("team"); pg.wait_for_timeout(150)
    pg.screenshot(path=S+"/team_m.png")
done()
