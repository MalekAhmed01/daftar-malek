from harness import *
import datetime
EVS="Object.values(db.files).filter(f=>f.name.startsWith('events-')).flatMap(f=>Object.values(f.docs))"
def info(pg):
    return pg.evaluate("(()=>{const t=tasks.find(x=>x.id==='uitask');return t?{pd:t.planDate,pp:t.pp||[],n:evCount(t),inToday:inToday(t)}:null})()")
with page(1280,800) as pg:
    pg.wait_for_timeout(500)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:plusDays(-10),reasons:EV_DEF,hardDays:{}})"); pg.wait_for_timeout(300)
    pg.evaluate("(()=>{const d=evAdd(evWd(),-1);db.collection('daysheet').doc(d).set({d,status:'done'})})()"); pg.wait_for_timeout(500)
    pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{ppFrom:today()})))"); pg.wait_for_timeout(300)
    pg.evaluate("write('uitask',{title:'تاسك الاختبار الحقيقي',area:'study',kind:'',pri:'red',client:'',stage:'',due:'',notes:'',status:'open',planDate:today(),createdAt:Date.now()-5*864e5,doneAt:null,doneDate:null},true)"); pg.wait_for_timeout(300)
    pg.tab("today"); pg.wait_for_timeout(300)
    row=pg.locator('button[data-tomorrow="uitask"]')
    ok(row.count()==1 and row.inner_text().strip()=="أجّل","real «أجّل» button is on the Today row")
    for day in (1,2,3):
        # put the task back on today's plan (as the user would on the day), click the REAL button
        pg.evaluate("writeRaw('uitask',{planDate:today()})"); pg.wait_for_timeout(300)
        pg.tab("today")
        pg.screenshot(path=S+"/evui_day%d_before.png"%day)
        pg.locator('button[data-tomorrow="uitask"]').click(); pg.wait_for_timeout(1500)
        i=info(pg); print("after click",day,i, "toast:",pg.evaluate("(document.querySelector('#toast')||{}).innerText"))
        pg.screenshot(path=S+"/evui_day%d_after.png"%day)
        tx=pg.evaluate("document.querySelector('#toast').innerText")
        # 15 Dec (#91): «أجّل» now moves to tomorrow with «رجوع»; the count warning joins that toast from the 2nd time on
        exp={1:"بكره",2:"المرة الجاية هتحتاج قرار",3:"لازم قرار"}[day]
        ok(exp in tx and not pg.evaluate("document.querySelector('#toast').hidden"),"real click %d: visible toast says '%s' (got: %s)"%(day,exp,tx))
        ok(i["n"]==day,"real click %d: counter = %d"%(day,day))
        if day==3: until(pg,"!!document.getElementById('ev-sheet')",9000)
        else: pg.wait_for_timeout(5600)
        ok(pg.locator("#ev-sheet").count()==(1 if day==3 else 0),"real click %d: forced sheet %s"%(day,"opens" if day==3 else "does not open"))
        ok("يوم صعب" not in pg.inner_text("body") and pg.locator("[data-evhard]").count()==0,"no «يوم صعب» button/text on screen")
        # next day: shift the task's recorded miss one day back to emulate a day passing
        pg.evaluate("(()=>{const t=tasks.find(x=>x.id==='uitask');const sh=d=>{const x=new Date(d);x.setDate(x.getDate()-1);return x.toLocaleDateString('sv')};return writeRaw('uitask',{pp:(t.pp||[]).map(sh)})})()"); pg.wait_for_timeout(300)
    done()
