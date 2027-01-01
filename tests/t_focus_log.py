# #66: a session that was forgotten is logged on its own day, and a session of any day can be corrected. Both stores.
import datetime
import testclock
from harness import *
day=lambda n:(testclock.today()+datetime.timedelta(days=n)).isoformat()
rows=lambda pg:pg.evaluate("[...document.querySelectorAll('#view .ses')].map(x=>x.querySelector('.st').innerText.trim()+'|'+x.querySelector('input').value)")
store=lambda pg:pg.gh.load_json("focus")
def stored(pg,test,what):
    for _ in range(80):
        if test(store(pg)): break
        pg.wait_for_timeout(100)
    ok(test(store(pg)),what)
head=lambda pg:pg.inner_text("#view .sl-nav")
def work(build):
    print("==",build)
    with page(400,900,build=build) as pg:
        pg.evaluate("""([y,w])=>{const t=(id,x)=>write(id,{title:id,area:'work',pri:'blue',status:'open',planDate:today(),kind:'',client:'',createdAt:1,...x},true),s=(id,x)=>sesCol.doc(id).set({taskId:'a',title:'مهمة أولى',area:'work',client:'',min:25,at:Date.now(),...x});
          return Promise.all([...sessions.map(x=>sesCol.doc(x.id).delete()),t('a',{title:'مهمة أولى'}),t('b',{title:'مهمة ثانية',area:'study',planDate:''}),t('c',{title:'انتهت قبل أيام',status:'done',doneDate:w,client:'عميل'}),s('s1',{date:y,min:40}),s('s2',{date:w,min:15}),s('s3',{date:today(),min:25})])}""",[day(-1),day(-3)])
        ok(until(pg,"sessions.length===3&&tasks.some(t=>t.id==='c')"),"setup"); stored(pg,lambda d:set(d)=={"s1","s2","s3"},"setup: stored"); pg.tab("focus")
        print("- the days")
        ok(rows(pg)==["مهمة أولى|25"] and "25" in head(pg),"today's sessions, with their sum"); ok(pg.is_disabled("#view [data-sl='1']"),"there is no tomorrow")
        pg.click("#view [data-sl='-1']"); ok(rows(pg)==["مهمة أولى|40"] and "40" in head(pg),"yesterday's: %s %s"%(rows(pg),head(pg))); ok(pg.evaluate("document.activeElement.dataset.sl")=="-1" and until(pg,"$('#toast-say').textContent.length>3"),"the keyboard stays on the arrow, and the day is said aloud")
        pg.click("#view [data-sl='-1']"); ok(rows(pg)==[] and "لا توجد جلسات" in pg.inner_text("#view .sl"),"a day with none says so"); pg.click("#view [data-sl='-1']"); ok(rows(pg)==["مهمة أولى|15"],"three days ago")
        print("- correcting")
        pg.fill("#view .ses input","20"); pg.keyboard.press("Tab"); stored(pg,lambda d:d["s2"]["min"]==20,"the minutes of an old session"); ok(until(pg,"document.querySelector('#view .sl-nav').innerText.includes('20')"),"and the day's sum follows")
        pg.click("#view [data-sestask]"); ok(until(pg,"document.querySelector('.pop')") and "مهمة ثانية" in pg.inner_text(".pop") and "انتهت قبل أيام" in pg.inner_text(".pop"),"a press on its task offers the others, also finished ones"); ok(pg.evaluate("(()=>{const p=document.querySelector('.pop');p.scrollTop=1e6;const r=p.getBoundingClientRect(),l=p.lastElementChild.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight&&l.bottom<=innerHeight})()"),"a long menu stays on the screen and scrolls to its end"); pg.locator(".pop button",has_text="انتهت قبل أيام").click()
        stored(pg,lambda d:(d["s2"]["taskId"],d["s2"]["title"],d["s2"]["client"],d["s2"]["min"])==("c","انتهت قبل أيام","عميل",20),"its task is changed, with the client"); ok(pg.evaluate("document.querySelector('.pop')===null"),"the menu closes"); ok(until(pg,"document.querySelector('#view .ses .st').innerText.includes('انتهت قبل أيام')"),"and shown")
        pg.click("#toast button"); stored(pg,lambda d:(d["s2"]["taskId"],d["s2"]["area"],d["s2"]["client"])==("a","work",""),"undo puts the task back")
        pg.click("#view [data-sestask]"); pg.locator(".pop button",has_text="من غير تاسك").click(); stored(pg,lambda d:d["s2"]["taskId"]=="" and d["s2"]["area"]=="","or no task at all")
        pg.evaluate("sesCol.doc('s2').delete()"); until(pg,"!sessions.some(s=>s.id==='s2')")
        # every open task is there, and the copies that a repeating task leaves behind are not
        pg.evaluate("()=>{window.__t=tasks;tasks=[...tasks,...Array.from({length:60},(_,i)=>({id:'x'+i,title:'ي مهمة '+i,status:'open',area:'work'})),...Array.from({length:30},(_,i)=>({id:'tr'+i,title:'متكررة',status:'done',doneDate:today(),repeatOf:'q',area:'work'}))];sesCol.doc('s1')}"); pg.evaluate("()=>{focDay=evAdd(today(),-1);render()}"); pg.click("#view [data-sestask]"); pop=pg.inner_text(".pop"); ok("ي مهمة 59" in pop and "متكررة" not in pop and "انتهت آخر 30 يومًا" in pop,"no open task is left out, and a repeating one is not listed once a day")
        pg.evaluate("startPomo('')"); pg.evaluate("()=>{pomo.start-=300000}"); pg.click("#view [data-sestask]") if not pg.locator(".pop").count() else None; pg.locator(".pop button").first.focus(); pg.keyboard.press("KeyS"); pg.wait_for_timeout(150); ok(pg.evaluate("!!pomo&&!pomo.doneAt"),"a letter pressed in the menu does not end the running session"); pg.keyboard.press("Escape"); pg.evaluate("()=>{cancelPomo();tasks=window.__t;focDay=evAdd(today(),-3);render()}")
        print("- a forgotten session")
        ok(pg.input_value("#ma-day")==day(-3),"the form is for the day that is shown"); pg.select_option("#ma-task","c"); pg.fill("#ma-min","50"); pg.click("#f-manual button[type=submit]")
        stored(pg,lambda d:any(x["date"]==day(-3) and x["min"]==50 and x["taskId"]=="c" for x in d.values()),"saved on that day, on a task that is done"); ok(until(pg,"document.querySelectorAll('#view .ses').length===1") and "يدوي" in pg.inner_text("#view .ses") and pg.input_value("#ma-min")=="","it shows there, as written by hand, and the box is empty")
        pg.click("#toast button"); ok(until(pg,"document.querySelectorAll('#view .ses').length===0"),"undo takes it away")
        pg.fill("#ma-day",day(-1)); pg.fill("#ma-min","10"); pg.evaluate("render()"); ok((pg.input_value("#ma-day"),pg.input_value("#ma-min"))==(day(-1),"10"),"a redraw keeps what was typed in both boxes"); pg.click("#f-manual button[type=submit]"); ok(until(pg,"document.querySelectorAll('#view .ses').length===2"),"another day in the form: the list goes to that day: %s"%rows(pg))
        n=len(store(pg))
        for d,m,why in ((day(1),"10","tomorrow"),("","10","no day"),(day(-1),"","no minutes"),(day(-1),"0","zero"),(day(-1),"700","more than ten hours")):
            pg.fill("#ma-day",d); pg.fill("#ma-min",m); pg.click("#f-manual button[type=submit]"); pg.wait_for_timeout(80); e=pg.locator("#ma-err"); ok(e.count()==1 and len(e.inner_text())>5 and pg.input_value("#ma-min")==m,f"refused under the form, which keeps its words: {why}"); f="ma-day" if why in ("tomorrow","no day") else "ma-min"; ok(pg.evaluate("document.activeElement.id")==f and pg.get_attribute("#"+f,"aria-describedby")=="ma-err" and not pg.get_attribute("#"+("ma-min" if f=="ma-day" else "ma-day"),"aria-invalid"),"the cursor goes to what is wrong, which names the error")
        pg.fill("#ma-min","12"); ok(pg.locator("#ma-err").count()==0,"the message goes when it is corrected"); pg.wait_for_timeout(900); ok(len(store(pg))==n,"and nothing of it was saved")
        pg.fill("#ma-day",day(-1)); pg.evaluate("()=>{const f=document.querySelector('#f-manual');f.requestSubmit();f.requestSubmit()}"); pg.wait_for_timeout(1000); ok(len(store(pg))==n+1,"pressed twice: once"); ok(pg.evaluate("document.activeElement.id")=="ma-go","after a save the keyboard is on the button")
        pg.evaluate("()=>{focDay='';render()}"); pg.select_option("#ma-task","a"); pg.fill("#ma-min","5"); pg.evaluate("()=>{focDay=evAdd(today(),-2);render()}"); ok(pg.input_value("#ma-day")==day(-2),"a task or minutes that were chosen do not fix the day"); pg.fill("#ma-day",day(-1)); pg.evaluate("goView('today')"); pg.tab("focus"); ok(pg.input_value("#ma-day")==day(0),"and a day that was chosen is not kept for another visit")
        print("- a save that fails")
        pg.evaluate("()=>{window.__d=sesCol.doc;sesCol.doc=()=>({set:()=>Promise.reject(new Error('no')),update:()=>Promise.reject(new Error('no'))})}"); pg.fill("#ma-min","33"); pg.click("#f-manual button[type=submit]"); ok(until(pg,"$('#toast').textContent.length>3") and pg.input_value("#ma-min")=="33","it says so, and the form keeps its words"); pg.evaluate("()=>{sesCol.doc=window.__d}")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"no sideways scroll on a phone"); pg.evaluate("goView('today')"); pg.tab("focus"); ok(rows(pg)==["مهمة أولى|25"],"opened again, the page starts from today")
        pg.evaluate("()=>{arrived.focus=false;sessions=[];render()}"); ok("جارٍ التحميل" in pg.inner_text("#view .sl") and "0 د" not in head(pg),"not loaded yet: no sum of nothing"); pg.evaluate("weekFail('focus')"); ok(pg.locator("#view .sl [data-weekretry=focus]").count()==1,"it did not load: a button to try again")
    with page(400,900,build=build) as pg:
        pg.evaluate("Promise.all([...sessions.map(x=>sesCol.doc(x.id).delete()),...tasks.map(t=>col.doc(t.id).delete())])"); until(pg,"!tasks.length"); pg.tab("focus"); pg.fill("#ma-min","15"); pg.click("#f-manual button[type=submit]"); stored(pg,lambda d:[(x["taskId"],x["min"],x["date"]) for x in d.values()]==[("",15,day(0))],"with no task at all a session can still be logged")
work("stage_full.html"); work(SB_BUILD)
done()
