import testclock  # today() in Cairo, see testclock.py
from harness import *
import datetime
T=testclock.today(); Y=(T-datetime.timedelta(days=1)).isoformat()
with page() as pg:
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(200)
    pg.evaluate("()=>{const t=tasks.find(x=>x.id==='d1018-3');const d=new Date();d.setHours(2,10,0,0);write(t.id,{doneAt:d.getTime()})}"); pg.wait_for_timeout(200)
    pg.tab("week"); t=pg.inner_text("#view")
    ok("اللي خلص" in t and "آخر اللي خلص" not in t and pg.locator(".dnav").count()==1,"one day view in week")
    ok(pg.inner_text(".dlab").startswith("النهارده") and pg.locator('[data-dday="1"][disabled]').count()==1,"starts on today, can't go forward")
    ok(pg.locator("[data-nday]").count()==1,"after-midnight task offers 'count on yesterday'")
    pg.locator(".dnav").scroll_into_view_if_needed(); pg.screenshot(path=S+"/days.png")
    pg.click("[data-nday]"); pg.wait_for_timeout(1400)
    ok(pg.gh.load_json("tasks")["d1018-3"]["doneDate"]==Y,"moved to yesterday")
    ok("فيديو المقابلة التجريبي" not in pg.inner_text("#view"),"gone from today's list")
    pg.click('[data-dday="-1"]'); pg.wait_for_timeout(100)
    ok(pg.inner_text(".dlab").startswith("امبارح") and "فيديو المقابلة التجريبي" in pg.inner_text("#view") and "رجّعه" in pg.inner_text("#view"),"shows on yesterday with undo")
    n=pg.locator("#view .section:last-of-type .task").count(); print("yesterday items",n)
    for _ in range(3): pg.click('[data-dday="-1"]'); pg.wait_for_timeout(50)
    print(pg.inner_text(".dlab"))
    pg.click('[data-dday="0"]'); pg.wait_for_timeout(50); ok(pg.inner_text(".dlab").startswith("النهارده"),"label jumps back to today")
done()
