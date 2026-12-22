# The shared-space page (dev/space): two people, two accounts, two browsers, one real database (space_mock.py). Every change is made
# by hand in one browser and must show in the other without a reload.
import contextlib, datetime, os, re, sys
from playwright.sync_api import sync_playwright
import testclock
from space_mock import FakeSpace, SITE
S = os.path.dirname(os.path.abspath(__file__)); SHOTS = os.environ.get("SHOTS_DIR")
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
day = lambda n: (testclock.today() + datetime.timedelta(days=n)).isoformat()
HTML = open("../space_full.html", encoding="utf8").read(); PW = "synthetic-pass-1"
XSS = '<img src=x onerror="window.pwned=1">'

def until(pg, js, arg=None, timeout=9000):
    # always a function: the page's policy forbids eval, which a plain expression would need
    try: pg.wait_for_function(js if "=>" in js.split("(")[0] or js.startswith("()") else "()=>" + js, arg=arg, timeout=timeout); return True
    except Exception: return False
sees = lambda pg, t, **k: until(pg, "t=>document.getElementById('app').innerText.includes(t)", t, **k)
gone = lambda pg, t: until(pg, "t=>!document.getElementById('app').innerText.includes(t)", t)
toast = lambda pg, t: until(pg, "t=>document.getElementById('toast').innerText.includes(t)", t)
text = lambda pg: pg.inner_text("#app")
def btn(pg, name, within="body", exact=True): return pg.locator(within).get_by_role("button", name=name, exact=exact)
def row(pg, title): return pg.locator(".item").filter(has=pg.locator("b", has_text=title))

with sync_playwright() as p:
    sb = FakeSpace(); chrome = p.chromium.launch()
    for m in ["nour", "tarek", "sara"]: sb.add_user(f"{m}@example.invalid", PW)
    def person(w=1280, h=900, scheme="light", **kw):
        ctx = chrome.new_context(viewport={"width": w, "height": h}, color_scheme=scheme, reduced_motion="reduce", timezone_id=testclock.TZ, **kw)
        testclock.install(ctx); ctx.route("https://example-project.supabase.co/**", sb.handle)
        ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
        pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.on("console", lambda m: pg.errs.append(m.text) if "Content Security Policy" in m.text or "Refused to" in m.text else None)
        pg.asked = []; pg.on("request", lambda r: pg.asked.append(r.url)); return pg
    def login(pg, who, label="ادخل"):
        pg.fill("[name=email]", f"{who}@example.invalid"); pg.fill("[name=pw]", PW); btn(pg, label).click()
    def shot(pg, name):
        if SHOTS: os.makedirs(SHOTS, exist_ok=True); pg.screenshot(path=f"{SHOTS}/{name}.png", full_page=True)

    # ----- the owner: sign in, make the space, invite
    a = person(); a.goto(SITE); sees(a, "مساحة مشتركة")
    a.fill("[name=email]", "nour@example.invalid"); a.fill("[name=pw]", "wrong"); btn(a, "ادخل").click()
    ok(sees(a, "الإيميل أو الباسورد مش مظبوط") and a.input_value("[name=email]") == "nour@example.invalid", "a wrong password says so and keeps the email")
    login(a, "nour"); ok(sees(a, "اعمل مساحة مشتركة"), "a new account is asked to make a space")
    a.fill("[name=name]", "شغل الفيديوهات"); a.fill("[name=me]", "نور"); sb.fail["space_create"] = "lost"; btn(a, "اعمل المساحة").click()
    ok(sees(a, "مفيش نت") and a.input_value("[name=name]") == "شغل الفيديوهات", "an answer that got lost: the page says so and keeps the text")
    btn(a, "اعمل المساحة").click()
    ok(sees(a, "إنت لوحدك") and len(sb.db.admin("select 1 from public.spaces")["rows"]) == 1, "trying again does not make a second space")
    shot(a, "empty-laptop")
    btn(a, "الأعضاء واللينك").click(); btn(a, "اعمل لينك دعوة").click(); a.wait_for_selector("#link"); link = a.input_value("#link")
    ok(link.startswith(SITE + "#i=") and "لحد" in a.inner_text("#panel"), "the owner gets a link with its end date")

    # ----- the partner, on a phone: what the invite says, then in
    b = person(400, 860, "dark", has_touch=True); b.goto(link)
    ok(sees(b, "نور بيدعوك لمساحة") and "شغل الفيديوهات" in text(b) and "مش هتشوف" in text(b), "the invite says who, where, and what stays hidden, before signing in")
    shot(b, "invite-phone")
    login(b, "tarek", "كمّل"); b.wait_for_selector("[name=me]"); b.fill("[name=me]", "نور"); btn(b, "ادخل المساحة").click()
    ok(sees(b, "الاسم ده موجود"), "a name that is taken is refused with a reason")
    b.fill("[name=me]", "طارق"); btn(b, "ادخل المساحة").click(); ok(sees(b, "لسه مفيش عملاء") and "#i=" not in b.url, "the partner is in, and the link is out of the address bar")
    ok(until(a, "document.getElementById('panel').innerText.includes('طارق')"), "the owner sees them arrive, without a reload")
    c = person(); c.goto(link); ok(sees(c, "اللينك ده مبقاش شغال") and "شغل الفيديوهات" not in text(c), "a used link shows nothing to someone else")
    btn(a, "الأعضاء واللينك").click()

    # ----- a client, the agreement, both agree
    a.fill("#f-client [name=name]", "أكاديمية سطور"); btn(a, "ضيف", "#f-client").click(); ok(sees(a, "لسه مفيش اتفاق مكتوب"), "a new client opens on its page")
    b.evaluate("h=>{location.hash=h}", a.url.split("#")[1]); ok(sees(b, "لسه مفيش اتفاق مكتوب", timeout=2500), "a link to a client that was just added opens for the partner at once"); b.evaluate("location.hash='#/'")
    ok(sees(b, "أكاديمية سطور"), "and it shows in the partner's list")
    a.fill("[name=count]", "3"); a.fill("[name=starts]", day(-10)); a.fill("[name=ends]", day(-20)); btn(a, "احفظ الاتفاق").click()
    ok(toast(a, "لازم يبقى بعد") and a.input_value("[name=count]") == "3", "an end before the start is caught, nothing is lost")
    a.fill("[name=ends]", day(9)); a.fill("[name=price]", "100"); a.select_option("[name=cur]", "USD"); a.fill("[name=terms]", "تعديلين على كل فيديو " + XSS); a.fill("[name=link]", "https://example.com/contract")
    btn(a, "احفظ الاتفاق").click(); ok(sees(a, "مستني موافقة طارق") and "100 دولار" in text(a), "saved, waiting for the partner")
    ok(sees(b, "فاضل 3") and "اتسلم 0 من 3" in text(b), "the partner's list has the count"); b.locator(".client").first.click()
    ok(sees(b, "موافق على الاتفاق ده؟") and b.get_attribute("#deal a", "href") == "https://example.com/contract", "the partner is asked, with the contract link")
    btn(b, "موافق").click(); ok(sees(b, "نور وطارق موافقين") and sees(a, "نور وطارق موافقين"), "both agreed, on both screens")

    # ----- videos and tasks, each with an owner and a date; the counter
    def add(pg, kind, title, who=None, due=None):
        f = f"#f-{kind} "; pg.fill(f + "[name=title]", title); pg.wait_for_selector(f + "[name=due]")
        if who: pg.select_option(f + "[name=who]", label=who)
        if due: pg.fill(f + "[name=due]", due)
        btn(pg, "ضيف", f).click(); row(pg, title).wait_for()
    add(a, "video", "الفيديو التعريفي", due=day(1)); add(a, "video", "إعلان الكورس", "على طارق", day(-1)); add(a, "task", "مونتاج التعريفي"); add(a, "task", "نراجع الصفحة", "علينا إحنا الاتنين", day(2))
    ok(a.input_value("#f-video [name=title]") == "" and a.evaluate("document.activeElement.name") == "title", "after adding, the line is empty and ready for the next")
    ok(sees(b, "نراجع الصفحة") and "على نور · تسليم بكره" in row(b, "الفيديو التعريفي").inner_text() and "على نور وطارق" in row(b, "نراجع الصفحة").inner_text(), "the partner sees each with its owner and date")
    ok("متأخر" in row(b, "إعلان الكورس").inner_text(), "a late one says so in words")
    ok(row(b, "الفيديو التعريفي").get_by_role("button").count() == 0 and btn(b, "اتسلم", "#videos", False).count() == 1, "nobody gets buttons for the other's work")
    ok("لسه فيديو واحد من الاتفاق ما اتكتبوش" in text(a) and "عشان نلحق الميعاد: فيديو كل 3 أيام" in text(a), "what is not written yet, and the pace")
    row(a, "الفيديو التعريفي").get_by_role("button", name="المرحلة", exact=False).click(); btn(a, "تعديلات", ".stages").click()
    ok(until(b, "document.querySelector('#videos').innerText.includes('تعديلات')") and b.inner_text(".nums dd >> nth=0") == "0", "a video at «تعديلات» is not counted")
    row(a, "مونتاج التعريفي").get_by_role("button", name="خلصت", exact=False).click(); ok(toast(a, "خلصت") and a.inner_text(".nums dd >> nth=0") == "0", "a finished task is not counted")
    row(a, "الفيديو التعريفي").get_by_role("button", name="اتسلم", exact=False).click()
    ok(toast(a, "فاضل 2 لـأكاديمية سطور") and until(b, "document.querySelectorAll('.nums dd')[1].innerText==='2'"), "«اتسلم» moves the counter for both")
    ok(a.evaluate("document.activeElement.dataset.do") == "undo", "the keyboard lands on «رجوع»"); a.keyboard.press("Enter")
    ok(until(b, "document.querySelectorAll('.nums dd')[1].innerText==='3'") and "تعديلات" in row(a, "الفيديو التعريفي").inner_text(), "«رجوع» gives it back for both, at the stage it was")
    row(b, "نراجع الصفحة").get_by_role("button", name="خلصت", exact=False).tap(); toast(b, "خلصت")
    btn(a, "خلص", "#work", False).click(); ok(sees(a, "نراجع الصفحة") and "طارق" in row(a, "نراجع الصفحة").inner_text() and "النهارده" in row(a, "نراجع الصفحة").inner_text(), "a joint task finished by one shows for the other, with who and when")
    ok("نور" in row(a, "مونتاج التعريفي").inner_text(), "and what I finished, with my name"); shot(a, "client-done-laptop")
    row(a, "نراجع الصفحة").get_by_role("button", name="رجّعها", exact=False).click(); ok(until(b, "document.getElementById('tasks').innerText.includes('نراجع الصفحة')"), "either one can bring it back"); btn(a, "المفتوح", "#work", False).click()

    # ----- editing at the same time: nobody is overwritten unseen, and a half-written line survives the other's changes
    b.fill("#f-task [name=title]", "نص مكتوب"); b.evaluate("document.querySelector('#f-task [name=title]').setSelectionRange(3,3)")
    row(a, "نراجع الصفحة").locator(".ttl").click(); a.fill(".item [name=title]", "نراجع الصفحة كلها"); btn(a, "احفظ", ".item").click()
    ok(sees(b, "نراجع الصفحة كلها") and b.input_value("#f-task [name=title]") == "نص مكتوب" and b.evaluate("document.activeElement.name+document.activeElement.selectionStart") == "title3", "the partner's change does not touch what I am writing, nor the cursor")
    row(a, "نراجع الصفحة").locator(".ttl").click(); a.fill(".item [name=title]", "كلام نور"); row(b, "نراجع الصفحة").locator(".ttl").click(); b.fill(".item [name=title]", "كلام طارق"); btn(b, "احفظ", ".item").click()
    sees(a, "كلام طارق"); btn(a, "احفظ", ".item").click(); ok(sees(a, "المحفوظ دلوقتي") and a.input_value(".item [name=title]") == "كلام نور" and "كلام طارق" in text(b), "two edits at once: the second is told, and keeps its text")
    btn(a, "احفظ", ".item").click(); ok(sees(b, "كلام نور"), "and can then decide to write over it")
    btn(a, "عدّل الاتفاق").click(); a.fill("[name=count]", "5"); btn(b, "عدّل الاتفاق").click(); b.fill("[name=count]", "4"); btn(b, "احفظ الاتفاق").click(); ok(sees(b, "مستني موافقة نور"), "an edited agreement needs approval again")
    btn(a, "احفظ الاتفاق").click(); ok(sees(a, "المحفوظ دلوقتي: 4 فيديوهات") and a.input_value("[name=count]") == "5", "the agreement too is not overwritten unseen"); btn(a, "سيبه زي ما هو").click(); btn(a, "موافق").click(); sees(b, "نور وطارق موافقين")

    # ----- «اللي عليّا» from every client
    a.goto(SITE + "#/"); a.fill("#f-client [name=name]", "كافيه " + XSS); btn(a, "ضيف", "#f-client").click(); a.wait_for_selector("#f-deal-first"); add(a, "video", "ريل " + XSS, "على طارق"); add(a, "video", "ريل نور")
    b.goto(SITE + "#/mine"); b.wait_for_selector("#mine"); sees(b, "ريل <img"); m = b.inner_text("#mine")
    ok("إعلان الكورس" in m and "ريل <img" in m and "كلام نور" in m and "عليك إنت ونور" in m and "ريل نور" not in m and "الفيديو التعريفي" not in m, "my work from every client, the joint one included, and nothing of the other's")
    ok(m.index("إعلان الكورس") < m.index("كلام نور") < m.index("ريل <img"), "in the order of the dates, no date last")
    ok(all(pg.evaluate("window.pwned") is None for pg in (a, b)) and b.locator("#app img").count() == 0, "text from the other person is shown as text")

    # ----- layout, on a phone and a laptop, light and dark, with a very long name
    long = "عميل اسمه طويل جدًا " * 5; a.goto(SITE + "#/"); a.fill("#f-client [name=name]", long[:120]); btn(a, "ضيف", "#f-client").click(); a.wait_for_selector("#f-deal-first"); add(a, "video", "VeryLongLatinTitleWithoutAnySpaces" * 5, "على طارق"); add(a, "task", "تاسك بعنوان طويل " * 10)
    axe = open(f"{S}/npmm/node_modules/axe-core/axe.min.js", encoding="utf8").read(); ids = [r["id"] for r in sb.db.admin("select id from public.space_clients order by created_at")["rows"]]
    for w, scheme in [(400, "light"), (400, "dark"), (320, "light"), (1280, "light"), (1280, "dark")]:
        for pg, who in ((a, "owner"), (b, "partner")):
            pg.set_viewport_size({"width": w, "height": 860}); pg.emulate_media(color_scheme=scheme)
            for name, h in [("space", "#/"), ("mine", "#/mine"), ("client", "#/c/" + ids[0]), ("long", "#/c/" + ids[2])]:
                pg.goto(SITE + h); pg.wait_for_selector("#top" if h[2:3] != "c" else "#deal")
                if name == "space" and pg.locator("#panel").count() == 0: btn(pg, "الأعضاء واللينك").click()
                if name == "client" and who == "owner": row(pg, "الفيديو التعريفي").locator(".ttl").click()
                over = pg.evaluate("document.documentElement.scrollWidth-innerWidth"); small = pg.evaluate("[...document.querySelectorAll('#app button,#app input,#app select,#app .link,#app .tabs a')].filter(e=>e.getBoundingClientRect().height<44).map(e=>e.outerHTML.slice(0,80))")
                if w in (400, 1280):
                    pg.evaluate(axe); bad = pg.evaluate("async()=>(await axe.run(document,{runOnly:['wcag2a','wcag2aa','wcag21aa','best-practice']})).violations.map(v=>v.id+': '+v.nodes[0].html.slice(0,140))")
                    ok(not bad, f"{name} for the {who} at {w}px {scheme}: accessibility (axe) {bad}")
                ok(over <= 0 and not small, f"{name} for the {who} at {w}px {scheme}: fits, and every control is 44px {over} {small}")
                if w in (400, 1280): shot(pg, f"{name}-{who}-{w}-{scheme}")

    # ----- offline: the last state stays, a change says it was not saved, and it recovers alone
    a.set_viewport_size({"width": 400, "height": 860}); a.goto(SITE + "#/c/" + ids[0]); a.wait_for_selector("#deal"); sb.offline = True
    ok(sees(a, "مش متصل") and "الفيديو التعريفي" in text(a), "no internet: it says so, and the last state stays"); shot(a, "offline-phone")
    a.fill("#f-task [name=title]", "تاسك من غير نت"); btn(a, "ضيف", "#f-task").click(); ok(toast(a, "ما اتحفظش") and a.input_value("#f-task [name=title]") == "تاسك من غير نت", "a change is not claimed as saved, and the text stays")
    sb.offline = False; ok(until(a, "!document.getElementById('off')", timeout=40000), "it comes back by itself"); btn(a, "ضيف", "#f-task").click(); ok(sees(a, "تاسك من غير نت"), "and the change can be sent")
    sb.fail["space_item_stage"] = 500; row(a, "الفيديو التعريفي").get_by_role("button", name="اتسلم", exact=False).click(); ok(toast(a, "فيه مشكلة عندنا") and "الفيديو التعريفي" in a.inner_text("#videos"), "a server error is told, and nothing looks done"); sb.fail.clear()
    sb.fail["space_list"] = 500; d = person(); d.goto(SITE); sees(d, "مساحة مشتركة"); login(d, "nour"); ok(sees(d, "مش عارفين نفتح المساحة"), "opening fails: a page that says so, not an empty one"); sb.fail.clear(); btn(d, "جرّب تاني").click(); ok(sees(d, "شغل الفيديوهات"), "and «جرّب تاني» works")

    # ----- a hidden page asks nothing; a quiet space costs a small answer
    d.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true});document.dispatchEvent(new Event('visibilitychange'))"); d.wait_for_timeout(300); n = len(d.asked); d.wait_for_timeout(5000); ok(len(d.asked) == n, "a page in the background asks nothing")
    d.evaluate("delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))"); d.wait_for_timeout(600); ok(len(d.asked) > n, "and asks at once when it is back")

    # ----- the session: refreshed quietly, and asked for again when it is really over
    sb.expire_access(); row(a, "تاسك من غير نت").get_by_role("button", name="خلصت", exact=False).click(); ok(toast(a, "خلصت"), "an expired token is renewed without a word")
    # ----- removed: the space closes on their screen
    btn(d, "الأعضاء واللينك").click(); btn(d, "شيله").click(); ok("مش هيشوف المساحة بعدها" in d.inner_text("#panel"), "removing asks first"); btn(d, "أيوه، شيله").click()
    ok(sees(b, "مبقتش في المساحة دي") and "أكاديمية" not in b.content().split("<script>")[0], "a removed partner's open page closes, and nothing of the space is left in it")
    sb.expire_access(); sb.revoke_refresh(); ok(sees(a, "سجّل دخول تاني", timeout=15000), "a session that is over asks for the password"); login(a, "nour"); ok(sees(a, "أكاديمية سطور") or sees(a, "شغل الفيديوهات"), "and goes on")

    # ----- the page itself: one script, one address, never framed
    ok(all(u.startswith((SITE, "https://example-project.supabase.co/", "data:")) for pg in (a, b, c, d) for u in pg.asked), "the page talks to its own database and to nobody else")
    csp = re.search(r'Content-Security-Policy" content="([^"]+)"', HTML)[1]; ok("unsafe" not in csp and "default-src 'none'" in csp and "connect-src https://example-project.supabase.co;" in csp, "its policy allows nothing inline and one address")
    a.evaluate("()=>{const s=document.createElement('script');s.textContent='window.inj=1';document.body.append(s)}"); ok(a.evaluate("window.inj") is None, "an injected script does not run"); a.errs = [e for e in a.errs if "script-src" not in e]
    ok(not re.search(r"localStorage.*(price|items)", HTML), "nothing of the space is kept in the browser"); keys = a.evaluate("Object.keys(localStorage)"); ok(set(keys) <= {"daftar-space-session", "daftar-space-last"}, f"only the sign-in is {keys}")
    for pg, who in [(a, "owner"), (b, "partner"), (c, "outsider"), (d, "second window")]: ok(pg.errs == [], f"no script errors for the {who} {pg.errs}")
    chrome.close(); sb.db.close()
print(len(fails), "failures")
