# 9 Dec: the end-of-day sheet (test branch). Sections, saving, day reason, snooze/bar, auto-close, next-morning cards.
import sys
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
DOCS="Object.values((db.files['daysheet']||{docs:{}}).docs)"
EVS="Object.values(db.files).filter(f=>f.name.startsWith('events-')).flatMap(f=>Object.values(f.docs))"
with page(1280,800,build=B) as pg:
    pg.wait_for_timeout(600)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evWd(),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); pg.wait_for_timeout(500)
    pg.evaluate("Promise.all(tasks.map(t=>writeRaw(t.id,{planDate:'',ppFrom:today()})))"); pg.wait_for_timeout(300)
    for i in range(4):
        pg.evaluate("write('dst%d',{title:'تاسك شيت %d',area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',status:'open',planDate:evWd(),createdAt:Date.now(),doneAt:null,doneDate:null},true)"%(i,i))
    pg.wait_for_timeout(500)
    pg.evaluate("db.collection('config').doc('eventlog').update({sheetTime:'00:00'})")
    ok(pg.evaluate("dsOn()"),"sheet is on (test branch)")
    pg.tab("today")
    # it opens only when the page's copy is the newest. While an edit is still on its way the answer is no, and it asks again every minute: here the minute's tick comes sooner
    for _ in range(30):
        pg.evaluate("dsTick()")
        if until(pg,"!!document.querySelector('#dsheet')",500): break
    # due from 00:00 -> opens by itself
    ok(pg.locator("#dsheet").count()==1,"opens by itself when due")
    ok(pg.get_attribute("#dsheet .ds-sheet","role")=="dialog","it is a dialog")
    heads=pg.evaluate("[...document.querySelectorAll('#dsheet h3')].map(h=>h.textContent)")
    print(heads)
    for w in ["الورد والروتين","الشعور","السبب","ملخص اليوم","نوتس بكرة"]: ok(w in heads,"section "+w)
    for w in ["النوم","ما أنجزته"]: ok(w not in heads,"no section "+w)
    ok(pg.locator("#ds-from,#ds-to,#ds-cuts").count()==0,"no sleep inputs in the sheet")
    ok(pg.locator("#dsheet [data-dsday]").count()==5,"low day (4 planned, 0 done): day-reason chips shown")
    ok(pg.locator("#dsheet [data-dsrs]").count()==0 and pg.locator("#dsheet [data-dswhy]").count()==1,"per-task reasons are collapsed behind one button")
    pg.click("[data-dswhy]"); ok(pg.locator("#dsheet input[data-dsrt]").count()>=4 and pg.locator("#dsheet [data-dsrs]").count()==0,"button opens one free-text field per task (no preset chips)")
    pg.click("[data-dswhy]"); ok(pg.locator("#dsheet input[data-dsrt]").count()==0,"and closes them again")
    pg.click("[data-dswhy]")
    pg.screenshot(path=S+"/dsheet_laptop.png")
    # external day reason hides the per-task lines
    pg.click("[data-dsday=ext]"); ok(pg.locator("#dsheet input[data-dsrt]").count()==0 and pg.locator("#dsheet [data-dswhy]").count()==0,"external reason hides task reasons and the button")
    pg.click("[data-dsday=ext]"); ok(pg.locator("#dsheet [data-dswhy]").count()==1,"unselect brings the button back")
    pg.click("[data-dsday=tired]")
    pg.click("[data-dsset='energy|7']"); pg.click("[data-dsset='mood|6']")
    ok(pg.get_attribute("[data-dsset='energy|7']","aria-pressed")=="true","energy 7 pressed")
    pg.click("[data-dssum=heavy]"); pg.fill("#ds-why","يوم زحمة"); pg.fill("#ds-note","ابدأ بالمشروع")
    pg.wait_for_timeout(900)
    d=pg.evaluate(DOCS+"[0]"); print(d.get("status"),d.get("energy"),d.get("sleep"))
    ok(d and d["energy"]==7 and d["status"]=="open","draft autosaved while open")
    pg.screenshot(path=S+"/dsheet_filled.png")
    # finish: reasons are prefilled? answer routine via a chip, then finish
    # routine is read from the Daftar: shown as a summary, chips only behind «راجع / عدّل», and never blocks a full finish
    ok(pg.locator("#dsheet [data-dsr]").count()==0 and "من الدفتر" in pg.inner_text("#dsheet"),"routine is a read-only summary from the Daftar (no chips by default)")
    pg.click("[data-dsrout]"); ok(pg.locator("#dsheet [data-dsr]").count()>=1,"«راجع / عدّل» opens the chips for a correction")
    pg.click("#dsheet [data-dsr]"); pg.wait_for_timeout(300)
    pg.fill("#dsheet input[data-dsrt] >> nth=0","اتأجل لأن العميل لسه ما بعتش الملفات"); pg.wait_for_timeout(300)
    pg.click("[data-dsfin]"); pg.wait_for_timeout(900)
    ok(pg.locator("#dsheet").count()==0,"closes after finish")
    d=pg.evaluate(DOCS+"[0]"); ok(d["status"] in ("done","closed"),"saved with status "+d["status"])
    ok(d["note"]=="ابدأ بالمشروع" and d["sum"]["k"]=="heavy","note and summary saved")
    ev=pg.evaluate(EVS+".map(e=>e.type)"); print("events:",ev, pg.evaluate("Object.keys(db.files)"))
    ok("day_reason_set" in ev,"day_reason_set event written")
    ok(pg.evaluate(EVS+".filter(e=>e.type==='reason_set'&&e.reasonText==='اتأجل لأن العميل لسه ما بعتش الملفات').length")==1,"free-text task reason saved as reason_set (reasonText), nothing else invented")
    ok(pg.evaluate("!!evCfg.hardDays[today()]"),"low day recorded in hardDays")
    ok(pg.locator(".ds-bar:visible").count()==0,"no bar after finishing")
    # snooze twice -> bar stays
    pg.evaluate("(()=>{dsDocs={};localStorage.removeItem('ds-snooze');localStorage.removeItem('ds-opened');db.collection('daysheet').doc(evWd()).set({d:evWd(),status:'open'})})()"); pg.wait_for_timeout(700)
    pg.evaluate("dsOpen()"); pg.click("[data-dssnz=\"60\"]"); pg.wait_for_timeout(300)
    ok(pg.locator(".ds-bar:visible").count()==0,"after 1st snooze no bar")
    pg.evaluate("localStorage.setItem('ds-snooze',JSON.stringify({d:evWd(),until:0,n:1}));localStorage.setItem('ds-opened',evWd()+':1')"); pg.evaluate("dsOpen()")
    pg.click("[data-dssnz=\"60\"]"); pg.wait_for_timeout(300); pg.tab("today"); pg.wait_for_timeout(300)
    ok(pg.locator(".ds-bar:visible").count()==1,"after 2nd snooze it stays as a bar")
    pg.click(".ds-bar:visible [data-dsopen]"); ok(pg.locator("#dsheet").count()==1,"bar opens the sheet")
    pg.keyboard.press("Escape"); ok(pg.locator("#dsheet").count()==0,"Escape closes (keeps draft)")
    pg.evaluate("db.collection('config').doc('eventlog').update({since:plusDays(-10)})"); pg.wait_for_timeout(500)
    # catch-up of yesterday, auto-close of an old day
    pg.evaluate("(()=>{const d=evAdd(evWd(),-1);db.collection('daysheet').doc(d).set({d,status:'open',energy:5})})()"); pg.wait_for_timeout(500)
    pg.evaluate("dsTick()"); pg.wait_for_timeout(600)
    ok(pg.evaluate("dsDoc(evAdd(evWd(),-1)).status")=="open","yesterday's unfinished sheet stays open (catch-up in the morning)")
    ok(pg.evaluate("dsPending()[0]")==pg.evaluate("evAdd(evWd(),-1)"),"yesterday is the first pending sheet")
    pg.evaluate("localStorage.removeItem('ds-opened');localStorage.removeItem('ds-snooze')"); pg.evaluate("dsTick()"); pg.wait_for_timeout(500)
    ok(pg.locator("#dsheet").count()==1 and "امبارح" not in "" and pg.evaluate("dsDraft.d")==pg.evaluate("evAdd(evWd(),-1)"),"opens by itself for yesterday on the first visit")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
    ok(pg.locator(".ds-bar:visible").count()==1 and "امبارح" in pg.inner_text(".ds-bar:visible"),"bar says yesterday's sheet is not filled")
    # 22 Dec (Malek): beside the tasks, not above them, when there is a side panel
    vis=lambda s:pg.locator(s+":visible").count()
    ok(vis("#view .ds-bar")==0 and vis("#dock-empty .ds-bar")==1,"on a wide screen the reminder is in the side panel"); pg.click("#dock-empty .ds-bar [data-dsopen]"); ok(pg.locator("#dsheet").count()==1,"and opens the sheet"); pg.keyboard.press("Escape"); ok(until(pg,"!!document.querySelector('#dock-empty .ds-bar')"),"closed without finishing: the reminder is back")
    pg.set_viewport_size({"width":400,"height":850}); pg.evaluate("render()"); ok(vis("#view .ds-bar")==1 and vis(".ds-bar")==1,"no room for a panel: it stays on the page"); pg.set_viewport_size({"width":1280,"height":800}); pg.evaluate("render()")
    pg.evaluate("(()=>{const d=evAdd(evWd(),-3);db.collection('daysheet').doc(d).set({d,status:'open'})})()"); pg.wait_for_timeout(300)
    pg.evaluate("dsTick()"); pg.wait_for_timeout(500)
    ok(pg.evaluate("dsDoc(evAdd(evWd(),-3)).status")=="partial","an older day (2+ days back) closes as partial")
    pg.evaluate("(()=>{const d=evAdd(evWd(),-1);const x=dsDoc(d);x.status='done';dsDocs[d]=x;db.collection('daysheet').doc(d).set(x)})()")
    # next morning cards: note + day-reason question for a low day
    pg.evaluate("(()=>{const p=evAdd(evWd(),-1);dsDocs[p]={...dsDoc(p),note:'سطر امبارح',noteSeen:false,dayReason:null,dayAsked:false,status:'done'};tasks.forEach(t=>{});})()")
    pg.evaluate("(()=>{const p=evAdd(evWd(),-1);for(let i=0;i<3;i++)writeRaw('old'+i,{title:'قديم'+i,status:'open',planDate:p,area:'study',kind:'',pri:'blue',client:'',stage:'',due:'',notes:'',createdAt:Date.now(),doneAt:null,doneDate:null},true).catch(()=>{})})()")
    pg.evaluate("render()"); pg.wait_for_timeout(300); pg.tab("today")
    print(pg.evaluate("dsCards().length"))
    # 23 Dec (Malek): the morning cards are beside the tasks too, on a wide screen; without the side panel they stay on the page
    ok("سطر امبارح" in pg.inner_text("#dock-empty"),"yesterday's note shows in the side panel"); vis=lambda s:pg.locator(s+":visible").count()
    ok(vis("#view .ds-card")==0 and vis("#dock-empty .ds-card[role=region]")==2,"the note and the question are not above the tasks")
    fit=pg.evaluate("[...document.querySelectorAll('#dock-empty .ds-card[role=region]')].map(c=>{const r=c.getBoundingClientRect();return [...c.querySelectorAll('button')].every(b=>{const x=b.getBoundingClientRect();return x.left>=r.left&&x.right<=r.right&&x.height>=40})})"); ok(fit==[True,True],"their buttons fit inside the narrow panel %s"%fit)
    pg.set_viewport_size({"width":400,"height":850}); pg.evaluate("render()"); ok(vis("#view .ds-card")==2 and vis(".ds-card[role=region]")==2,"on a phone they stay on top of the page"); pg.set_viewport_size({"width":1280,"height":800}); pg.evaluate("render()")
    pg.click("#dock-empty [data-dsnote]"); ok(until(pg,"!document.querySelector('#dock-empty [data-dsnote]')"),"«تمام» closes the note from the panel")
    pg.click("#dock-empty [data-dsmorn$='|skip']"); ok(until(pg,"!document.querySelector('#dock-empty [data-dsmorn]')"),"and the question is answered from there")
    ok(pg.errs==[] if hasattr(pg,"errs") else True,"no errors")

# five prayers button in the routine settings, grouped in the sheet
with page(1280,800,build=B) as pg:
    pg.wait_for_timeout(600)
    pg.tab("settings"); pg.wait_for_timeout(400)
    ok(pg.locator("[data-srtpray]").count()==1,"settings has «+ الصلوات الخمس»")
    pg.click("[data-srtpray]"); pg.wait_for_timeout(300)
    ok(pg.evaluate("setDraft.routine.filter(i=>/^p_/.test(i.id)).length")==5,"five prayers added to the routine draft")
    ok(pg.evaluate("setDraft.routine[0].t")=="الفجر","prayers come first")
    # click and read the toast in one step: a late «اتحفظ ✓» toast from the first click's save could land between the two calls
    ok("موجودة" in pg.evaluate("()=>{document.querySelector('[data-srtpray]').click();return document.querySelector('#toast').textContent}"),"second click does not duplicate")
    ok(pg.evaluate("setDraft.routine.filter(i=>/^p_/.test(i.id)).length")==5,"still five")
    pg.evaluate("routineItems=[...DS_PRAY.map(p=>({...p})),{id:'ward',t:'الورد'}]")
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evWd(),reasons:EV_DEF,hardDays:{},sheetTime:'00:00'})"); pg.wait_for_timeout(1500)
    pg.evaluate("dsOpen()"); pg.wait_for_timeout(300)
    heads=pg.evaluate("[...document.querySelectorAll('#dsheet h3')].map(h=>h.textContent)")
    ok("الورد والروتين" in heads,"sheet has one routine section: %s"%heads)
    pg.evaluate("routineItems=[...DS_PRAY.map(p=>({...p})),{id:'ward',t:'الورد'}];routineDays[evWd()]={d:evWd(),done:{}};dsPaint()")   # start from a day with nothing ticked: the fixtures tick «ward» on some days
    ok("الصلاة: اتعمل 0 من 5" in pg.inner_text("#dsheet") and "الروتين: اتعمل 0 من 1" in pg.inner_text("#dsheet"),"summary counts prayers and rest from the Daftar")
    pg.evaluate("routineDays[evWd()]={d:evWd(),done:{p_fajr:true,p_dhuhr:true,ward:true}};dsPaint()")
    ok("الصلاة: اتعمل 2 من 5" in pg.inner_text("#dsheet") and "الروتين: اتعمل 1 من 1" in pg.inner_text("#dsheet"),"ticked items on Today show up in the sheet without asking")
    pg.click("[data-dsrout]"); ok(pg.locator("#dsheet [data-dsr^=p_]").count()==5,"five prayer chips behind the revision button")
done()
