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

    print("- write as much as you like")
    long="كنت أرتب الشقة اليوم وأغلب الوقت ذهب في نقل الأثاث وتنظيف المطبخ ثم انتظرت الكهربائي حتى المساء. "*3
    for box in ("#ds-own","#ds-why","#ds-note"):
        ok(pg.get_attribute(box,"maxlength") is None,"no length limit on "+box)
    pg.focus("#ds-own"); pg.keyboard.insert_text(long); pg.press("#ds-own","Enter")
    ok(saved(T)["why"].get("b:"+long.strip()) is True,"a long cause is kept whole")
    ok(pg.evaluate("[document.documentElement,document.querySelector('#dsheet .ds-sheet')].every(e=>e.scrollWidth<=e.clientWidth)"),"a long cause wraps on a phone")
    pg.evaluate("t=>{const k='b:'+t;dsDraft.why[k]=false;dsSave(dsDraft);dsPaint()}",long.strip()); saved(T)
    # what is being written is all in sight: the box wraps and grows, and Enter does not break the line
    for box in ("#ds-own","#ds-why","#ds-note"):
        pg.fill(box,""); h=pg.evaluate("s=>document.querySelector(s).offsetHeight",box); pg.focus(box); pg.keyboard.insert_text(long)
        ok(pg.evaluate("([s,h])=>{const e=document.querySelector(s);return e.offsetHeight>h&&e.scrollWidth<=e.clientWidth&&e.scrollHeight<=e.clientHeight+2}",[box,h]),"all of a long text shows in "+box)
    pg.press("#ds-why","Enter"); d=saved(T); ok(d["sum"]["why"]==long and d["note"]==long,"line and note kept whole, Enter adds no line")
    pg.evaluate("dsPaint()")
    ok(pg.evaluate("(e=>e.scrollHeight<=e.clientHeight+2)(document.querySelector('#ds-why'))"),"still all in sight after a redraw")
    pg.fill("#ds-own",""); pg.fill("#ds-why","نمت متأخراً"); pg.fill("#ds-note",""); saved(T)
    # one word with no space, as a pasted link, stays inside the screen on Today and in the month report
    word="x"*200
    inside="s=>[...document.querySelectorAll(s)].every(e=>{const r=document.createRange();r.selectNodeContents(e);const b=r.getBoundingClientRect();return b.left>=-1&&b.right<=innerWidth+1})"
    pg.click("#dsheet [data-dsx]")
    pg.evaluate("w=>{const c=document.createElement('div');c.id='probe';c.innerHTML='<div class=\"ds-card\"><b>n</b><span>'+w+'</span></div><section class=\"an-card\"><h2>'+w+'</h2></section><div class=\"mr-side\"><h3>'+w+'</h3></div>';document.querySelector('#view').prepend(c)}",word)
    for s_ in ("#probe .ds-card span","#probe .an-card h2","#probe .mr-side h3"): ok(pg.evaluate(inside,s_),"a long word stays on screen: "+s_)
    pg.evaluate("document.querySelectorAll('#probe').forEach(e=>e.remove());dsOpen(evWd())")

    print("- a good day asks what helped")
    pg.click(TODAY_BTN%"good")
    ok(pg.locator("#dsheet [data-dsfeel]").count()==0 and pg.locator("#dsheet [data-dscause]").count()==6,"no feelings, six things that help")
    ok(pg.locator("#dsheet [data-dscause='b:انقطاع الإنترنت']").count()==0,"a cause of a hard day is not offered as help")
    pg.click(TODAY_BTN%"heavy"); ok(pressed("#dsheet [data-dscause=sleep]"),"back to heavy: what was chosen is still chosen")

    print("- finishing")
    pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')"); d=stored(T)
    ok(d.get("status")=="done","an answered day is done: %s"%d.get("status"))

    for n in (3,29):
        for i in range(8): pg.evaluate("([i,d])=>db.collection('tasks').doc('lo'+i).set({id:'lo'+i,title:'مهمة مخترعة',area:'work',planDate:d,done:false,createdAt:1})",["%d-%d"%(n,i),day(n)])
    until(pg,"tasks.filter(t=>t.id.startsWith('lo')).length===16&&"+IDLE,10000)
    ok(pg.evaluate("d=>dsStats(d).low",day(3)),"setup: day -3 was a low day")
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
    print("- found by the review")
    pg.evaluate("localStorage.removeItem('ds-snooze')")
    pg.evaluate("dsOpen(evWd())"); pg.click("#dsheet [data-dsgo='-1']"); pg.click(TODAY_BTN%"heavy")
    pg.fill("#ds-own","سبب لم يُضف"); pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')")
    ok(stored(day(1))["why"].get("b:سبب لم يُضف") is True,"a cause typed and not added is kept on «تم»")
    pg.evaluate("dsOpen(evWd())"); pg.fill("#ds-own","بالأرقام"); pg.press("#ds-own","Enter") if pg.locator("#ds-own").count() else None
    ok(saved(T)["why"].get("b:بالأرقام") is True,"Enter adds a typed cause")
    n=pg.locator("#dsheet [data-dscause]").count()
    pg.fill("#ds-own","قلة النوم"); pg.press("#ds-own","Enter")
    ok(pg.locator("#dsheet [data-dscause]").count()==n and pressed("#dsheet [data-dscause=sleep]") and "b:قلة النوم" not in saved(T)["why"],"typing a listed cause chooses it, no twin")
    pg.fill("#ds-own","بالسهم"); pg.click("#dsheet [data-dsgo='-1']")
    ok(stored(T)["why"].get("b:بالسهم") is True,"a cause typed and not added is kept on leaving by the arrow")
    ok(pg.locator("#dsheet [data-dssnz]").count()==0,"a finished day is not snoozed")
    ok(pg.locator("#ds-note").count()==1,"yesterday's note is still shown tomorrow morning: it can be written")
    pg.click("#dsheet [data-dsgo='-1']")
    ok(pg.locator("#dsheet [data-dssnz]").count()==0 and pg.locator("#ds-note").count()==0,"an older day: no snooze, no note for tomorrow")
    pg.evaluate("dsGo(evAdd(evWd(),-28))"); pg.focus("#dsheet [data-dsgo='-1']"); pg.press("#dsheet [data-dsgo='-1']","Enter")
    ok(pg.evaluate("document.activeElement.dataset.dsgo")=="1","focus moves to the other arrow on the last day")
    pg.click(TODAY_BTN%"ok"); pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')")
    ok(pg.evaluate("d=>dsStats(d).low&&!evCfg.hardDays[d]",day(29)),"filling a day weeks old does not change postponement counting")
    pg.locator("#view [data-dsopen]").click(); pg.fill("#ds-why","من التحليلات"); pg.wait_for_timeout(900); pg.click("#dsheet [data-dsx]"); until(pg,IDLE,10000)
    ok(pg.evaluate("document.activeElement.hasAttribute('data-dsopen')"),"focus returns to the button after the page was redrawn")
    pg.evaluate("window.__a=[arrived.ledger,arrived.config];arrived.config=false;dsOpen(evWd())")
    pg.evaluate("ldWalletsCame({exists:false})")
    ok(pg.locator("#dsheet [data-dsbuy]").count()==1,"wallets that come while the sheet is open show the purchases")
    pg.evaluate("arrived.ledger=false;dsPaint();weekFail('ledger')")
    ok(pg.locator("#dsheet [data-weekretry]").count()==1,"a failed load is said in the open sheet, with a retry")
    pg.evaluate("arrived.ledger=true;dsPaint()"); pg.click("#dsheet [data-dsx]")
    pg.evaluate("dsLoaded=false;render()"); ok(pg.locator("#view [data-dsopen]").count()==0,"no button before the sheets came")
    pg.evaluate("dsOpen(evWd())"); ok(pg.locator("#dsheet").count()==0,"and no blank sheet"); pg.evaluate("dsLoaded=true;render()")
    print("- the second review")
    HIDE="()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.visibilityState}"
    # filled in the morning: the day is not over, so it is not a hard one yet
    for i in range(4): pg.evaluate("i=>db.collection('tasks').doc('mo'+i).set({id:'mo'+i,title:'مهمة الصباح',area:'work',status:'open',planDate:evWd(),createdAt:1})",i)
    pg.evaluate("(async()=>{await db.collection('daysheet').doc(evWd()).update({status:'open'})})()"); until(pg,"tasks.filter(t=>t.id.startsWith('mo')).length===4&&!dsClosed(dsDoc(evWd()))&&"+IDLE,10000)
    ok(pg.evaluate("dsStats(evWd()).low&&!dsDue()"),"setup: nothing is done yet, and the sheet is not due")
    pg.evaluate("dsOpen(evWd())"); pg.click(TODAY_BTN%"good"); pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')"); pg.wait_for_timeout(300)
    ok(pg.evaluate("!evCfg.hardDays[evWd()]"),"finishing it before its time does not make the day a hard one")
    pg.evaluate("evCfg.sheetTime='11:00'"); ok(pg.evaluate("dsDue()&&dsStats(evWd()).low"),"setup: now its time has come, and the day is still a low one")
    pg.evaluate("dsOpen(evWd())"); pg.click("#dsheet [data-dsfin]"); until(pg,"!document.querySelector('#dsheet')"); ok(until(pg,"evCfg.hardDays[evWd()]===true"),"finished again when it is due: counted as a hard day")
    pg.evaluate("evCfg.sheetTime='23:59';evCfg.hardDays={}")
    # a typed cause, and the page goes away
    pg.evaluate("dsOpen(evWd())"); pg.click(TODAY_BTN%"heavy"); pg.wait_for_timeout(900); pg.fill("#ds-own","قبل القفل"); pg.evaluate(HIDE)
    ok(until(pg,"(dsDocs[evWd()].why||{})['b:قبل القفل']===true") and pg.input_value("#ds-own")=="","a typed cause is kept when the page is hidden")
    ok(pg.evaluate("document.activeElement.id")=="ds-own","and the cursor stays in its box: "+pg.evaluate("document.activeElement.id||document.activeElement.tagName"))
    pg.click("#dsheet [data-dsx]")
    # only the day that is waiting can be put off
    pg.evaluate("([a,b])=>{for(const d of [a,b])db.collection('daysheet').doc(d).update({status:'open'})}",[day(1),T]); until(pg,"!dsClosed(dsDoc(evWd()))&&!dsClosed(dsDoc(evAdd(evWd(),-1)))&&"+IDLE,10000)
    ok(pg.evaluate("dsTarget()")==day(1),"setup: yesterday is the one waiting: "+str(pg.evaluate("dsTarget()")))
    pg.evaluate("dsOpen(evAdd(evWd(),-1))"); ok(pg.locator("#dsheet [data-dssnz]").count()==3,"yesterday, waiting: it can be put off")
    pg.click("#dsheet [data-dsgo='1']"); ok(pg.locator("#dsheet [data-dssnz]").count()==0,"from it to today: putting off today would bring yesterday up again")
    # a note that was read and then changed
    pg.click("#dsheet [data-dsgo='-1']"); pg.evaluate("d=>db.collection('daysheet').doc(d).update({note:'قديمة',noteSeen:true})",day(1)); until(pg,IDLE,10000); pg.evaluate("dsGo(dsDraft.d)")
    pg.fill("#ds-note","ملاحظة جديدة"); d=saved(day(1)); ok(d["note"]=="ملاحظة جديدة" and d["noteSeen"] is False,"a note changed after it was read shows again")
    ok(pg.evaluate("['ds-own','ds-why','ds-note'].map(i=>getComputedStyle(document.getElementById(i)||document.querySelector('#dsheet .ds-in')).textAlign).every(x=>x==='right')"),"the boxes start on the right, also for English")
    # trying the money again keeps the cursor in the window
    pg.evaluate("arrived.ledger=false;dsPaint();weekFail('ledger');db.load=()=>{}"); pg.focus("#dsheet [data-weekretry]"); pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
    ok(pg.evaluate("!!document.activeElement.closest('#dsheet')"),"after a retry the cursor is still in the sheet: "+pg.evaluate("document.activeElement.id||document.activeElement.tagName"))
    pg.evaluate("arrived.ledger=true"); pg.click("#dsheet [data-dsx]")
    ok(not pg.errs,"no script errors %s"%pg.errs[:3])
done()
