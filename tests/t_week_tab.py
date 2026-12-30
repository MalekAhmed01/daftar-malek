# 26 Dec: «الأسبوع» is a tab of «التحليلات», not a page of its own; the 30-day parts are on the second tab.
from harness import *
SEED = """()=>{const d=n=>plusDays(-n);
  tasks=[0,1,2,10].map(n=>({id:'w'+n,title:'t'+n,area:'work',status:'done',doneDate:d(n),doneAt:Date.now(),createdAt:1,pri:'blue'}));
  arrived.tasks=true;render()}"""
for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(390, 844, **kw) as pg:
        ok(pg.locator("#side [data-nav=week]").count() == 0 and pg.locator("#side [data-nav=analytics]").count() == 1, "one row in the menu")
        pg.evaluate("goView('analytics')"); pg.evaluate(SEED)
        on = lambda: pg.evaluate("[...document.querySelectorAll('#view [data-antab][aria-pressed=true]')].map(b=>b.dataset.antab)")
        ok(on() == ["week"], f"the week tab opens first {on()}")
        ok(pg.locator("#view .an-card").count() == 0 and pg.locator("#view .dnav").count() == 1, "the week: what was done, day by day, no 30-day cards")
        ok("3 تاسك" in pg.inner_text("#view"), "done in the last 7 days")
        ok(pg.locator("#view .tb-bars").count() == 0 and "العادات اليومية" not in pg.inner_text("#view"), "the charts the 30 days have are gone from the week")
        pg.focus("#view [data-antab=month]"); pg.keyboard.press("Enter")
        ok(on() == ["month"] and pg.evaluate("document.activeElement.dataset.antab") == "month", "the tab works from the keyboard and keeps the focus")
        ok(pg.locator("#view .an-card.an-insights").count() == 1 and pg.locator("#view .dnav").count() == 0, "30 days: the cards, the wider look among them")
        a = pg.inner_text("#view [data-an='done'] b"); b = pg.inner_text("#view [data-an='insights']")
        ok(a == "4" and "أنجزت 4 " in b, f"both count today too: {a} / {b}")
        pg.evaluate("goView('today')"); pg.go_back(); pg.wait_for_timeout(200)
        ok(pg.evaluate("view") == "analytics" and on() == ["month"], f"Back returns to the tab that was open {on()}")
        pg.evaluate("menuHide=new Set(['analytics']);render()")
        ok(pg.locator("#side [data-nav=analytics]").count() == 1, "whoever had hidden only the analytics keeps the week")
        pg.evaluate("menuHide=new Set(['analytics','week']);goView('week')")
        ok(pg.evaluate("view") == "today", "both hidden: the old name does not open it")
        pg.evaluate("menuHide=new Set()")
        pg.evaluate("goView('today');goView('week')")
        ok(pg.evaluate("view") == "analytics" and on() == ["week"], "the old name opens the week tab")
        pg.evaluate("location.hash='#/today'"); pg.wait_for_timeout(150); pg.evaluate("location.hash='#/week'")
        ok(until(pg, "view==='analytics'&&location.hash==='#/analytics'"), "an old address still opens")
        ok(pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), "no sideways scroll on a phone")
    with page(390, 844, init="for(const p of ['','test:','beta:'])localStorage.setItem(p+'view','week')", **kw) as pg:
        ok(pg.evaluate("view") == "analytics" and pg.locator("#view [data-antab]").count() == 2, "someone who left on the week page comes back to it")
done()
