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
# 25 Dec, six-section review: the month arrows belong to the month's grid, names are read whole on a phone, days are finger size there
from playwright.sync_api import Browser
_new=Browser.new_context; Browser.new_context=lambda self,**k:_new(self,**{**k,"has_touch":True,"is_mobile":True})
with page(390,844) as pg:
    pg.wait_for_timeout(500); pg.evaluate("()=>{hbOn=true;routineItems=[{id:'a',t:'رياضة'},{id:'b',t:'قراءة عشر صفحات من الكتاب قبل النوم'}];goView('habits')}"); pg.wait_for_timeout(300)
    y=lambda s:pg.locator(s).first.bounding_box()["y"]; ok(y(".hb-today")<y(".hb-head")<y(".hb-wrap"),"today first, then the month's arrows above its grid")
    ok(pg.evaluate("[...document.querySelectorAll('.hb-nm')].every(e=>e.scrollHeight<=e.clientHeight+1&&e.scrollWidth<=e.clientWidth+1)"),"a habit's name is read whole")
    c=pg.evaluate("[...document.querySelectorAll('.hb-c')].map(e=>{const r=e.getBoundingClientRect();return Math.min(r.width,r.height)})"); ok(min(c)>=44,f"a day is finger size {min(c)}")
    con=pg.evaluate("""()=>{const v=c=>{c=c.match(/[\\d.]+/g).slice(0,3).map(x=>x/255);if(/srgb/.test(c))c=c.map(x=>x*255);c=c.map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4);return .2126*c[0]+.7152*c[1]+.0722*c[2]};
      const cv=document.createElement('canvas').getContext('2d'),rgb=s=>{cv.fillStyle=s;cv.fillRect(0,0,1,1);const d=cv.getImageData(0,0,1,1).data;return `${d[0]},${d[1]},${d[2]}`},e=document.querySelector('.hb-c:not([disabled]):not([data-today])')||document.querySelector('.hb-c'),a=v(rgb(getComputedStyle(e).borderTopColor)),b=v(rgb(getComputedStyle(document.querySelector('.hb-wrap')).backgroundColor));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}"""); ok(con>=3,f"a day that passed unmarked can be seen {con:.1f}")
    ok("آخر 7 أيام" in pg.inner_text(".hb-today"),"says what the dots are")
    pg.evaluate("()=>{routineItems=[];goView('habits')}"); pg.click("#view [data-goto='settings']"); pg.wait_for_timeout(200); ok(pg.evaluate("view")=="settings","no habits yet: a button to where they are added")
done()
