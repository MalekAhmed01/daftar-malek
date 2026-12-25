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
# an English name starts where the Arabic ones do, beside its box, and a long one is cut at its end
NAMES="""()=>[...document.querySelectorAll('.hb-nm,tbody th.hb-n')].map(e=>{const r=document.createRange();r.selectNodeContents(e);const t=r.getBoundingClientRect(),b=e.getBoundingClientRect(),p=parseFloat(getComputedStyle(e).paddingRight);
  return {t:e.textContent,cut:t.width>b.width-2*p+1,right:Math.round(b.right-p-t.right),left:Math.round(t.left-b.left-p),en:/^[A-Z]/.test(e.textContent)}})"""
for w in (1280,390):
    with page(w,844) as pg:
        pg.wait_for_timeout(500); pg.evaluate("()=>{hbOn=true;routineItems=[{id:'a',t:'رياضة'},{id:'b',t:'English practice'},{id:'c',t:'Read ten pages of the English book before going to sleep, then write one line about them'}];goView('habits')}"); pg.wait_for_timeout(300)
        N=pg.evaluate(NAMES); ok(len(N)==7 and all(abs(n["right"])<=2 for n in N if not n["cut"]),f"{w}: every name starts at the right {N}")
        ok(any(n["cut"] for n in N) and all(abs(n["left"])<=2 for n in N if n["cut"]),f"{w}: a long English name shows its start {[n for n in N if n['cut']]}")
        if w==390: ok(pg.evaluate("(()=>{const w=document.querySelector('.hb-wrap'),R=()=>[...w.querySelectorAll('tbody th.hb-n')].map(e=>Math.round(w.getBoundingClientRect().right-e.getBoundingClientRect().right));w.scrollLeft=0;const a=R();w.scrollLeft=-1e4;return [...a,...R()].every(x=>Math.abs(x)<=2)})()"),"390: the names column stays at the right while the days scroll, English names too")
done()
