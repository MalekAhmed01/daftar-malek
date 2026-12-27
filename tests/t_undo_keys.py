from harness import *
with page(390,844) as pg:
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(200)
    ok("رجوع" in pg.inner_text("#toast"),"tick shows undo")
    pg.click(".toast-undo"); pg.wait_for_timeout(200)
    ok(pg.evaluate("tasks.find(t=>t.id==='d1018-3').status")=="open","undo brings it back")
    pg.fill("#qa-title","! تسليم مهم"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(200)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="تسليم مهم"]; ok(t and t[0]["pri"]=="red","«!» makes it red")
    pg.tab("week"); pg.keyboard.press("n"); pg.wait_for_timeout(150)
    ok(pg.evaluate("view")=="analytics" and pg.evaluate("document.activeElement.id")=="cap-title","N opens the quick add sheet")   # #121: it used to jump to today's box
    pg.keyboard.press("Escape"); pg.tab("today")
    pg.evaluate("()=>meetCol.doc('mz').set({title:'ميتنج الورقة',date:today(),time:'23:50',calId:'',createdAt:1})"); pg.wait_for_timeout(200)
    pg.evaluate("document.querySelector('[data-paper]').click()"); pg.wait_for_timeout(100); ok("ميتنج الورقة" in pg.input_value("#paper-text"),"paper copy lists today's meetings")
    pg.keyboard.press("Escape")
    pg.tab("all"); pg.click('[data-edit="s04"]'); pg.click("#ed-delete"); pg.click("#ed-delete"); pg.wait_for_timeout(500)
    ok("رجوع" in pg.inner_text("#toast"),"delete shows undo"); pg.click(".toast-undo"); pg.wait_for_timeout(1500)
    ok(any(x["id"]=="s04" for x in pg.evaluate("tasks")),"undo delete restores the task")
    # FAB doesn't cover the last row
    pg.tab("today"); pg.evaluate("scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(100)
    cov=pg.evaluate("""()=>{const f=document.querySelector('#ai-fab').getBoundingClientRect();return [...document.querySelectorAll('#view button')].filter(b=>{const r=b.getBoundingClientRect();return r.bottom>f.top&&r.top<f.bottom&&r.right>f.left&&r.left<f.right&&r.top<innerHeight}).length}""")
    ok(cov==0,"✦ button covers nothing")
done()
