# 25 Dec 2026 (review of #192): «رجوع» after editing a meeting never deletes it, and the calendar button uses the person's own time zone.
from harness import *
import testclock
T = testclock.today().isoformat(); made = []
def script(route):
    d = json.loads(route.request.post_data or "{}"); made.append(d)
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"ok": True, "id": d.get("id") or "ev%d" % len(made)}), headers={"access-control-allow-origin": "*"})
for build in ("beta_full.html", "stage_full.html"):
    with page(420, 900, build=build) as pg:
        pg.context.route("https://script.google.com/**", script); pg.evaluate("()=>{window.open=()=>{}}"); until(pg, "loaded")
        # a meeting written before the calendar was linked
        pg.evaluate("d=>meetCol.doc('old1').set({title:'قديم',date:d,time:'23:30',calId:''})", T); pg.evaluate("setCol.doc('calendar').set({url:'https://script.google.com/macros/s/T/exec',key:'k'})"); until(pg, "!!calCfg"); pg.tab("today")
        pg.click('[data-meetedit="old1"]'); pg.fill("#me-time", "23:40"); pg.click(".meet-ed button[type=submit]")
        ok(until(pg, "(meetings.find(m=>m.id==='old1')||{}).calId") and until(pg, "/التقويم/.test(document.querySelector('#toast').innerText)"), f"{build}: an edit adds the older meeting to the calendar, and says it was added: " + pg.inner_text("#toast"))
        if pg.locator("#toast .toast-undo").count(): pg.click("#toast .toast-undo"); pg.wait_for_timeout(400)
        ok(pg.evaluate("(meetings.find(m=>m.id==='old1')||{}).time") == "23:40", f"{build}: and no «رجوع» there deletes it")
        # a new one can still be taken back
        n = pg.evaluate("meetings.length"); pg.fill("#qa-title", "كول مع زيتونة بكره الساعة 5"); pg.press("#qa-title", "Enter"); ok(until(pg, "!!document.querySelector('#toast .toast-undo')"), f"{build}: a new meeting has «رجوع»")
        pg.click("#toast .toast-undo"); ok(until(pg, "meetings.length===%d" % n) and made[-1]["action"] == "delete", f"{build}: which takes it and its event back")
ZONES = [("Asia/Riyadh", "20270115T170000"), ("Africa/Cairo", "20270115T170000")]
with sync_playwright() as p:
    b = p.chromium.launch(); html = open("../build/beta_full.html", encoding="utf8").read()
    for z, d in ZONES:
        ctx = b.new_context(timezone_id=z); ctx.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html", body=html) if r.request.url.endswith("/beta/") else r.abort()); pg = ctx.new_page(); pg.goto("https://malekahmed01.github.io/daftar-malek/beta/")
        u = pg.evaluate("()=>{const q=new URL(calUrl({title:'x',date:'2027-01-15',time:'17:00'})).searchParams;return [q.get('ctz'),q.get('dates').split('/')[0],calTimes({date:'2027-01-15',time:'17:00'}).start]}")
        ok(u[:2] == [z, d], f"{z}: the calendar page opens at the hour that was typed, in this zone: {u}"); ctx.close()
    b.close()
done()
