import testclock  # today() in Cairo, see testclock.py
from harness import *
# the «التسكات» view shows only the first 6 rows of a long area list; open every «عرض N كمان» so the row under test is on the page
def more(pg):
    while pg.locator('[data-more][aria-expanded="false"]').count(): pg.locator('[data-more][aria-expanded="false"]').first.click(); pg.wait_for_timeout(100)
import datetime
dow=(testclock.today().weekday()+1)%7   # python Mon=0 -> js Sun=0
other=(dow+2)%7
with page(420,900) as pg:
    pg.tab("all"); pg.evaluate("openEditor(null)"); pg.fill("#f-title","الجيم"); pg.select_option("#f-area","personal"); pg.dispatch_event("#f-area","change")
    pg.uncheck("#f-today"); (pg.click("#ed-rep-add") if pg.is_visible("#ed-rep-add") else None); pg.click(f'[data-rp="{dow}"]'); pg.click(f'[data-rp="{other}"]')
    pg.screenshot(path=S+"/rep-ed.png")
    pg.click("#overlay button[type=submit]"); pg.wait_for_timeout(300)
    t=[x for x in pg.evaluate("tasks") if x["title"]=="الجيم"][0]; ok(sorted(t["repeat"]["days"])==sorted([dow,other]),"saved repeat days")
    pg.tab("today"); ok("الجيم" in pg.inner_text("#view") and "↻ كل" in pg.inner_text("#view"),"shows today on its day with ↻ tag")
    pg.click(f'[data-toggle="{t["id"]}"]'); pg.wait_for_timeout(300)
    ts=pg.evaluate("tasks"); cp=[x for x in ts if x.get("repeatOf")==t["id"]]
    tpl=[x for x in ts if x["id"]==t["id"]][0]
    ok(len(cp)==1 and cp[0]["status"]=="done" and cp[0]["doneDate"]==pg.evaluate("today()") and tpl["status"]=="open" and tpl["lastDone"]==pg.evaluate("today()"),"tick saves a done copy, template stays open")
    pg.evaluate("folded.delete('t:done');render()"); pg.wait_for_timeout(100)
    v=pg.inner_text("#view"); ok(v.count("الجيم")==1,"gone from today's list, shows once in خلص النهارده")
    pg.click(f'[data-toggle="{cp[0]["id"]}"]'); pg.wait_for_timeout(300)
    ok(not [x for x in pg.evaluate("tasks") if x.get("repeatOf")==t["id"]] and "الجيم" in pg.inner_text("#view"),"untick brings it back to today")
    pg.locator(f'[data-plan="{t["id"]}"]').first.dispatch_event('click'); pg.wait_for_timeout(200)
    ok("الجيم" not in pg.inner_text("#view") and pg.evaluate(f"tasks.find(x=>x.id==='{t['id']}').skip")==pg.evaluate("today()"),"أجّل skips today only")
    pg.tab("all"); more(pg); ok("↻" in pg.inner_text("#view"),"listed in التسكات with ↻")
    pg.locator(f'[data-plan="{t["id"]}"]').first.dispatch_event('click'); pg.wait_for_timeout(200); pg.tab("today"); ok("الجيم" in pg.inner_text("#view"),"+ النهارده brings it back today")
    # off-day: simulate other day only
    pg.evaluate(f"()=>write('{t['id']}',{{repeat:{{days:[{other}]}},planDate:'',skip:''}})"); pg.wait_for_timeout(200); pg.evaluate("render()")
    ok("الجيم" not in pg.inner_text("#view"),"not shown on other days")
    # remove repeat
    pg.tab("all"); more(pg); pg.click(f'[data-edit="{t["id"]}"]'); (None if pg.is_visible("#ed-more") else pg.click("#ed-more-b")); pg.click('[data-rp="none"]'); pg.wait_for_timeout(100); pg.click("#ed-close"); pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("tasks")[t["id"]].get("repeat") is None,"repeat removed → normal task")
done()
