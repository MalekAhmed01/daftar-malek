# 30 Dec: the daily sheet asks how the day was, what was felt and what weighed on it or helped, and any recent day can be
# opened again (#280). Unplanned purchases are marked on the money ledger's own rows. All data is invented.
import sys, json
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
IDLE="Object.values(db.files).every(f=>f.fresh)&&!db.busy()"
TODAY_BTN="#dsheet [data-dssum='%s']"
with page(400,900,build=B) as pg:
    T=pg.evaluate("evWd()"); day=lambda n:pg.evaluate("n=>evAdd(evWd(),-n)",n)
    def stored(d): until(pg,IDLE,10000); return pg.gh.load_json("daysheet").get(d,{})
    def saved(d): pg.wait_for_timeout(900); return stored(d)
    pressed=lambda s:pg.get_attribute(s,"aria-pressed")=="true"
    pg.wait_for_timeout(600)
    pg.evaluate("d=>localStorage.setItem('ds-opened',d+':0')",day(1))   # yesterday's sheet was offered already: it does not open by itself here
    pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-40),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})")
    ok(until(pg,"dsOn()&&dsLoaded&&"+IDLE,10000),"sheet is on")
    old={"d":day(3),"status":"done","energy":7,"mood":8,"av":1,"angry":True,"spent":90,"sum":{"k":"","why":"سطر قديم"},"reasons":{"x":"قديم"},"note":"","upd":1}
    pg.evaluate("([d,x])=>db.collection('daysheet').doc(d).set(x)",[day(3),old]); until(pg,"!!dsDocs['%s']&&"%day(3)+IDLE,10000)

    print("- what the sheet asks")
    pg.evaluate("dsClose();dsOpen(evWd())")
    ok("كيف كان يومك؟" in pg.inner_text("#dsheet"),"the first question is how the day was")
    ok(pg.locator("#dsheet [data-dsset],#dsheet [data-dsangry],#ds-spent,#dsheet [data-dsrt],#dsheet [data-dswhy],#dsheet [data-dsskip]").count()==0,
       "no ratings out of 10, nerves button, typed amount, per-task reasons or skip buttons")
    ok(pg.locator("#dsheet [data-dsfeel],#dsheet [data-dscause]").count()==0,"causes wait for the first answer")
    pg.click(TODAY_BTN%"heavy")
    ok(pg.locator("#dsheet [data-dsfeel]").count()==5 and pg.locator("#dsheet [data-dscause]").count()==7,"a heavy day: five feelings and seven causes")
    pg.click("#dsheet [data-dsfeel=upset]"); pg.click("#dsheet [data-dscause=sleep]"); pg.fill("#ds-why","نمت متأخراً")
    d=saved(T)
    ok(d.get("sum")=={"k":"heavy","why":"نمت متأخراً"} and d.get("feel")=={"upset":True} and d.get("why")=={"sleep":True},"saved: %s"%d)
    pg.click("#dsheet [data-dscause=sleep]"); ok(saved(T)["why"]=={"sleep":False},"a second tap takes a cause back")
    pg.click("#dsheet [data-dscause=sleep]")

    print("- a cause of your own")
    pg.fill("#ds-own","انقطاع الإنترنت"); pg.click("#dsheet [data-dsown]")
    ok(pressed("#dsheet [data-dscause='b:انقطاع الإنترنت']") and pg.input_value("#ds-own")=="","added and chosen, the box is empty again")
    pg.fill("#ds-own","  "); pg.press("#ds-own","Enter"); ok(pg.locator("#dsheet [data-dscause]").count()==8,"blank text adds nothing")
    ok(saved(T)["why"].get("b:انقطاع الإنترنت") is True,"and it is stored")

    print("- a good day asks what helped")
    pg.click(TODAY_BTN%"good")
    ok(pg.locator("#dsheet [data-dsfeel]").count()==0 and pg.locator("#dsheet [data-dscause]").count()==6,"no feelings, six things that help")
    ok(pg.locator("#dsheet [data-dscause='b:انقطاع الإنترنت']").count()==0,"a cause of a hard day is not offered as help")
    pg.click(TODAY_BTN%"heavy"); ok(pressed("#dsheet [data-dscause=sleep]"),"back to heavy: what was chosen is still chosen")

    print("- finishing")
    pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')"); d=stored(T)
    ok(d.get("status")=="done","an answered day is done: %s"%d.get("status"))

    print("- another day")
    pg.evaluate("dsOpen(evWd())")
    ok(pg.locator("#dsheet [data-dsgo='1']").is_disabled(),"no day after today")
    pg.click("#dsheet [data-dsgo='-1']"); ok(pg.evaluate("dsDraft.d")==day(1),"the arrow opens the day before")
    ok(saved(day(1))=={} ,"looking at a day writes nothing")
    pg.click("#dsheet [data-dsgo='-1']"); pg.click("#dsheet [data-dsgo='-1']")
    ok(pg.evaluate("dsDraft.d")==day(3) and pg.input_value("#ds-why")=="سطر قديم","a finished day opens again")
    pg.click(TODAY_BTN%"ok"); d=saved(day(3))
    ok(d["sum"]["k"]=="ok" and d["status"]=="done" and d["mood"]==8 and d["angry"] is True and d["spent"]==90 and d["reasons"]=={"x":"قديم"},"corrected, and the old answers stay: %s"%d)
    pg.fill("#ds-why","سطر معدّل"); pg.click("#dsheet [data-dsgo='1']")
    ok(saved(day(3))["sum"]["why"]=="سطر معدّل","leaving by the arrow keeps what was typed")
    ok(pg.evaluate("!evCfg.hardDays[evAdd(evWd(),-3)]"),"correcting an old day does not change its postponement counting")
    pg.evaluate("dsGo(evAdd(evWd(),-29))"); ok(pg.locator("#dsheet [data-dsgo='-1']").is_disabled(),"thirty days back at most")
    pg.click("#dsheet [data-dsx]")

    print("- purchases from the ledger")
    pg.evaluate("dsOpen(evWd())"); ok(pg.locator("#dsheet [data-dsbuy]").count()==0 and "بدون تخطيط" not in pg.inner_text("#dsheet"),"nothing about money while it is off")
    pg.click("#dsheet [data-dsx]")
    pg.evaluate("db.collection('config').doc('money').set({on:true,charity:15})"); until(pg,"mnyOn&&"+IDLE,10000)
    pg.evaluate("""d=>db.collection('ledger').doc(d.slice(0,7)).set({m:d.slice(0,7),tx:[
      {id:'r1',d,k:'exp',a:120,w:'cash',cat:'طعام',note:'غداء مخترع'},{id:'r2',d,k:'exp',a:300,w:'cash',cat:'اشتراكات',note:'برنامج مخترع'},
      {id:'r3',d,k:'inc',a:900,w:'cash',cat:'هدية'}]})""",T)
    until(pg,"arrived.ledger===true&&arrived.config===true&&"+IDLE,10000)
    pg.evaluate("dsOpen(evWd())")
    ok(pg.locator("#dsheet [data-dsbuy]").count()==1,"one purchase to mark: not the subscription, not the income")
    ok("برنامج مخترع" in pg.inner_text("#dsheet") and "خارج الحساب" in pg.inner_text("#dsheet"),"the subscription is shown as not counted")
    pg.click("#dsheet [data-dsbuy=r1]"); ok(saved(T).get("unplanned")=={"r1":True},"marked unplanned")
    pg.click("#dsheet [data-dsbuy=r1]"); ok(saved(T).get("unplanned")=={"r1":False},"and unmarked")
    ok(pg.gh.load_json("ledger")[T[:7]]["tx"][0]=={"id":"r1","d":T,"k":"exp","a":120,"w":"cash","cat":"طعام","note":"غداء مخترع"},"the ledger itself is not written")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"no sideways scroll on a phone")
    pg.screenshot(path=S+"/day_sheet_phone.png")
    pg.click("#dsheet [data-dsx]")

    print("- reaching it, and numbers typed elsewhere")
    pg.evaluate("goView('analytics')"); pg.locator("#view [data-dsopen]").click()
    ok(pg.locator("#dsheet").count()==1,"the analytics page opens the sheet at any hour"); pg.click("#dsheet [data-dsx]")
    for typed,want in [("1,000",1000),("١٬٠٠٠",1000),("12,5",12.5),("١،٥",1.5),("0,500",0.5),("۱۲",12),("\u200f1500",1500),("75 ج",None),("1 500",None),("-5",None),("15,0000",None),("",None)]:
        got=pg.evaluate("s=>dsNum(s)",typed); ok(got==want,"dsNum «%s» is %s: %s"%(typed,want,got))
    ok(not pg.errs,"no script errors %s"%pg.errs[:3])
done()
