# 26 Dec: a page of charts from the notebook's own data (#56): totals, done per day, focus by area, habits, money by month.
from harness import *

SEED = """()=>{const d=n=>plusDays(-n);
  tasks=[...Array(5)].map((_,i)=>({id:'an'+i,title:'t'+i,area:'work',status:'done',doneDate:d(i)}))
    .concat([{id:'old',title:'old',area:'work',status:'done',doneDate:d(45)},{id:'old2',title:'old',area:'work',status:'done',doneDate:d(46)},{id:'old3',title:'old',area:'work',status:'done',doneDate:d(70)}]);
  sessions=[{id:'a',area:'work',min:90,date:d(1)},{id:'b',area:'study',min:30,date:d(2)},{id:'c',area:'work',min:600,date:d(45)}];
  routineItems=[{id:'x',t:'رياضة'}];routineDays={[d(0)]:{done:{x:true}},[d(1)]:{done:{x:true}},[d(40)]:{done:{x:true}}};
  mnyOn=false;render()}"""

for build in (None, SB_BUILD):
    kw = {"build": build} if build else {}
    print("==", "account" if build else "GitHub")
    with page(390, 844, **kw) as pg:
        pg.evaluate("goView('analytics');anTab='month';render()")
        ok(pg.evaluate("view") == "analytics" and "التحليلات" in pg.inner_text("#view-title"), "the page opens under its name")
        ok(until(pg, "location.hash==='#/analytics'"), "it has its own address")
        pg.evaluate(SEED)
        stat = lambda k: pg.inner_text(f"#view [data-an='{k}'] b")
        ok(stat("done") == "5", f"tasks done counts the last 30 days only: {stat('done')}")
        ok(stat("focus") == "2", f"focus hours: {stat('focus')}")
        ok(pg.locator("#view [data-an='days'] svg .an-line").count() == 1 and pg.locator("#view .an-day").count() == 30, "done tasks are a line over 30 days")
        ok(pg.locator("#view [data-an='areas'] svg .an-arc").count() == 2, "focus is a ring, one arc a section")
        ok("أكثر" in pg.inner_text("#view [data-an='done']"), "the total is compared with the 30 days before")
        ok("1.5" in pg.inner_text("#view [data-an='areas']"), "focus is split by area")
        ok("2 من 14" in pg.inner_text("#view [data-an='habits']"), "each habit says how many of the last 14 days")
        ok(pg.locator("#view [data-an='money']").count() == 0, "no money card while the money page is off")
        pg.evaluate("""()=>{mnyOn=true;arrived.moneymonths=true;mnyM={[today().slice(0,7)]:{jobs:[{id:'j',price:900,paid:700}],exp:[{id:'e',amount:200,done:true}]}};render()}""")
        card = pg.inner_text("#view [data-an='money']")
        ok("700" in card and "200" in card, "money paid in and out, by month")
        ok(pg.locator("#view [data-an='money'] .an-col").count() == 12, "six months, two columns each")
        pg.evaluate("tasks=[];sessions=[];routineDays={};render()")
        ok("لا توجد" in pg.inner_text("#view [data-an='days']"), "an empty chart says so")
        pg.evaluate("delete arrived.focus;render()")
        ok("التحميل" in pg.inner_text("#view [data-an='areas']"), "data that has not arrived is not called empty")
        ok(pg.evaluate("document.documentElement.scrollWidth<=document.documentElement.clientWidth+1"), "no sideways scroll on a phone")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")

# found by the review: real loads that fail or come back empty, and how sleep is counted
NO_COPY="Object.keys(localStorage).filter(k=>k.includes('cache')).forEach(k=>localStorage.removeItem(k))"
for store in ({},{"build":SB_BUILD}):
    name="account" if store else "GitHub"
    for col in ("tasks","moneymonths"):
        with page(1280,800,init=NO_COPY,**store) as pg:
            if store:
                hit=lambda u:"/rest/v1/" in u and "eq."+col in u
                pg.route(hit,lambda r:r.fulfill(status=500,headers={"access-control-allow-origin":"*"},body="{}"))
            else: pg.gh.fail(500,"GET",col+r"[./]",times=None)
            pg.evaluate("goView('analytics')"); pg.reload(); until(pg,"loaded"); pg.evaluate("mnyOn=true;goView('analytics');anTab='month';render()")
            ok(until(pg,f"arrived.{col}==='bad'"),f"{name}: {col} failed to load")
            pg.wait_for_timeout(300)
            ok(pg.locator("#view .an").count()==1 and pg.locator(f"#view [data-weekretry={col}]").count()>=1,f"{name}, {col}: the page stays and offers to try again")
            if col=="tasks": ok("جارٍ التحميل" not in pg.inner_text("#view"),f"{name}: no card is left loading after a failure")
            if store: pg.unroute(hit)
            else: pg.gh.rules.clear()
            pg.evaluate("db.until=0"); pg.locator(f"#view [data-weekretry={col}]").first.click()
            ok(until(pg,f"arrived.{col}===true&&!document.querySelector('#view').innerText.includes('جارٍ التحميل')"),f"{name}, {col}: it arrives and is drawn, also when empty")
with page(390,844) as pg:
    pg.evaluate("""()=>{goView('analytics');anTab='month';render();const d=n=>plusDays(-n);
      tasks=[1,2,3,4,5,6].map(n=>({id:'s'+n,title:'s',area:'work',status:'done',doneDate:d(n)}));
      sessions=[{id:'n',area:'',min:120,date:d(1)}];
      const day=(min)=>({sleep:{from:'23:00',to:'07:00',min}});
      dsLoaded=true;dsDocs={[d(1)]:day(300),[d(2)]:day(300),[d(3)]:day(300),[d(4)]:day(0),[d(5)]:day(0),[d(6)]:day(0)};render()}""")
    t=pg.inner_text("#view [data-an='sleep']")
    ok("أقل من 6" in t and "7 ساعات" in t,"sleep uses the minutes slept, not only bed to waking")
    ok("بدون قسم" in pg.inner_text("#view [data-an='areas']"),"focus with no area is in the chart too")
    pg.evaluate("dsDocs={};render()")
    ok(pg.locator("#view [data-an='sleep']").count()==0,"no sleep card when no night was ever recorded")
    ok("آخر 30" in pg.inner_text("#view [data-an='done']"),"the total says which days it counts")
# found by the review of the redraw: which way the line runs, reading a value by touch, and an honest comparison
for store in ({},{"build":SB_BUILD}):
    with page(390,844,**store) as pg:
        pg.evaluate("""()=>{goView('analytics');anTab='month';render();const d=n=>plusDays(-n);
          tasks=[0,1,2,3,4,5,6,7,8].map(i=>({id:'t'+i,title:'t',area:'work',status:'done',doneDate:d(0)})).concat([{id:'p',title:'p',area:'work',status:'done',doneDate:d(31)}]);
          sessions=[];mnyOn=true;arrived.moneymonths=true;
          mnyM={[mnyShift(today().slice(0,7),-1)]:{jobs:[{id:'j',price:500,paid:321}],exp:[]}};render()}""")
        peak=pg.evaluate("""()=>{const l=document.querySelector('#view .an-line'),m=l.getScreenCTM(),p=[...l.points].sort((a,b)=>a.y-b.y)[0];
          return new DOMPoint(p.x,p.y).matrixTransform(m).x}""")
        label=pg.locator("#view .an-axis span").last.bounding_box(); first=pg.locator("#view .an-axis span").first.bounding_box()
        ok(abs(peak-label["x"])<abs(peak-first["x"]),f"today's tasks are drawn on the side that says today: {peak}")
        day=pg.locator(f"#view .an-day[data-anpick]").last
        box=pg.locator("#view .an-day").evaluate_all("l=>l.map(e=>[e.dataset.anpick,e.getBoundingClientRect().x]).sort((a,b)=>a[1]-b[1])[0][0]")
        ok(box.endswith(pg.evaluate("today()")),"the strip on that side is today's")
        pg.locator(f"#view [data-anpick='day:{pg.evaluate('today()')}']").click()
        ok("9" in pg.inner_text("#view [data-an='days'] .an-lead"),"a press on a day writes its number")
        pg.keyboard.press("ArrowRight"); ok(pg.evaluate("document.activeElement.dataset.anpick")=="day:"+pg.evaluate("plusDays(-1)"),"arrows move between days")
        pg.locator(f"#view [data-anpick='month:{pg.evaluate('mnyShift(today().slice(0,7),-1)')}']").click()
        ok("321" in pg.inner_text("#view [data-an='money'] .an-lead"),"a press on a month writes its money")
        pg.evaluate("render()"); ok("321" in pg.inner_text("#view [data-an='money'] .an-lead"),"and a redraw keeps the choice")
        ok(pg.locator("#view [data-an='done'] .an-delta").count()==0,"no comparison when the records do not cover the 30 days before")
        ok(not pg.errs, f"no script errors {pg.errs[:2]}")
# the review of #240 and #241
with page(390, 844, build=SB_BUILD) as pg:
    pg.evaluate("goView('analytics');anTab='month';render()"); pg.evaluate("""()=>{const d=n=>plusDays(-n);arrived.tasks=arrived.routine=true;tasks=[0,1,2].flatMap(n=>[1,2,3,4,5].map(i=>({id:n+'t'+i,title:'t',area:'work',status:'done',doneDate:d(n)})));routineItems=[{id:'x',t:'أ'},{id:'y',t:'ب'}];
      routineDays=Object.fromEntries([0,1,2].map(n=>[d(n),{done:{x:true,y:true}}]));sessions=[];mnyOn=true;arrived.moneymonths=false;mnyM={[today().slice(0,7)]:{jobs:[{id:'j',price:900,paid:700}],exp:[]}};render()}""")
    lead = pg.inner_text("#view [data-an='days'] .an-lead"); ok("المتوسط 5 " in lead and "3" in lead, "a notebook of 3 days: the average is over those days, and it says so: " + lead); ok(pg.inner_text("#view [data-an='adherence'] b") == "100%" and "3 من 3" in pg.inner_text("#view [data-an='habits']"), "the habits too: " + pg.inner_text("#view [data-an='adherence']"))
    ok("التحميل" in pg.inner_text("#view [data-an='money']"), "money that has not come is not zero because of one row added here: " + pg.inner_text("#view [data-an='money']")[:80])
    # a finger slides over the days
    b = pg.locator("#view .an-hits").bounding_box(); pg.locator("#view .an-hits").scroll_into_view_if_needed(); b = pg.locator("#view .an-hits").bounding_box()
    ev = lambda k, x: pg.evaluate("([k,x,y])=>{const e=document.elementFromPoint(x,y);(window.held=k==='pointerdown'?e:window.held||e).dispatchEvent(new PointerEvent(k,{bubbles:true,clientX:x,clientY:y,pointerType:'touch',isPrimary:true,buttons:k==='pointerup'?0:1}))}", [k, x, b["y"] + 50])
    ev("pointerdown", b["x"] + 100); ev("pointermove", b["x"] + 150); ev("pointermove", b["x"] + 2); ev("pointerup", b["x"] + 2); lead = pg.inner_text("#view [data-an='days'] .an-lead"); ok(pg.evaluate("anPick.day===today()") and "5" in lead and "المتوسط" not in lead, "sliding to the edge shows today: " + lead)
    pg.evaluate("()=>{anPick={};render()}"); ev("pointerdown", b["x"] + 100); pg.evaluate("([x,y])=>held.dispatchEvent(new PointerEvent('pointermove',{bubbles:true,clientX:x,clientY:y,pointerType:'touch',isPrimary:true,buttons:1}))", [b["x"] + 104, b["y"] + 20]); ev("pointercancel", b["x"] + 104); ok("المتوسط" in pg.inner_text("#view [data-an='days'] .an-lead"), "a finger that scrolls the page over the chart picks nothing")
    ev("pointerdown", b["x"] + 100); ev("pointermove", b["x"] + 130); ev("pointercancel", b["x"] + 130); ok("المتوسط" in pg.inner_text("#view [data-an='days'] .an-lead"), "and what it picked before the page took over goes back"); ev("pointerdown", b["x"] + 100); ev("pointermove", b["x"] + 2); ev("pointerup", b["x"] + 2)
    pg.wait_for_timeout(500); pg.locator("#view .an-day[aria-pressed=true]").click(); ok("المتوسط" in pg.inner_text("#view [data-an='days'] .an-lead"), "pressing the chosen day again brings the average back"); ok(not pg.errs, f"no script errors {pg.errs[:2]}")
done()
