from harness import page, ok, done
# a section with many tasks shows 6 and «عرض N كمان»; one over the limit stays whole; it closes when you leave the page
MK="""(n,area)=>{for(let i=0;i<n;i++)tasks.push({id:"tl"+area+i,title:"تاسك "+area+i,area,kind:"",pri:i%3?"blue":"red",client:"",status:"open",planDate:"",createdAt:1e12+i,doneAt:null,doneDate:null});}"""
for w,h in ((390,844),(1440,900)):
    with page(w,h) as pg:
        pg.evaluate("tasks=tasks.filter(t=>t.area!=='side'&&t.area!=='content')")
        pg.evaluate(f"({MK})(10,'side')"); pg.evaluate(f"({MK})(7,'content')")
        pg.tab("all")
        rows=lambda a:pg.evaluate(f"[...document.querySelectorAll('#view .section')].find(s=>s.querySelector('h2').textContent.includes('{a}'))?.querySelectorAll('.task').length")
        ok(rows("مشاريع جانبية")==6,f"{w}: long section shows 6, got {rows('مشاريع جانبية')}")
        ok(rows("محتوى")==7,f"{w}: a list one over the limit stays whole, got {rows('محتوى')}")
        # the other sections hold whatever the fixtures have, so look only at the two sections this test fills
        sec=lambda a:pg.locator('#view .section',has=pg.locator('h2',has_text=a))
        more=lambda:sec("مشاريع جانبية").locator('[data-more]')
        btn=more(); n=btn.count()+sec("محتوى").locator('[data-more]').count(); ok(btn.count()==1 and n==1,"one more-button in the two sections, got %d"%n)
        ok("4 كمان" in btn.first.inner_text(),"label says 4 more: "+btn.first.inner_text())
        btn.first.click(); pg.wait_for_timeout(200)
        ok(rows("مشاريع جانبية")==10,f"{w}: tapping shows all 10, got {rows('مشاريع جانبية')}")
        ok(more().first.inner_text().strip()=="أقل","button now says أقل")
        pg.screenshot(path=f"longlists_{w}.png")
        more().first.click(); pg.wait_for_timeout(200)
        ok(rows("مشاريع جانبية")==6,"أقل folds back to 6")
        more().first.click(); pg.wait_for_timeout(100)
        pg.tab("today"); pg.tab("all")
        ok(rows("مشاريع جانبية")==6,"closes after leaving the page")
        pg.tab("area:side"); pg.wait_for_timeout(150)
        ok(pg.evaluate("document.querySelectorAll('#view .section .task').length")==6,"area page also shows 6")
done()
