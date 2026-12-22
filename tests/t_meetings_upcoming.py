import testclock
from harness import *
import datetime
# #98: a meeting after today shows in «الجاي» on its day, however far it is
day=lambda n:(testclock.today()+datetime.timedelta(days=n)).isoformat()
with page(390,844) as pg:
    pg.evaluate("""async L=>{for(const [i,t,d] of L)await meetCol.doc(i).set({title:t,date:d,time:'17:00',createdAt:1})}""",[["m0","ميتنج النهارده",day(0)],["m2","ميتنج بعد يومين",day(2)],["m10","ميتنج بعد عشرة",day(10)],["m40","ميتنج بعد أربعين",day(40)]])
    until(pg,"meetings.length>=4"); tasks_=pg.evaluate("navCounts().upcoming"); pg.tab("upcoming")
    heads=lambda: pg.evaluate("[...document.querySelectorAll('#view .section')].map(s=>[s.querySelector('h2').innerText,s.innerText])")
    H=heads(); find=lambda t:[h for h,x in H if t in x]
    ok(len(find("ميتنج بعد عشرة"))==1,f"the one in 10 days is there {find('ميتنج بعد عشرة')}")
    ok(str((testclock.today()+datetime.timedelta(days=10)).day) in "".join(find("ميتنج بعد عشرة")),"under its date")
    ok(len(find("ميتنج بعد أربعين"))==1 and len(find("ميتنج بعد يومين"))==1,"and the near and the far ones")
    ok(find("ميتنج النهارده")==[],"today's is on «النهارده», not here")
    order=pg.evaluate("[...document.querySelectorAll('#view .meet-n')].map(e=>e.innerText)"); ok(order==["ميتنج بعد يومين","ميتنج بعد عشرة","ميتنج بعد أربعين"],f"in order {order}")
    ok("5:00" in pg.inner_text("#view .meet"),"with its time")
    pg.click("[data-meetedit=m10]"); pg.fill("#me-title","اسم جديد"); pg.evaluate("meetCol.doc('m2').update({title:'اتغير من جهاز تاني'})"); pg.wait_for_timeout(500)
    ok(pg.locator("#me-title").count()==1 and pg.input_value("#me-title")=="اسم جديد","a change from another device does not close what I am editing")
    pg.click(".meet-ed button[type=submit]"); ok(until(pg,"document.querySelector('#view').innerText.includes('اسم جديد')"),"it can be edited here")
    pg.click("[data-meetdel=m40]"); pg.click("[data-meetdel=m40]"); ok(until(pg,"!document.querySelector('#view').innerText.includes('ميتنج بعد أربعين')"),"and removed, and the page follows")
    pg.evaluate("()=>{tasks=[];render()}"); ok("مفيش حاجة متخططة" not in pg.inner_text("#view") and pg.locator("#view .meet").count()==2,"with no tasks at all the meetings still show")
    pg.evaluate("()=>{meetings=[];render()}"); ok("مفيش حاجة متخططة" in pg.inner_text("#view"),"with neither, the page says so")
    pg.tab("today"); 
done()
