# 10 Dec: sleep from the calendar, filled silently into the daily sheet doc (test branch). Apps Script is mocked; no real network.
import sys, json
from harness import *
B=sys.argv[1] if len(sys.argv)>1 else "stage_full.html"
calls=[]
def script(route):
    body=json.loads(route.request.post_data or "{}"); calls.append(body)
    good=body.get("key")=="k"*48
    out={"ok":True,"day":body.get("day"),"sleep":{"from":"01:00","to":"10:30","pieces":2,"cuts":1,"minutes":540}} if good else {"ok":False,"err":"forbidden"}
    route.fulfill(status=200,content_type="application/json",body=json.dumps(out),headers={"access-control-allow-origin":"*"})
with page(1280,800,build=B) as pg:
    pg.context.route("https://script.google.com/**",script)
    pg.wait_for_timeout(600)
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evWd(),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); pg.wait_for_timeout(400)
    # the real Apps Script address comes from appscript/sleep_url.txt, a private file that is not in the repo (the build then has SL_URL="").
    # Give the page a fake one (mocked above); the key generation below stores it in settings/sleepcal like the real one.
    pg.evaluate("slCfg.url='https://script.google.com/macros/s/TEST/exec'")
    # settings row + key generation
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(500)
    ok(pg.locator("#sl-key").count()==1,"settings has the sleep key field")
    pg.once("dialog",lambda d:d.accept())
    pg.click("[data-slmk]"); pg.wait_for_timeout(500)
    k=pg.input_value("#sl-key"); ok(len(k)==48 and all(c in "0123456789abcdef" for c in k),"generated a 48-hex key")
    saved=pg.evaluate("Object.values((db.files['settings']||{docs:{}}).docs).find(x=>x.key)")
    ok(saved and saved["key"]==k,"key saved in settings/sleepcal")
    # wrong key -> nothing is filled, and nothing shows
    pg.fill("#sl-key","wrong"); pg.dispatch_event("#sl-key","change"); pg.wait_for_timeout(300)
    calls.clear(); pg.evaluate("dsOpen()"); pg.wait_for_timeout(700)
    ok(pg.evaluate("dsDraft.sleep.from")=="" and len(calls)==1,"wrong key: sleep stays empty (one rejected request)")
    ok("النوم" not in pg.evaluate("[...document.querySelectorAll('#dsheet h3')].map(h=>h.textContent)"),"the sheet has no sleep section")
    pg.evaluate("dsClose()")
    # right key -> auto-fills silently when the sheet opens, and it is stored
    pg.evaluate("slCfg.key='%s'"%("k"*48)); calls.clear()
    pg.evaluate("dsOpen()"); pg.wait_for_timeout(1500)
    sl=pg.evaluate("dsDraft.sleep")
    ok(sl["from"]=="01:00" and sl["to"]=="10:30" and sl["cuts"]==1 and sl.get("auto"),"auto-fill on open (silent)")
    ok(len(calls)==1 and calls[0]["action"]=="sleep" and "key" in calls[0] and "token" not in calls[0],"one read-only request")
    stored=pg.evaluate("Object.values((db.files['daysheet']||{docs:{}}).docs).map(x=>x.sleep)")
    ok(any(x and x.get("from")=="01:00" for x in stored),"sleep is saved in the day's doc")
    ok(pg.locator("#dsheet input[type=time]").count()==0,"no time inputs shown")
    # an existing value is never overwritten, and no request is made
    pg.evaluate("dsDraft.sleep={from:'03:15',to:'10:30',cuts:0}; dsSave(dsDraft,true)"); pg.wait_for_timeout(500); n=len(calls)
    pg.evaluate("dsClose()"); pg.evaluate("dsOpen()"); pg.wait_for_timeout(900)
    ok(pg.evaluate("dsDraft.sleep.from")=="03:15" and len(calls)==n,"reopen keeps the stored sleep, no new request")
    # duration wording (hours + minutes, Egyptian) for the analytics
    cases={270:"4 ساعات ونص",210:"3 ساعات ونص",205:"3 ساعات و25 دقيقة",525:"8 ساعات و45 دقيقة",60:"ساعة",120:"ساعتين",90:"ساعة ونص",45:"45 دقيقة",30:"نص ساعة",1:"دقيقة",660:"11 ساعة",662:"11 ساعة ودقيقتين",125:"ساعتين و5 دقايق",0:""}
    for m,w in cases.items():
        got=pg.evaluate("slHrs(%d)"%m); ok(got==w,"slHrs(%d) = %s (got %s)"%(m,w,got))
    ok(pg.evaluate("slSpan('23:30','08:15')")==525 and pg.evaluate("slSpan('01:00','10:30')")==570,"span crosses midnight")
    pg.screenshot(path=S+"/sleepcal_sheet.png")
done()
