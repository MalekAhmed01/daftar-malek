# Daily sheet: one tap for «شعرت بعصبية» and a line for the day's spending (#182). All data is invented.
import sys, json
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
IDLE="Object.values(db.files).every(f=>f.fresh)&&!db.busy()"
ANGRY="#dsheet [data-dsangry]"; SPENT="#ds-spent"; NONE="#dsheet [data-dsnospend]"
with page(400,900,build=B) as pg:
    T=pg.evaluate("evWd()")
    def stored():
        until(pg,IDLE,10000); return pg.gh.load_json("daysheet").get(T,{})
    def saved(): pg.wait_for_timeout(900); return stored()
    pg.wait_for_timeout(600)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evWd(),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})")
    ok(until(pg,"dsOn()&&dsLoaded&&"+IDLE,10000),"sheet is on")

    print("- nerves")
    pg.evaluate("dsOpen(evWd())")
    ok(pg.locator(ANGRY).count()==1 and pg.get_attribute(ANGRY,"aria-pressed")=="false","one button for nerves, not pressed")
    pg.click("[data-dsset='mood|6']"); d=saved()
    ok(d.get("mood")==6 and d.get("av")==1 and "angry" not in d,"a mood marks that nerves could be answered, without writing an answer: %s"%d)
    pg.click(ANGRY); d=saved()
    ok(d.get("angry") is True and pg.get_attribute(ANGRY,"aria-pressed")=="true","one tap stores it")
    pg.click(ANGRY); ok(saved().get("angry") is False,"a second tap takes it back")

    print("- spending is there only with money on")
    ok(pg.locator(SPENT).count()==0,"no spending line while money is off")
    pg.click("[data-dsx]")
    pg.evaluate("db.collection('config').doc('money').set({on:true,charity:15})"); until(pg,"mnyOn&&"+IDLE,10000)
    pg.evaluate("dsOpen(evWd())")
    ok(pg.locator(SPENT).count()==1 and pg.input_value(SPENT)=="","an empty spending line with money on")
    ok("spent" not in stored(),"nothing is recorded until something is said")
    pg.fill(SPENT,"١٨٠٫٥"); ok(saved().get("spent")==180.5,"Arabic digits and decimal mark are a number")
    pg.click(NONE); d=saved()
    ok(d.get("spent")==0 and pg.input_value(SPENT)=="0" and pg.get_attribute(NONE,"aria-pressed")=="true","«لم أصرف» is zero")
    pg.click(NONE); d=saved()
    ok(d.get("spent") is None and pg.input_value(SPENT)=="","pressed again: not recorded, which is not zero: %s"%d.get("spent"))
    pg.fill(SPENT,"12.125"); ok(saved().get("spent")==12.125,"three decimals (dinar) are kept")
    pg.fill(SPENT,""); ok(saved().get("spent") is None,"rubbed out: not recorded")
    pg.fill(SPENT,"abc"); ok(saved().get("spent") is None,"letters are not a number")
    pg.fill(SPENT,"40"); saved(); pg.click("[data-dsx]"); pg.evaluate("dsOpen(evWd())")
    ok(pg.input_value(SPENT)=="40","the number is back when the sheet is opened again")
    pg.screenshot(path=S+"/dsheet_nerves_spend.png")

    print("- answers from another device stay")
    saved()   # nothing from this page is still waiting to be sent
    docs=pg.gh.load_json("daysheet"); docs[T].update(angry=True,spent=75)
    pg.gh.put_text("data/daysheet.json",json.dumps(docs,ensure_ascii=False))
    pg.click("[data-dsset='energy|5']"); d=saved()
    ok(d.get("angry") is True and d.get("spent")==75 and d.get("energy")==5,"a tap here does not undo them: %s"%d)
done()
