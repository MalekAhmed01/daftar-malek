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
    def becomes(key,val):
        for _ in range(50):
            d=stored()
            if key in d and d[key]==val: return True
            pg.wait_for_timeout(200)
        return False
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

    pg.click("[data-dsx]")
    pg.evaluate("t=>{dsDocs={};db.collection('daysheet').doc(t).delete()}",T); until(pg,IDLE,10000)
    pg.evaluate("dsOpen(evWd())"); pg.click(ANGRY); d=saved()
    ok(d.get("av")==1 and d.get("angry") is True and not d.get("mood"),"a tap alone marks the sheet too: %s"%d)
    pg.click(ANGRY); pg.click("[data-dsset='mood|6']")

    if B==SB_BUILD:   # in an account: the switch says what the sheet asks
        pg.click("[data-dsx]"); pg.tab("settings"); s=pg.inner_text("[data-setsec=sheet]"); ok("العصبية" in s and "مصروف" in s,"the switch names nerves and spending"); pg.tab("today"); pg.evaluate("dsOpen(evWd())")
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
    for typed,want in [("1,000",1000),("١٬٠٠٠",1000),("1،000",1000),("12,5",12.5),("١،٥",1.5),("0,500",0.5),("۱۲",12),("\u200f1500",1500),("\u2067250\u2069",250)]:
        pg.fill(SPENT,typed); ok(becomes("spent",want),"«%s» is %s: %s"%(typed,want,stored().get("spent")))
    for bad in ["75 ج","abc","-5","1 500",".0004","15,0000","1234567890"]:
        pg.fill(SPENT,"40"); becomes("spent",40); pg.evaluate("document.activeElement.blur()"); pg.fill(SPENT,bad); d=saved()   # 40 was there before the box was entered
        ok(d.get("spent")==40,"«%s» does not wipe the stored number: %s"%(bad,d.get("spent")))
        ok(pg.get_attribute(SPENT,"aria-invalid")=="true" and pg.is_visible("#ds-spent-err"),"«%s» is said to be unreadable"%bad)
    pg.click("[data-dsset='energy|3']")
    ok(pg.input_value(SPENT)=="1234567890" and pg.is_visible("#ds-spent-err"),"another tap keeps what was typed and the message")
    pg.fill(SPENT,"40"); ok(not pg.is_visible("#ds-spent-err") and pg.get_attribute(SPENT,"aria-invalid")=="false","a number clears the message")
    pg.fill(SPENT,"40"); saved(); pg.click("[data-dsx]"); pg.evaluate("dsOpen(evWd())")
    ok(pg.input_value(SPENT)=="40","the number is back when the sheet is opened again")
    pg.screenshot(path=S+"/dsheet_nerves_spend.png")

    print("- text that is not a number is never dropped without a word")
    red=lambda sel,css:pg.evaluate("([s,c])=>{const x=document.createElement('i');x.style.color='var(--red)';document.body.append(x);const r=getComputedStyle(x).color;x.remove();return getComputedStyle(document.querySelector(s))[c]===r}",[sel,css])
    pg.fill(SPENT,"75"); becomes("spent",75); pg.evaluate("document.activeElement.blur()")
    for bad in ("1 500","40+25","15,0000","1234567890","abc"):   # key by key: the beginning of the first four is a number
        pg.click(SPENT); pg.keyboard.press("Control+A"); pg.keyboard.type(bad,delay=20); d=saved(); ok(d.get("spent")==75 and pg.is_visible("#ds-spent-err"),"«%s» typed: the number from before stays, not its beginning: %s"%(bad,d.get("spent")))
        ok("ds-spent-err" in pg.get_attribute(SPENT,"aria-describedby"),"and a screen reader gets the message")
        for _ in bad: pg.keyboard.press("Backspace")
        ok(pg.input_value(SPENT)==("75" if bad=="abc" else "") and "ds-spent-err" not in pg.get_attribute(SPENT,"aria-describedby"),"rubbed out: the message is gone; only text that was never a number brings the stored one back: %r"%pg.input_value(SPENT))
        pg.keyboard.type("60"); ok(pg.input_value(SPENT)=="60","the next key replaces it, it is not joined to it: "+pg.input_value(SPENT)); becomes("spent",60); pg.keyboard.press("Control+A"); pg.keyboard.type("75"); becomes("spent",75); pg.evaluate("document.activeElement.blur()")
    pg.fill(SPENT,"40"); becomes("spent",40); pg.evaluate("document.activeElement.blur()"); pg.fill(SPENT,"40+25")
    ok(red("#ds-spent-err","color") and red(SPENT,"borderTopColor"),"the message and the box are red, not grey like the hint")
    pg.click("[data-dsfin]"); pg.wait_for_timeout(300)
    ok(pg.locator("#dsheet").count()==1 and pg.evaluate("document.activeElement.id")=="ds-spent","«خلّصت» does not close the sheet: the box is shown instead")
    pg.click("[data-dsx]"); pg.wait_for_timeout(200)
    ok("40+25" in pg.inner_text("#toast") and stored().get("spent")==40,"closing it says what was not saved: "+pg.inner_text("#toast"))
    pg.evaluate("dsOpen(evWd())"); ok(pg.input_value(SPENT)=="40" and not pg.is_visible("#ds-spent-err"),"opened again: the stored number, without the message")
    pg.click(NONE); becomes("spent",0); pg.fill(SPENT,"abc"); ok(pg.get_attribute(NONE,"aria-pressed")=="false","while the text is unreadable «لم أصرف» is not pressed")
    pg.click(NONE); ok(becomes("spent",0) and pg.input_value(SPENT)=="0" and not pg.is_visible("#ds-spent-err"),"«لم أصرف» clears the text and the message")
    pg.fill(SPENT,"5"); ok(pg.get_attribute(NONE,"aria-pressed")=="false","a number releases the button"); pg.fill(SPENT,"0"); ok(pg.get_attribute(NONE,"aria-pressed")=="true","and a zero presses it")
    saved(); pg.click("[data-dsx]"); saved(); pg.evaluate("dsOpen(evWd())"); pg.fill(SPENT,"abc")
    docs=pg.gh.load_json("daysheet"); docs[T].update(spent=75); pg.gh.put_text("data/daysheet.json",json.dumps(docs,ensure_ascii=False)); pg.evaluate("document.activeElement.blur();db.poll()"); until(pg,"dsDraft.spent===75",8000)
    pg.fill(SPENT,""); pg.wait_for_timeout(900); ok(pg.input_value(SPENT)=="75" and stored().get("spent")==75,"rubbing out unreadable text shows the number another device saved, and does not wipe it: %s"%stored().get("spent"))

    # bad text is left there, another device saves an amount, and the user comes back to the box
    pg.fill(SPENT,"40"); saved(); pg.click("[data-dsx]"); saved(); pg.evaluate("dsOpen(evWd())"); pg.click(SPENT); pg.keyboard.press("Control+A"); pg.keyboard.type("abc"); saved(); pg.evaluate("document.activeElement.blur()")
    docs=pg.gh.load_json("daysheet"); docs[T].update(spent=99); pg.gh.put_text("data/daysheet.json",json.dumps(docs,ensure_ascii=False)); pg.evaluate("db.poll()"); until(pg,"dsDraft.spent===99",8000)
    pg.click(SPENT); pg.keyboard.press("Control+A"); pg.keyboard.type("1 500",delay=20); ok(saved().get("spent")==99,"the other device's amount is not written over: %s"%stored().get("spent"))
    pg.click("[data-dsx]"); saved(); pg.evaluate("dsOpen(evWd())")

    print("- answers from another device stay")
    saved()   # nothing from this page is still waiting to be sent
    docs=pg.gh.load_json("daysheet"); docs[T].update(angry=True,spent=75)
    pg.gh.put_text("data/daysheet.json",json.dumps(docs,ensure_ascii=False))
    pg.click("[data-dsset='energy|5']"); d=saved()
    ok(d.get("angry") is True and d.get("spent")==75 and d.get("energy")==5,"a tap here does not undo them: %s"%d)
done()
