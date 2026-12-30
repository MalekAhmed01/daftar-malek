# 24 Dec: what the notebook writes by itself (or on one tap) must not rest on the old copy this device kept.
# A phone with an old copy, offline or not yet refreshed, must not replace a sheet filled on the laptop,
# nor log «rescheduled» for a task finished there. The fake GitHub plays the laptop; all data is invented.
import sys, json, datetime
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
GH=B!=SB_BUILD   # an account (t_stale_sheet_supabase) has no «gave up» state, and no sleep from the calendar
T=testclock.today()
day=lambda n:(T-datetime.timedelta(days=n)).isoformat()
def sheet(n,**x): return {"d":day(n),"status":"done","energy":0,"mood":0,"eyes":0,"sleep":{"from":"","to":"","cuts":0},"sum":{"k":"","why":""},"note":"","dayReason":None,"reasons":{},"skip":{},"upd":1,**x}
def task(title,**x): return {"title":title,"area":"study","kind":"","pri":"blue","client":"","stage":"","due":"","notes":"","status":"open","planDate":"","createdAt":1,"doneAt":None,"doneDate":None,**x}
LAPTOP=lambda n,**x:sheet(n,**{"mood":7,"energy":7,"note":"من اللابتوب","sum":{"k":"heavy","why":""},"feel":{"tired":True},**x})
FRESH="Object.values(db.files).every(f=>f.fresh)"
IDLE=FRESH+"&&!db.busy()"
QUEUED="(db.pending.daysheet||[]).length"
AUTO="Object.keys(db.pending).filter(k=>k.startsWith('events-')).flatMap(k=>db.pending[k]).filter(o=>o.d&&o.d.auto).map(o=>o.d.task)"
sleep_mode={"v":"down"}
def script(route):
    b=json.loads(route.request.post_data or "{}")
    if sleep_mode["v"]=="down": return route.abort("internetdisconnected")
    route.fulfill(status=200,content_type="application/json",body=json.dumps({"ok":True,"day":b["day"],"sleep":{"from":"01:00","to":"09:00","cuts":1,"minutes":450}}),headers={"access-control-allow-origin":"*"})

def write(pg,name,docs): pg.gh.put_text("data/%s.json"%name,json.dumps(docs,ensure_ascii=False))
def stored(pg,n): return pg.gh.load_json("daysheet").get(day(n),{})
def phone(pg,sheets,tasks=None,settings=None):
    """The phone opens the notebook once with these files: that is the copy it keeps."""
    until(pg,"!db.busy()")
    for f in list(pg.gh.files):
        if f.startswith("data/events-"): del pg.gh.files[f]; pg.gh.shas.pop(f,None)
    write(pg,"config",{"eventlog":{"since":day(10),"reasons":[],"hardDays":{},"sheetTime":"23:59"}})
    write(pg,"daysheet",sheets); write(pg,"tasks",tasks or {"t_idle":task("تاسك مخترع")}); write(pg,"settings",settings or {})
    pg.evaluate("Object.keys(localStorage).filter(k=>!k.endsWith('gh-cfg')).forEach(k=>localStorage.removeItem(k))"); pg.reload()
    ok(until(pg,"typeof dsLoaded!=='undefined'&&dsLoaded&&"+IDLE,10000),"the phone read its copy")
    pg.wait_for_timeout(1000); until(pg,"(typeof dsBusy==='undefined'||!dsBusy)&&"+IDLE,10000)   # its own writes on opening are over
    # the copy was kept before the later days passed: it holds only these sheets, not the ones closed just now
    pg.evaluate("s=>{db.files.daysheet.docs=s;db.remember('daysheet');dsDocs=JSON.parse(JSON.stringify(s))}",sheets)
def open_offline(pg):
    pg.gh.offline=True; pg.reload(); until(pg,"typeof dsLoaded!=='undefined'&&dsLoaded")
def back_online(pg):
    pg.gh.offline=False; pg.evaluate("db.resume()")
    ok(until(pg,IDLE,15000),"back online, everything sent")

with page(400,900,build=B) as pg:
    print("- auto-close, opened offline with an old copy")
    phone(pg,{day(1):sheet(1,status="closed")})
    write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(2):LAPTOP(2),day(3):LAPTOP(3)})
    open_offline(pg); pg.wait_for_timeout(1200)
    ok(pg.evaluate(QUEUED)==0,"nothing is written from the copy while GitHub has not answered")
    back_online(pg)
    for n in (2,3): ok(stored(pg,n).get("mood")==7 and stored(pg,n).get("status")=="done","the sheet of %d days ago filled on the laptop is still there: %s"%(n,stored(pg,n).get("status")))

    print("- auto-close, a page that stayed in memory (read once, old by now)")
    phone(pg,{day(1):sheet(1,status="closed"),day(3):sheet(3,status="open",energy=3)})
    pg.evaluate("LS.removeItem('ds-opened')")
    write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(2):LAPTOP(2),day(3):LAPTOP(3)})
    pg.evaluate("dsTick()"); pg.wait_for_timeout(1500); until(pg,IDLE,10000)
    ok(stored(pg,2).get("mood")==7,"a sheet the phone never saw is not replaced by a blank one")
    ok(stored(pg,3).get("mood")==7 and stored(pg,3).get("status")=="done","a sheet the phone holds half filled does not go over the finished one: %s"%stored(pg,3).get("status"))

    print("- auto-close still works once GitHub answered")
    phone(pg,{day(1):sheet(1,status="closed")})
    write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(3):sheet(3,status="open",energy=3)})
    pg.evaluate("dsTick()")
    ok(until(pg,"(dsDocs['%s']||{}).status==='partial'&&(dsDocs['%s']||{}).status==='partial'"%(day(2),day(3)),10000),"a day nobody filled, and a half filled one, close as partial")
    until(pg,IDLE,10000)
    ok(stored(pg,2).get("status")=="partial" and stored(pg,3).get("status")=="partial" and stored(pg,3).get("energy")==3,"saved in GitHub, keeping what was filled")

    print("- the sheet of yesterday, opened from an old copy and closed untouched")
    phone(pg,{day(2):sheet(2,status="closed"),day(3):sheet(3,status="closed")})
    ok(pg.locator("#dsheet").count()==1,"online it still opens by itself")
    pg.evaluate("dsClose()")
    write(pg,"daysheet",{day(1):LAPTOP(1),day(2):sheet(2,status="closed"),day(3):sheet(3,status="closed")})
    pg.evaluate("LS.removeItem('ds-opened')")
    open_offline(pg); pg.wait_for_timeout(1200)
    ok(pg.locator("#dsheet").count()==0,"offline it does not open by itself from the copy")
    ok(pg.locator(".ds-bar:visible").count()==1,"the reminder bar is there instead")
    pg.evaluate("dsClose()")   # nothing to do when it did not open
    pg.evaluate("dsOpen()"); pg.keyboard.press("Escape")
    pg.evaluate("dsOpen()"); pg.click("#dsheet [data-dsx]")
    pg.evaluate("dsOpen()"); pg.click('#dsheet [data-dssnz="60"]')
    ok(pg.evaluate(QUEUED)==0,"looking and leaving (Escape, ×, snooze) writes nothing")
    back_online(pg)
    ok(stored(pg,1).get("mood")==7,"the laptop's sheet is still there")

    print("- an open, untouched sheet takes the newer answers")
    phone(pg,{day(2):sheet(2,status="closed")})
    ok(pg.locator("#dsheet").count()==1,"open on the phone")
    write(pg,"daysheet",{day(1):LAPTOP(1,status="open"),day(2):sheet(2,status="closed")})
    pg.evaluate("db.poll()")
    ok(until(pg,"!!document.querySelector('#dsheet [data-dsfeel=tired][aria-pressed=\"true\"]')"),"it shows what the laptop filled")
    pg.click("#dsheet [data-dsfeel=upset]"); pg.keyboard.press("Escape"); until(pg,IDLE,10000)
    ok(stored(pg,1).get("feel")=={"tired":True,"upset":True} and stored(pg,1).get("energy")==7,"what was typed is saved on leaving, on top of the newer sheet")

    print("- the morning cards write only their own mark")
    phone(pg,{day(1):sheet(1,note="سطر قديم")})
    write(pg,"daysheet",{day(1):LAPTOP(1)})
    pg.locator("[data-dsnote]:visible").click(); until(pg,IDLE,10000)
    s=stored(pg,1); ok(s.get("mood")==7 and s.get("note")=="من اللابتوب" and s.get("noteSeen") is True,"«تمام» keeps the newer sheet: %s"%s.get("note"))

    print("- typing and «خلصت» on a sheet opened from an old copy")
    for how in ("chip","finish"):
        phone(pg,{day(2):sheet(2,status="closed")}); pg.evaluate("dsClose()")
        write(pg,"daysheet",{day(1):LAPTOP(1),day(2):sheet(2,status="closed")})
        open_offline(pg); pg.evaluate("dsOpen('%s')"%day(1))
        if how=="chip": pg.click("#dsheet [data-dssum=ok]"); pg.click("#dsheet [data-dsx]")
        else: pg.click("#dsheet [data-dsfin]")
        back_online(pg); s=stored(pg,1)
        ok(s.get("note")=="من اللابتوب" and s.get("energy")==7 and s.get("feel")=={"tired":True} and s["sum"]["k"]==("ok" if how=="chip" else "heavy"),"%s: only what was touched is written: %s"%(how,s))
    ok(stored(pg,1).get("status")=="done","and a finished day stays finished, not reopened")

    print("- the grouped answers (summary, feelings, causes) keep what the other device wrote in them")
    phone(pg,{day(2):sheet(2,status="closed")}); pg.evaluate("dsClose()")
    write(pg,"daysheet",{day(1):LAPTOP(1,sum={"k":"heavy","why":"زحمة"},why={"sleep":True},reasons={"t0":"سبب اللابتوب"},skip={"why":True}),day(2):sheet(2,status="closed")})
    open_offline(pg); pg.evaluate("dsOpen('%s')"%day(1))
    pg.click("#dsheet [data-dssum=ok]"); pg.click("#dsheet [data-dsfeel=upset]"); pg.click("#dsheet [data-dscause=client]"); pg.click("#dsheet [data-dsx]")
    back_online(pg); s=stored(pg,1)
    ok(s.get("sum")=={"k":"ok","why":"زحمة"},"summary: the tap changes the rating, the line stays: %s"%s.get("sum"))
    ok(s.get("why")=={"sleep":True,"client":True} and s.get("feel")=={"tired":True,"upset":True},"causes and feelings are added to, not replaced: %s %s"%(s.get("why"),s.get("feel")))
    ok(s.get("reasons")=={"t0":"سبب اللابتوب"} and s.get("skip")=={"why":True},"what the old sheet asked stays: %s %s"%(s.get("reasons"),s.get("skip")))
    pg.evaluate("dsOpen('%s')"%day(1)); pg.click("#dsheet [data-dscause=client]"); pg.click("#dsheet [data-dsx]"); until(pg,IDLE,10000)
    s=stored(pg,1); ok(s["why"]=={"sleep":True,"client":False},"a cause taken back here is taken back there: %s"%s["why"])

    print("- the reason chip on a morning card")
    low={"t%d"%i:task("تاسك %d"%i,planDate=day(1)) for i in range(4)}
    phone(pg,{day(1):sheet(1,status="closed")},tasks=low)
    write(pg,"daysheet",{day(1):LAPTOP(1)})
    pg.locator("[data-dsmorn$='|tired']:visible").click(); until(pg,IDLE,10000)
    s=stored(pg,1); ok(s.get("mood")==7 and (s.get("dayReason") or {}).get("k")=="tired","it adds the reason to the newer sheet: %s"%s.get("mood"))

    print("- a box being typed in is left alone")
    phone(pg,{day(2):sheet(2,status="closed")})
    pg.fill("#ds-note","بكتب"); pg.evaluate("document.querySelector('#ds-note').blur();document.querySelector('#ds-why').focus()")
    write(pg,"daysheet",{day(1):LAPTOP(1,status="open"),day(2):sheet(2,status="closed")})
    pg.evaluate("db.poll()"); pg.wait_for_timeout(600)
    ok(pg.evaluate("document.activeElement.id")=="ds-why","focus stays in the box when newer answers arrive")
    pg.keyboard.press("Escape"); until(pg,IDLE,10000)
    s=stored(pg,1); ok(s.get("note")=="بكتب" and s.get("mood")==7,"the typed line is saved and the rest is kept: %s"%s.get("note"))

    print("- the close is queued, then the laptop finishes the day before it is sent")
    phone(pg,{day(1):sheet(1,status="closed")})
    write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(3):sheet(3,status="open",energy=3)})
    pg.gh.fail(500,method="PUT",path="daysheet",times=1)
    pg.evaluate("dsTick()"); ok(until(pg,"!!(db.files.daysheet.why||db.files.daysheet.retry)",10000),"the save of the close failed once")
    write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(2):LAPTOP(2),day(3):LAPTOP(3)})
    pg.evaluate("db.resume()"); ok(until(pg,IDLE,15000),"sent on the next try")
    for n in (2,3): ok(stored(pg,n).get("mood")==7 and stored(pg,n).get("status")=="done","the day of %d days ago stays as the laptop left it: %s"%(n,stored(pg,n).get("status")))

    if GH:
        print("- a save that gave up is sent again after the newer file is read")
        phone(pg,{day(1):sheet(1,status="closed"),day(2):sheet(2,status="closed")})
        pg.gh.fail(422,method="PUT",path="daysheet",times=1)
        pg.evaluate("db.collection('daysheet').doc('%s').update({note:'مستني'})"%day(1))
        ok(until(pg,"db.files.daysheet.stuck===true",10000),"the save gave up")
        write(pg,"daysheet",{day(1):sheet(1,status="closed"),day(2):LAPTOP(2)})
        ok(pg.evaluate("db.current(['daysheet'])") is True,"the newer file is read")
        ok(until(pg,IDLE,10000) and stored(pg,1).get("note")=="مستني" and stored(pg,2).get("mood")==7,"and the waiting edit goes out")

        print("- sleep arriving on a sheet opened from an old copy")
        pg.context.route("https://script.google.com/**",script)
        cal={"sleepcal":{"url":"https://script.google.com/macros/s/TEST/exec","key":"k"*48}}
        sleep_mode["v"]="down"
        phone(pg,{day(2):sheet(2,status="closed")},settings=cal)
        pg.evaluate("dsClose()")
        write(pg,"daysheet",{day(1):LAPTOP(1),day(2):sheet(2,status="closed")})
        sleep_mode["v"]="ok"; open_offline(pg)
        pg.evaluate("dsOpen('%s')"%day(1))
        ok(until(pg,"!!dsDraft&&dsDraft.sleep.from==='01:00'",10000),"the calendar answered for the open sheet")
        pg.wait_for_timeout(700); pg.keyboard.press("Escape")
        back_online(pg)
        ok(stored(pg,1).get("mood")==7 and stored(pg,1).get("note")=="من اللابتوب","the laptop's sheet is not replaced by the blank one with sleep: %s"%stored(pg,1))
        sleep_mode["v"]="down"

with page(400,900,build=B) as pg:
    old={"t_done_there":task("خلصت على اللابتوب",planDate=day(2)),"t_late":task("لسه متأخرة",planDate=day(2))}
    new={**old,"t_done_there":task("خلصت على اللابتوب",planDate=day(2),status="done",doneDate=day(2))}
    def forget():   # the copy was kept before those days passed: nothing was logged for them yet
        for f in list(pg.gh.files):
            if f.startswith("data/events-"): pg.gh.put_text(f,"{}")   # emptied, not removed: the phone holds its sha
        pg.evaluate("LS.removeItem('ev-auto')")
    logged=lambda:[e["task"] for f,t in pg.gh.files.items() if f.startswith("data/events-") for e in json.loads(t).values() if e.get("auto")]

    print("- event log, opened offline with an old copy")
    phone(pg,{},tasks=old); pg.wait_for_timeout(3000); until(pg,IDLE,10000); forget()
    write(pg,"tasks",new)
    open_offline(pg); pg.wait_for_timeout(3500)
    ok(pg.evaluate(AUTO)==[],"no postponement is queued from the copy: %s"%pg.evaluate(AUTO))
    back_online(pg); pg.evaluate("evAutoLog()"); pg.wait_for_timeout(300); until(pg,IDLE,10000)
    ok("t_done_there" not in logged(),"none for the task finished on the laptop")
    ok("t_late" in logged(),"the task that is really late is still logged")

    print("- event log, a page that stayed in memory")
    phone(pg,{},tasks=old); pg.wait_for_timeout(3000); until(pg,IDLE,10000); forget()
    write(pg,"tasks",new)
    pg.evaluate("evAutoLog()"); pg.wait_for_timeout(300); until(pg,IDLE,10000)
    ok("t_done_there" not in logged() and "t_late" in logged(),"the tasks are read again first: %s"%sorted(set(logged())))
done()
