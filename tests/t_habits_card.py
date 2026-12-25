# 25 Dec: habits start with today (big rows, a phone can use them), and a streak no longer restarts on the 1st of the month.
from harness import *
import datetime
T=testclock.today()
day=lambda n:(T-datetime.timedelta(days=n)).isoformat()
ITEMS="[{id:'a',t:'رياضة'},{id:'b',t:'قراءة قبل النوم بعنوان طويل جدًا جدًا جدًا'}]"
def open_habits(pg,back=120):
    pg.evaluate("async([ds])=>{await Promise.all(ds.map(d=>routCol.doc(d).set({d,done:{a:true}})))}",[[day(i) for i in range(1,back+1)]]); pg.wait_for_timeout(2500)
    pg.evaluate("()=>{hbOn=true;routineItems=%s;goView('habits')}"%ITEMS); pg.wait_for_timeout(400)
row=lambda pg,i:pg.locator(f'.hb-today [data-hbt^="{i}|"]')
with page(400,850) as pg:
    pg.wait_for_timeout(500); open_habits(pg)
    ok(pg.locator(".hb-today [data-hbt]").count()==2,"today's habits, one row each")
    b=row(pg,"a").bounding_box(); ok(b["height"]>=44 and b["width"]>=300,"a row is easy to press: "+str(b))
    ok("120 يوم" in row(pg,"a").inner_text(),"the streak runs across months, and an unmarked today does not break it: "+row(pg,"a").inner_text())
    row(pg,"a").click(); pg.wait_for_timeout(400)
    ok(row(pg,"a").get_attribute("aria-pressed")=="true" and "121 يوم" in row(pg,"a").inner_text(),"press marks today")
    ok(pg.evaluate("!!routineDays[today()].done.a"),"saved with the routine")
    ok(pg.locator(".hb-today .hb-dots").first.locator("i").count()==7,"the last seven days at a glance")
    pg.click(".hb-today [data-hbday='1']"); pg.wait_for_timeout(200)
    ok(row(pg,"b").get_attribute("data-hbt")==f"b|{day(1)}","yesterday can be filled in")
    row(pg,"b").click(); pg.wait_for_timeout(400); ok(pg.evaluate("d=>!!routineDays[d].done.b",day(1)),"and it is saved on yesterday")
    ok(pg.evaluate("document.documentElement.scrollWidth<=401"),"nothing wider than the phone")
    pg.evaluate("goView('today')"); pg.evaluate("goView('habits')"); pg.wait_for_timeout(300); ok(row(pg,"b").get_attribute("data-hbt")==f"b|{day(0)}","coming back to the page shows today again")
    ok(pg.locator("table.hb-t tbody tr").first.locator("td.hb-s").nth(2).inner_text().startswith("121"),"the grid shows the same streak")
    pg.click('[data-hbm="-1"]'); pg.wait_for_timeout(300); ok(pg.locator(".hb-today").count()==0,"an older month is the grid only")
done()
