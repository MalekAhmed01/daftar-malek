# 30 Dec: the month report (#280): what came back on heavy days, good days beside heavy ones, a calendar to read and open a day,
# and the sleep card no longer counting days from before the notebook was used. All data is invented.
import sys, calendar
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
IDLE="Object.values(db.files).every(f=>f.fresh)&&!db.busy()"
def sheet(d,k,why=(),line="",sleep=0,**x):
    return {"d":d,"status":"done","sum":{"k":k,"why":line},"why":{w:True for w in why},"sleep":{"from":"","to":"","cuts":0,"min":sleep},"upd":1,**x}
with page(400,900,build=B) as pg:
    pg.wait_for_timeout(600)
    T=pg.evaluate("evWd()"); day=lambda n:pg.evaluate("n=>evAdd(evWd(),-n)",n)
    P=pg.evaluate("mnyShift(evWd().slice(0,7),-1)"); Q=pg.evaluate("mnyShift(evWd().slice(0,7),-2)")
    of=lambda m,n:"%s-%02d"%(m,n)
    pg.evaluate("d=>localStorage.setItem('ds-opened',d+':0')",day(1))
    pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-200),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})")
    ok(until(pg,"dsOn()&&dsLoaded&&"+IDLE,10000),"sheet is on")
    docs=[sheet(of(P,n),"heavy",["sleep"] if n<=4 else ["client"],line="سطر مخترع %d"%n if n<=2 else "",sleep=300) for n in range(1,7)]
    docs[0]["unplanned"]={"r1":True}
    docs+=[sheet(of(P,n),"good",["hard","g:مشي"] if n<=10 else [],sleep=480) for n in range(7,15)]
    docs+=[sheet(of(P,n),"ok") for n in (15,16)]
    docs+=[sheet(of(Q,n),"heavy",["money"]) for n in (1,2,3)]
    docs+=[sheet(T,"good",["calm"],line="اليوم المخترع")]
    for d in docs: pg.evaluate("x=>db.collection('daysheet').doc(x.d).set(x)",d)
    pg.evaluate("db.collection('config').doc('money').set({on:true,charity:15})")
    pg.evaluate("""d=>db.collection('ledger').doc(d.slice(0,7)).set({m:d.slice(0,7),tx:[{id:'r1',d,k:'exp',a:120,w:'cash',cat:'طعام',note:'غداء مخترع'}]})""",of(P,1))
    ok(until(pg,"dsDocs['%s']&&mnyOn&&"%of(Q,3)+IDLE,15000),"invented sheets are stored")
    before=pg.gh.load_json("daysheet")

    print("- the tab")
    pg.evaluate("dsClose();goView('analytics')"); pg.click("#view [data-antab=report]")
    text=lambda:pg.inner_text("#view")
    ok(pg.locator("#view [data-mr='1']").is_disabled(),"no month after this one")
    pg.click("#view [data-mr='-1']")
    ok("أكثر ما تكرر في أيامك الثقيلة: قلة النوم" in text(),"the cause that came back most is named")
    ok("4 من أصل 6" in text(),"with how many of the heavy days")
    ok("5:00" in text() and "8:00" in text(),"sleep on heavy days beside good days")
    ok("وليس معناها" in text(),"and it says this is not a cause")
    ok("مشي" in text() and "إنجاز مهمة صعبة" in text(),"what helped on good days, own causes too")
    ok("سطر مخترع 1" in text(),"the user's own lines from those days")
    ok("120" in pg.inner_text("#view .an-mr-buys") and "غداء" not in pg.inner_text("#view .an-mr-buys"),"unplanned purchases are summed")
    n=calendar.monthrange(int(P[:4]),int(P[5:]))[1]
    ok(pg.locator("#view [data-mrday]").count()==n,"one square for each day of the month")
    pg.click("#view [data-mrday='%s']"%of(P,5))
    ok("ثقيل" in pg.inner_text("#view .mr-pick") and "ضغط العملاء" in pg.inner_text("#view .mr-pick"),"a day can be read")
    ok(pg.evaluate("document.activeElement.dataset.mrday")==of(P,5),"focus stays on the day")

    print("- a month with few days")
    pg.click("#view [data-mr='-1']")
    ok("ما زالت البيانات قليلة" in text() and "أكثر ما تكرر" not in text(),"nothing is concluded from three days")
    ok(pg.locator("#view [data-mrday]").count()>=28,"the calendar is there")

    print("- opening a day from the report")
    pg.click("#view [data-mr='1']"); pg.click("#view [data-mr='1']")
    pg.click("#view [data-mrday='%s']"%T); pg.click("#view .mr-pick [data-dsopen]")
    ok(pg.evaluate("dsDraft&&dsDraft.d")==T,"the sheet opens on that day")
    pg.click("#dsheet [data-dsx]")
    ok(pg.evaluate("document.activeElement.hasAttribute('data-dsopen')"),"and focus comes back")
    until(pg,IDLE,10000)
    ok(pg.gh.load_json("daysheet")==before,"reading the report writes nothing")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"no sideways scroll on a phone")
    pg.click("#view [data-mr='-1']"); pg.screenshot(path=S+"/month_report_phone.png",full_page=True)

    print("- the sleep card counts only days the notebook was used")
    html=pg.evaluate("""()=>{const day=n=>evAdd(evWd(),-n),was=[doneLeaves,dsDocs];
      doneLeaves=()=>[1,2,3,4,5,6].flatMap(n=>[{status:'done',doneDate:day(n),doneAt:0},{status:'done',doneDate:day(n),doneAt:0}]);
      dsDocs={};[1,2,3,10,11,12,13,14,15].forEach(n=>dsDocs[day(n)]={sleep:{min:300}});[4,5,6].forEach(n=>dsDocs[day(n)]={sleep:{min:480}});
      const h=anSleep();[doneLeaves,dsDocs]=was;return h}""")
    ok("(عدد الأيام: 3)" in html and "(عدد الأيام: 9)" not in html,"days before the first finished task are left out, and the count is written: %s"%html[:200])
    ok(not pg.errs,"no script errors %s"%pg.errs[:3])
done()
