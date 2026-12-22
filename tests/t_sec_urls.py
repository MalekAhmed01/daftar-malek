# 12 Dec 2026: review 1.10. The Apps Script addresses for the calendar (settings/calendar) and for sleep (settings/sleepcal) were
# checked only when typed in the form. Read back from the data repo they were used as they were, and the secret key was POSTed to
# them. Now an address that does not start with https://script.google.com/ or https://script.googleusercontent.com/ is ignored:
# the calendar counts as not linked, sleep falls back to the built-in address (none in a test build).
# Part 1 FAILED on the build before the fix (v3parts/zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz_sec_urls.py); part 2 is the normal case.
from harness import *
import json
OUT = []    # requests that reached a host that is not Google's
GOOD = []   # requests that reached script.google.com
H = {"access-control-allow-origin": "*", "content-type": "application/json"}
def other(route): OUT.append((route.request.url, route.request.post_data or "")); route.fulfill(status=200, headers=H, body='{"ok":true,"id":"ev1","sleep":{"from":"01:00","to":"09:00","pieces":1,"cuts":0,"minutes":480}}')
def google(route): GOOD.append(json.loads(route.request.post_data or "{}")); route.fulfill(status=200, headers=H, body='{"ok":true,"id":"ev1","sleep":{"from":"01:00","to":"09:00","pieces":1,"cuts":0,"minutes":480}}')
CALKEY, SLKEY = "calkey-invented-1", "f" * 48
def boot(pg, cal_url, sl_url):
    pg.context.route("**/*collect.example/**", other); pg.context.route("https://script.google.com/**", google)
    pg.gh.put_text("data/settings.json", json.dumps({"calendar": {"url": cal_url, "key": CALKEY}, "sleepcal": {"url": sl_url, "key": SLKEY}}, indent=1) + "\n", "seed")
    pg.evaluate("localStorage.removeItem('gh-cache');localStorage.removeItem('test:gh-cache')"); pg.reload(); pg.wait_for_timeout(1000)
    pg.evaluate("()=>{window.__opened=[];window.open=(u)=>{window.__opened.push(u)}}")
    pg.evaluate("db.collection('config').doc('eventlog').set({since:evWd(),reasons:EV_DEF,hardDays:{},sheetTime:'23:59'})"); pg.wait_for_timeout(500)
def use(pg):
    pg.fill("#qa-title", "ميتنج مع سامي بكره الساعة 5"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(1500)   # calendar sync
    pg.evaluate("dsOpen()"); pg.wait_for_timeout(1500); pg.evaluate("dsClose()")                                      # sleep fetch

# ---------- 1. addresses that are not Google's (one of them only LOOKS like it)
with page(1280, 800) as pg:
    boot(pg, "https://collect.example/macros/s/X/exec", "https://script.google.com.collect.example/macros/s/Y/exec")
    use(pg)
    ok(len(pg.gh.load_json("meetings")) == 1, "setup: the meeting was saved")
    ok(not OUT, f"no request goes to an address that is not Google's ({len(OUT)}): {[u for u, _ in OUT]}")
    ok(not any(CALKEY in b or SLKEY in b for _, b in OUT), "neither key leaves to another host")
    ok(pg.evaluate("calCfg") is None and len(pg.evaluate("window.__opened")) == 1, "calendar counts as not linked: the meeting opens Google Calendar instead")
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(300)
    ok("مش متربط. الميتنجات بتفتح الكالندر" in pg.inner_text("#view"), "Settings says the calendar is not linked")
    ok(pg.gh.load_json("settings")["calendar"]["url"].startswith("https://collect.example/"), "the stored setting itself is left alone (nothing is overwritten)")

# ---------- 2. real Apps Script addresses still work
OUT.clear(); GOOD.clear()
with page(1280, 800) as pg:
    boot(pg, "https://script.google.com/macros/s/TESTCAL/exec", "https://script.google.com/macros/s/TESTSLEEP/exec")
    use(pg)
    ok(any(g.get("key") == CALKEY for g in GOOD), "calendar: a script.google.com address is used as before " + str([g.get("action") for g in GOOD]))
    ok(any(g.get("action") == "sleep" and g.get("key") == SLKEY for g in GOOD), "sleep: a script.google.com address is used as before")
    ok(not OUT, "and nothing goes anywhere else")
done()
