import testclock  # today() in Cairo, see testclock.py
from harness import *
import datetime
with page(420,900,motion="no-preference") as pg:
    # project with subtasks planned yesterday is not «متأجل» and not in today
    y=(testclock.today()-datetime.timedelta(days=1)).isoformat()
    pg.evaluate(f"()=>{{write('pj-dafter',{{planDate:'{y}'}})}}"); pg.wait_for_timeout(200)
    v=pg.inner_text("#view"); ok("مشروع الدفتر التجريبي" not in v.split("خلص النهارده")[0],"long-term project from yesterday isn't carried into today")
    pg.tab("all"); ok("متأجل" not in pg.locator('.task:has([data-edit="pj-dafter"])').first.inner_text(),"no «متأجل» on a project")
    pg.tab("today")
    # quick priority
    pg.fill("#qa-title","تسليم فيديو!"); pg.wait_for_timeout(50); ok("p-red" in pg.get_attribute("#qa-pri","class"),"«!» at the end turns the dot red live")
    pg.press("#qa-title","Enter"); pg.wait_for_function("tasks.some(x=>x.title==='تسليم فيديو')",timeout=5000)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="تسليم فيديو"]; ok(t and t[0]["pri"]=="red","saved red without the !")
    pg.click("#qa-pri"); pg.click('[data-qapri="black"]'); pg.fill("#qa-title","حاجة سودا"); pg.press("#qa-title","Enter"); pg.wait_for_function("tasks.some(x=>x.title==='حاجة سودا')",timeout=5000)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="حاجة سودا"]; ok(t and t[0]["pri"]=="black","color menu picks black")
    ok(pg.locator(".task.fresh").count()>=1,"new task flashes")
    # ink animation then done
    pg.evaluate("()=>{window.__t=0;const o=tick;window.tick=()=>{window.__t++}}")
    tid=t[0]["id"]
    # the class is there for a moment only: it is noted when it comes, a busy machine can miss it by asking now and then
    pg.evaluate("()=>{window.__tk=0;new MutationObserver(()=>{window.__tk=Math.max(window.__tk,document.querySelectorAll('.task.ticking').length)}).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['class']})}")
    pg.click(f'[data-toggle="{tid}"]'); ok(until(pg,"window.__tk===1",3000),"tick animation runs")
    ok(until(pg,f"tasks.find(x=>x.id==='{tid}').status==='done'"),"then it's done")
    ok("من" in pg.inner_text("#counts") or "/" in pg.inner_text("#counts"),"header ring shows done/total")
    pg.screenshot(path=S+"/v3a.png")
done()
