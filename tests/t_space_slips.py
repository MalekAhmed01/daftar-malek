# The shared-space page when a save goes wrong: an answer that is lost, two people on one form, a session that ends in the middle of a
# line, leaving a half-written page. In each, nothing typed disappears unseen and nothing is called saved that is not.
import os
from playwright.sync_api import sync_playwright
from space_mock import Pair, PW, SITE, btn, day, go, gone, person, row, sees, toast, until, val
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
HTML = open(os.environ.get("SPACE_HTML", "../build/space_full.html"), encoding="utf8").read()
FAST = "{const o=AbortSignal.timeout.bind(AbortSignal);AbortSignal.timeout=ms=>o(ms/10)}"   # 15 s of patience in 1.5

with sync_playwright() as p:
    chrome = p.chromium.launch(); w = Pair(chrome, HTML); sb, db = w.sb, w.db; a = w.open(); b = w.open("tarek")

    # ----- the answer to a save is lost, then something else is typed
    c1, c2 = w.client("عميل أول"), w.client("عميل تاني"); go(a, "#/c/" + c1)
    def lose(fn, press): sb.fail[fn] = "lost"; press(); toast(a, "مش متأكدين إنه اتحفظ"); a.wait_for_timeout(300)
    add = lambda t, pg=a: (pg.fill("#f-video [name=title]", t), btn(pg, "ضيف", "#f-video").click())
    lose("space_item_save", lambda: add("فيديو أ")); row(a, "فيديو أ").wait_for(); add("فيديو ب"); toast(a, "اتضاف")
    ok(w.titles(c1) == ["فيديو أ", "فيديو ب"] and sees(a, "فيديو ب"), f"an answer is lost, then another video is added: both are saved {w.titles(c1)}")
    sb.fail["space_state"] = 500; lose("space_item_save", lambda: add("فيديو ج")); add("فيديو ج"); toast(a, "اتضاف"); sb.fail.clear(); ok(w.titles(c1).count("فيديو ج") == 1, "the same one sent again is not doubled")
    lose("space_item_save", lambda: add("فيديو د")); go(a, "#/c/" + c2); add("فيديو د"); toast(a, "اتضاف"); ok(w.titles(c2) == ["فيديو د"], "nor does it cross to another client")
    go(a, "#/", "#f-client"); name = lambda t: (a.fill("#f-client [name=name]", t), btn(a, "ضيف", "#f-client").click())
    lose("space_client_save", lambda: name("عميل ضاع رده")); name("عميل بعده")
    ok(sees(a, "لسه مفيش اتفاق مكتوب") and a.inner_text("h1") == "عميل بعده", "the same for clients: the new one is saved and opens")
    def write(pg, count, price="", end=20, terms=""): pg.fill("[name=count]", str(count)); pg.fill("[name=ends]", day(end)); pg.fill("[name=price]", price); pg.fill("[name=terms]", terms)
    save = lambda pg: btn(pg, "احفظ الاتفاق").click()
    go(a, "#/c/" + c2); write(a, 3, "100"); lose("space_deal_save", lambda: save(a)); a.fill("[name=price]", "150"); save(a); a.wait_for_timeout(500)
    if a.locator("#f-deal-first").count(): ok("150" in a.input_value("[name=price]") and "المحفوظ دلوقتي" in a.inner_text("#deal"), "an agreement corrected after a lost answer: what is saved is shown, what is typed stays"); save(a)
    ok(sees(a, "150 جنيه") and w.current(c2)["price"] == "150.00", f"and the correction is saved {w.current(c2)}")

    # ----- two people on one form
    c3 = w.client("عميل مشترك"); go(a, "#/c/" + c3); a.fill("[name=count]", "7"); a.fill("[name=terms]", "كلام نور"); w.deal(c3, w.tarek, p_terms="كلام طارق")
    ok(sees(a, "المحفوظ دلوقتي: 3 فيديوهات") and val(a, "[name=terms]") == "كلام نور" and val(a, "[name=count]") == "7", "the partner writes the first agreement before me: my words stay, and theirs are shown")
    if a.locator("[name=count]").count(): save(a)
    ok(sees(b, "7") and (w.current(c3)["count"], w.current(c3)["terms"]) == (7, "كلام نور"), "and saving puts mine over theirs, knowingly")
    c4 = w.client("عميل مشترك 2"); go(a, "#/c/" + c4); write(a, 8, terms="كلامي"); sb.fail["space_state"] = 500; a.wait_for_selector("#off"); w.deal(c4, w.tarek); sb.fail.clear(); save(a)
    ok(sees(a, "المحفوظ دلوقتي: 3 فيديوهات") and val(a, "[name=terms]") == "كلامي", "the same when I press save before their agreement shows")
    go(a, "#/c/" + c3); btn(a, "عدّل العميل").click(); a.fill("#f-rename [name=name]", "اسم نور"); db.rpc(w.tarek, "space_client_save", p_space=w.sp, p_id=c3, p_name="اسم طارق", p_rev=0)
    until(a, "document.querySelector('h1').innerText==='اسم طارق'"); btn(a, "احفظ", "#top").click()
    ok(sees(a, "المحفوظ دلوقتي: «اسم طارق»") and val(a, "#f-rename [name=name]") == "اسم نور", "two renames at once: the second is told"); btn(a, "احفظ", "#top").click(); ok(until(a, "document.querySelector('h1').innerText==='اسم نور'"), "and can decide")

    # ----- the partner's changes move my line, and a third person joins, while I am writing
    c7 = w.client("عميل الترتيب"); his = w.video(c7, "بتاع طارق", [w.him], w.tarek, day(1)); w.video(c7, "بتاعي", due=day(2)); go(a, "#/c/" + c7); row(a, "بتاعي").locator(".ttl").click(); a.fill(".item [name=title]", "بكتب هنا")
    db.rpc(w.tarek, "space_item_save", p_space=w.sp, p_client=c7, p_id=his, p_kind="video", p_title="بتاع طارق", p_assignees=[w.him], p_due=day(5), p_rev=0); until(a, "document.querySelector('#videos .item b').innerText==='بتاعي'")
    ok(a.evaluate("document.activeElement.name") == "title" and val(a, ".item [name=title]") == "بكتب هنا", "the lines change places around the one I am writing in, and the keyboard stays"); a.keyboard.press("Escape"); ok(a.locator(".item form").count() == 0 and a.evaluate("document.activeElement.dataset.do") == "edit", "Escape closes the form and stays on its line")
    a.fill("#f-task [name=title]", "على الاتنين"); a.select_option("#f-task [name=who]", label="علينا إحنا الاتنين"); w.join(w.sara, "سارة"); until(a, "document.querySelector('#f-task [name=who]').innerText.includes('سارة')")
    ok(a.evaluate("document.querySelector('#f-task [name=who]').selectedOptions[0].innerText") == "علينا كلنا", "a third person joins: the choice stays on the same people"); a.fill("#f-task [name=title]", "")
    db.rpc(w.nour, "space_member_remove", p_space=w.sp, p_member=next(m["id"] for m in db.rpc(w.nour, "space_state", p_space=w.sp)["members"] if m["name"] == "سارة"))

    # ----- the save worked but the new numbers did not come
    c8 = w.client("عميل العدد"); w.deal(c8); w.video(c8, "فيديو العدد"); go(a, "#/c/" + c8); row(a, "فيديو العدد").wait_for(); sb.fail["space_state"] = 500; row(a, "فيديو العدد").get_by_role("button", name="اتسلم", exact=False).click(); toast(a, "اتسلم")
    ok("فاضل" not in a.inner_text("#toast"), "a delivery whose new count did not arrive does not tell the old one"); sb.fail.clear(); ok(until(a, "document.querySelectorAll('.nums dd')[1].innerText==='2'", timeout=20000), "and the count comes by itself")

    # ----- two spaces: an answer for the first that comes after the second was opened
    s2 = w.space("مساحة تانية"); other = w.client("عميل المساحة التانية", s2); a.goto(SITE + "#/"); a.reload(); a.wait_for_selector("[data-pick=space]"); held = []
    a.route("**/rpc/space_state", lambda r: held.append(r) if not held else sb.handle(r)); w.client("تغيير في الأولى"); a.wait_for_timeout(100)
    while not held: a.wait_for_timeout(100)
    first = a.input_value("[data-pick=space]"); a.select_option("[data-pick=space]", s2 if first == w.sp else w.sp); a.wait_for_timeout(200); sb.handle(held[0]); a.wait_for_selector("#clients .client"); a.wait_for_timeout(300)
    ok(("مساحة تانية" in a.inner_text("h1")) == (first == w.sp) and ("عميل المساحة التانية" in a.inner_text("#clients")) == (first == w.sp), "a late answer for the space I left does not open it again")
    a.unroute("**/rpc/space_state"); a.select_option("[data-pick=space]", w.sp); sees(a, "عميل أول")

    # ----- another person signed in from another tab: nothing is written in their name
    go(a, "#/c/" + c1); mine = a.evaluate("localStorage['daftar-space-session']"); a.fill("#f-task [name=title]", "باسم مين"); a.evaluate("s=>{localStorage['daftar-space-session']=s;document.querySelector('#f-task .main').click()}", b.evaluate("localStorage['daftar-space-session']")); a.wait_for_timeout(700)
    ok("باسم مين" not in w.titles(c1), "a task typed by one person is not saved under the one who signed in elsewhere"); a.evaluate("s=>{localStorage['daftar-space-session']=s}", mine); a.reload(); a.wait_for_selector("#deal")

    # ----- typed while a save is on its way
    go(a, "#/c/" + c1); a.evaluate("()=>{const f=window.fetch;window.fetch=async(...x)=>{if(String(x[0]).includes('space_item_save'))await new Promise(r=>setTimeout(r,900));return f(...x)}}")
    add("وأنا بحفظ"); a.fill("#f-video [name=title]", "اللي بعده"); toast(a, "اتضاف"); ok(a.input_value("#f-video [name=title]") == "اللي بعده", "the next title, typed during the save, stays")

    # ----- leaving a half-written page and coming back
    go(a, "#/c/" + c3); btn(a, "عدّل الاتفاق").click(); a.fill("[name=terms]", "نص الاتفاق الجديد"); a.fill("#f-task [name=title]", "نص تاسك"); a.fill("#f-task [name=due]", day(4)); a.go_back(); a.wait_for_selector("#deal"); ok(not val(a, "[name=terms]"), "another client's page does not carry it"); a.go_forward(); sees(a, "اسم نور")
    ok(val(a, "[name=terms]") == "نص الاتفاق الجديد" and val(a, "#f-task [name=title]") == "نص تاسك" and val(a, "#f-task [name=due]") == day(4), "the back button, then forward: the half-written forms are as they were")
    if a.locator("[name=terms]").count(): btn(a, "سيبه زي ما هو").click()

    # ----- the session ends in the middle of a form
    btn(a, "عدّل الاتفاق").click(); a.fill("[name=terms]", "قبل ما الجلسة تخلص"); sb.expire_access(); sb.revoke_refresh(); ok(sees(a, "سجّل دخول تاني"), "the session is over: it asks to sign in")
    ok(val(a, "[name=terms]") == "قبل ما الجلسة تخلص", "over the page, not instead of it"); w.login(a); gone(a, "سجّل دخول تاني"); a.wait_for_timeout(300)
    if a.locator("[name=terms]").count(): save(a)
    ok(sees(a, "قبل ما الجلسة تخلص") and w.current(c3)["terms"] == "قبل ما الجلسة تخلص", "and after signing in the form is saved"); w.login(b, "tarek"); sees(b, "العملاء")
    btn(a, "عدّل الاتفاق").click(); a.fill("[name=terms]", "كلام نور الخاص"); sb.expire_access(); sb.revoke_refresh(); sees(a, "سجّل دخول تاني"); w.login(a, "sara")
    ok(sees(a, "اعمل مساحة مشتركة") and "كلام نور" not in a.inner_html("#app"), "someone else signing in there gets their own page, with nothing of the first"); a.close(); b.close(); a = w.open()

    # ----- a password change with a token the server refuses; a server that never answers
    go(a, "#/", "#tabs"); btn(a, "الأعضاء واللينك").click(); sb.access.clear(); a.fill("#f-pw [name=pw]", PW + "2"); btn(a, "غيّره").click(); ok(toast(a, "الباسورد اتغيّر"), "a password change renews a refused session first"); sb.users["nour@example.invalid"]["password"] = PW
    hung = []; h = w.open(init=FAST); go(h, "#/c/" + c1); h.route("**/auth/v1/token**", lambda r: hung.append(r)); sb.access.clear(); h.fill("#f-video [name=title]", "نت معلّق"); btn(h, "ضيف", "#f-video").click()
    ok(toast(h, "مش متأكدين إنه اتحفظ") and h.get_attribute("#app", "aria-busy") is None, "a renewal that never answers does not lock the page"); [r.abort() for r in hung]; hung.clear(); h.context.close()
    h = person(chrome, sb, HTML, init=FAST); h.goto(SITE); h.route("**/auth/v1/token**", lambda r: hung.append(r)); w.login(h); ok(sees(h, "مش عارفين نوصل"), "nor does signing in"); [r.abort() for r in hung]; hung.clear(); h.context.close()
    ok(all(pg.errs == [] for pg in (a, b)), "no script errors")
    chrome.close(); sb.db.close()
print(len(fails), "failures")
