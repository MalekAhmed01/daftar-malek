# 25 Dec (#56): the weekly review also looks at the last 30 days: the day you finish most, the section left untouched,
# and finished tasks on routine days against other days (two kinds of data joined by date).
from harness import *
import datetime
T=testclock.today(); day=lambda n:(T-datetime.timedelta(days=n)).isoformat()
def seed(pg,n):
    pg.wait_for_timeout(500)
    pg.evaluate("Promise.all(tasks.map(t=>col.doc(t.id).delete()))"); pg.wait_for_timeout(1200)
    pg.evaluate("Promise.all(Object.keys(routineDays).map(d=>routCol.doc(d).delete()))"); pg.wait_for_timeout(1200)
    pg.evaluate("""async([days,good])=>{routineItems=[{id:'a',t:'رياضة'}];
      for(let i=0;i<days.length;i++){const d=days[i],on=i<good;await routCol.doc(d).set({d,done:{a:on}});
        for(let k=0;k<(on?3:1);k++)await col.doc('x'+i+'_'+k).set({title:'t',area:'work',status:'done',doneDate:d,doneAt:1,createdAt:1})}}""",[[day(i) for i in range(1,n+1)],n//2])
    pg.wait_for_timeout(2500); pg.evaluate("()=>{routineItems=[{id:'a',t:'رياضة'}];goView('analytics');anTab='month';render()}"); pg.wait_for_timeout(500)
with page(400,850) as pg:
    seed(pg,10)
    txt=pg.inner_text("#view [data-an='insights']")
    ok("آخر 30 يومًا" in txt,"looks at 30 days")
    ok("3" in txt and "1" in txt and "أيام الروتين" in txt,"routine days against the others: "+txt)
    ok("أكثر يوم" in txt,"the day you finish most")
    ok("لا يعني" in txt,"says a link is not a cause")
    ok(pg.evaluate("document.documentElement.scrollWidth<=401"),"nothing wider than the phone")
with page(400,850) as pg:
    seed(pg,2)
    ok("أيام الروتين" not in pg.inner_text("#view"),"too few days: no comparison drawn from them")
done()
