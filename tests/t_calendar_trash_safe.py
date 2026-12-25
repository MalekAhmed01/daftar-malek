# #14: one meeting is one calendar event, and a wrong device clock does not empty the trash.
import json, time
from harness import *
import testclock
# calendar: a slow answer
EV = {}; HOLD = []
def apps(route):
    d = json.loads(route.request.post_data or "{}"); h = {"access-control-allow-origin": "*", "content-type": "application/json"}
    if d.get("action") == "save":
        i = d["id"] or f"ev{len(EV) + 1}"; EV[i] = d["title"]
        if HOLD: HOLD.append((route, i, h)); return
        return route.fulfill(status=200, body=json.dumps({"ok": True, "id": i}), headers=h)
    if d.get("action") == "delete": EV.pop(d["id"], None)
    route.fulfill(status=200, body='{"ok":true}', headers=h)
def answer(pg):
    r, i, h = HOLD.pop(); r.fulfill(status=200, body=json.dumps({"ok": True, "id": i}), headers=h); pg.wait_for_timeout(500)
NEW = "(async()=>{calCfg={url:'https://script.google.com/macros/s/A/exec',key:'k'};await meetCol.doc('m1').set({title:'أول اسم',date:nextDay(today()),time:'17:00',createdAt:Date.now()});calSave('m1')})()"
with page(1000, 800) as pg:
    pg.context.route("https://script.google.com/**", apps); HOLD[:] = [None]
    pg.evaluate(NEW); pg.wait_for_timeout(400)
    pg.evaluate("(async()=>{await meetCol.doc('m1').update({title:'اسم تاني'});calSave('m1')})()"); pg.wait_for_timeout(400)
    while len(HOLD) > 1: answer(pg)
    ok(list(EV.values()) == ["اسم تاني"], "edited before the calendar answered: one event, with the new name " + str(EV))
    ok(pg.evaluate("meetings.find(m=>m.id==='m1').calId") in EV, "and the meeting points at it")
EV.clear()
with page(1000, 800) as pg:
    pg.context.route("https://script.google.com/**", apps); HOLD[:] = [None]
    pg.evaluate(NEW); pg.wait_for_timeout(400)
    pg.evaluate("meetCol.doc('m1').delete()"); pg.wait_for_timeout(300)
    while len(HOLD) > 1: answer(pg)
    ok(EV == {}, "deleted before the calendar answered: no event stays behind " + str(EV))

# trash: 8 days old by the site's clock goes; a device clock that is wrong deletes nothing
def trash(ahead, header):
    with page(1000, 800) as pg:
        now = pg.evaluate("Date.now()")
        pg.gh.put_text("data/trash.json", json.dumps({"x1": {"kind": "note", "id": "x1", "data": {"text": "a"}, "subs": [], "title": "a", "deletedAt": now - int(ahead * 864e5)}}))
        stamp = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime(now / 1000 + header * 86400))
        pg.context.route(SITE + "**", lambda r: r.fulfill(status=200, headers={"date": stamp} if header else {}, body="") if r.request.method == "HEAD" else r.fallback())
        pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')")
        pg.reload(); pg.wait_for_timeout(2500)
        return "x1" in (pg.gh.load_json("trash") or {})
ok(trash(8, 0.0001) is False, "older than a week: removed for good")
ok(trash(3, 0.0001) is True, "three days old: kept")
ok(trash(8, -6) is True, "the device clock is six days ahead: kept")
ok(trash(8, 0) is True, "no clock to compare with: kept until next time")

# the site's clock: stamps follow it, and a device clock that jumps in an open page is noticed
def jumped(build):
    with page(1000, 800, build=build) as pg:
        def stamp(route): route.fulfill(status=200, headers={"date": site_date()}, body="") if route.request.method == "HEAD" else route.fallback()
        pg.context.route("https://malekahmed01.github.io/**", stamp)
        add = "(async([id,age])=>{await trashCol.doc(id).set({kind:'note',id,data:{text:id},subs:[],title:id,deletedAt:Date.now()-age*864e5})})"
        pg.evaluate(add, ["old", 8]); pg.wait_for_function("!trash.some(x=>x.id==='old')", timeout=8000)
        pg.evaluate(add, ["new", 1]); pg.wait_for_timeout(500)
        pg.evaluate("(()=>{const real=Date.now;Date.now=()=>real()+10*864e5})()")
        pg.evaluate(add, ["next", -10]); pg.wait_for_timeout(1500)
        ok(pg.evaluate("trash.some(x=>x.id==='new')"), build + ": the device clock jumped ten days after the first check: kept")
def slow(build):
    with page(1000, 800, build=build, init="(()=>{const real=Date.now;Date.now=()=>real()-9*864e5})()") as pg:
        pg.wait_for_timeout(1000)
        pg.evaluate("(async()=>{await toTrash('note',{id:'n1',text:'a'},[])})()"); pg.wait_for_timeout(500)
        at = pg.evaluate("trash.find(x=>x.data.text==='a').deletedAt")
        ok(abs(at / 1000 - testclock.noon().timestamp()) < 3600, build + ": deleted on a device nine days behind: stamped by the site's clock")
# a calendar that never answers does not hold the next save, and closing the page meanwhile asks first
def hung(build):
    with page(1000, 800, build=build) as pg:
        asked = []
        pg.context.route("https://script.google.com/**", lambda r: asked.append(r) if len(asked) == 0 else r.fulfill(status=200, body='{"ok":true,"id":"ev9"}', headers={"access-control-allow-origin": "*"}))
        pg.evaluate("CAL_WAIT=6000"); pg.evaluate(NEW); pg.wait_for_timeout(3000)
        ok(pg.evaluate("!window.dispatchEvent(new Event('beforeunload',{cancelable:true}))"), build + ": closing while the calendar is being written asks first")
        pg.evaluate("(async()=>{await meetCol.doc('m1').update({title:'اسم تاني'});calSave('m1')})()"); pg.wait_for_timeout(6000)
        ok(pg.evaluate("meetings.find(m=>m.id==='m1').calId") == "ev9", build + ": no answer: the next save still goes")
for b in ("stage_full.html", SB_BUILD):
    jumped(b); slow(b); hung(b)
done()
