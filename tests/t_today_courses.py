from harness import *
# 26 Nov: Today one list, lessons inside the course, projects closed, «تبع مشروع», day menu, right click, wide titles, side panel.
SEED="""async()=>{const T=today();
  await write("tn_w",{title:"شغل اختبار",area:"work",kind:"",pri:"blue",client:"",status:"open",planDate:T,createdAt:Date.now(),doneAt:null,doneDate:null},true);
  await write("tn_p",{title:"شخصي اختبار",area:"personal",kind:"",pri:"blue",client:"",status:"open",planDate:T,createdAt:Date.now(),doneAt:null,doneDate:null},true);
  await write("tn_les",{title:"درس سايب",area:"study",kind:"",pri:"blue",client:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null,lessonOf:"xx",lesson:"a|b"},true);
  await write("tn_pj",{title:"مشروع اختبار",area:"side",kind:"",pri:"blue",client:"",status:"open",planDate:"",long:true,createdAt:Date.now(),doneAt:null,doneDate:null},true);
  await write("tn_s1",{title:"خطوة 1",area:"side",kind:"",pri:"blue",client:"",status:"open",planDate:"",parentId:"tn_pj",createdAt:Date.now(),doneAt:null,doneDate:null},true);
  await write("tn_lone",{title:"تاسك سايب في الجانبية وعنوانه طويل جداً عشان نشوف إنه بيتلف على أكتر من سطر في اللوحة اللي في الجنب ومش بيتقص",area:"side",kind:"",pri:"blue",client:"",status:"open",planDate:"",createdAt:Date.now(),doneAt:null,doneDate:null},true);
  render()}"""
with page(1440,900,"light") as pg:
    pg.evaluate(SEED); pg.tab("today"); pg.wait_for_timeout(200)
    v=pg.inner_text("#view")
    ok("شغل اختبار" in v and "شخصي اختبار" in v,"both today tasks shown")
    ok(pg.evaluate("""()=>{const s=[...document.querySelectorAll('#view .section')].find(x=>x.innerText.includes('شخصي اختبار'));return !!s&&s.innerText.includes('شغل اختبار')}"""),"M1: personal and work tasks in the same Today list")
    pg.tab("all"); pg.evaluate("document.querySelectorAll('[data-more][aria-expanded=false]').forEach(b=>b.click())"); pg.wait_for_timeout(200); v=pg.inner_text("#view")
    ok("درس سايب" not in v,"M2: unplanned lesson task is not a loose task in كل التسكات")
    pg.tab("area:side"); pg.evaluate("document.querySelectorAll('[data-more][aria-expanded=false]').forEach(b=>b.click())"); pg.wait_for_timeout(200)
    ok(pg.evaluate("""()=>{const r=[...document.querySelectorAll('#view .task')].find(x=>x.innerText.includes('مشروع اختبار'));return !!r&&r.classList.contains('long-line')&&!!r.querySelector('[data-nav="project:tn_pj"]')&&!r.querySelector('.sub')}"""),"M6c: project is one closed line with a link to its page")
    pg.tab("proj"); pg.wait_for_timeout(150)
    ok(pg.evaluate("""()=>{const b=document.querySelector('[data-fold="pjo:tn_pj"]');return !!b&&b.getAttribute('aria-expanded')==='false'}"""),"M5: project starts closed")
    ok(pg.evaluate("""()=>!!document.querySelector('[data-fold="pjo:learn"]')"""),"M6a: courses and books in one closed group")
    pg.click('[data-fold="pjo:tn_pj"]'); pg.wait_for_timeout(150)
    ok("خطوة 1" in pg.inner_text("#view"),"tapping a project opens it")
    # task details: day menu, title wraps, «تبع مشروع»
    pg.tab("all"); pg.evaluate("openEditor(tasks.find(x=>x.id==='tn_lone'))"); pg.wait_for_timeout(250)
    ok(pg.evaluate("document.querySelector('#f-title').tagName")=="TEXTAREA" and pg.evaluate("document.querySelector('#f-title').scrollHeight>document.querySelector('#f-title').clientHeight+2")==False and pg.evaluate("document.querySelector('#f-title').clientHeight")>40,"long title wraps on more than one line")
    ok("اتضاف يوم" in pg.inner_text("#ed-made"),"«اتضاف يوم ...» instead of «اتعمل»")
    pg.click("#ed-today"); pg.wait_for_timeout(150)
    tom=pg.evaluate("plusDays(1)")
    ok(pg.evaluate("!!document.querySelector('[data-setdayin]')")and not pg.evaluate(f"!!document.querySelector('[data-setday=\"tn_lone|{tom}\"]')"),"M7: day menu has يوم تاني and no tomorrow shortcut")
    pg.screenshot(path=S+"/nov26_daymenu.png")
    pg.fill("[data-setdayin]",tom); pg.wait_for_timeout(500)
    ok(pg.evaluate("tasks.find(x=>x.id==='tn_lone').planDate")==tom,"picking another day sets planDate")
    pg.evaluate("edFlush()"); pg.wait_for_timeout(500)
    ok(pg.evaluate("tasks.find(x=>x.id==='tn_lone').planDate")==tom,"auto-save does not undo the day")
    ok(pg.is_visible("#proj-field"),"M3: «تبع مشروع» shows for a side task")
    pg.select_option("#f-proj","tn_pj"); pg.wait_for_timeout(700)
    ok(pg.evaluate("tasks.find(x=>x.id==='tn_lone').parentId")=="tn_pj","picking a project makes the task its step")
    pg.screenshot(path=S+"/nov26_detail.png")
    pg.evaluate("closeEditor()"); pg.wait_for_timeout(200)
    # right click opens the row menu with delete
    pg.tab("today"); pg.wait_for_timeout(150)
    r=pg.locator("#view .task",has_text="شغل اختبار").first
    r.click(button="right"); pg.wait_for_timeout(200)
    ok(pg.evaluate("!!document.querySelector('.pop [data-rowdel=\"tn_w\"]')"),"right click opens the quick menu with «امسح»")
    pg.click('.pop [data-rowdel="tn_w"]'); pg.wait_for_timeout(700)
    ok(not pg.evaluate("tasks.some(x=>x.id==='tn_w')"),"delete from the menu (goes to المحذوفات, with رجوع)")
    # side panel: grip, hide, show
    ok(pg.evaluate("document.body.classList.contains('dock-on')") and pg.is_visible("#dk-grip"),"side panel has a resize edge")
    w0=pg.evaluate("document.querySelector('#dock-empty').getBoundingClientRect().width")
    bb=pg.locator("#dk-grip").bounding_box(); pg.mouse.move(bb["x"]+5,400); pg.mouse.down(); pg.mouse.move(bb["x"]+125,400,steps=5); pg.mouse.up(); pg.wait_for_timeout(150)
    w1=pg.evaluate("document.querySelector('#dock-empty').getBoundingClientRect().width")
    ok(w1>w0+80,f"dragging the edge widens the panel {w0}->{w1}")
    pg.click("[data-dkhide]"); pg.wait_for_timeout(200)
    ok(not pg.evaluate("document.body.classList.contains('dock-on')") and pg.is_visible("#dk-show"),"«اخفي» hides the panel, «اللوحة» shows")
    pg.click("#dk-show"); pg.wait_for_timeout(200)
    ok(pg.evaluate("document.body.classList.contains('dock-on')"),"«اللوحة» brings it back")
    pg.screenshot(path=S+"/nov26_today.png")
done()
