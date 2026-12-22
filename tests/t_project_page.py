from harness import *
with page(1100,900) as pg:
    pg.evaluate("""write('tc9',{title:'كورس افتر',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,
      course:{chapters:[{id:'c1',t:'',lessons:[1,2,3,4,5,6].map(n=>({id:'l'+n,t:'درس '+n,done:n<2,doneDate:null}))}]}},true)""")
    pg.evaluate("write('tb9',{title:'كتاب',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,book:{total:200,page:20,author:'',log:[]}},true)")
    pg.wait_for_timeout(300); pg.tab("proj"); pg.wait_for_timeout(200)
    pid=pg.evaluate("projItems().find(t=>!t.course&&!t.book&&subsOf(t.id).some(s=>s.status!=='done')).id")
    blk=pg.locator(".pj-blk",has=pg.locator(f'[data-fold="pjo:{pid}"]'))
    ok(blk.locator(".task").count()==0,"26 Nov (M5): projects start closed")
    pg.click(f'[data-fold="pjo:{pid}"]'); pg.click('[data-fold="pjo:learn"]'); pg.wait_for_timeout(150)
    for i in ["tc9","tb9"]: pg.click(f'[data-fold="pjo:{i}"]'); pg.wait_for_timeout(120)
    ok(blk.locator(".task").count()>=1,"project steps show after opening it")
    ok(pg.locator('.pj-blk [data-les^="tc9|"]').count()==4 and "كمان 1" in pg.inner_text("#view"),"course: next 4 lessons + more link")
    ok(pg.locator('.pj-blk [data-bklog="tb9"]').count()==1,"book: log pages right there")
    pg.screenshot(path=S+"/projpage.png",full_page=True)
    # add a step from the page
    blk.locator("[data-addsub] input").fill("خطوة من الصفحة"); blk.locator("[data-addsub] input").press("Enter"); pg.wait_for_timeout(300)
    ok("خطوة من الصفحة" in blk.inner_text(),"add a step from the projects page")
    # tick a lesson from the page
    pg.click('.pj-blk [data-les="tc9|c1|l2"]'); pg.wait_for_timeout(300)
    ok(pg.evaluate("tasks.find(t=>t.id==='tc9').course.chapters[0].lessons[1].done") is True,"tick a lesson from the page")
    # log pages from the page
    pg.fill("#bk-page-tb9","35"); pg.click('[data-bklog="tb9"] button[type=submit]'); pg.wait_for_timeout(300)
    ok(pg.evaluate("tasks.find(t=>t.id==='tb9').book.page")==35,"log pages from the page")
    # fold one, it stays folded
    pg.click(f'[data-fold="pjo:{pid}"]'); pg.wait_for_timeout(100); pg.tab("today"); pg.tab("proj")
    ok(pg.locator(".pj-blk",has=pg.locator(f'[data-fold="pjo:{pid}"]')).locator(".task").count()==0,"a folded project stays folded")
    pg.click('.pj-go>>nth=0'); pg.wait_for_timeout(150); ok(pg.evaluate("view")=="project","«افتح ›» still opens the project page")
with page(390,844) as pg:
    pg.tab("proj"); pg.wait_for_timeout(200); pg.screenshot(path=S+"/projpage_m.png")
done()
