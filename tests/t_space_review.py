# What the review of the shared-space page found (#123): signing out ends this session only, nothing is sent in the name of somebody who
# signed in from another tab, a save whose answer was lost is settled when it turns up, and there is a way out when the database is not ready.
import os
from playwright.sync_api import sync_playwright
from space_mock import Pair, PW, SITE, URL, btn, go, person, row, sees, toast, until
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
HTML = open(os.environ.get("SPACE_HTML", "../build/space_full.html"), encoding="utf8").read()
KEEP = "localStorage['daftar-space-session']"

with sync_playwright() as p:
    chrome = p.chromium.launch(); w = Pair(chrome, HTML); sb, db = w.sb, w.db; c1, c2 = w.client("عميل أول"), w.client("عميل تاني"); a = w.open(at="#/c/" + c1); b = w.open("tarek"); his = b.evaluate(KEEP)

    # ----- a save whose answer was lost, seen a moment later
    add = lambda t: (a.fill("#f-video [name=title]", t), btn(a, "ضيف", "#f-video").click()); title = lambda: a.input_value("#f-video [name=title]")
    def lost(fn):
        while fn in sb.fail: a.wait_for_timeout(50)
        until(a, "!document.getElementById('app').hasAttribute('aria-busy')"); toast(a, "مش متأكدين إنه اتحفظ")
    def lose(t): sb.fail["space_item_save"] = "lost"; sb.fail["space_state"] = 500; add(t); lost("space_item_save")
    lose("فيديو متكرر"); ok(title() == "فيديو متكرر", "an answer is lost: the title stays"); sb.fail.clear(); row(a, "فيديو متكرر").wait_for(timeout=20000)
    ok(toast(a, "«فيديو متكرر» اتحفظ") and title() == "", "when it turns up, the page says it was saved and empties the line")
    add("فيديو متكرر"); toast(a, "اتضاف"); ok(w.titles(c1).count("فيديو متكرر") == 2, f"so a second one with the same title is really added {w.titles(c1)}")
    lose("فيديو تاني"); a.fill("#f-video [name=title]", "كلام جديد"); sb.fail.clear(); row(a, "فيديو تاني").wait_for(timeout=20000); ok(title() == "كلام جديد", "what was typed meanwhile stays"); a.fill("#f-video [name=title]", "")
    lose("فيديو وأنا ماشي"); go(a, "#/c/" + c2); until(a, "document.querySelector('h1').innerText==='عميل تاني'"); ok(title() == "", "a half-written line does not follow me to another client"); sb.fail.clear(); toast(a, "«فيديو وأنا ماشي» اتحفظ") or until(a, "document.getElementById('toast').innerText.includes('ماشي')", timeout=15000)
    go(a, "#/c/" + c1); row(a, "فيديو وأنا ماشي").wait_for(); ok(title() == "", "the same when I had left that page")
    go(a, "#/", "#f-client"); sb.fail["space_client_save"] = "lost"; sb.fail["space_state"] = 500; a.fill("#f-client [name=name]", "عميل ضاع رده"); btn(a, "ضيف", "#f-client").click(); lost("space_client_save"); sb.fail.clear()
    ok(toast(a, "«عميل ضاع رده» اتحفظ") or until(a, "document.getElementById('toast').innerText.includes('عميل ضاع رده')", timeout=15000), "and for a client"); ok(a.input_value("#f-client [name=name]") == "", "whose line is emptied too")

    # ----- somebody else signs in from another tab while a request is on its way
    go(a, "#/c/" + c1); mine = a.evaluate(KEEP); held = []
    a.route("**/rpc/space_item_save", lambda r: held.append(r) if not held else sb.handle(r)); a.fill("#f-video [name=title]", "باسم مين"); btn(a, "ضيف", "#f-video").click()
    while not held: a.wait_for_timeout(50)
    a.evaluate("s=>{%s=s}" % KEEP, his); held[0].fulfill(status=401, headers={"access-control-allow-origin": "*", "content-type": "application/json"}, body='{"message":"JWT expired"}'); a.wait_for_timeout(900)
    ok("باسم مين" not in w.titles(c1), "a save the server refused is not sent again in the name of the other account")
    ok(sb.access.get(a.evaluate("JSON.parse(%s).access_token" % KEEP)) == w.tarek, "and their sign-in is left alone"); a.unroute("**/rpc/space_item_save")
    a.evaluate("s=>{%s=s}" % KEEP, mine); a.goto(SITE + "#/"); a.reload(); a.wait_for_selector("#tabs"); btn(a, "الأعضاء واللينك").click(); a.fill("#f-pw [name=pw]", "another-pass-9")
    a.evaluate("s=>{%s=s;document.querySelector('#f-pw button').click()}" % KEEP, his); a.wait_for_timeout(700); ok(sb.users["tarek@example.invalid"]["password"] == PW, "nor is the other account's password changed")
    a.evaluate("s=>{%s=s}" % KEEP, mine); a.reload(); a.wait_for_selector("#tabs"); btn(a, "الأعضاء واللينك").click(); a.evaluate("s=>{%s=s;[...document.querySelectorAll('[data-do=logout]')][0].click()}" % KEEP, his); a.wait_for_timeout(700)
    ok(a.evaluate("localStorage.getItem('daftar-space-session')") == his, "«اخرج» on the old page does not sign the other account out"); a.context.close()
    s = person(chrome, sb, HTML); s.goto(SITE); s.wait_for_selector("[name=email]"); w.login(s, "sara"); s.wait_for_selector("#f-create"); s.fill("#f-create [name=name]", "مساحة سارة"); s.fill("#f-create [name=me]", "سارة")
    s.evaluate("s=>{%s=s;document.querySelector('#f-create button').click()}" % KEEP, his); s.wait_for_timeout(700)
    ok(db.admin("select count(*)::int n from public.spaces where name='مساحة سارة'")["rows"][0]["n"] == 0, "nor is a space opened in their name, before there is one to look at"); s.context.close()

    # ----- signing out here leaves the person's other devices, and the beta, signed in
    x, y = w.open(), w.open(); btn(x, "الأعضاء واللينك").click(); btn(x, "اخرج من الحساب").click(); x.wait_for_selector("#f-login"); sb.expire_access(); y.reload()
    ok(until(y, "document.querySelector('#tabs')") and any("logout?scope=local" in u for u in x.asked), "signing out ends this session only"); x.context.close()

    # ----- the page is there and its database is not
    sb.fail["space_list"] = 404; y.reload(); ok(sees(y, "مش عارفين نفتح المساحة") and "النت" not in y.inner_text("#app"), "when the database is not ready the internet is not blamed")
    out = btn(y, "اخرج من الحساب"); ok(out.count() == 1, "and there is a way out")
    if out.count(): out.click(); ok(sees(y, "معندكش حساب؟"), "that works")
    sb.fail.clear(); h = person(chrome, sb, HTML); sb.offline = True; h.goto(SITE + "#i=synthetic"); ok(sees(h, "اتأكد من النت") and btn(h, "اخرج من الحساب").count() == 0, "with no internet it says so, and offers no way out to somebody who is not in"); sb.offline = False
    ok(all(pg.errs == [] for pg in (b, y, h)), "no script errors")
    chrome.close(); db.close()
print(len(fails), "failures")
