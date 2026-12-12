from harness import *
# the «التسكات» view shows only the first 6 rows of a long area list; open every «عرض N كمان» so the row under test is on the page
def more(pg):
    while pg.locator('[data-more][aria-expanded="false"]').count(): pg.locator('[data-more][aria-expanded="false"]').first.click(); pg.wait_for_timeout(100)
with page(1000,900) as pg:
    # 1. meeting time: the AM the browser box starts on, when that hour already passed today
    r=pg.evaluate("""()=>{const real=Date.now;Date.now=()=>new Date(2026,9,23,11,41).getTime();
      const out=[pmFix("2026-10-23","01:39"),pmFix("2026-10-23","13:39"),pmFix("2026-10-23","11:50"),pmFix("2026-10-24","01:39"),pmFix("2026-10-23","00:30")];Date.now=real;return out}""")
    ok(r==["13:39","13:39","11:50","01:39","00:30"],"past AM time becomes PM, the rest stay: "+str(r))
    # the real flow: quick box, no time written, time box picked on an hour that already passed
    pg.tab("today")
    pg.evaluate("window._realNow=Date.now;Date.now=()=>new Date(2026,9,23,11,41).getTime()")
    pg.fill("#qa-title","ميتنج أكمي"); pg.wait_for_timeout(150)
    pg.fill("#qm-date","2026-10-23"); pg.dispatch_event("#qm-date","input")
    pg.fill("#qm-time","01:39"); pg.dispatch_event("#qm-time","input"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(1400)
    m=[x for x in pg.gh.load_json("meetings").values() if x["title"]=="ميتنج أكمي"]
    ok(m and m[0]["time"]=="13:39","saved as afternoon: "+str(m))
    pg.evaluate("render()"); ok("ميتنج أكمي" in pg.inner_text("#view"),"meeting shows in today")
    pg.evaluate("Date.now=window._realNow")
    # 2. a done subtask shows in «خلص النهارده»
    sid=pg.evaluate("""(()=>{const p=tasks.find(t=>!t.parentId&&t.status==="open"&&subsOf(t.id).filter(s=>s.status==="open").length>=2);
      const s=subsOf(p.id).find(s=>s.status==="open");return s.id})()""")
    title=pg.evaluate(f"tasks.find(t=>t.id==='{sid}').title")
    pg.evaluate(f"toggleTask(tasks.find(t=>t.id==='{sid}'))"); pg.wait_for_timeout(400); pg.tab("today")
    dsec=pg.locator('[data-fold="t:done"]')
    if dsec.get_attribute("aria-expanded")=="false": dsec.click(); pg.wait_for_timeout(150)
    sec=pg.locator(".section",has=dsec).inner_text()
    ok(title in sec and "↳" in sec,"done subtask listed with its parent")
    # 3. course lessons without chapters
    pg.tab("all"); pg.evaluate("openEditor(null)"); pg.fill("#f-title","كورس جافاسكريبت"); pg.select_option("#f-area","study"); pg.dispatch_event("#f-area","change"); pg.check("#f-course"); pg.click("#overlay button[type=submit]"); pg.wait_for_timeout(300); more(pg)
    id=[x["id"] for x in pg.evaluate("tasks") if x["title"]=="كورس جافاسكريبت"][0]
    pg.click(f'[data-expand="c:{id}"]'); pg.wait_for_timeout(100)
    pg.fill(f"#chles-{id}","#1 Intro\n#2 To do list"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    pg.fill(f"#chles-{id}","#3 To do list"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    pg.fill(f"#chles-{id}","2"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    c=pg.evaluate(f"tasks.find(t=>t.id==='{id}').course")
    ok(len(c["chapters"])==1 and c["chapters"][0]["t"]=="" and [l["t"] for l in c["chapters"][0]["lessons"]]==["#1 Intro","#2 To do list","#3 To do list","درس 4","درس 5"],"no chapter name: lessons go to one group "+str([l["t"] for l in c["chapters"][0]["lessons"]]))
    ok("الدروس" in pg.inner_text(".c-ch") and pg.locator(".c-l").count()==5,"shows as «الدروس»")
    pg.fill(f"#chname2-{id}","مشاريع"); pg.fill(f"#chles-{id}","Project 1"); pg.click(f'[data-chadd2="{id}"] button'); pg.wait_for_timeout(200)
    ok(len(pg.evaluate(f"tasks.find(t=>t.id==='{id}').course.chapters"))==2,"a named chapter still works")
    pg.locator(".course2").first.scroll_into_view_if_needed(); pg.screenshot(path=S+"/course_flat.png")
    # 4. goals: own name, linked to what it counts
    pg.tab("settings"); pg.evaluate("goals=[];render()"); pg.click("[data-goaladd]"); pg.wait_for_timeout(300)
    ok(pg.evaluate("document.activeElement.dataset.goalname")=="0","new goal: the name box gets focus")
    pg.fill('[data-goalname="0"]',"كورس السايبر"); pg.press('[data-goalname="0"]',"Tab"); pg.wait_for_timeout(200)
    pg.select_option('[data-goalon="0"]',"kind:study:cyber"); pg.wait_for_timeout(1500)
    g=pg.gh.load_json("config")["goals"]["items"]
    ok(g[0]["name"]=="كورس السايبر" and g[0]["on"]=="kind:study:cyber","saved name + link: "+str(g))
    pg.locator("#goals-set").scroll_into_view_if_needed(); pg.screenshot(path=S+"/goals_name.png")
    pg.tab("today"); ok("كورس السايبر" in pg.inner_text(".goal-pills"),"today shows the name he wrote")
    pg.tab("focus"); ok("كورس السايبر" in pg.inner_text("#view"),"focus shows it too")
done()
