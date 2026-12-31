# #167, review of PR #168: the first day of a new agreement, correcting a delivery's day, a slow start, a price that cannot be read, payments without a price
from deals_kit import *
NAME="ركن"
def deal(pg,id,start,end,count=4,price=None,cid="q",**k): put(pg,"deals",id,{"clientId":cid,"count":count,"start":day(start),"end":day(end),"price":price,"cur":"EGP","bdone":0,"bpaid":0,"createdAt":1,**k})
def gave(pg,id,n): put(pg,"tasks",id,task("تسليم "+id,NAME,status="done",doneDate=day(n),doneAt=5,deliveredOn=day(n)))
def new(pg): pg.evaluate("n=>{dlForm=null;clOpen=n;folded.add('cl-idle-open');deals.forEach(d=>folded.add('dl-open:'+d.id));render()}",NAME); pg.click(f'[data-dlnew="{NAME}"]')
def first(pg): new(pg); return pg.input_value("#dl-start")
def warn(pg): return pg.inner_text("#dl-warn") if pg.locator("#dl-warn").count() else ""
def submit(pg): pg.click("#dl-form button[type=submit]")
def on(pg,id): return pg.evaluate("i=>tasks.find(t=>t.id===i).deliveredOn",id)
def became(pg,id,d): return until(pg,f"tasks.find(t=>t.id==='{id}').deliveredOn==={json.dumps(d)}",3000)
@contextlib.contextmanager
def client(w=400):
    with page(w,900) as pg:
        pg.set_default_timeout(2500); pg.tab("clients"); put(pg,"clients","q",{"name":NAME,"mode":"single","createdAt":1})
        try: yield pg
        except Exception as e: ok(False,"stopped: "+str(e).split("\n")[0])

with client() as pg:
    print("== the first day of a new agreement")
    ok(first(pg)==day(0),"the client's first agreement: today")
    deal(pg,"a",-20,10); gave(pg,"e1",-3)
    ok(first(pg)==day(11),"still running with videos left: the day after its last day: "+pg.input_value("#dl-start"))
    w=warn(pg); ok("3" in w and "يتوقف" not in w,"and it says how many videos are left on it: "+w)
    pg.fill("#dl-start",day(0)); w=warn(pg); ok("3" in w and "يتوقف" in w and "تنتقل" not in w,"cut short: says the old one stops counting: "+w)
    pg.fill("#dl-start",day(-5)); w=warn(pg); ok("تنتقل من اتفاق آخر إلى هذا الاتفاق: 1" in w,"a first day before a recorded delivery: says how many move: "+w)
    fill(pg,3,day(-5),day(30)); ok(save(pg),"it informs and does not block")
    b=[k for k in saved(pg,"deals") if k!="a"][0]; ok(num(pg,"done",b)=="1","and the delivery is where the form said")
    pg.click(f'[data-dledit="{b}"]'); ok(warn(pg)=="","an edit that leaves the first day alone says nothing"); pg.fill("#dl-start",day(-10)); ok("يتوقف" in warn(pg),"one that moves it does"); pg.click("[data-dlcancel]")
    pg.evaluate("i=>db.collection('deals').doc(i).delete()",b)
    deal(pg,"a",-20,10,count=1); ok(first(pg)==day(0) and warn(pg)=="","complete, nothing delivered on it today: today")
    gave(pg,"e1",0); ok(first(pg)==day(1) and warn(pg)=="","the last video was delivered today: tomorrow, so it stays where it was")
    pg.fill("#dl-start",day(0)); ok("تنتقل من اتفاق آخر إلى هذا الاتفاق: 1" in warn(pg),"today would move it, and the form says so")
    deal(pg,"a",-20,-1,count=9); gave(pg,"e1",-3); ok(first(pg)==day(0),"its time is over: today"); gave(pg,"e1",0); ok(first(pg)==day(1),"its time is over, and one was delivered on it today: tomorrow")
    deal(pg,"a",-20,0,count=9); ok(first(pg)==day(1),"its last day is today: tomorrow")
    deal(pg,"a",5,30,count=9); ok(first(pg)==day(31),"not started yet: the day after its last day")
    deal(pg,"a",0,30,count=1,bdone=1); ok(first(pg)==day(1),"complete and began today: tomorrow, since two cannot begin on one day")

with client(1000) as pg:
    print("== the day of a delivery can be corrected")
    deal(pg,"a",-420,10); gave(pg,"e1",-3); gave(pg,"e2",-5); pg.evaluate("folded.add('dl-open:a');render()"); D1="#dl-day-e1"
    ok(pg.input_value(D1)==day(-3) and "تسليم e1" in pg.get_attribute(D1,"aria-label") and (pg.get_attribute(D1,"min"),pg.get_attribute(D1,"max"))==("2000-01-01",day(0)),"each line has its day, with the task's name")
    ok(pg.locator(D1).bounding_box()["height"]>=40,"tall enough for a finger")
    pg.focus(D1); pg.fill(D1,day(-7)); ok(became(pg,"e1",day(-7)) and saved(pg,"tasks")["e1"]["deliveredOn"]==day(-7),"a new day is saved")
    pg.wait_for_timeout(100); ok(pg.evaluate("document.activeElement.id")=="dl-day-e1","the keyboard stays in the field")
    undo(pg); ok(became(pg,"e1",day(-3)),"and undo restores the day before")
    for v,why in (("","empty"),(day(1),"tomorrow"),("1999-12-31","before 2000")):
        pg.focus(D1); pg.fill(D1,v); pg.wait_for_timeout(100); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(450)
        ok(on(pg,"e1")==day(-3) and pg.input_value(D1)==day(-3),f"not saved, and the line keeps its day: {why}")
    pg.click(D1); pg.click("[data-pktoday]"); ok(became(pg,"e1",day(0)),"chosen in the calendar: saved at once"); pg.wait_for_timeout(100); ok(pg.evaluate("document.activeElement.id")=="dl-day-e1","and the focus is back in the field"); undo(pg); ok(became(pg,"e1",day(-3)) and until(pg,"document.querySelector('%s').value==='%s'"%(D1,day(-3))),"undone with the cursor in the field: it shows the day before again: "+pg.input_value(D1))
    pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(500); ok(on(pg,"e1")==day(-3),"and leaving the field does not save the undone day again: %s"%on(pg,"e1"))
    # typed by keyboard: whole days on the way are not saved, and the field is not drawn again under the fingers
    pg.focus(D1); [pg.keyboard.press(k) for k in ("Tab","Tab","ArrowDown")]; pg.wait_for_timeout(450); typed=pg.input_value(D1)
    ok(on(pg,"e1")==day(-3),"while typing nothing is saved yet")
    want=typed; pg.keyboard.press("Tab"); ok(want[:4]==str(int(day(-3)[:4])-1) and became(pg,"e1",want),f"leaving the field saves what was typed: {typed}")
    pg.wait_for_timeout(450); ok(pg.evaluate("document.activeElement.dataset.dlback")=="e1","and the keyboard keeps its place after leaving")
    pg.focus(D1); pg.keyboard.press("Backspace"); pg.wait_for_timeout(50); part=pg.input_value(D1); pg.evaluate("document.activeElement.blur()"); pg.wait_for_timeout(450)
    ok(part=="" and on(pg,"e1")==want and pg.input_value(D1)==want,"a day typed in part is not saved, and the line goes back to its day")
    print("== taking a delivery back")
    pg.focus(D1); [pg.keyboard.press(k) for k in ("Tab","Tab","ArrowUp")]; pg.click('[data-dlback="e1"]'); pg.wait_for_timeout(450); ok(on(pg,"e1") is None,"pressed straight from a day being typed: taken back, and it stays so")
    undo(pg); ok(became(pg,"e1",want),"undo")
    pg.click('[data-dlback="e2"]'); ok(became(pg,"e2",None),"taken back"); ok(pg.locator("#toast .toast-undo:visible").count()==1,"with an undo")
    undo(pg); ok(became(pg,"e2",day(-5)),"which restores the same day, not today")
    pg.fill("#dl-day-e2",day(-6)); pg.evaluate("document.activeElement.blur()"); became(pg,"e2",day(-6)); pg.fill("#dl-day-e2",day(-500)); became(pg,"e2",day(-500))
    ok(num(pg,"done","a")=="1" and "لا يُحسب" in pg.inner_text("#toast"),"a day before the first agreement: the message says it counts nowhere: "+pg.inner_text("#toast")); undo(pg); ok(became(pg,"e2",day(-6)) and any(num(pg,"done","a")=="2" or pg.wait_for_timeout(100) for _ in range(40)),"and undo brings it back")

with client() as pg:
    print("== a new device where the clients load last")
    sent(pg); pg.gh.put_text("data/clients.json",json.dumps({"q":{"name":NAME,"mode":"single","createdAt":1}},ensure_ascii=False)); pg.gh.fail(500,path="clients\\.json",times=999); put(pg,"tasks","n1",task("فيديو",NAME)); sent(pg)
    pg.evaluate("(()=>{const k=localStorage.getItem('gh-cfg');localStorage.clear();localStorage.setItem('gh-cfg',k)})()"); pg.reload(); until(pg,"loaded&&dlIn.deals&&dlIn.pays"); pg.tab("clients")
    ok(not pg.evaluate("clients.length") and NAME in pg.inner_text("#view"),"the client is known only from a task so far")
    ok(pg.locator("[data-dlnew]").count()==0 and "لم تُحمَّل" in pg.inner_text("#view"),"no agreement can be added before the clients are here")

with client() as pg:
    print("== a price that cannot be read")
    for id,val,key in (("dl-price","price",None),("dl-bpaid","bpaid",0)):
        new(pg); fill(pg,3,day(-2),day(9)); pg.focus("#"+id); pg.keyboard.type("9e"); pg.focus("#dl-count"); pg.evaluate("render()")
        n=len(saved(pg,"deals")); submit(pg); pg.wait_for_timeout(100)
        ok(pg.is_visible("#dl-err") and len(saved(pg,"deals"))==n and pg.evaluate("document.activeElement.id")==id,f"{val}: lost in a redraw, so the user is told first")
        if not pg.locator("#dl-form").count(): pg.evaluate("i=>deals.forEach(d=>db.collection('deals').doc(d.id).delete())"); continue
        submit(pg); ok(until(pg,"!document.querySelector('#dl-form')",1500),"told once: then an empty field is accepted")
        pg.evaluate("deals.forEach(d=>db.collection('deals').doc(d.id).delete())"); until(pg,"!deals.length")
    new(pg); fill(pg,3,day(0),day(9)); pg.focus("#dl-price"); pg.keyboard.type("9e"); pg.keyboard.press("Backspace"); pg.keyboard.press("Backspace"); ok(save(pg),"emptied by hand: no question")

with client() as pg:
    print("== payments stay in sight without a price")
    deal(pg,"a",-20,10,price=None); put(pg,"dealpays","p",{"dealId":"a","amount":70,"day":day(-1),"createdAt":1}); pg.evaluate("folded.add('dl-open:a');render()")
    ok("70 جنيه" in pg.inner_text('[data-dl="a"] .dl-more') and pg.locator('[data-dlpaydel="p"]').count()==1,"a recorded payment is listed and can be deleted")
    pg.click('[data-dlpaydel="p"]'); until(pg,"!dealPays.length"); ok("الدفعات" not in pg.inner_text('[data-dl="a"]'),"no price and no payments: no list")
    deal(pg,"a",-20,10,price=None,bpaid=30); pg.wait_for_timeout(150); ok("30 جنيه" in pg.inner_text('[data-dl="a"]'),"paid before it was written here counts as one")
    gave(pg,"e1",-3); put(pg,"tasks","long",task("عنوان طويل جداً "*8,NAME,status="done",doneDate=day(-1),doneAt=5,deliveredOn=day(-1))); pg.wait_for_timeout(150)
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"nothing is wider than a 400px phone")
    ok(pg.evaluate("[...document.querySelectorAll('.dl button,.dl input')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height<40).length")==0,"and everything is tall enough")
done()
