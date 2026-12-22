# 21 Dec 2026 (#110): a countdown share link: a small page of its own (c/), fed only by what is after # in the address.
import sys, json, base64, subprocess, tempfile, datetime, os
from harness import *
import testclock
AX=open(S+"/npmm/node_modules/axe-core/axe.min.js",encoding="utf8").read()
OUT=tempfile.mkdtemp(); subprocess.run([sys.executable,S+"/../scripts/build_share.py",OUT+"/index.html"],check=True)
PAGE=open(OUT+"/index.html",encoding="utf8").read()
D0=testclock.today(); day=lambda n:(D0+datetime.timedelta(days=n)).isoformat()
enc=lambda o:base64.urlsafe_b64encode(json.dumps(o,ensure_ascii=False).encode()).decode().rstrip("=")
mk=lambda **k:enc({"v":1,"t":"رحلة","d":day(5),**k})
URL="https://malekahmed01.github.io/daftar-malek/c/"
with page(1280,800) as pg:
    until(pg,"loaded")
    pg.evaluate("""d=>db.collection("config").doc("countdowns").set({on:true,items:[{id:"a",t:"رحلة & <b>",d:d,rep:"year",unit:"d",bg:"blue",look:"clock",time:"18:30",pin:false}]})""",day(5))
    pg.tab("countdown"); pg.click("[data-cdn-share]")
    ok("الاسم والتاريخ" in pg.locator("#cdn-share").inner_text() and "مش هيتغير" in pg.locator("#cdn-share").inner_text(),"it says what the link shows and that it is a fixed copy, before copying")
    link=pg.input_value("#cdn-link"); ok(link.startswith(SITE+"c/#"),"the link is next to the notebook: "+link[:70])
    got=json.loads(base64.urlsafe_b64decode(link.split("#")[1]+"==").decode())
    ok(got=={"v":1,"t":"رحلة & <b>","d":day(5),"time":"18:30","tz":testclock.TZ,"rep":"year","bg":"blue","look":"clock"},"only the card's own details are in it %s"%got)
    pg.context.grant_permissions(["clipboard-read","clipboard-write"]); pg.click("[data-cdn-copy]")
    ok(until(pg,"document.querySelector('#toast').textContent.includes('اتنسخ')") and pg.evaluate("navigator.clipboard.readText()")==link,"copied")
    pg.add_script_tag(content=AX); r=pg.evaluate("axe.run({include:[['#view']]}).then(r=>r.violations.map(v=>v.id))"); ok(r==[],"axe: share box %s"%r)
    pg.keyboard.press("Escape"); ok(pg.locator("#cdn-share").count()==0 and pg.evaluate("document.activeElement.matches('[data-cdn-share]')"),"Escape closes it and focus goes back")
    shared=link.split("#")[1]
with sync_playwright() as p:
    b=p.chromium.launch()
    def view(frag,w=400,h=850,scheme="light",tz=testclock.TZ,now=None,frozen=False):
        ctx=b.new_context(viewport={"width":w,"height":h},color_scheme=scheme,timezone_id=tz,reduced_motion="reduce",bypass_csp=False); pg=ctx.new_page(); pg.errs=[]; pg.reqs=[]
        pg.on("pageerror",lambda e:pg.errs.append(str(e))); pg.on("console",lambda m:m.type=="error" and pg.errs.append(m.text)); pg.on("request",lambda r:pg.reqs.append(r.url))
        ctx.route("**/*",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=PAGE))
        pg.clock.set_fixed_time(now) if frozen else pg.clock.install(time=now) if now else testclock.install(ctx)
        pg.goto(URL+"#"+frag); pg.wait_for_timeout(150); return pg
    def shut(pg,name): ok(pg.errs==[] and [u for u in pg.reqs if u.startswith("http") and u.split("#")[0]!=URL]==[],name+": no errors, nothing else is loaded %s %s"%(pg.errs,pg.reqs[1:])); pg.context.close()
    num=lambda pg:[int("".join(x.split())) for x in pg.locator("#n b").all_inner_texts()]
    # 22 Dec: the four numbers read as four, each in its own box
    for W,H,scheme,bg in ((1280,700,"dark",""),(400,850,"light",""),(400,850,"dark","orange"),(850,400,"light","red")):
        pg=view(mk(look="clock",time="18:30",tz=testclock.TZ,bg=bg),w=W,h=H,scheme=scheme)
        g=pg.evaluate("""()=>{const s=[...document.querySelectorAll('#n .four>span')],r=s.map(e=>e.getBoundingClientRect());let gap=1e9;
          r.forEach((a,i)=>r.slice(i+1).forEach(b=>{gap=Math.min(gap,Math.max(a.left-b.right,b.left-a.right,a.top-b.bottom,b.top-a.bottom))}));
          return {n:s.length,gap,box:s.every(e=>getComputedStyle(e).backgroundColor!=='rgba(0, 0, 0, 0)'),inside:s.every((e,i)=>[...e.children].every(c=>{const q=c.getBoundingClientRect();return q.left>=r[i].left&&q.right<=r[i].right+.5})),fits:document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1}}""")
        ok(g["n"]==4 and g["gap"]>=8 and g["box"] and g["inside"] and g["fits"],"clock %dx%d %s: four separate boxes %s"%(W,H,bg or "paper",g)); pg.screenshot(path=S+"/clock_%d_%s.png"%(W,bg or scheme)); shut(pg,"clock boxes")
    # 22 Dec (Malek): a unit that has run out goes away (no «00 يوم»), and the numbers read left to right like a digital clock
    at0=datetime.datetime(2026,12,21,10,0,0,tzinfo=datetime.timezone.utc); EV={"v":1,"t":"x","tz":"Africa/Cairo"}   # 12:00 in Cairo
    lab=lambda pg:pg.evaluate("[...document.querySelectorAll('#n .four span,#n .big,#n .clock span')].map(e=>[e.getBoundingClientRect(),e.querySelector('b').textContent,e.querySelector('small').textContent]).sort((a,b)=>Math.abs(a[0].top-b[0].top)>20?a[0].top-b[0].top:a[0].left-b[0].left).map(x=>x[1]+' '+x[2])")
    for look,d,t,want in (("clock","2026-12-23","15:20",["2 يوم","03 ساعات","20 دقيقة","00 ثانية"]),("clock","2026-12-21","17:30",["5 ساعات","30 دقيقة","00 ثانية"]),("clock","2026-12-21","12:05",["5 دقايق","00 ثانية"]),("","2026-12-21","17:30",["5 ساعات","30 دقيقة","00 ثانية"]),("","2026-12-24","17:30",["3 أيام","05 ساعات","30 دقيقة","00 ثانية"])):
        for W,H in ((1280,700),(400,850)):
            pg=view(enc({**EV,"look":look,"d":d,"time":t}),w=W,h=H,scheme="dark",now=at0,frozen=True); got=lab(pg)
            ok(got==want,f"{look or 'big'} {t} {W}: {got}"); ok(len(got)==len(want) and not got[0].startswith("0"),f"{len(want)} numbers, none of them a run-out one")
            ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1"),"fits"); ok(got[0] in pg.get_attribute("#n","aria-label").replace("،",""),"a screen reader gets whole numbers: %s"%pg.get_attribute("#n","aria-label")); pg.screenshot(path=S+f"/cd_{look or 'big'}_{len(want)}_{W}.png"); shut(pg,"units")
    pg=view(enc({**EV,"look":"clock","d":"2026-12-21","time":"12:01"}),now=at0); pg.clock.run_for(5000); ok(len(num(pg))==1 and 50<=num(pg)[0]<60,"the last minute is seconds only %s"%num(pg)); pg.clock.run_for(60000); ok("النهارده" in pg.inner_text("#n"),"then the day itself"); shut(pg,"last minute")
    U=datetime.timezone.utc; at=lambda *a:datetime.datetime(*a,tzinfo=U)
    pg=view(shared); ok(pg.locator("#t").inner_text()=="رحلة & <b>" and pg.locator("b",has_text="رحلة").count()==0,"the name is plain text"); ok(num(pg)[:2]==[5,6],"5 days 6 hours to 18:30 from noon %s"%num(pg)); ok("رحلة" in pg.title(),"title"); shut(pg,"shared card")
    pg=view(enc({"v":1,"t":"x","d":"2026-12-26"}),now=at(2026,12,21,9,59,50)); big=pg.evaluate("parseFloat(getComputedStyle(document.querySelector('.big b')).fontSize)/innerHeight"); ok(big>.25,"the count is the page, not a small card (%.2f of the height)"%big); a=num(pg); ok(a[:2]==[4,12],"to midnight in the viewer's zone %s"%a); pg.clock.run_for(3000); ok(num(pg)!=a,"it is live"); shut(pg,"live")
    E={"v":1,"t":"x","d":"2026-12-26","time":"18:30","tz":"Africa/Cairo"}
    pg=view(enc(E),tz="Asia/Dubai",now=at(2026,12,26,15,30,0)); ok(num(pg)[0] in (1,59) and len(num(pg)) in (2,3),"a time is the same moment for someone in another country %s"%num(pg)); shut(pg,"zones")
    pg=view(enc({**E,"d":"2026-04-25","tz":"Africa/Cairo"}),now=at(2026,4,23,16,29,50)); ok(num(pg)[:2]==[2,0],"daylight saving does not add an hour %s"%num(pg)); shut(pg,"dst")
    pg=view(enc({"v":1,"t":"x","d":day(0)})); ok("النهارده" in pg.locator("#n").inner_text(),"the day itself"); ok(pg.evaluate("(()=>{const g=document.createRange();g.selectNodeContents(document.querySelector('.big b'));const r=g.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.width>innerWidth*.6})()"),"the word fills a phone and fits"); pg.screenshot(path=S+"/share_today.png"); shut(pg,"today")
    pg=view(enc({"v":1,"t":"x","d":"2025-08-02"}),now=at(2026,12,21,10,0,0)); ok(num(pg)==[506],"506 days since %s"%num(pg)); shut(pg,"past")
    pg=view(enc({"v":1,"t":"x","d":"2020-12-20","rep":"year"}),now=at(2026,12,21,10,0,0)); ok(num(pg)[0]==363 and "2027" in pg.locator("#w").inner_text(),"a yearly one moves on %s"%num(pg)); shut(pg,"yearly")
    for name,f in {"nothing":"","junk":"%%%","not json":enc("x")[:-1],"null":enc(None),"no date":enc({"v":1,"t":"x"}),"bad date":enc({"v":1,"t":"x","d":"2026-02-31"}),"huge":"A"*50000}.items():
        pg=view(f); ok(pg.locator("#bad").is_visible() and not pg.locator("#card").is_visible(),"broken link (%s) shows a message"%name); shut(pg,name)
    pg=view(mk(t="<img src=x onerror=window.pwn=1>",bg='x" onclick="',tz="Nope/Zone",time="10:00")); ok(pg.evaluate("window.pwn===undefined") and pg.locator("img").count()==0 and pg.locator("#card").is_visible(),"hostile values stay harmless"); shut(pg,"hostile")
    ok("unsafe-eval" not in PAGE and "script-src 'sha256-" in PAGE and "default-src 'none'" in PAGE,"locked down: this page shares an origin with the notebook and its key")
    pg=view(mk()); r=pg.evaluate("""()=>new Promise(r=>{const s=document.createElement('script');s.textContent='window.inj=1';document.body.append(s);setTimeout(()=>r(window.inj),50)})"""); ok(r is None,"an injected script does not run"); pg.context.close()
    for scheme in ("light","dark"):
        for bg,W,H in (("",320,640),("red",1440,800),("orange",740,340),("black",1024,1366)):
            pg=view(mk(t="اسم طويل جدًا لحاجة مستنيها من زمان ومحتاجة أكتر من سطر",d=day(12345),bg=bg,time="20:00",tz=testclock.TZ),w=W,h=H,scheme=scheme)
            if scheme=="dark": ok(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--paper').trim().toUpperCase()")=="#0E0E0E","shared page: dark is black")
            ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth&&document.documentElement.scrollHeight<=innerHeight+1"),f"{scheme} {bg or 'plain'}: fits {W}x{H}"); ok(pg.evaluate("(()=>{const c=document.getElementById('card').getBoundingClientRect(),r=[...document.querySelectorAll('#n b')].map(b=>{const g=document.createRange();g.selectNodeContents(b);const x=g.getBoundingClientRect(),y=b.getBoundingClientRect();return {left:x.left,right:x.right,top:y.top,bottom:y.bottom}});return r.every((a,i)=>a.left>=c.left&&a.right<=c.right&&r.every((b,j)=>i===j||a.right<=b.left||b.right<=a.left||a.bottom<=b.top||b.bottom<=a.top))})()"),"the numbers do not run into each other"); pg.screenshot(path=S+f"/share_{scheme}_{bg or 'plain'}.png"); shut(pg,scheme+bg)
    # --- the looks, on every kind of screen
    FIT="""(()=>{const e=document.documentElement;if(e.scrollWidth>innerWidth||e.scrollHeight>innerHeight+1)return 'page scrolls';
      for(const b of document.querySelectorAll('#n b,#n .dots i,#t')){const g=document.createRange();g.selectNodeContents(b);const r=(b.tagName==='I'?b:g).getBoundingClientRect();if(r.left<-1||r.right>innerWidth+1)return b.tagName+' is cut'}return ''})()"""
    for look in ("clock","leaf","dots"):
        for d,W,H,bg,sch in ((5,390,800,"","light"),(130,1440,800,"","light"),(506,1024,1366,"blue","light"),(12345,320,640,"","dark"),(90,740,340,"orange","light"),(-506,390,800,"red","light")):
            pg=view(mk(look=look,d=day(d),bg=bg,t="رحلة أسوان"),w=W,h=H,scheme=sch); r=pg.evaluate(FIT); ok(r=="",f"{look} {d} {W}x{H}: {r or 'fits'}")
            if look=="clock" and d>0: ok(num(pg)[0]==d-1 and len(num(pg))==4,"clock: days, hours, minutes, seconds")
            if look!="clock": ok(str(abs(d)) in pg.locator("#card").inner_text(),f"{look}: says the number of days")
            if look=="dots" and abs(d)<=400: ok(pg.locator(".dots i").count()==abs(d),"dots: one for each day")
            pg.screenshot(path=S+f"/look_{look}_{W}.png"); shut(pg,look)
        pg=view(mk(look=look,d=day(0))); ok("النهارده" in pg.locator("#n").inner_text(),look+": the day itself"); shut(pg,look)
    # --- 22 Dec: a page left open takes a new version by itself, so a link sent long ago never stays on the old look
    import re
    NEW=re.sub(r'(<meta name="share-version" content=")[^"]*',r'\1newer',PAGE,count=1)
    ok(NEW!=PAGE,"the page carries its version")
    for what,serve in {"same":lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=PAGE),"new":lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=NEW),"offline":lambda r:r.abort(),"error":lambda r:r.fulfill(status=503,body="x")}.items():
        pg=view(mk(look="clock",time="18:30",tz=testclock.TZ)); pg.evaluate("window.old=1"); n=len(pg.reqs); pg.context.unroute("**/*"); pg.context.route("**/*",serve)
        pg.clock.fast_forward(16*60*1000); pg.wait_for_timeout(500); left=pg.evaluate("window.old!==1")
        ok(left==(what=="new"),f"{what}: "+("opens the new version" if what=="new" else "stays as it is")); ok(len(pg.reqs)>n and all(u.split("#")[0]==URL for u in pg.reqs[n:]),"it only asks for its own address, without what is in the link"); until(pg,"!document.getElementById('card').hidden&&document.querySelectorAll('#n b').length>2"); ok(pg.locator("#t").inner_text()=="رحلة" and len(num(pg))>=3,"the countdown is still there: %s"%num(pg)); pg.context.close()
    # --- all of them in one link
    L=[{"t":n,"d":day(d),"look":l,"bg":c} for n,d,l,c in (("سفر",5,"",""),("امتحان طويل الاسم جدًا في مادة صعبة",40,"clock","blue"),("عيد",130,"leaf","red"),("مشروع",90,"dots","black"),("بداية",-506,"","orange"),("النهارده",0,"leaf",""),("بعيد",12345,"dots",""))]
    for W,H,sch in ((390,800,"light"),(1440,900,"light"),(820,1100,"dark"),(320,640,"dark")):
        pg=view(enc({"v":2,"l":L+[{"t":"","d":"x"},None]}),w=W,h=H,scheme=sch)
        ok(pg.locator("#board .cdn-tile").count()==7 and not pg.locator("#card").is_visible(),f"all {W}: every good card, no broken ones")
        ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),f"all {W}: no sideways scroll")
        tops=pg.evaluate("[...document.querySelectorAll('#board .cdn-tile')].map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.top),Math.round(r.height)]})"); row=[h for t,h in tops if t==tops[0][0]]; ok(len(row)>1 and len(set(row))==1,f"all {W}: more than one in a row, equally tall {row}")
        cut=pg.evaluate("""[...document.querySelectorAll('.cdn-tile')].flatMap(t=>{const a=t.getBoundingClientRect();return [...t.querySelectorAll('b,h2,p,.cdn-dots i')].filter(b=>{const g=document.createRange();g.selectNodeContents(b);const r=(b.tagName==='I'?b:g).getBoundingClientRect();return r.left<a.left||r.right>a.right||(b.tagName!=='B'&&r.bottom>a.bottom)}).map(b=>b.textContent)})"""); ok(cut==[],f"all {W}: nothing is cut {cut}")
        pg.screenshot(path=S+f"/all_{W}.png",full_page=True)
        pg.click(".cdn-tile >> nth=2"); pg.locator("#card").wait_for(state="visible"); ok(pg.locator("#t").inner_text()=="عيد","all: a card opens full screen")
        pg.click("#back"); pg.locator("#board").wait_for(state="visible"); ok(pg.locator("#board .cdn-tile").count()==7 and not pg.locator("#card").is_visible(),"all: and back"); shut(pg,f"all {W}")
    pg=view(mk()); ok(not pg.locator("#back").is_visible(),"a single link has no way to others"); shut(pg,"single")
    pg=view(enc({"v":2,"l":[]})); ok(pg.locator("#bad").is_visible(),"an empty list shows the message"); shut(pg,"empty list")
    pg=view(mk(look="nope")); ok(pg.locator(".big").count()==1,"an unknown look falls back to the big number"); shut(pg,"unknown look")
    ctx=b.new_context(viewport={"width":400,"height":850},bypass_csp=True); testclock.install(ctx); ctx.route("**/*",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=PAGE)); pg=ctx.new_page(); pg.goto(URL+"#"+mk()); pg.add_script_tag(content=AX)
    r=pg.evaluate("axe.run().then(r=>r.violations.map(v=>v.id))"); ok(r==[],"axe: shared page %s"%r)
    b.close()
done()
