from harness import *
# bug tmwxcwjl5xgbb: «يوم تاني…» in the row menu used to close the menu without opening the date field
with page(1100,900) as pg:
    pg.evaluate("""(async()=>{await write('rd1',{title:'تاسك للتجربة',area:'work',kind:'',pri:'red',client:'',stage:'',due:'',notes:'',status:'open',planDate:'',createdAt:Date.now(),doneAt:null,doneDate:null},true)})()""")
    pg.wait_for_timeout(300); pg.evaluate("goView('all')"); pg.wait_for_timeout(300)
    pg.locator('.task',has_text='تاسك للتجربة').first.click(button="right"); pg.wait_for_timeout(300)
    ok("يوم تاني…" in pg.locator('[role=menuitem]').all_inner_texts(),"row menu offers يوم تاني")
    pg.click('[data-dayother]'); pg.wait_for_timeout(300)
    ok(pg.locator('.pop-date').count()==1,"يوم تاني opens the day menu with the date field")
    d=pg.evaluate("plusDays(5)")
    pg.fill('[data-setdayin]',d); pg.wait_for_timeout(500)
    ok(pg.evaluate("tasks.find(t=>t.id==='rd1').planDate")==d,"picked date saved as planDate")
    ok(pg.locator('[role=menu]').count()==0,"menu closes after picking")
    # other menu buttons still close their menu
    pg.locator('.task',has_text='تاسك للتجربة').first.click(button="right"); pg.wait_for_timeout(300)
    pg.click('[data-edit]'); pg.wait_for_timeout(400)
    ok(pg.locator('[role=menu]').count()==0,"normal menu items still close the menu")
done()
