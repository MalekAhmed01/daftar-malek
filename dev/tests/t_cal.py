import testclock  # today() in Cairo, see testclock.py
from harness import *
import json, datetime
tm=(testclock.today()+datetime.timedelta(days=1)).isoformat()
EV={}; KEY=[None]
def apps(route):
    r=route.request; h={"access-control-allow-origin":"*","content-type":"application/json"}
    if r.method!="POST": return route.fulfill(status=200,body='{"ok":true}',headers=h)
    d=json.loads(r.post_data)
    if KEY[0] is None: KEY[0]=d["key"]
    if d["key"]!=KEY[0]: res={"ok":False,"err":"key"}
    elif d["action"]=="ping": res={"ok":True}
    elif d["action"]=="delete": EV.pop(d["id"],None); res={"ok":True}
    else: i=d["id"] or f"ev{len(EV)+1}"; EV[i]=d; res={"ok":True,"id":i}
    route.fulfill(status=200,body=json.dumps(res),headers=h)
with page(420,900) as pg:
    pg.context.route("https://script.google.com/**",apps)
    pg.evaluate("()=>{window.__opened=[];window.open=(u)=>{window.__opened.push(u)}}")
    n0=len(pg.evaluate("tasks"))
    pg.fill("#qa-title","ميتنج مع محمد بكره الساعة 5"); pg.wait_for_timeout(50)
    ok("5:00 م" in pg.inner_text("#qa-meet"),"preview line")
    pg.press("#qa-title","Enter"); pg.wait_for_timeout(1500)
    ok(len(pg.evaluate("tasks"))==n0,"meeting is NOT a task")
    ms=pg.gh.load_json("meetings"); ok(len(ms)==1 and list(ms.values())[0]["time"]=="17:00","saved in meetings")
    v=pg.inner_text("#view"); ok("الميتنجات" in v and "بكره 5:00 م" in v and "ميتنج مع محمد" in v,"strip on today")
    ok(len(pg.evaluate("window.__opened"))==1,"not linked: calendar opens filled")
    # link calendar
    pg.fill("#qa-title","كول 9 بالليل"); pg.click("#qa-meet [data-calsetup]"); pg.wait_for_timeout(100)
    pg.fill("#cal-url","https://script.google.com/macros/s/ABC/exec"); pg.click("#cal-form button[type=submit]"); pg.wait_for_timeout(1500)
    pg.fill("#qa-title","كول مع زيتونة بعد بكره 3:30"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(1600)
    ok(len(EV)==1,"linked: added to calendar by itself")
    # edit time inline
    mid=[k for k,v in pg.gh.load_json("meetings").items() if v["title"]=="كول مع زيتونة"][0]
    pg.click(f'[data-meetedit="{mid}"]'); pg.fill("#me-time","16:00"); pg.click(".meet-ed button[type=submit]"); pg.wait_for_timeout(1500)
    ok(pg.gh.load_json("meetings")[mid]["time"]=="16:00" and len(EV)==1,"edit moves the same event")
    pg.screenshot(path=S+"/meet-strip.png")
    pg.click(f'[data-meetdel="{mid}"]'); pg.click(f'[data-meetdel="{mid}"]'); pg.wait_for_timeout(1500)
    ok(mid not in pg.gh.load_json("meetings") and not EV,"delete removes meeting and event")
    # alert 15 min before
    # the browser runs on the fixed test clock (testclock.py), so "in 10 minutes" must come from the page, not from this machine
    soon=datetime.datetime.fromtimestamp(pg.evaluate("Date.now()")/1000,testclock.ZONE)+datetime.timedelta(minutes=10)
    pg.evaluate(f"()=>meetCol.doc('mx').set({{title:'ميتنج قريب',date:'{soon.date().isoformat()}',time:'{soon.strftime('%H:%M')}',calId:'',createdAt:1}})"); pg.wait_for_timeout(300)
    ok(pg.is_visible("#meet-alert") and "ميتنج قريب" in pg.inner_text("#meet-alert"),"alert shows 15 min before")
    # tasks editor has no time field anymore
    pg.tab("all"); pg.evaluate("openEditor(null)"); ok(pg.locator("#f-time").count()==0,"task editor has no meeting time"); pg.click("#ed-cancel")
    # clients arrow
    pg.tab("clients"); pg.locator(".proj-head [data-fold]").first.click(); pg.wait_for_timeout(100)
    ok(pg.locator(".proj-head [data-fold][aria-expanded=false]").count()==1,"client card folds")
done()
