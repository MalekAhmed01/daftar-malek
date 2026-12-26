# 26 Dec: a page of charts from the notebook's own data (#56): totals, done per week, focus by area, habits, money by month.
from harness import *

SEED = """()=>{const d=n=>plusDays(-n);
  tasks=[...Array(5)].map((_,i)=>({id:'an'+i,title:'t'+i,area:'work',status:'done',doneDate:d(i)}))
    .concat([{id:'old',title:'old',area:'work',status:'done',doneDate:d(45)}]);
  sessions=[{id:'a',area:'work',min:90,date:d(1)},{id:'b',area:'study',min:30,date:d(2)},{id:'c',area:'work',min:600,date:d(45)}];
  routineItems=[{id:'x',t:'رياضة'}];routineDays={[d(0)]:{done:{x:true}},[d(1)]:{done:{x:true}}};
  mnyOn=false;render()}"""

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(390, 844, **kw) as pg:
        pg.evaluate("goView('analytics')")
        ok(pg.evaluate("view") == "analytics" and "التحليلات" in pg.inner_text("#view-title"), "the page opens under its name")
        ok(until(pg, "location.hash==='#/analytics'"), "it has its own address")
        pg.evaluate(SEED)
        stat = lambda k: pg.inner_text(f"#view [data-an='{k}'] b")
        ok(stat("done") == "5", f"tasks done counts the last 30 days only: {stat('done')}")
        ok(stat("focus") == "2", f"focus hours: {stat('focus')}")
        ok(pg.locator("#view .an-week").count() == 4, "done tasks are drawn week by week")
        ok("1.5" in pg.inner_text("#view [data-an='areas']"), "focus is split by area")
        ok("2 من 14" in pg.inner_text("#view [data-an='habits']"), "each habit says how many of the last 14 days")
        ok(pg.locator("#view [data-an='money']").count() == 0, "no money card while the money page is off")
        pg.evaluate("""()=>{mnyOn=true;arrived.moneymonths=true;mnyM={[today().slice(0,7)]:{jobs:[{id:'j',price:900,paid:700}],exp:[{id:'e',amount:200,done:true}]}};render()}""")
        card = pg.inner_text("#view [data-an='money']")
        ok("700" in card and "200" in card, "money paid in and out, by month")
        pg.evaluate("tasks=[];sessions=[];routineDays={};render()")
        ok("لا يوجد" in pg.inner_text("#view [data-an='weeks']"), "an empty chart says so")
        pg.evaluate("delete arrived.focus;render()")
        ok("التحميل" in pg.inner_text("#view [data-an='areas']"), "data that has not arrived is not called empty")
        ok(pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), "no sideways scroll on a phone")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
done()
