# 21 Dec 2026 (#110): countdown page (optional, off by default): cards that count days to or since a date.
import sys, datetime
from harness import *
import testclock
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()
T=testclock.today(); T=T if isinstance(T,str) else T.isoformat()
D0=datetime.date.fromisoformat(T)
day=lambda n:(D0+datetime.timedelta(days=n)).isoformat()
AXE="axe.run({include:[['#view']]},{runOnly:['wcag2a','wcag2aa','wcag21aa']}).then(r=>r.violations.map(v=>v.id+':'+v.nodes.length+' '+v.nodes[0].html.slice(0,120)))"
def add(pg,name,d,**k):
    pg.click("[data-cdn-add]"); pg.fill("#cdn-t",name); pg.fill("#cdn-d",d)
    if k.get("time"): pg.fill("#cdn-h",k["time"])
    if k.get("rep"): pg.select_option("#cdn-r",k["rep"])
    if k.get("bg"): pg.check(f'input[name="cdn-bg"][value="{k["bg"]}"]',force=True)
    if k.get("pin"): pg.check("#cdn-p")
    pg.click("#cdn-form button[type=submit]")
card=lambda pg,name:pg.locator(".cdn-card",has_text=name)
stored=lambda pg:pg.evaluate("db.files.config.docs.countdowns")
with page(1280,800,build=B) as pg:
    until(pg,"loaded")
    ok(pg.evaluate("cdnOn")==False and pg.locator('[data-nav="countdown"]').count()==0,"off by default, no menu entry")
    pg.tab("settings"); pg.check("#cdn-on")
    ok(until(pg,"cdnOn===true"),"the settings switch turns it on")
    pg.tab("countdown")
    ok(pg.evaluate("location.hash")=="#/countdown","it has its own address")
    ok(pg.locator("#view-title").inner_text()=="العد التنازلي","page title")
    ok(pg.locator("#view .empty").count()==1,"empty state")
    # --- pure date maths
    n=lambda it,t:pg.evaluate("([i,t])=>cdnLeft(i,t)",[it,t])
    ok(n({"d":"2026-12-26","rep":""},"2026-12-21")==5,"5 days left")
    ok(n({"d":"2025-08-02","rep":""},"2026-12-21")==-506,"506 days since")
    ok(n({"d":"2026-04-25","rep":""},"2026-04-23")==2 and n({"d":"2026-10-31","rep":""},"2026-10-29")==2,"daylight-saving days count as one day each")
    ok(n({"d":"2026-12-19","rep":"week"},"2026-12-21")==5 and n({"d":"2026-12-14","rep":"week"},"2026-12-21")==0,"weekly moves to the next one, and is today on its day")
    ok(n({"d":"2020-12-20","rep":"year"},"2026-12-21")==364 and n({"d":"2020-12-21","rep":"year"},"2026-12-21")==0,"yearly moves to next year only after its day")
    nx=lambda it,t:pg.evaluate("([i,t])=>cdnNext(i,t)",[it,t])
    ok(nx({"d":"2024-02-29","rep":"year"},"2026-01-10")=="2026-02-28" and nx({"d":"2024-02-29","rep":"year"},"2027-03-01")=="2028-02-29","29 February")
    ok(nx({"d":"2027-05-01","rep":"week"},"2026-12-21")=="2027-05-01","a repeat that has not started keeps its first date")
    # --- add
    add(pg,"رحلة",day(5)); 
    ok(until(pg,"cdnItems.length===1"),"added"); c=card(pg,"رحلة")
    ok(c.locator(".cdn-n").inner_text().split()[0]=="5" and "باقي" in c.inner_text() and "أيام" in c.inner_text(),"shows 5 days left: "+c.inner_text().replace("\n"," "))
    ok(pg.evaluate("document.activeElement.matches('[data-cdn-add]')"),"focus goes back to the add button")
    add(pg,"بداية",day(-506),bg="sand"); c=card(pg,"بداية")
    ok("506" in c.locator(".cdn-n").inner_text() and "عدّى" in c.inner_text(),"shows 506 days since")
    c.locator("[data-cdn-unit]").click()
    ok(until(pg,"cdnItems.some(x=>x.unit==='w')"),"the unit is switched"); t=card(pg,"بداية").locator(".cdn-n").inner_text()
    ok("72" in t and "2" in t.split("72")[1] and "أسبوع" in t,"506 days = 72 weeks and 2 days: "+t.replace("\n"," "))
    add(pg,"امتحان",T,time="18:30"); ok("النهارده" in card(pg,"امتحان").inner_text(),"the day itself")
    ok([x["t"] for x in stored(pg)["items"]]==["رحلة","بداية","امتحان"] and stored(pg)["on"]==True,"everything is stored in config/countdowns")
    names=pg.locator(".cdn-card h2").all_inner_texts()
    ok(names==["امتحان","رحلة","بداية"],"nearest first, past ones last %s"%names)
    # --- bad input
    pg.click("[data-cdn-add]"); pg.fill("#cdn-t","   "); pg.fill("#cdn-d",day(3)); pg.click("#cdn-form button[type=submit]")
    ok(pg.locator("#cdn-err").inner_text()!="" and pg.evaluate("cdnItems.length")==3,"an empty name is refused with a message")
    pg.fill("#cdn-t","<img src=x onerror=window.pwn=1>"); pg.evaluate("render()")
    ok(pg.input_value("#cdn-d")==day(3),"a repaint in the middle keeps what was typed")
    pg.click("#cdn-form button[type=submit]"); until(pg,"cdnItems.length===4")
    ok(pg.evaluate("window.pwn")is None and pg.locator(".cdn-card img").count()==0,"a name is shown as text")
    # --- edit, pin
    card(pg,"رحلة").locator("[data-cdn-edit]").click(); ok(pg.input_value("#cdn-t")=="رحلة","edit opens with the values")
    pg.fill("#cdn-t","رحلة أسوان"); pg.check("#cdn-p"); pg.click("#cdn-form button[type=submit]")
    ok(until(pg,"cdnItems.filter(x=>x.pin).length===1"),"pinned"); ok(card(pg,"رحلة أسوان").count()==1,"renamed")
    card(pg,"بداية").locator("[data-cdn-edit]").click(); pg.check("#cdn-p"); pg.click("#cdn-form button[type=submit]")
    ok(pg.evaluate("cdnItems.filter(x=>x.pin).map(x=>x.t)")==["بداية"],"only one card is pinned")
    pg.tab("today"); ok(pg.locator(".cdn-pin").count()==1 and "بداية" in pg.locator(".cdn-pin").inner_text(),"the pinned card shows in Today")
    pg.click(".cdn-pin"); ok(until(pg,"view==='countdown'"),"and opens the page")
    # --- delete + undo
    card(pg,"امتحان").locator("[data-cdn-edit]").click(); pg.click("[data-cdn-del]"); ok(until(pg,"cdnItems.length===3"),"deleted")
    pg.click("#toast button"); ok(until(pg,"cdnItems.length===4") and pg.evaluate("cdnItems[2].t")=="امتحان","undo puts it back in its place")
    # --- escape closes the form
    pg.click("[data-cdn-add]"); pg.keyboard.press("Escape"); ok(pg.locator("#cdn-form").count()==0,"Escape closes the form")
    pg.click("[data-cdn-add]"); pg.add_script_tag(content=AX)
    r=pg.evaluate(AXE); ok(r==[],"axe: no violations %s"%r)
    pg.click("[data-cdn-cancel]")
    # --- off and on again keeps the cards
    pg.tab("settings"); pg.uncheck("#cdn-on"); until(pg,"cdnOn===false")
    ok(pg.locator('[data-nav="countdown"]').count()==0 and len(stored(pg)["items"])==4,"turning it off hides it and keeps the cards")
    pg.tab("today"); ok(pg.locator(".cdn-pin").count()==0,"and removes the pinned card")
    pg.tab("settings"); pg.check("#cdn-on"); pg.wait_for_timeout(200)
    pg.wait_for_function("!db.busy()",timeout=8000); pg.reload(); until(pg,"cdnItems.length===4"); ok(pg.evaluate("cdnItems.length")==4,"still there after a reload")
    # --- the page left open past midnight
    pg.tab("countdown"); pg.evaluate("document.querySelector('.cdn-card').dataset.old='1';document.dispatchEvent(new Event('visibilitychange'))")
    ok(pg.locator(".cdn-card[data-old]").count()==0,"coming back to the tab counts again")
    # --- a re-read of the same data does not repaint; new data from another device does, and keeps a half-typed form
    pg.evaluate("document.querySelector('.cdn-card').dataset.old='1';cdnBoot({exists:true,data:()=>JSON.parse(JSON.stringify(db.files.config.docs.countdowns))})")
    ok(pg.locator(".cdn-card[data-old]").count()==1,"the same data does not repaint the page")
    pg.click("[data-cdn-add]"); pg.fill("#cdn-t","نص كلمة")
    pg.evaluate("(()=>{const d=db.files.config.docs.countdowns;d.items=d.items.slice(0,3);db.emit('config')})()")
    ok(pg.locator(".cdn-card").count()==3 and pg.input_value("#cdn-t")=="نص كلمة","an update from another device keeps the open form")
    pg.set_viewport_size({"width":1280,"height":800}); pg.screenshot(path=S+"/countdown_form.png"); pg.click("[data-cdn-cancel]")
    # --- damaged data
    pg.evaluate("""db.collection("config").doc("countdowns").set({on:true,items:[null,5,{id:"a",t:"x",d:"2026-02-31"},{id:'"><b>',t:"سليم",d:"2027-01-01",bg:"zzz",rep:"q",unit:9}]})""")
    pg.tab("countdown"); ok(pg.locator(".cdn-card").count()==1,"broken rows are skipped, a good one stays")
for scheme in ("light","dark"):
    with page(400,850,scheme=scheme,build=B) as pg:
        until(pg,"loaded")
        pg.evaluate("""([a,b,c])=>db.collection("config").doc("countdowns").set({on:true,items:[{id:"a",t:"اسم طويل جدًا لحاجة مستنيها من زمان ومحتاجة أكتر من سطر عشان تتقري كلها",d:a,rep:"",unit:"d",bg:"",time:"",pin:true},{id:"b",t:"بداية",d:b,rep:"",unit:"w",bg:"sand",time:""},{id:"c",t:"ليلة",d:c,rep:"year",unit:"d",bg:"night",time:"20:00"},{id:"d",t:"بحر",d:c,rep:"",unit:"d",bg:"sea",time:""},{id:"e",t:"أزرق",d:c,rep:"",unit:"d",bg:"blue",time:""},{id:"f",t:"أخضر",d:c,rep:"",unit:"d",bg:"green",time:""},{id:"g",t:"وردي",d:c,rep:"",unit:"d",bg:"rose",time:""}]})""",[day(12345),day(-506),day(40)])
        pg.tab("countdown")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),scheme+": no horizontal scroll on a phone")
        small=pg.evaluate("[...document.querySelectorAll('#view button')].filter(b=>b.offsetParent&&(b.offsetHeight<44||b.offsetWidth<44)).map(b=>b.outerHTML.slice(0,80))")
        ok(small==[],scheme+": buttons are at least 44px %s"%small)
        pg.add_script_tag(content=AX); r=pg.evaluate(AXE); ok(r==[],scheme+": axe %s"%r)
        pg.screenshot(path=S+f"/countdown_{scheme}.png",full_page=True)
        pg.tab("today"); ok(pg.locator(".cdn-pin").count()==1,scheme+": pinned in Today"); pg.screenshot(path=S+f"/countdown_today_{scheme}.png")
done()
