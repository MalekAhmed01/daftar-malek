# #167, from the full review: which agreement a delivery belongs to, what an edit may not lose, and clients with two rows
from deals_kit import *
def deal(pg,id,cid,start,end,count=4,price=None,**k): put(pg,"deals",id,{"clientId":cid,"count":count,"start":day(start),"end":day(end),"price":price,"cur":"EGP","bdone":0,"bpaid":0,"createdAt":1,**k})
def client(pg,id,name): put(pg,"clients",id,{"name":name,"mode":"single","createdAt":1})
def gave(pg,id,name,n): put(pg,"tasks",id,task("تسليم "+id,name,status="done",doneDate=day(n),doneAt=5,deliveredOn=day(n)))
def drop(pg,id): pg.click(f'[data-dledit="{id}"]'); pg.click(f'[data-dldel="{id}"]'); t=pg.inner_text(f'[data-dldel="{id}"]'); pg.click(f'[data-dldel="{id}"]'); until(pg,f"!deals.some(d=>d.id==='{id}')"); return t
def rename(pg,a,b): pg.click(f'[data-cledit="{a}"]'); pg.fill("#cl-name",b); pg.click('[data-clsave2] button[type=submit]'); pg.wait_for_timeout(250)
def open_card(pg,name): pg.evaluate("n=>{clOpen=n;folded.add('cl-idle-open');render()}",name)
def submit(pg): pg.click("#dl-form button[type=submit]")
where="(document.activeElement||{}).tagName"

with page(400,900) as pg:
    pg.set_default_timeout(4000); pg.tab("clients")
    print("== a delivery belongs only to an agreement that had started")
    client(pg,"q","ركن"); deal(pg,"a","q",-60,-10); deal(pg,"b","q",-5,30,count=6,createdAt=pg.evaluate("Date.now()"))
    for i,n in enumerate((-40,-30,-20)): gave(pg,f"e{i}","ركن",n)
    for i in range(2): put(pg,"dealpays",f"ea{i}",{"dealId":"a","amount":10,"day":day(-9),"createdAt":1})
    until(pg,"document.querySelector('[data-dl=\"b\"]')"); ok(num(pg,"done","b")=="0","the running one starts at zero")
    pg.evaluate("folded.add('dl-open:b');render()")
    said=drop(pg,"a"); ok("2" in said and "نهائياً" in said,"deleting says it is final and how many payments go: "+said)
    ok(num(pg,"done","b")=="0" and num(pg,"left","b")=="6",f"deleting an old agreement does not move its deliveries to the next: {num(pg,'done','b')}")
    pg.click('[data-dledit="b"]'); pg.fill("#dl-start",day(-35)); ok(pg.is_visible("#dl-rec") and "2" in pg.inner_text("#dl-rec"),"the form says what is already recorded here, so it is not typed again"); pg.click("[data-dlcancel]")
    client(pg,"f","قادم"); deal(pg,"fu","f",5,30); put(pg,"tasks","f1",task("مبكر","قادم")); until(pg,"document.querySelector('[data-toggle=\"f1\"]')")
    ok(pg.locator('[data-dlv="f1"]').count()==0,"no delivery button before the first day of the first agreement: it would count nowhere")

    print("== finished late, on an earlier day")
    pg.click('[data-dlnew="الواحة"]'); fill(pg,5,day(-3),day(20)); save(pg); put(pg,"tasks","w1",task("خلص أمس","الواحة"))
    pg.evaluate("([d])=>write('w1',{status:'done',doneDate:d,doneAt:Date.parse(d+'T20:00')})",[day(-1)]); pg.wait_for_timeout(150)
    ok(pg.evaluate("tasks.find(t=>t.id==='w1').deliveredOn")==day(-1) and num(pg,"done")=="1","a task marked finished «yesterday» is delivered that day (#263)")
    pg.evaluate("db.collection('tasks').doc('w1').update({deliveredOn:null})"); ok(until(pg,"!!document.querySelector('.dl-wait [data-dlv=\"w1\"]')"),"one finished by an older copy, with no delivery day, still waits to be delivered"); pg.evaluate("d=>db.collection('tasks').doc('w1').update({deliveredOn:d})",day(-1)); pg.wait_for_timeout(150)
    pg.evaluate("openEditor(tasks.find(t=>t.id==='w1'))"); ok("تم تسليم 1 من 5" in pg.inner_text("#overlay"),"the task's editor says where the agreement stands"); pg.evaluate("document.querySelector('#overlay').hidden=true")

    print("== an edit loses nothing")
    client(pg,"m","ورق"); deal(pg,"m1","m",-60,-20,bdone=2); deal(pg,"m2","m",-10,30,price=400,bdone=1,bpaid=100,createdAt=pg.evaluate("Date.now()")); until(pg,"document.querySelector('[data-dl=\"m2\"]')")
    pg.evaluate("folded.add('dl-open:m2');render()")
    pg.click('[data-dledit="m1"]'); pg.fill("#dl-bdone",""); ok(pg.is_visible("#dl-bdone"),"emptying the field does not hide it"); 
    if pg.is_visible("#dl-bdone"): pg.fill("#dl-bdone","3")
    save(pg); ok(saved(pg,"deals")["m1"]["bdone"]==3,"and the new number is saved")
    pg.click('[data-dledit="m2"]'); pg.fill("#dl-start",day(0)); pg.fill("#dl-price",""); save(pg); m=saved(pg,"deals")["m2"]
    ok((m["bdone"],m["bpaid"])==(1,100),f"moving the first day or emptying the price keeps what came before: {m}")
    deal(pg,"n1","c-fix-4",-1,30,count=9,createdAt=pg.evaluate("Date.now()-864e5")); gave(pg,"n2","النخلة",0); until(pg,"document.querySelector('[data-dl=\"n1\"]')")
    pg.click('[data-dledit="n1"]'); ok(not pg.is_visible("#dl-bdone"),"written on its first day: a later edit does not ask what came before"); pg.click("[data-dlcancel]")
    pg.click('[data-dledit="n1"]'); pg.fill("#dl-price",""); pg.focus("#dl-price"); pg.keyboard.type("9e"); submit(pg)
    ok(pg.is_visible("#dl-err"),"a price that is not a number is refused, not saved as «no price»"); pg.evaluate("dlForm=null;render()")
    pg.click('[data-dledit="n1"]'); pg.evaluate("db.collection('deals').doc('n1').update({price:999})"); pg.fill("#dl-count","10"); save(pg); n=saved(pg,"deals")["n1"]
    ok((n["count"],n["price"])==(10,999),f"only what was changed is written: {n}")
    put(pg,"dealpays","n1p",{"dealId":"n1","amount":40,"day":day(0),"createdAt":1}); until(pg,"dealPays.some(p=>p.id==='n1p')")
    pg.click('[data-dledit="n1"]'); pg.select_option("#dl-cur","USD"); submit(pg); ok(pg.is_visible("#dl-err") and saved(pg,"deals")["n1"]["cur"]=="EGP","the currency does not change under payments already written"); pg.click("[data-dlcancel]")
    pg.click('[data-dledit="n1"]'); pg.fill("#dl-count","11"); pg.evaluate("db.collection('deals').doc('n1').delete()"); pg.wait_for_timeout(150)
    ok(pg.is_visible("#dl-form"),"deleted on another device: the open form stays")
    if pg.is_visible("#dl-form"): submit(pg)
    ok("n1" not in saved(pg,"deals") and pg.is_visible("#dl-err") and "حُذف" in pg.inner_text("#dl-err"),"and it is not called saved")

with page(400,900) as pg:
    pg.set_default_timeout(4000); pg.tab("clients")
    print("== an old agreement can be corrected")
    client(pg,"q","ركن"); deal(pg,"a","q",-60,-10,price=400); deal(pg,"b","q",-5,30,count=6); gave(pg,"e1","ركن",-20)
    put(pg,"dealpays","big",{"dealId":"a","amount":4000,"day":day(-9),"createdAt":1}); until(pg,"document.querySelector('[data-dlold=\"a\"]')&&dealPays.length")
    ok("زيادة 3,600" in pg.inner_text('[data-dlold="a"]'),"paid too much on an old one: «زيادة»")
    pg.click('[data-dlold="a"] [data-fold="dl-open:a"]'); pg.click('[data-dlback="e1"]'); until(pg,"!tasks.find(t=>t.id==='e1').deliveredOn"); ok("0 من 4" in pg.inner_text('[data-dlold="a"]'),"its deliveries can be taken back")
    pg.click('[data-dlpaydel="big"]'); until(pg,"!dealPays.length"); ok("غير المدفوع 400" in pg.inner_text('[data-dlold="a"]'),"and a wrong payment deleted")
    ok(pg.evaluate(where)!="BODY","the keyboard keeps its place after deleting a payment")
    put(pg,"deals","a",{**saved(pg,"deals")["a"],"price":None}); pg.wait_for_timeout(150); ok(pg.locator('[data-dlold="a"]').count()==0,"an old one with nothing to pay moves to the details")
    pg.click('[data-fold="dl-open:b"]'); ok(pg.locator('[data-dlold="a"]').count()==1,"and is there")

    print("== where a client is listed")
    client(pg,"s","ساحل"); deal(pg,"s1","s",-60,-20); deal(pg,"s2","s",-19,-1,count=1); gave(pg,"s3","ساحل",-5); pg.wait_for_timeout(150)
    ok(pg.locator('[data-fold="cl:ساحل"]').count()==0,"an old agreement that ended short does not keep the client in front for ever")
    put(pg,"tasks","s4",task("زيادة لم تُسلَّم","ساحل",status="done",doneDate=day(0),doneAt=9e12)); pg.wait_for_timeout(150)
    ok(pg.locator('.dl-wait [data-dlv="s4"]').count()==1,"a task waiting for delivery does")
    client(pg,"l","لؤلؤة"); deal(pg,"l1","l",-20,-1,count=1); put(pg,"tasks","l2",task("الأخير","لؤلؤة")); until(pg,"document.querySelector('[data-dlv=\"l2\"]')")
    pg.focus('[data-dlv="l2"]'); pg.keyboard.press("Enter"); until(pg,"tasks.find(t=>t.id==='l2').deliveredOn"); pg.wait_for_timeout(100)
    ok(pg.locator('[data-dl="l1"]').count()==1 and card(pg,"لؤلؤة").locator('[data-dlnew]').count()==1,"after the last delivery the card stays, with «اتفاق جديد»")
    ok(pg.evaluate(where)!="BODY","and the keyboard keeps its place")

    print("== renaming")
    client(pg,"d1","مكرر"); client(pg,"d2","مكرر"); deal(pg,"dd","d2",-20,20); gave(pg,"d3","مكرر",-2); until(pg,"document.querySelector('[data-dl=\"dd\"]')")
    rename(pg,"مكرر","مفرد"); ok(card(pg,"مفرد").locator('[data-dl="dd"]').count()==1 and num(pg,"done","dd")=="1","a client with two rows keeps the agreement under the new name")
    rename(pg,"مفرد","ركن"); ok(saved(pg,"deals")["dd"]["clientId"]!="q" and saved(pg,"tasks")["d3"]["client"]=="مفرد" and "اتفاق" in pg.inner_text("#toast"),"two clients that both have agreements are not merged: the deliveries would be split again")
    pg.evaluate("clEdit=null;render()")
    pg.click('[data-dlnew="Acme"]'); pg.fill("#dl-count","7"); rename(pg,"Acme","Acme2"); ok(pg.locator("#dl-form").count()==1 and pg.input_value("#dl-count")=="7","an agreement that is being written survives a rename"); pg.evaluate("dlForm=null;render()")

    print("== one payment form after another")
    client(pg,"o","أول"); client(pg,"t","ثانٍ"); deal(pg,"o1","o",-5,9,price=100); deal(pg,"t1","t",-5,9,price=100); until(pg,"document.querySelector('[data-dlpay=\"t1\"]')")
    pg.click('[data-dlpay="o1"]'); pg.fill("#dl-amt","55"); pg.evaluate("document.querySelector('[data-dlpay=\"t1\"]').click()"); ok(pg.input_value("#dl-amt")=="","the second form does not show the first one's amount")
    pg.click("[data-dlcancel]")

    print("== offline, and agreements that did not load")
    sent(pg); pg.gh.offline=True; pg.evaluate("Object.defineProperty(navigator,'onLine',{get:()=>false,configurable:true})")
    drop(pg,"o1"); ok("على هذا الجهاز" in pg.inner_text("#toast"),"deleting offline says it is on this device only")

with page(400,900) as pg:
    pg.set_default_timeout(4000)
    pg.gh.put_text("data/deals.json",json.dumps({"x":{"clientId":"c-fix-5","count":4,"start":day(-9),"end":day(9),"price":None,"cur":"EGP","createdAt":1}})); pg.gh.fail(500,path="deals\\.json",times=999)
    pg.evaluate("(()=>{const k=localStorage.getItem('gh-cfg');localStorage.clear();localStorage.setItem('gh-cfg',k)})()"); pg.reload(); pg.wait_for_timeout(900); pg.tab("clients")
    ok(pg.locator("[data-dlnew]").count()==0 and "لم تُحمَّل الاتفاقات" in pg.inner_text("#view"),"not loaded is not «no agreement»: nothing to add, and it says so")
    rename(pg,"الواحة","النخلة"); ok(pg.evaluate("clients.some(c=>c.id==='c-fix-5')"),"and two clients are not merged, or an agreement could be lost")
done()
