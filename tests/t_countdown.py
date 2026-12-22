# 21 Dec 2026 (#110): countdown page (optional, off by default): cards that count days to or since a date.
import re, sys, datetime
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
    add(pg,"بداية",day(-506),bg="red"); c=card(pg,"بداية")
    ok("506" in c.locator(".cdn-n").inner_text() and "عدّى" in c.inner_text(),"shows 506 days since")
    c.locator("[data-cdn-unit]").click()
    ok(until(pg,"cdnItems.some(x=>x.unit==='w')"),"the unit is switched"); t=card(pg,"بداية").locator(".cdn-n").inner_text()
    ok("72" in t and "يومين" in t.split("72")[1] and "أسبوع" in t,"506 days = 72 weeks and 2 days: "+t.replace("\n"," "))
    add(pg,"امتحان",T,time="18:30"); ok(card(pg,"امتحان").locator(".cdn-four b").all_inner_texts()[:1]==["6"] and "ساعات" in card(pg,"امتحان").inner_text(),"on the day itself it counts the hours, not just «النهارده»: "+card(pg,"امتحان").inner_text().replace("\n"," "))
    ok([x["t"] for x in stored(pg)["items"]]==["رحلة","بداية","امتحان"] and stored(pg)["on"]==True,"everything is stored in config/countdowns")
    names=pg.locator(".cdn-card h2 span").all_inner_texts()
    ok(names==["امتحان","رحلة","بداية"],"nearest first, past ones last %s"%names)
    # --- bad input
    pg.click("[data-cdn-add]"); pg.fill("#cdn-t","   "); pg.fill("#cdn-d",day(3)); pg.click("#cdn-form button[type=submit]")
    ok(pg.locator("#cdn-t-err").inner_text()!="" and pg.evaluate("cdnItems.length")==3,"an empty name is refused with a message")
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
    pg.tab("today"); ok(pg.locator("#dock-empty .cdn-pin").count()==1 and "بداية" in pg.locator("#dock-empty .cdn-pin").inner_text(),"the pinned card shows in the side panel")
    # 22 Dec (Malek): the main column is for the tasks. The countdown sits in «ملخص النهارده»; with no panel (hidden, or a phone) it goes under the tasks
    vis=lambda s:pg.locator(s+":visible").count(); ok(vis("#view .cdn-pin")==0 and vis("#dock-empty .cdn-pin")==1,"and not above the tasks")
    pg.tab("upcoming"); pg.evaluate("Object.assign(cdnItems.find(x=>x.pin),{rep:'',d:today(),time:'12:50'});render()"); ok(vis("#dock-empty .cdn-pin")==1 and until(pg,"(()=>{const s=()=>document.querySelector('#dock-empty .cdn-pin .cdn-n b').textContent;window.__u=window.__u||s();return s()!==__u})()"),"it is there, and moves, beside the other task pages"); pg.tab("today")
    pg.click("[data-dkhide]"); ok(vis(".cdn-pin")==1 and vis("#view .cdn-pin")==1 and until(pg,"(()=>{const s=()=>document.querySelector('#view .cdn-pin .cdn-n b').textContent;window.__h=window.__h||s();return s()!==__h})()"),"panel hidden: the card moves to the page, still counting"); pg.click("#dk-show"); ok(vis("#view .cdn-pin")==0 and vis("#dock-empty .cdn-pin")==1,"panel back: so is the card")
    # 22 Dec (Malek): the card in Today is a countdown, not the word «النهارده»
    pin=lambda **k:(pg.evaluate("k=>{Object.assign(cdnItems.find(x=>x.pin),{rep:'',time:''},k);render()}",k),pg.inner_text("#dock-empty .cdn-pin").replace("\n"," "))[1]
    # 22 Dec (Malek, after a UI/UX review): the boxes read «20 hours, 9 days» from the right. Now one big number beside the name, and more detail the closer it gets
    big=lambda:pg.inner_text("#dock-empty .cdn-pin .cdn-n").replace("\n"," ").split(); sub=lambda:" ".join(pg.locator("#dock-empty .cdn-pin .cdn-ps").all_inner_texts())
    a=pin(d=day(9),time="16:30"); ok(big()==["9","أيام"] and sub()=="" and "باقي" in a,"a week away or more: days only: "+a)
    x=pg.evaluate("['.cdn-pk','.cdn-pt'].map(s=>{const r=document.querySelector('#dock-empty .cdn-pin '+s)?.getBoundingClientRect();return r?[r.left,r.right]:[0,0]})"); ok(0<x[0][0]-x[1][1]<40,"the number comes first from the right, right beside the name %s"%x)
    a=pin(d=day(3),time="16:30"); ok(big()==["3","أيام"] and sub()=="و4 ساعات","days away: the days are big, the hours small after them: "+a)
    a=pin(d=day(1),time="13:30"); ok(big()==["1","يوم"] and sub()=="وساعة","one hour is «وساعة»: "+a); a=pin(d=day(1),time="14:30"); ok(sub()=="وساعتين","two are «وساعتين»: "+a)
    a=pin(d=T,time="16:30"); ok(big()==["4","ساعات"] and re.fullmatch(r"و\d+ دقيقة",sub()) and "النهارده 4:30 م" in a,"the last day: hours and minutes, no seconds: "+a)
    a=pin(d=T,time="12:50"); ok(re.fullmatch(r"\d\d:\d\d",big()[0]) and big()[1]=="دقيقة" and sub()=="","the last hour: minutes and seconds: "+a)
    ok(until(pg,"(()=>{const s=()=>document.querySelector('#dock-empty .cdn-pin .cdn-n b').textContent;window.__s=window.__s||s();return s()!==__s})()"),"it moves by itself"); say=pg.get_attribute("#dock-empty .cdn-pin","aria-label"); ok(re.search(r"باقي \d+ دقيقة",say) and ":" not in say.split("،")[1],"a screen reader is not read the seconds: "+say)
    at=lambda left:pg.evaluate("""left=>{const it=cdnItems.find(x=>x.pin),e=cdnEnd(it,it.d),o=Date.now;Date.now=()=>e-left*1000;try{const p=cdnPinIn(it),d=document.createElement('div');d.innerHTML=p.html;return [(d.querySelector('.cdn-n')||d).textContent.replace(/\\s+/g,' ').trim(),d.querySelector('.cdn-ps')?.textContent||'',p.say]}finally{Date.now=o}}""",left)
    r=at(45); ok(r[0]=="45 ثانية" and "أقل من دقيقة" in r[2],"the last minute: seconds %s"%r); r=at(3600); ok(r[:2]==["1 ساعة",""],"exactly an hour: nothing after it %s"%r); r=at(3599); ok(r[0]=="59:59 دقيقة","one second later %s"%r); r=at(305); ok(r[0]=="5:05 دقايق","seconds keep two digits %s"%r)
    a=pin(d=T,time="10:00"); ok("جه وقته" in a and "10:00 ص" in a,"after its moment: "+a); a=pin(d=T); ok("النهارده" in a and pg.locator("#dock-empty .cdn-pin .cdn-ps").count()==0,"no time: the day itself: "+a); a=pin(d=day(1)); ok("1" in a and "بكره" in a,"tomorrow: "+a)
    a=pin(d=day(-506)); ok("72" in a and "عدّى" in a,"a day long ago, in weeks as its card is set: "+a)
    pg.click("#dock-empty .cdn-pin"); ok(until(pg,"view==='countdown'"),"and opens the page")
    # --- delete + undo
    card(pg,"امتحان").locator("[data-cdn-edit]").click(); pg.click("[data-cdn-del]"); ok(until(pg,"cdnItems.length===3"),"deleted")
    pg.click("#toast button"); ok(until(pg,"cdnItems.length===4") and pg.evaluate("cdnItems[2].t")=="امتحان","undo puts it back in its place")
    # --- each card has its own look, seen while making it
    pg.click("[data-cdn-add]"); ok(pg.locator("#cdn-prev .cdn-card").count()==0,"no preview before there is a date")
    pg.fill("#cdn-t","معرض"); pg.fill("#cdn-d",day(9)); ok("معرض" in pg.locator("#cdn-prev .cdn-card").inner_text() and pg.evaluate("document.activeElement.id")=="cdn-d","the preview follows the form and does not take the focus")
    for look in ("clock","leaf","dots"):
        pg.check(f'input[name="cdn-look"][value="{look}"]',force=True); ok(pg.locator(f"#cdn-prev .cdn-l-{look}").count()==1,"preview: "+look)
    ok(pg.locator("#cdn-prev .cdn-dots i").count()==9,"one dot for each day left"); ok(pg.locator("#cdn-prev button,#cdn-prev a").count()==0,"nothing to press in the preview")
    pg.check('input[name="cdn-bg"][value="red"]',force=True); ok(pg.locator("#cdn-prev .cdn-red").count()==1,"preview: colour")
    pg.screenshot(path=S+"/countdown_make.png",full_page=True)
    pg.click("#cdn-form button[type=submit]"); until(pg,"cdnItems.length===5"); ok([(x["look"],x["bg"]) for x in stored(pg)["items"] if x["t"]=="معرض"]==[("dots","red")],"look and colour are stored")
    ok(card(pg,"رحلة أسوان").locator(".cdn-dots").count()==0,"the other cards keep theirs")
    a=card(pg,"معرض").locator("a.cdn-tile"); ok("c/#" in a.get_attribute("href") and a.get_attribute("target")=="_blank" and "noopener" in a.get_attribute("rel"),"any card opens as a full page")
    import base64, json as J
    al=pg.locator("a[data-cdn-all]"); got=J.loads(base64.urlsafe_b64decode(al.get_attribute("href").split("#")[1]+"==")); ok(got["v"]==2 and [x["t"] for x in got["l"]]==pg.locator(".cdn-card h2 span").all_inner_texts() and "id" not in got["l"][0],"one link shows them all, in the same order")
    card(pg,"معرض").locator("[data-cdn-edit]").click(); pg.check('input[name="cdn-look"][value="clock"]',force=True); pg.click("#cdn-form button[type=submit]")
    ok(until(pg,"document.querySelectorAll('.cdn-l-clock').length===1") and [int(x) for x in card(pg,"معرض").locator(".cdn-n b").all_inner_texts()][0]==8,"clock: 8 days and some hours from noon")
    ok("ساعة" in card(pg,"معرض").inner_text() and "دقيقة" in card(pg,"معرض").inner_text(),"clock shows hours and minutes")
    ok(pg.evaluate("(()=>{const r=[...document.querySelectorAll('.cdn-l-clock .cdn-four span')].map(e=>e.getBoundingClientRect());return r[0].left<r[1].left&&r[2].left<r[3].left&&r[0].top<r[2].top})()"),"days first, read left to right")
    ok(pg.evaluate("(()=>{const d=new Date(Date.now()+5*36e5),t=cdnTile({t:'x',d:ymd(d),time:String(d.getHours()).padStart(2,'0')+':30',look:'clock',rep:'',bg:''},'');return t.querySelectorAll('.cdn-four small').length})()")==3,"no days left: no «0 يوم» on the card")
    pg.evaluate("document.querySelector('.cdn-l-clock .cdn-n b').textContent='0';cdnTick()"); ok(card(pg,"معرض").locator(".cdn-n b").first.inner_text()=="8","the clock card moves by itself")
    card(pg,"معرض").locator("[data-cdn-edit]").click(); pg.click("[data-cdn-del]"); until(pg,"cdnItems.length===4")
    # --- layout: equal cards in a row, two in a row on a phone, the preview beside the fields on a wide screen
    H="""[...document.querySelectorAll('.cdn-card[data-cdn-card] .cdn-tile')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.height)]})"""
    hs=pg.evaluate(H); ok(len({h for t,h in hs if t==hs[0][0]})==1 and sum(t==hs[0][0] for t,h in hs)>1,f"cards in a row are equally tall {hs}")
    ok(pg.evaluate("[8,9,10].map(n=>cdnTile({t:'x',d:cdnDay(cdnMs(today())+n*864e5),time:'',rep:'',unit:'w',look:'',bg:''},'').querySelector('.cdn-n small').textContent)")==["أسبوع ويوم","أسبوع ويومين","أسبوع و3 أيام"],"weeks read like speech")
    # --- escape closes the form
    pg.click("[data-cdn-add]"); pg.keyboard.press("Escape"); ok(pg.locator("#cdn-form").count()==0,"Escape closes the form")
    pg.click("[data-cdn-add]"); pg.add_script_tag(content=AX)
    r=pg.evaluate(AXE); ok(r==[],"axe: no violations %s"%r)
    pg.click("[data-cdn-cancel]")
    # --- off and on again keeps the cards
    pg.tab("settings"); pg.uncheck("#cdn-on"); until(pg,"cdnOn===false")
    ok(pg.locator('[data-nav="countdown"]:visible').count()==0 and len(stored(pg)["items"])==4,"turning it off hides it and keeps the cards")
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
    hs=pg.evaluate(H); ok(sum(t==hs[0][0] for t,h in hs)>1 and len({h for t,h in hs if t==hs[0][0]})==1,f"phone: two in a row, equally tall {hs}")
    pg.set_viewport_size({"width":1280,"height":800}); pg.fill("#cdn-t","سفر"); pg.fill("#cdn-d",day(40)); pg.screenshot(path=S+"/countdown_form.png")
    a,b_=[pg.locator(x).bounding_box() for x in ("#cdn-prev","#cdn-t")]; ok(a["x"]+a["width"]<=b_["x"] and a["y"]<200,"wide screen: the preview sits beside the fields"); pg.click("[data-cdn-cancel]")
    # --- damaged data
    pg.evaluate("""db.collection("config").doc("countdowns").set({on:true,items:[null,5,{id:"a",t:"x",d:"2026-02-31"},{id:'"><b>',t:"سليم",d:"2027-01-01",bg:"zzz",rep:"q",unit:9}]})""")
    pg.tab("countdown"); ok(pg.locator(".cdn-card").count()==1,"broken rows are skipped, a good one stays")
for scheme in ("light","dark"):
    with page(400,850,scheme=scheme,build=B) as pg:
        until(pg,"loaded")
        pg.evaluate("""([a,b,c])=>db.collection("config").doc("countdowns").set({on:true,items:[{id:"a",t:"اسم طويل جدًا لحاجة مستنيها من زمان ومحتاجة أكتر من سطر عشان تتقري كلها",d:a,rep:"",unit:"d",bg:"",time:"",pin:true},{id:"b",t:"بداية",d:b,rep:"",unit:"w",bg:"red",look:"leaf",time:""},{id:"c",t:"ليلة",d:c,rep:"year",unit:"d",bg:"black",look:"clock",time:"20:00"},{id:"d",t:"بحر",d:c,rep:"",unit:"d",bg:"orange",look:"dots",time:""},{id:"e",t:"اسم طويل لحاجة مستنيها من زمان ومحتاجة سطرين",d:c,rep:"",unit:"d",bg:"",look:"leaf",time:""},{id:"f",t:"قديم",d:c,rep:"",unit:"d",bg:"sand",time:""}]})""",[day(12345),day(-506),day(40)])
        pg.tab("countdown")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),scheme+": no horizontal scroll on a phone")
        small=pg.evaluate("[...document.querySelectorAll('#view button')].filter(b=>b.offsetParent&&(b.offsetHeight<44||b.offsetWidth<44)).map(b=>b.outerHTML.slice(0,80))")
        ok(small==[],scheme+": buttons are at least 44px %s"%small)
        pg.add_script_tag(content=AX); r=pg.evaluate(AXE); ok(r==[],scheme+": axe %s"%r)
        pg.screenshot(path=S+f"/countdown_{scheme}.png",full_page=True)
        pg.tab("today"); ok(pg.locator(".cdn-pin").count()==1,scheme+": pinned in Today"); ok(pg.evaluate("document.querySelector('#view .cdn-pin').getBoundingClientRect().top>=Math.max(...[...document.querySelectorAll('#view .task')].map(x=>x.getBoundingClientRect().bottom))"),scheme+": on a phone it is under the tasks"); r=pg.evaluate("(()=>{const b=document.querySelector('.cdn-pin'),t=b.querySelector('.cdn-pt b');return t?[b.scrollWidth<=b.clientWidth,Math.round(t.getBoundingClientRect().height/parseFloat(getComputedStyle(t).lineHeight))]:[]})()"); ok(r==[True,2],scheme+": on a phone a long name gets two lines %s"%r); r=pg.evaluate(AXE.replace("#view",".cdn-pin")); ok(r==[],scheme+": axe on it %s"%r); pg.screenshot(path=S+f"/countdown_today_{scheme}.png")
done()
