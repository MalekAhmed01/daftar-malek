from harness import *
with page(1100,900) as pg:
    pg.evaluate("""write('tpm1',{title:'مشروع تجريبي',area:'side',kind:'',pri:'blue',client:'عميل س',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,long:true},true)""")
    pg.evaluate("""write('tpm1-a',{title:'خطوة ١',area:'side',kind:'',pri:'blue',client:'عميل س',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,parentId:'tpm1'},true)""")
    pg.evaluate("""write('tpm1-b',{title:'خطوة ٢',area:'side',kind:'',pri:'blue',client:'عميل س',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null,parentId:'tpm1'},true)""")
    pg.wait_for_timeout(300)
    pg.evaluate("goView('project:tpm1')"); pg.wait_for_timeout(200)
    ok("حدد هدف وديدلاين" in pg.inner_text("#view"),"header offers goal + deadline")
    # set goal + deadline
    pg.click('[data-pjmeta="open"]'); pg.wait_for_timeout(100)
    pg.fill("#pjm-goal","تسليم الموقع"); pg.fill("#pjm-date","2099-01-01")
    pg.click('#pjm-form button[type=submit]'); pg.wait_for_timeout(300)
    pr=pg.evaluate("tasks.find(t=>t.id==='tpm1').project")
    ok(pr and pr["goal"]=="تسليم الموقع" and pr["targetDate"]=="2099-01-01","goal + deadline saved on the task")
    ok("تسليم الموقع" in pg.inner_text("#view") and "1 يناير" in pg.inner_text("#view"),"goal and deadline shown")
    # waiting
    pg.once("dialog",lambda d:d.accept("عميل س"))
    pg.click('[data-wait="tpm1-a"]'); pg.wait_for_timeout(300)
    w=pg.evaluate("tasks.find(t=>t.id==='tpm1-a').waitingOn")
    ok(w and w["who"]=="عميل س" and w["since"],"waiting saved on the step")
    ok("مستني عميل س" in pg.inner_text("#view") and "1 مستنيين" in pg.inner_text("#view"),"badge + header count")
    pg.screenshot(path=S+"/projmeta.png",full_page=True)
    pg.click('[data-wait="tpm1-a"]'); pg.wait_for_timeout(300)
    ok(not pg.evaluate("tasks.find(t=>t.id==='tpm1-a').waitingOn"),"waiting cleared")
    # list shows deadline
    pg.tab("proj"); pg.wait_for_timeout(200)
    ok("1 يناير" in pg.inner_text("#view"),"projects list shows the deadline")
    # nothing else broke: parent still closes only after all steps
    ok(pg.evaluate("tasks.find(t=>t.id==='tpm1').status")=="open","project still open")
done()
