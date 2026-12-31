# 31 Dec: the monthly step (#280): one step chosen from a month's report for the next month, changed and removed, and shown in that
# month's report with the heavy days before and after. All data is invented.
import sys, json
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
IDLE="Object.values(db.files).every(f=>f.fresh)&&!db.busy()"
IDEA="لا عمل بعد الساعة 1 ليلاً"
def sheet(d,k,why=()):
    return {"d":d,"status":"done","sum":{"k":k,"why":""},"why":{w:True for w in why},"sleep":{"from":"","to":"","cuts":0,"min":0},"upd":1}
with page(400,900,build=B) as pg:
    pg.wait_for_timeout(600)
    P=pg.evaluate("mnyShift(evWd().slice(0,7),-1)"); Q=pg.evaluate("mnyShift(evWd().slice(0,7),-2)"); C=pg.evaluate("evWd().slice(0,7)")
    of=lambda m,n:"%s-%02d"%(m,n)
    pg.evaluate("d=>localStorage.setItem('ds-opened',d+':0')",pg.evaluate("evAdd(evWd(),-1)"))
    pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-200),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})")
    ok(until(pg,"dsOn()&&dsLoaded&&"+IDLE,10000),"sheet is on")
    rated=lambda m,k,a,b,why=():[sheet(of(m,n),k,why) for n in range(a,b+1)]
    for d in rated(P,"heavy",1,4,["sleep"])+rated(P,"heavy",5,6,["client"])+rated(P,"good",7,16):
        pg.evaluate("x=>db.collection('daysheet').doc(x.d).set(x)",d)
    # a step of another month is already stored
    pg.evaluate("db.collection('config').doc('monthstep').patch({steps:{'2000-01':{t:'خطوة قديمة',c:[],d:'2000-01-01'}}},{steps:'map'},{steps:{}})")
    ok(until(pg,"dsDocs['%s']&&"%of(P,16)+IDLE,15000),"invented sheets are stored")
    steps=lambda:(pg.gh.load_json("config").get("monthstep") or {}).get("steps") or {}
    def stored(test,what):
        for _ in range(100):
            if test(steps()): break
            pg.wait_for_timeout(100)
        ok(test(steps()),what+": "+json.dumps(steps(),ensure_ascii=False))
    card=lambda:pg.inner_text("#view .an-mr-step")
    chip=lambda:pg.locator("#view [data-mridea]",has_text=IDEA)
    saved=lambda:" ".join(pg.locator("#view .an-mr-step .mr-said").all_inner_texts())

    print("- choosing")
    pg.evaluate("dsClose();goView('analytics')"); pg.click("#view [data-antab=report]")
    ok(pg.locator("#view .an-mr-step").count()==1 and "خطوة واحدة لشهر" in card(),"last month's report asks for one step")
    ok(chip().count()==1 and "الرد على العملاء" not in card(),"the ideas are for the cause that came back most")
    ok("اضغط على فكرة لحفظها" in card() and "عدد الأيام الثقيلة التي فيها «قلة النوم»" in card(),"it says that a press saves, and which number is looked at: "+card())
    ok(pg.evaluate("getComputedStyle(document.querySelector('#mr-step'),'::placeholder').color===getComputedStyle(document.querySelector('#view .an-mr-step .ds-dim')).color"),"the hint inside the box is as dark as the other dim text")
    # another device chose a step for one more month, and this page has not heard of it
    far=pg.gh.load_json("config"); far["monthstep"]["steps"]["2000-02"]={"t":"من جهاز آخر","c":[],"d":"2000-02-01"}
    pg.gh.put_text("data/config.json",json.dumps(far,ensure_ascii=False))
    chip().focus(); pg.keyboard.press("Enter")   # by keyboard: a redraw keeps the focus for who moves that way
    stored(lambda s:(s.get(C) or {}).get("t")==IDEA and s[C]["c"]==["sleep"],"the idea is stored for the next month with its cause")
    ok("2000-01" in steps() and "2000-02" in steps(),"the steps of other months stay, also one this page never saw")
    ok(chip().get_attribute("aria-pressed")=="true","it shows as chosen")
    until(pg,IDLE,10000)
    ok(pg.evaluate("'mridea' in document.activeElement.dataset"),"and the focus stays on the idea")

    print("- changing")
    pg.fill("#mr-step","أنام قبل الثانية"); pg.evaluate("render()")
    ok(pg.input_value("#mr-step")=="أنام قبل الثانية" and pg.evaluate("document.activeElement.id")=="mr-step","typed text and focus stay over a redraw")
    pg.evaluate("document.activeElement.blur();render()")
    ok(pg.input_value("#mr-step")=="أنام قبل الثانية","and without the focus")
    pg.click("#view [data-mr='1']"); pg.click("#view [data-mr='-1']")
    ok(pg.input_value("#mr-step")=="أنام قبل الثانية","and after looking at another month")
    pg.focus("#mr-step"); pg.keyboard.press("Enter")
    stored(lambda s:(s.get(C) or {}).get("t")=="أنام قبل الثانية","Enter saves the typed step")
    ok(chip().get_attribute("aria-pressed")=="false" and saved()=="أنام قبل الثانية" and pg.input_value("#mr-step")=="","it is shown as the saved step, the box is empty again, and the idea is not chosen")
    pg.fill("#mr-step","كلام لم يُحفظ"); pg.click("#view [data-mr='1']"); pg.click("#view [data-mr='-1']")
    ok(saved()=="أنام قبل الثانية" and pg.input_value("#mr-step")=="كلام لم يُحفظ","words that were not saved do not hide the saved step")
    pg.fill("#mr-step","خطوة أخرى"); pg.keyboard.press("Enter"); stored(lambda s:(s.get(C) or {}).get("t")=="خطوة أخرى","replaced with Enter")
    pg.click("#toast button"); stored(lambda s:(s.get(C) or {}).get("t")=="أنام قبل الثانية","undone, with the cursor still in the box")
    ok(until(pg,"document.querySelector('#view .an-mr-step .mr-said').innerText==='أنام قبل الثانية'") and pg.input_value("#mr-step")=="","and the undone words are gone from the card")
    pg.click("#view [data-mredit]")
    ok(pg.input_value("#mr-step")=="أنام قبل الثانية" and pg.evaluate("document.activeElement.id")=="mr-step","the saved step can be put back in the box to be changed")
    pg.fill("#mr-step","كلام جديد"); pg.click("#view [data-mredit]"); ok(pg.input_value("#mr-step")=="أنام قبل الثانية","also over other words")
    ok(pg.evaluate("document.activeElement.dataset.k")=="mr-change","without the cursor in the box: a phone's keyboard would cover the undo")
    pg.click("#toast button"); ok(until(pg,"document.querySelector('#mr-step').value==='كلام جديد'") and pg.evaluate("m=>mrDraft[m]",C)=="كلام جديد","which undo brings back")
    pg.fill("#mr-step",""); ok(saved()=="أنام قبل الثانية","an emptied box does not look like no step")
    pg.fill("#mr-step","   "); pg.click("#view [data-mrsave]")
    ok("اكتب خطوتك أولاً" in card() and pg.evaluate("m=>mrSteps[m].t",C)=="أنام قبل الثانية","an empty step is not saved, and it says so under the box")
    ok(pg.evaluate("(()=>{const b=document.activeElement,e=document.getElementById(b.getAttribute('aria-describedby'));return b.id==='mr-step'&&b.getAttribute('aria-invalid')==='true'&&!!e&&e.innerText.includes('اكتب خطوتك')})()"),"the cursor goes to the box, which names its error")
    pg.fill("#mr-step","ثانية"); ok("اكتب خطوتك أولاً" not in card() and not pg.get_attribute("#mr-step","aria-invalid"),"the message goes when the box changes")
    pg.fill("#mr-step","أنام مبكرًا"); pg.click("#view [data-mrsave]")
    stored(lambda s:(s.get(C) or {}).get("t")=="أنام مبكرًا","the save button saves")

    print("- the next month's report")
    pg.click("#view [data-mr='1']")
    ok("أنام مبكرًا" in pg.inner_text("#view .an-mr-after"),"it states the step, though the month has few days")
    ok("بعد انتهاء الشهر" in pg.inner_text("#view .an-mr-after") and "أقل مما" not in pg.inner_text("#view .an-mr-after"),"and compares nothing while the month runs")
    pg.click("#view [data-mr='-1']")

    print("- replacing, and what is typed")
    chip().click(); stored(lambda s:(s.get(C) or {}).get("t")==IDEA,"an idea over a typed step")
    pg.click("#toast button")
    stored(lambda s:(s.get(C) or {}).get("t")=="أنام مبكرًا","undo brings the replaced step back")
    pg.fill("#mr-step","لم أحفظها بعد"); pg.click("#view [data-mrdrop]"); stored(lambda s:s.get(C) is None,"removed while something is typed")
    ok(pg.input_value("#mr-step")=="لم أحفظها بعد","removing keeps what was typed and not saved")
    ok(pg.evaluate("document.activeElement.dataset.k")=="mr-save","the focus goes to the save button: no keyboard opens over the undo")
    pg.click("#view [data-mrsave]"); stored(lambda s:(s.get(C) or {}).get("t")=="لم أحفظها بعد","and it can be saved")

    print("- a save that fails")
    pg.evaluate("""()=>{window.__col=db.collection;db.collection=function(n){const c=__col.call(db,n);
      return n!=='config'?c:{doc:id=>({patch:()=>Promise.reject(new Error('no'))})}}}""")
    pg.fill("#mr-step","لن تصل"); pg.click("#view [data-mrsave]")
    ok(until(pg,"$('#toast').textContent.includes('تعذّر الحفظ')"),"it says so")
    ok(pg.input_value("#mr-step")=="لن تصل" and pg.evaluate("m=>mrSteps[m].t",C)=="لم أحفظها بعد","the text stays, the stored step is as it was")
    pg.click("#view [data-mrdrop]")
    ok(pg.evaluate("m=>(mrSteps[m]||{}).t",C)=="لم أحفظها بعد" and pg.input_value("#mr-step")=="لن تصل","nor is it removed")
    pg.evaluate("db.collection=__col")
    pg.fill("#mr-step","أنام مبكرًا"); pg.click("#view [data-mrsave]"); stored(lambda s:(s.get(C) or {}).get("t")=="أنام مبكرًا","saved again")

    print("- removing")
    pg.click("#view [data-mrdrop]")
    stored(lambda s:s.get(C) is None,"the step is removed")
    ok(pg.locator("#view [data-mrdrop]").count()==0,"the button goes")
    pg.click("#toast button")
    stored(lambda s:(s.get(C) or {}).get("t")=="أنام مبكرًا","undo brings it back")
    chip().click(); stored(lambda s:(s.get(C) or {}).get("t")==IDEA,"chosen again")
    chip().click(); stored(lambda s:s.get(C) is None,"pressing the chosen idea removes it")
    # a double tap: two presses at one place of the screen, while the first one moves what is under the finger
    size=pg.viewport_size; pg.set_viewport_size({"width":360,"height":740})
    def twice(i,say):
        pg.wait_for_timeout(450); b=pg.locator("#view [data-mridea]").nth(i); b.evaluate("x=>x.scrollIntoView({block:'center',behavior:'instant'})"); t=b.get_attribute("data-mridea"); at=b.bounding_box()
        pg.mouse.dblclick(at["x"]+at["width"]/2,at["y"]+at["height"]/2); pg.wait_for_timeout(200)
        ok(pg.evaluate("m=>(mrSteps[m]||{}).t",C)==t and pg.evaluate("document.activeElement.id")!="mr-step",say)
    twice(1,"a double tap on the second idea, where the delete button comes, chooses it")
    twice(0,"and on the first one, with a step already saved")
    pg.set_viewport_size(size); pg.wait_for_timeout(450)
    pg.locator("#view [data-mridea]").nth(1).focus(); pg.keyboard.press("Enter"); pg.keyboard.press("Enter")
    ok(pg.evaluate("m=>(mrSteps[m]||{}).t",C)==pg.locator("#view [data-mridea]").nth(1).get_attribute("data-mridea"),"Enter pressed twice at once chooses it too")
    pg.wait_for_timeout(450); pg.click("#view [data-mredit]"); chip().click()
    ok(pg.input_value("#mr-step")=="" and saved()==IDEA,"an idea over a step that was being changed: its words do not stay in the box")
    pg.click("#toast button"); pg.wait_for_timeout(450); pg.click("#view [data-mredit]")
    pg.evaluate("()=>{const b=document.querySelector('#view [data-mrdrop]');b.click()}")   # as a phone that leaves the cursor in the box
    ok(until(pg,"!document.querySelector('#view .an-mr-step .mr-said')") and pg.input_value("#mr-step")=="","nor the words of a removed step")
    pg.evaluate("d=>{window.__one=dsDocs;dsDocs={...dsDocs};for(const k in dsDocs)if((dsDocs[k].sum||{}).k==='heavy')dsDocs[k]={...dsDocs[k],why:{sleep:true,client:true}};mrSteps={};render()}")
    pg.wait_for_timeout(450); chip().click()
    ok(pg.evaluate("m=>mrSteps[m].c.join()",C)=="sleep","causes tie: an idea is looked at for its own cause")
    pg.evaluate("m=>mrStepSet(m,'خطوة مكتوبة')",C); ok(pg.evaluate("m=>mrSteps[m].c.join()",C)=="sleep,client","and typed words for each of them")
    pg.evaluate("()=>{dsDocs=__one;render()}")

    print("- phone and dark")
    pg.set_viewport_size({"width":360,"height":740})
    pg.fill("#mr-step","x"*80); pg.click("#view [data-mrsave]"); stored(lambda s:(s.get(C) or {}).get("t")=="x"*80,"a long step")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"no sideways scroll on a 360px phone")
    ok(pg.evaluate("Math.min(...[...document.querySelectorAll('#view .an-mr-step button,#view .an-mr-step input')].map(b=>b.getBoundingClientRect().height))")>=43.5,"everything in the card can be pressed")
    pg.fill("#mr-step",""); pg.screenshot(path=S+"/month_step_phone.png",full_page=True)

    print("- what the report says")
    # months made in the page: nothing is stored
    def month(sheets,steps=None,m=None,money=True,state=True,on=""):
        return pg.evaluate("""([m,sheets,steps,money,state,on])=>{const was=[dsDocs,ldM,mnyOn,mrMonth,mrSteps,arrived.config,mrDraft],now=Date.now;
          if(on){const at=new Date(on+'T12:00').getTime();Date.now=()=>at}
          dsDocs={};sheets.forEach(x=>dsDocs[x.d]=x);ldM={};mnyOn=money;mrMonth=m;mrSteps=steps;arrived.config=state;mrDraft={};
          const el=document.createElement('div');el.innerHTML=monthReport();[dsDocs,ldM,mnyOn,mrMonth,mrSteps,arrived.config,mrDraft]=was;Date.now=now;
          const q=s=>(el.querySelector(s)||{}).textContent||'';
          return {after:q('.an-mr-after'),step:q('.an-mr-step'),ideas:el.querySelectorAll('[data-mridea]').length,box:!!el.querySelector('#mr-step'),img:!!el.querySelector('img'),retry:!!el.querySelector('[data-weekretry]')}}""",[m or P,sheets,{} if steps is None else steps,money,state,on])
    step=lambda c,d=None,t="خطوة مخترعة":{P:{"t":t,"c":c,"d":d or of(Q,28)}}
    two=lambda a,b,na=20,nb=20,k="sleep":(rated(Q,"heavy",1,a,[k]) if a else [])+rated(Q,"good",a+1,na)+(rated(P,"heavy",1,b,[k]) if b else [])+rated(P,"good",b+1,nb)
    r=month(two(6,2),step(["sleep"]))
    ok("خطوة مخترعة" in r["after"] and "6 من 20" in r["after"] and "2 من 20" in r["after"],"the step with the heavy days before and after: "+r["after"])
    ok("أقل مما" in r["after"] and "لا تعني أن الخطوة هي السبب" in r["after"],"fewer, and no claim of a cause")
    r=month(two(2,8),step(["sleep"])); ok("أكثر مما" in r["after"],"more: "+r["after"])
    r=month(two(4,3),step(["sleep"])); ok("لا يوجد فرق واضح" in r["after"],"one day is no difference: "+r["after"])
    r=month(two(6,2,na=30,nb=15),step(["sleep"])); ok("لا يوجد فرق واضح" in r["after"],"the shares are compared, not the counts: "+r["after"])
    r=month(two(6,2,na=13),step(["sleep"]))
    ok("6 من 13" in r["after"] and "أقل مما" not in r["after"] and "14" in r["after"],"13 rated days before: counts, no conclusion: "+r["after"])
    r=month(two(6,2,nb=13),step(["sleep"])); ok("أقل مما" not in r["after"],"nor with 13 after: "+r["after"])
    r=month(two(6,2),step([])); ok("الأيام الثقيلة" in r["after"] and "قلة النوم" not in r["after"],"a step with no cause compares heavy days: "+r["after"])
    r=month(two(6,2),step(["sleep","client"])); ok("قلة النوم" in r["after"] and "ضغط العملاء" in r["after"],"causes that tied are each compared")
    r=month(two(6,2,k="b:زحمة"),step(["b:زحمة"])); ok("زحمة" in r["after"] and "6 من 20" in r["after"],"a cause the user typed: "+r["after"])
    r=month(two(6,2),step(["sleep"],of(P,9))); ok("تشمل أيامًا قبلها" in r["after"],"chosen inside the month: it says so")
    r=month(two(6,2),step(["sleep"],t="<img src=x onerror=alert(1)>")); ok(not r["img"] and "<img" in r["after"],"the step is shown as text")
    running={C:{"t":"خطوة مخترعة","c":["sleep"],"d":of(P,28)}}
    r=month(rated(P,"heavy",1,6,["sleep"])+rated(P,"good",7,20)+rated(C,"good",1,20),running,C,on=of(C,27))
    ok("لم ينته" in r["after"] and "أقل مما" not in r["after"] and "0 من 20" in r["after"],"a month still running is not compared: "+r["after"])
    r=month(rated(P,"good",1,20),running,C,on=of(C,1)); ok("0 من 0" not in r["after"] and "لا توجد أيام مسجلة" in r["after"] and "الأرقام" not in r["after"],"nothing rated yet, so nothing about numbers: "+r["after"])
    r=month(rated(Q,"good",1,20),step(["sleep"],of(P,9))); ok("لا توجد أيام مسجلة" in r["after"] and "بعد" not in r["after"].split("لا توجد")[1] and "الأرقام" not in r["after"],"nor when the month is over: "+r["after"])
    r=month(two(9,11,na=14,nb=14),step(["sleep"])); ok("أكثر مما" in r["after"],"exactly two days is a difference: "+r["after"])
    r=month(two(1,3),step(["sleep"])); ok("أكثر مما" in r["after"],"also from one to three: "+r["after"])
    r=month(two(3,1),step(["sleep"])); ok("أقل مما" in r["after"],"and from three to one: "+r["after"])
    ok(month(two(6,2),{})["after"]=="","no step, no card about it")
    r=month(rated(P,"good",1,14)); ok(r["box"] and r["ideas"]==0,"no heavy day: the box, no ideas")
    r=month(rated(P,"heavy",1,3,["sleep"])+rated(P,"heavy",4,6,["client"])+rated(P,"good",7,14)); ok(r["ideas"]==2,"a tie: one idea for each: %s"%r["ideas"])
    r=month(rated(P,"heavy",1,3,["b:زحمة"])+rated(P,"good",4,14),money=False); ok(r["box"] and r["ideas"]==0,"a typed cause, money off: the box, no ideas")
    r=month(rated(P,"good",1,13)); ok(not r["box"],"too few days: no step is asked for")
    r=month(rated(P,"good",1,13),{C:{"t":"خطوة مخترعة","c":[],"d":of(P,1)}}); ok(r["box"],"unless one is stored: it can still be changed")
    r=month(rated(Q,"good",1,20),m=Q); ok(not r["box"],"an older month asks for nothing")
    r=month(two(6,2),state=False); ok("جارٍ التحميل" in r["step"] and not r["box"] and r["after"]=="","while loading it says so, and offers nothing")
    r=month(two(6,2),state="bad"); ok(r["retry"] and "خطوة الشهر" in r["step"] and "المحافظ" not in r["step"],"failed: a retry, named after the step: "+r["step"])
    pg.evaluate("""([p,sheets])=>{window.__was=[dsDocs,mrSteps];dsDocs={};sheets.forEach(x=>dsDocs[x.d]=x)}""",[P,rated(P,"heavy",1,4,["sleep"])+rated(P,"good",5,8)])
    pg.evaluate("async c=>{mrSteps={[c]:{t:'قديمة',c:['client'],d:'2000-01-01'}};await mrStepSet(c,'معدّلة')}",C)
    ok(pg.evaluate("c=>mrSteps[c].c.join()",C)=="client","with too few rated days an edit concludes no new cause, the old one stays")
    pg.evaluate("c=>{mrSteps={};return mrStepSet(c,'جديدة')}",C)
    ok(pg.evaluate("c=>mrSteps[c].c.length",C)==0,"and a new step gets none")
    pg.evaluate("()=>{[dsDocs,mrSteps]=__was}")
    r=month(two(6,2),{P:{"t":5,"c":"x"},C:"x"}); ok(r["after"]=="" and r["box"],"a stored value of another shape is no step")
    if B==SB_BUILD:
        good=pg.evaluate("()=>BT_ROW.config({steps:{'2027-01':{t:'a',c:['sleep'],d:'2027-01-01'},'2027-02':null}},'monthstep')")
        bad=pg.evaluate("()=>[{steps:[1]},{steps:{a:{t:1}}},{steps:{a:{t:'a',c:[1]}}},{steps:{a:{t:'a',d:'<b>'}}}].some(v=>BT_ROW.config(v,'monthstep'))")
        ok(good and not bad,"a restored file is checked")
        until(pg,IDLE,10000)
        pg.evaluate("c=>btAddRows({config:{monthstep:{steps:{'1999-01':{t:'من ملف',c:[],d:'1999-01-01'},[c]:{t:'لا تغيّر',c:[],d:'1999-01-01'}}}}},()=>{})",C)
        stored(lambda s:(s.get("1999-01") or {}).get("t")=="من ملف" and s[C]["t"]!="لا تغيّر","a restored file adds the months the account does not have, and changes none it has")
        # the answer cannot be asked for: what this page holds may be old, so nothing is added over another device's step
        said=pg.evaluate("""async()=>{const l=[],was=db.current;db.current=async()=>false;
          await btAddRows({config:{monthstep:{steps:{'1999-02':{t:'من ملف',c:[],d:'1999-02-01'}}}}},x=>l.push(x));db.current=was;return l.join(' ')}""")
        ok(pg.evaluate("!mrSteps['1999-02']") and "خطوات الشهر" in said,"no fresh answer: the steps are left out, and it says so: "+said)
    ok(pg.evaluate("movedTitle('config','monthstep',{})")=="خطوة الشهر","an edit sent late, after the notebook moved, is named")
    pg.set_viewport_size({"width":400,"height":900})
    ok(not pg.errs,"no script errors %s"%pg.errs[:3])
done()
