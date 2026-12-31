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
    ok(pg.locator("#view [data-mrday='%s']"%of(P,1)).count()==1,"with little rated this month, it opens on last month's report")
    pg.click("#view [data-mr='1']"); ok(pg.locator("#view [data-mr='1']").is_disabled(),"no month after this one")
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
    pg.evaluate("render()"); pg.click("#dsheet [data-dsx]")
    ok(pg.evaluate("document.activeElement.dataset.k")=="mr-edit","and focus comes back to that button, though the page was redrawn")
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
    print("- found by the review")
    # statements from a month made in the page: nothing is stored
    def month(sheets,tx=(),money=True,done=()):
        return pg.evaluate("""([m,sheets,tx,money,done])=>{const was=[dsDocs,ldM,mnyOn,doneLeaves,mrMonth];
          dsDocs={};sheets.forEach(x=>dsDocs[x.d]=x);ldM={[m]:{m,tx}};mnyOn=money;mrMonth=m;
          doneLeaves=()=>done.map(d=>({status:'done',doneDate:d,doneAt:0}));
          const el=document.createElement('div');el.innerHTML=monthReport();[dsDocs,ldM,mnyOn,doneLeaves,mrMonth]=was;
          const q=s=>(el.querySelector(s)||{}).textContent||'';
          return {title:q('.an-mr-main h2'),main:q('.an-mr-main'),buys:q('.an-mr-buys'),all:el.textContent,words:q('.an-mr-words h2'),help:q('.an-mr-help h2'),bar:(el.querySelector('.an-mr-why .an-track i')||{style:{}}).style.width||''}}""",[P,sheets,list(tx),money,list(done)])
    rated=lambda k,a,b,why=(),**x:[sheet(of(P,n),k,why,**x) for n in range(a,b+1)]
    r=month(rated("good",1,14)); ok("لا توجد أيام ثقيلة" in r["title"],"no heavy day: it says so: "+r["title"])
    r=month(rated("heavy",1,2,["sleep"])+rated("good",3,14)); ok("3 أيام" in r["title"],"two days are not a repeat, and it says what a repeat takes: "+r["title"])
    ok("متوسط النوم" not in r["main"],"no comparison of two days with twelve")
    r=month(rated("heavy",1,3,["sleep"])+rated("heavy",4,6,["client"])+rated("good",7,14))
    ok("قلة النوم" in r["title"] and "ضغط العملاء" in r["title"],"a tie names both: "+r["title"])
    r=month(rated("heavy",1,3,["sleep"])+rated("good",4,14),done=[of(P,10)])
    ok("لا يوجد" in r["main"],"days before the first finished task are not days with nothing done: "+r["main"])
    ok("المهام المنجزة" in r["main"],"the good side still has its average")
    tx=[{"id":"r1","d":of(P,20),"k":"exp","a":50,"w":"cash","cat":"طعام"}]
    r=month(rated("good",1,14)+[sheet(of(P,20),"",unplanned={"r1":True})],tx); ok("50" in r["buys"],"a purchase marked on an unrated day counts: "+r["buys"])
    r=month(rated("heavy",1,3,["sleep"],unplanned={"gone":True})+rated("good",4,14)); ok("أيام فيها شراء بدون تخطيط0" in r["main"].replace(" ",""  ) or "أيام فيها شراء بدون تخطيط0" in r["main"],"a mark whose row is gone is not a day with a purchase: "+r["main"])
    r=month(rated("good",1,14),money=False); ok(r["buys"]=="" ,"money off and nothing marked: no purchases card: "+r["buys"])
    print("- found by the second review")
    r=month(rated("heavy",1,4,["sleep"],sleep=0)+rated("good",5,14,sleep=480)+[sheet(of(P,15),"heavy",["sleep"],sleep=120)])
    ok("2:00" not in r["main"] and "8:00" in r["main"] and "بيانات قليلة" in r["main"],"one recorded night is not the average of five days: "+r["main"][:200])
    r=month(rated("heavy",1,4,["sleep"])+rated("good",5,14),done=[of(P,n) for n in range(1,15)]); ok("0 من 4" in r["main"] and "0 من 10" in r["main"],"days with a purchase are out of how many: "+r["main"][:260])
    r=month(rated("heavy",1,2,["sleep"])+rated("heavy",3,6,["sleep"])+rated("heavy",7,8)+rated("good",9,14)); ok(r["bar"]=="75%","a full bar would be every heavy day: six of eight: "+r["bar"])
    r=month(rated("heavy",1,6)+rated("good",7,14)); ok("لا توجد أسباب مسجلة" in r["title"],"heavy days with no cause written: it does not say that none came back: "+r["title"])
    r=month(rated("heavy",1,2,["b:زحمة  الطريق"])+rated("heavy",3,4,["b:زحمة الطريق"])+rated("good",5,14)); ok("زحمة الطريق" in r["title"],"a cause typed with two spaces is the same cause: "+r["title"])
    r=month(rated("heavy",1,3,["b:constructor"])+rated("good",4,14)); ok("constructor" in r["title"] and "native code" not in r["all"],"any word can be a cause: "+r["title"])
    r=month(rated("heavy",1,3,["sleep"],unplanned={"r1":True})+rated("good",4,14),[{"id":"r1","d":of(P,1),"k":"exp","a":50,"w":"no-such","cat":"طعام"}]); ok("محفظة محذوفة" in r["buys"],"an amount of a deleted wallet says so: "+r["buys"])
    got=pg.evaluate("""([m,sheets])=>{const was=[dsDocs,ldM,mrMonth,arrived.ledger,mnyOn];dsDocs={};sheets.forEach(x=>dsDocs[x.d]=x);mrMonth=m;mnyOn=true;arrived.ledger=false;const h=monthReport();[dsDocs,ldM,mrMonth,arrived.ledger,mnyOn]=was;return h.includes('أيام فيها شراء')}""",[P,rated("heavy",1,3,["sleep"],unplanned={"r1":True})+rated("good",4,14)])
    ok(not got,"before the ledger came the comparison does not say 0 purchases")
    pg.evaluate("m=>{mrMonth=m;mrPick='';render()}",P)
    stops=pg.evaluate("[...document.querySelectorAll('#view [data-mrday]')].filter(b=>b.tabIndex===0).length"); ok(stops==1,"the calendar is one stop of Tab: %s"%stops)
    pg.click("#view [data-mrday='%s']"%of(P,10)); pg.keyboard.press("ArrowLeft"); ok(pg.evaluate("document.activeElement.dataset.mrday")==of(P,11),"left is the next day"); pg.keyboard.press("ArrowUp"); ok(pg.evaluate("document.activeElement.dataset.mrday")==of(P,4),"up is a week before"); pg.keyboard.press("ArrowRight"); pg.keyboard.press("Enter")
    ok("ثقيل" in pg.inner_text("#view .mr-pick") and until(pg,"$('#toast-say').textContent.includes('ثقيل')"),"Enter reads the day, and it is said aloud")
    said=pg.evaluate("$('#toast-say').textContent"); ok("ثقيل " in said,"with a space between its lines: "+said)
    pg.click("#view [data-mrday='%s']"%T) if pg.locator("#view [data-mrday='%s']"%T).count() else pg.evaluate("()=>{mrMonth='cur';mrPick='';render()}")
    ok(pg.locator("#view [aria-current=date]").get_attribute("data-mrday")==T,"today is marked")
    # on the first of a month today is the only day there is, so it is made a day that is not rated
    ok("ويمكنك تسجيل الأيام" in pg.evaluate("t=>{const was=dsDocs;dsDocs={...dsDocs};delete dsDocs[t];const el=document.createElement('div');el.innerHTML=monthReport();dsDocs=was;return el.querySelector('.an-mr-days').textContent}",T),"it says that a day not rated can still be rated")
    pg.evaluate("d=>{dsDocs[d]={...(dsDocs[d]||{d}),note:'اتصل بالبنك'};mrPick=d;render()}",T); ok("ملاحظة للغد: اتصل بالبنك" in pg.inner_text("#view .mr-pick"),"the note for tomorrow says what it is")
    ok(pg.evaluate("!document.querySelector('.an-tabs [data-dsopen]')&&!!document.querySelector('#view [data-dsopen=\"1\"]')"),"the sheet's button is not one of the tabs")
    ok(pg.evaluate("(()=>{const r=render;let n=0;render=function(){n++;return r.apply(this,arguments)};dsSig='the day before';dsTick();render=r;return n>0&&anTab==='report'})()"),"left open over 06:00, the report moves to the new day")
    pg.evaluate("evCfg.since='2000-01-01';mrMonth=mnyShift(evWd().slice(0,7),-13);render()")
    ok(pg.locator("#view [data-mr='-1']").is_disabled() or pg.evaluate("mrMonth>=evAdd(today(),-DS_HIST).slice(0,7)"),"no months older than the sheets the page holds")
    pg.set_viewport_size({"width":360,"height":740})
    pg.evaluate("m=>{mrMonth=m;mrPick='';dsDocs[m+'-05'].sum.why='x'.repeat(150);render()}",P)
    w=pg.evaluate("Math.min(...[...document.querySelectorAll('#view [data-mrday]')].map(b=>b.getBoundingClientRect().width))")
    ok(w>=43.5,"a day can be pressed on a 360px phone: %s"%w)
    pg.click("#view [data-mrday='%s']"%of(P,25))
    ok(pg.evaluate("document.querySelector('#view .mr-pick').getBoundingClientRect().bottom<=innerHeight"),"what was pressed is brought into view")
    pg.click("#view [data-mrday='%s']"%of(P,5))
    ok(pg.evaluate("[...document.querySelectorAll('#view .mr-pick p')].every(p=>p.scrollWidth<=p.clientWidth+1)"),"a long word wraps")
    ok(not pg.errs,"no script errors %s"%pg.errs[:3])
done()
