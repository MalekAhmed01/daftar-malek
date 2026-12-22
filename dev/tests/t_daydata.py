# 22 Dec: the day data the weekly insight will read. Older sheets are loaded, missing sleep comes from the calendar by itself,
# empty days are counted as missing, and a task finished after midnight counts for the work day it belongs to.
# Apps Script is mocked; all data is invented.
import sys, json, datetime
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
T=testclock.today()
day=lambda n:(T-datetime.timedelta(days=n)).isoformat()
KEY="k"*48
calls=[]; mode={"v":"ok"}
NONE={day(4)}                                    # the calendar has no sleep block that day
BAD={day(5)}                                     # a broken answer
def script(route):
    b=json.loads(route.request.post_data or "{}"); calls.append(b.get("day"))
    if mode["v"]=="down": return route.abort("internetdisconnected")
    if b.get("key")!=KEY: out={"ok":False,"err":"forbidden"}
    elif b["day"] in NONE: out={"ok":True,"day":b["day"],"sleep":None}
    elif b["day"] in BAD: out={"ok":True,"day":b["day"],"sleep":{"from":"<b>1</b>","to":"x","cuts":0}}
    else: out={"ok":True,"day":b["day"],"sleep":{"from":"01:00","to":"09:00","pieces":2,"cuts":1,"minutes":450}}
    route.fulfill(status=200,content_type="application/json",body=json.dumps(out),headers={"access-control-allow-origin":"*"})
def sheet(n,**x): return {"d":day(n),"status":"done","energy":0,"mood":0,"eyes":0,"sleep":{"from":"","to":"","cuts":0},"sum":{"k":"","why":""},"note":"","dayReason":None,"reasons":{},"skip":{},"upd":1,**x}
SHEETS={day(1):sheet(1,status="closed"),            # closed, so it does not open by itself and hide what is tested
        day(40):sheet(40,mood=6,energy=6),
        day(2):sheet(2,mood=7,energy=5,note="سطر مخترع"),
        day(3):sheet(3,mood=4,energy=4,sleep={"from":"03:15","to":"10:30","cuts":0}),
        day(6):sheet(6,status="partial")}         # closed by itself: 0 means «not recorded»
def seed(pg,key=KEY,sheets=SHEETS):
    """Put the notebook in the fake GitHub, then open the page again: the real way in."""
    until(pg,"!db.busy()")
    pg.gh.put_text("data/config.json",json.dumps({"eventlog":{"since":day(10),"reasons":[],"hardDays":{},"sheetTime":"23:59"}}))
    pg.gh.put_text("data/settings.json",json.dumps({"sleepcal":{"url":"https://script.google.com/macros/s/TEST/exec","key":key}}))
    pg.gh.put_text("data/daysheet.json",json.dumps(sheets))
    pg.gh.commits.clear(); calls.clear()
    pg.evaluate("Object.keys(localStorage).filter(k=>!k.endsWith('gh-cfg')).forEach(k=>localStorage.removeItem(k))"); pg.reload()
def stored(pg): return pg.gh.load_json("daysheet")
IDLE="!slFilling&&!db.busy()"

with page(1280,900,build=B) as pg:
    pg.context.route("https://script.google.com/**",script)
    seed(pg)
    ok(until(pg,"!!dsDocs['%s']"%day(40)),"a sheet from 40 days ago is loaded")
    # sleep comes without opening the sheet
    ok(until(pg,"((dsDocs['%s']||{}).sleep||{}).from==='01:00'"%day(1),15000),"yesterday's sleep came from the calendar, sheet never opened")
    ok(pg.locator("#dsheet").count()==0,"nothing opened on the screen")
    until(pg,IDLE,10000)
    s=stored(pg)
    ok(s[day(7)]=={"d":day(7),"sleep":{"from":"01:00","to":"09:00","cuts":1,"min":450,"auto":True}},"a day with no sheet at all: saved in GitHub, with the real minutes")
    ok(s[day(2)]["mood"]==7 and s[day(2)]["note"]=="سطر مخترع" and s[day(2)]["sleep"]["from"]=="01:00","a filled sheet only gains the sleep")
    ok(s[day(3)]["sleep"]["from"]=="03:15" and day(3) not in calls,"a stored sleep is never asked for or changed")
    ok(T.isoformat() not in calls,"today is not asked for: the day is not over")
    ok(day(4) not in s and day(5) not in s,"no sleep block, or a broken answer: nothing is written")
    ok(len(calls)==len(set(calls)) and len(calls)<=12,"one request per day, a limited number at a time (%d)"%len(calls))
    ok(len([c for c in pg.gh.commits if c[0]=="data/daysheet.json"])==1,"the whole batch is one save")
    # the rest of the 60 days follow in later rounds, then it stops
    for _ in range(8): pg.evaluate("slNext=0;dsTick()"); until(pg,"!slFilling",10000)
    until(pg,"!db.busy()",10000)
    ok(len(set(calls))==59 and max(calls)==day(1) and min(calls)==day(60),"the last 60 days are covered (%d)"%len(set(calls)))
    ok(len(calls)==len(set(calls)),"a day without a sleep block is not asked for again right away")
    n=len(calls); pg.reload(); until(pg,"dsLoaded&&!!slCfg.key"); pg.wait_for_timeout(500)
    ok(len(calls)==n,"nor after a reload")
    # settings: how much data there is
    pg.evaluate("goView('settings')"); ok(until(pg,"!!document.querySelector('#sl-state')"),"settings has the data line")
    t=pg.inner_text("#sl-state"); print(t)
    ok("المود والطاقة في 2" in t,"an auto-closed day (0) is missing, not a bad mood")
    ok("النوم في 12" in t and "14 يوم" in t,"sleep days are counted out of 14")

with page(400,900,build=B) as pg:                # a rejected key: one try, and the user is told
    pg.context.route("https://script.google.com/**",script)
    seed(pg,key="wrong"); ok(until(pg,"dsLoaded&&slErr==='key'",10000),"wrong key is noticed")
    for _ in range(3): pg.evaluate("dsTick()"); pg.wait_for_timeout(100)
    ok(len(calls)==1,"and stops the requests (%d)"%len(calls))
    pg.evaluate("goView('settings')"); until(pg,"!!document.querySelector('#sl-state')")
    ok("المفتاح" in pg.inner_text("#sl-state"),"settings says the key is wrong")
    ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"),"no sideways scroll on a phone")
    pg.fill("#sl-key",KEY); pg.dispatch_event("#sl-key","change")
    ok(until(pg,"!slErr&&((dsDocs['%s']||{}).sleep||{}).from==='01:00'"%day(1),15000),"the right key starts it at once")
    ok(until(pg,"!document.querySelector('#sl-state').textContent.includes('مرفوض')"),"and the line is updated in place")

with page(1280,900,build=B) as pg:               # no connection to the script: no data lost, tried again later
    pg.context.route("https://script.google.com/**",script)
    mode["v"]="down"; seed(pg); ok(until(pg,"dsLoaded&&slErr==='net'",10000),"script unreachable is noticed")
    for _ in range(3): pg.evaluate("dsTick()"); pg.wait_for_timeout(100)
    ok(len(calls)==1 and stored(pg)==SHEETS,"one try, nothing written")
    mode["v"]="ok"; pg.evaluate("slNext=0;dsTick()")
    ok(until(pg,"((dsDocs['%s']||{}).sleep||{}).from==='01:00'"%day(1),15000),"works again on the next round")
    # sleep that arrives while that day's sheet is open is kept when the sheet is saved
    until(pg,IDLE,10000)
    pg.evaluate("""()=>{const d='%s';dsOpen(d);dsDraft.sleep={from:'',to:'',cuts:0};slPut([[d,{from:'02:00',to:'08:00',cuts:0,auto:true}]])}"""%day(4))
    pg.click("[data-dsset='mood|5']"); pg.click("[data-dsset='energy|5']"); pg.click("[data-dsfin]"); until(pg,"!document.querySelector('#dsheet')&&!db.busy()",10000)
    x=stored(pg).get(day(4),{}); ok(x.get("mood")==5 and x["sleep"]["from"]=="02:00","an open sheet keeps the sleep that arrived meanwhile")

with page(1280,900,build=B) as pg:               # after midnight: the work day starts at 06:00
    pg.context.route("https://script.google.com/**",script)
    seed(pg); until(pg,"dsLoaded")
    r=pg.evaluate("""([d,n])=>{const at=(x,h)=>new Date(x+'T'+h).getTime(),b={status:'done',area:'work',pri:'blue',title:'مخترع'};
      tasks=[{...b,id:'a',planDate:d,doneDate:n,doneAt:at(n,'02:00')},          // finished 2 am: still d's work
             {...b,id:'b',planDate:d,doneDate:d,doneAt:at(d,'15:00')},
             {...b,id:'c',planDate:d,doneDate:n,doneAt:at(n,'06:30')},          // the next work day
             {...b,id:'e',planDate:'',doneDate:n,doneAt:at(n,'20:00')},
             {...b,id:'f',planDate:'',doneDate:d,doneAt:at(n,'01:00')},         // moved to d by hand
             {...b,id:'g',planDate:'',doneDate:n,doneAt:null}];
      return [dsStats(d),dsStats(n)].map(s=>[s.planned,s.done])}""",[day(3),day(2)])
    ok(r[0]==[4,3],"2 am counts for the day before, 6:30 does not %s"%r[0])
    ok(r[1]==[3,3],"and is not counted twice %s"%r[1])

HTML=open("../beta_full.html",encoding="utf8").read() if os.path.exists("../beta_full.html") else ""
ok(HTML and "slFill" not in HTML and "sl-state" not in HTML,"none of the calendar part is in the beta")
done()
