# 25 Dec 2026 (#45): an account can link Google Calendar (the person's own script), as the GitHub notebook does.
import json, os
os.environ["DAFTAR_BUILD"] = "beta_full.html"
from harness import *
calls = []
def script(route):
    body = json.loads(route.request.post_data or "{}"); calls.append(body)
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "id": "ev1"}), headers={"access-control-allow-origin": "*"})
with page(400, 850, build="beta_full.html") as pg:
    pg.context.route("https://script.google.com/**", script)
    until(pg, "loaded"); pg.tab("settings")
    ok(until(pg, "document.querySelector('#view').innerText.includes('الكالندر')"), "settings has the calendar row")
    ok(pg.locator("#sl-key").count() == 0, "no sleep row without the address of a sleep script")
    pg.evaluate("view='calendar';render()"); ok(until(pg, "!!document.querySelector('#cal-form')"), "the link-up form opens")
    pg.fill("#cal-url", "https://script.google.com/macros/s/TEST/exec"); pg.click("#cal-form button[type=submit]")
    ok(until(pg, "!!calCfg") and calls and calls[-1]["action"] == "ping", "linked after the script answered")
    for _ in range(50):
        saved = pg.gh.load_json("settings").get("calendar")
        if saved: break
        pg.wait_for_timeout(100)
    ok(saved and saved["url"].endswith("/TEST/exec") and saved["key"], "the link is kept in the account")
    # a meeting that never reached the calendar keeps its own button
    pg.evaluate("meetCol.doc('m0').set({title:'قديم',date:today(),time:'23:30'})"); pg.tab("today")
    ok(until(pg, "!!document.querySelector('.meet .meet-cal')"), "a meeting that is not in the calendar keeps the add button")
    pg.tab("settings"); n = len(calls)
    pg.evaluate("meetCol.doc('m1').set({title:'اجتماع',date:today(),time:'23:00'})"); until(pg, "meetings.some(m=>m.id==='m1')")
    pg.evaluate("calSave('m1')")
    ok(until(pg, "(meetings.find(m=>m.id==='m1')||{}).calId==='ev1'") and len(calls) > n, "a meeting is added to the calendar by itself")
    # the in-app file import takes no script link: it may be someone else's file
    f = {"data": {"settings": {"sleepcal": {"url": "https://script.google.com/macros/s/OTHER/exec", "key": "k" * 48}, "pomo": {"work": 25}}}}
    pg.evaluate("btAccount()"); pg.set_input_files("#bt-imp", {"name": "d.json", "mimeType": "application/json", "buffer": json.dumps(f).encode()})
    for _ in range(60):
        got = pg.gh.load_json("settings")
        if "pomo" in got: break
        pg.wait_for_timeout(100)
    ok("pomo" in got and "sleepcal" not in got, "the sleep script's address is not taken from a file: %s" % sorted(got))
    pg.evaluate("btClose('bt-acc')")
    # a moved notebook has the sleep script's address: its row shows
    pg.evaluate("db.collection('settings').doc('sleepcal').set({url:'https://script.google.com/macros/s/SLEEP/exec',key:''})")
    until(pg, "slCfg.url.includes('SLEEP')"); pg.tab("today"); pg.tab("settings")
    ok(until(pg, "!!document.querySelector('#sl-key')"), "with the address, settings has the sleep row")
done()
