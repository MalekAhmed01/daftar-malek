# #167: a second agreement, odd data, wrong input, no network
from deals_kit import *

with page(400,900) as pg:
    pg.set_default_timeout(6000)
    print("== a new agreement after an old one")
    pg.tab("clients")
    put(pg,"deals","a",{"clientId":"c-fix-5","count":4,"start":day(-40),"end":day(-9),"price":400,"cur":"USD","bdone":0,"bpaid":200,"createdAt":1})
    for i,n in enumerate((-30,-11,-10,-3)): put(pg,"tasks",f"o{i}",task(f"قديم {i}","الواحة",status="done",doneDate=day(n),doneAt=9e12,deliveredOn=day(n)))
    until(pg,"document.querySelector('[data-dl=\"a\"]')"); ok(nums(pg,"a")==["4","0","200 دولار","200 دولار"],f"before: {nums(pg,'a')}")
    ok("انتهت المدة" in pg.inner_text('[data-dl="a"]'),"says the time is over")
    pg.click('[data-dlnew="الواحة"]'); fill(pg,6,day(-40),day(20),5000,cur="EGP")
    ok(not pg.is_visible("#dl-bdone"),"a later agreement does not ask about before: deliveries are already here")
    pg.click("#dl-form button[type=submit]"); ok(pg.is_visible("#dl-err") and len(saved(pg,"deals"))==1,"the new one must start after the old one")
    pg.fill("#dl-start",day(-10)); save(pg); b=[k for k in saved(pg,"deals") if k!="a"][0]
    ok(nums(pg,b)==["2","4","0 جنيه","5,000 جنيه"],f"from its first day on, deliveries are the new one's, also when written late: {nums(pg,b)}")
    old=pg.inner_text('[data-dlold="a"]'); ok("2 من 4" in old and "200 دولار" in old,"before that day they stay on the old one, which still shows its money: "+old)
    ok("5,200" not in pg.inner_text("#view"),"two currencies are never added")
    pg.click('[data-dlpay="a"]'); pg.fill("#dl-amt","200"); pg.click("#dl-pay button[type=submit]"); until(pg,"dealPays.length===1"); ok(any(v["dealId"]=="a" and v["amount"]==200 for v in saved(pg,"dealpays").values()) and pg.locator('[data-dlold="a"]').count()==0,"the old one can still be paid, and once paid it leaves the front of the card")
    pg.click(f'[data-dledit="{b}"]'); pg.fill("#dl-start",day(-12)); save(pg); ok(num(pg,"done",b)=="3","moving the first day splits the deliveries again")
    put(pg,"deals","c",{"clientId":"c-fix-5","count":9,"start":day(5),"end":day(30),"price":None,"cur":"EGP","createdAt":99}); until(pg,"deals.length===3")
    ok(pg.locator(f'[data-dl="{b}"]').count()==1 and "يبدأ" in pg.inner_text('[data-dlold="c"]'),"one written early waits: the running one stays in front")

    print("== no price, too many, no client row, old packages")
    put(pg,"deals","g",{"clientId":"c-fix-1","count":1,"start":day(-5),"end":day(0),"price":None,"cur":"EGP","createdAt":1})
    for i in (1,2): put(pg,"tasks",f"g{i}",task(f"عمل {i}","Acme",status="done",doneDate=day(-1),doneAt=9e12,deliveredOn=day(-1)))
    until(pg,"document.querySelector('[data-dl=\"g\"]')||[...document.querySelectorAll('[data-clopen]')].length")
    if not pg.locator('[data-dl="g"]').count(): pg.evaluate("clOpen='Acme';folded.add('cl-idle-open');render()")
    g=pg.inner_text('[data-dl="g"]'); ok("مدفوع" not in g and pg.locator('[data-dl="g"] [data-dlpay]').count()==0,"no price: no money line"); ok(num(pg,"left","g")=="0" and "زيادة 1" in g,"delivered too many: «زيادة»")
    ok("ينتهي اليوم" in g,"the last day is still inside")
    put(pg,"tasks","z1",task("فيديو جديد","عميل بلا صف")); until(pg,"document.querySelector('[data-dlnew=\"عميل بلا صف\"]')")
    pg.click('[data-dlnew="عميل بلا صف"]'); fill(pg,3,day(0),day(10)); save(pg)
    z=[k for k,v in saved(pg,"clients").items() if v["name"]=="عميل بلا صف"]; ok(len(z)==1 and any(v["clientId"]==z[0] for v in saved(pg,"deals").values()),"a client known only from a task gets a row, and the agreement points at it")
    put(pg,"clients","pk",{"name":"باقة قديمة","mode":"package","target":8,"since":day(-30),"createdAt":1}); put(pg,"tasks","k1",task("ف","باقة قديمة",status="done",doneDate=day(-2),doneAt=1)); until(pg,"clients.some(c=>c.id==='pk')&&tasks.some(t=>t.id==='k1')")
    ok("1 من 8" in card(pg,"باقة قديمة").inner_text(),"an old package stays as it was")
    pg.click('[data-dlnew="باقة قديمة"]'); ok(pg.input_value("#dl-count")=="8" and pg.input_value("#dl-start")==day(-30),"the form takes its count and first day")
    pg.click("[data-dlcancel]"); ok("1 من 8" in card(pg,"باقة قديمة").inner_text() and saved(pg,"clients")["pk"]["target"]==8,"cancel changes nothing")

    put(pg,"clients","ce",{"name":"قروش","mode":"single","createdAt":1}); put(pg,"deals","ce",{"clientId":"ce","count":1,"bdone":1,"start":day(-5),"end":day(5),"price":0.3,"cur":"EGP","createdAt":1})
    for i,a in enumerate((0.1,0.2)): put(pg,"dealpays",f"ce{i}",{"dealId":"ce","amount":a,"day":day(0),"createdAt":1})
    ok(pg.evaluate("dealOwes(deals.find(d=>d.id==='ce'),dealsOf('قروش'),'قروش')") is False,"0.1 and 0.2 pay 0.3 in full: nothing is owed")

    print("== bad input, and typing is not lost")
    pg.click('[data-dlnew="باقة قديمة"]')
    for c,s,e,p,why in ((0,day(0),day(5),"","zero"),(1000,day(0),day(5),"","over 999"),(3,day(5),day(0),"","ends before it starts"),(3,"",day(5),"","no first day"),(3,day(0),"","","no last day")):
        fill(pg,c,s,e,p); pg.click("#dl-form button[type=submit]"); ok(pg.is_visible("#dl-err") and pg.locator("#dl-form").count()==1,"refused: "+why)
    fill(pg,7,day(0),day(5),"1234"); put(pg,"tasks","late",task("وصلت من جهاز آخر","الواحة")); pg.wait_for_timeout(150)
    ok(pg.input_value("#dl-count")=="7" and pg.input_value("#dl-price")=="1234" and pg.input_value("#dl-end")==day(5),"a change from another device does not empty the form")
    pg.click("[data-dlcancel]")
    print("== text from the data is never HTML")
    X='"><img src=x onerror="window.pwned=1">'
    put(pg,"deals",X,{"clientId":"c-fix-2","count":X,"start":X,"end":X,"price":X,"cur":X,"bdone":X,"bpaid":X,"createdAt":1}); put(pg,"dealpays",X,{"dealId":X,"amount":X,"day":X}); put(pg,"tasks",X,task(X,"Globex",status="done",doneAt=9e12,doneDate=day(0),deliveredOn=X))
    pg.evaluate("deals.concat(tasks).forEach(d=>folded.add('dl-open:'+d.id));clOpen='Globex';folded.add('cl-idle-open');render()"); pg.wait_for_timeout(200)
    ok(pg.evaluate("window.pwned")is None and pg.locator("#view img").count()==0,"ids, days and names are escaped"); ok("NaN" not in pg.inner_text("#view") and "Invalid" not in pg.inner_text("#view"),"and a broken row does not print NaN")

with page(400,900) as pg:
    pg.set_default_timeout(6000)
    print("== not «saved» while it is only here")
    pg.tab("clients"); pg.gh.offline=True; pg.evaluate("Object.defineProperty(navigator,'onLine',{get:()=>false})")
    pg.click('[data-dlnew="الواحة"]'); fill(pg,3,day(0),day(10),100); save(pg)
    ok("على هذا الجهاز" in pg.inner_text("#toast"),"offline: the message says it is on this device only: "+pg.inner_text("#toast"))
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"nothing is wider than a 400px phone")
    small=pg.evaluate("[...document.querySelectorAll('.dl button,[data-dlv],[data-dlnew]')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height<40).map(b=>b.textContent)"); ok(small==[],f"buttons are tall enough for a finger: {small}")
done()
