import testclock  # today() in Cairo, see testclock.py
from harness import *
import datetime
T=testclock.today(); Y=(T-datetime.timedelta(days=1)).isoformat()
with page(1000,800) as pg:
    pg.evaluate("openEditor(tasks.find(x=>x.id==='d1018-3'))"); pg.wait_for_timeout(150)
    ok(pg.locator("#done-field").is_hidden(),"open task: no done date field")
    pg.click("#ed-close")
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(300)
    pg.evaluate("openEditor(tasks.find(x=>x.id==='d1018-3'))"); pg.wait_for_timeout(150); (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); 
    ok(pg.locator("#done-field").is_visible() and pg.input_value("#f-done")==T.isoformat(),"done task shows «خلص يوم» = today")
    ok(pg.locator("#f-done").is_hidden() and pg.inner_text("#done-field summary").strip()=="خلص يوم: النهارده","folded: one line until tapped")
    pg.screenshot(path=S+"/donedate_shut.png"); pg.click("#done-field summary"); pg.wait_for_timeout(100)
    ok(pg.locator("#f-done").is_visible(),"one tap opens the date")
    ok(pg.get_attribute("#f-done","max")==T.isoformat(),"can't pick a future day")
    pg.screenshot(path=S+"/donedate.png")
    pg.fill("#f-done",Y); ok(pg.inner_text("#done-sum")!="النهارده","line follows the new date"); pg.click("#ed-close"); pg.wait_for_timeout(1400)
    t=pg.gh.load_json("tasks")["d1018-3"]
    ok(t["status"]=="done" and t["doneDate"]==Y,"saved as done yesterday")
    pg.tab("week"); pg.click('[data-dday="-1"]'); pg.wait_for_timeout(150)
    ok("فيديو المقابلة التجريبي" in pg.inner_text("#view"),"week shows it on yesterday")
    pg.evaluate("openEditor(null)"); pg.wait_for_timeout(100)
    ok(pg.locator("#done-field").is_hidden(),"new task: no done date field")
done()
