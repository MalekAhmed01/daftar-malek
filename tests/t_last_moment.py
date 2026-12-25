# #14: what was typed just before the page closes is kept, one meeting is one calendar event, and a wrong device clock does not empty the trash.
import json, time
import testclock
from harness import *
HIDE = "(()=>{Object.defineProperty(document,'visibilityState',{value:'hidden',configurable:true});Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))})()"
LEAVE = "dispatchEvent(new PageTransitionEvent('pagehide'))"
day = testclock.today().isoformat()

for name, js in [("the app goes to the background", HIDE), ("the page closes", LEAVE)]:
    with page(1000, 800) as pg:
        pg.evaluate("notesMode='journal';goView('notes');notesMode='journal';render()"); pg.wait_for_selector("#j-text")
        pg.focus("#j-text"); pg.keyboard.type("سطر آخر لحظة")
        kept = pg.evaluate(f"(()=>{{{js};return JSON.stringify(Object.entries(localStorage)).includes('سطر آخر لحظة')}})()")
        ok(kept, name + ": the journal line is already stored on the device")

with page(1000, 800) as pg:
    pg.tab("notes"); pg.click("[data-kcopen=text]"); pg.fill("#n-text", "نوت لسه ما اتقفلتش")
    pg.evaluate(LEAVE)
    ok(until(pg, "notes.some(n=>n.text==='نوت لسه ما اتقفلتش')"), "a new note still in its box is saved when the page closes")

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
done()
