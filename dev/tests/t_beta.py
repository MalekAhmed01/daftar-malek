# 1 Nov: the friends beta (accounts + Supabase), against a fake Supabase with the same per-user rule as the real tables.
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open("../beta_full.html", encoding="utf8").read()
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)

sb = FakeSupabase(KEY)
A = sb.add_user("sara@example.com", "pass-a-123"); B = sb.add_user("omar@example.com", "pass-b-456")

def ctx_for(p, w=400, h=860):
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": w, "height": h}, reduced_motion="reduce", accept_downloads=True); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body='@font-face{font-family:"IBM Plex Sans Arabic";src:url("https://fonts.gstatic.com/r.ttf")}'))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/ttf", body=open(f"{S}/fonts/ReadexPro.ttf", "rb").read()))
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    return b, ctx, pg

def login(pg, email, pw):
    pg.fill("#bt-email", email); pg.fill("#bt-pw", pw); pg.click("#bt-go"); pg.wait_for_timeout(500)

with sync_playwright() as p:
    # ---------- user A: first time
    b, ctx, pg = ctx_for(p)
    pg.goto(SITE); pg.wait_for_timeout(700)
    ok(pg.is_visible("#bt-login"), "first open: the login screen")
    pg.fill("#bt-pw", "abc"); pg.check("#bt-show"); ok(pg.get_attribute("#bt-pw", "type") == "text", "«اظهر الباسورد» shows the password"); pg.uncheck("#bt-show")
    login(pg, "sara@example.com", "wrong"); ok("غلط" in pg.inner_text("#bt-err") and pg.is_visible("#bt-login"), "wrong password: a clear message, still on login")
    login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(800)
    ok(not pg.is_visible("#bt-login") and pg.is_visible("#wl-form"), "signed in: the welcome appears (first time for this account)")
    pg.screenshot(path="beta_welcome.png")
    pg.fill("#wl-name", "سارة"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(2200)
    ra = sb.rows_of(A)
    ok(len(sb.rows_of(A, "tasks")) == 0 and pg.locator('input[name="wl-start"]').count() == 0, "a new account starts EMPTY: no samples, no choice")
    ok(sb.rows_of(A, "config").get("app", {}).get("welcomed") is True and sb.rows_of(A, "config")["app"].get("name") == "دفتر سارة", "welcome saved in the account (welcomed + name)")
    ok(pg.is_visible("#tour") and "أهلاً" in pg.inner_text("#tour-t") and "ابعت رأيك" not in pg.inner_text("#tour-b"), "after the welcome: the tour starts by itself")
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    ok("ابعت رأيك" in pg.inner_text("#tour-b"), "the last step of the beta tour mentions «ابعت رأيك»")
    pg.screenshot(path="beta_tour_end.png")
    pg.click(".tour-next"); pg.wait_for_timeout(1500)
    ok(sb.rows_of(A, "config")["app"].get("introDone") is True and pg.locator("#tour").count() == 0, "the tour is closed and remembered in the account")
    ok(pg.locator(".demo-flag").count() == 0, "no permanent banner")
    ok("دفتر سارة" in pg.inner_text("#app-name"), "the app shows the name: " + pg.inner_text("#app-name"))
    pg.click("#qa-title"); pg.fill("#qa-title", "تاسك سارة الجديد"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2200)
    ok(any(v.get("title") == "تاسك سارة الجديد" for v in sb.rows_of(A, "tasks").values()), "a new task reaches the database")
    pg.screenshot(path="beta_today.png")
    # 19 Nov: meetings in the beta: no «اربطه» link (no calendar link-up here), a calendar button on each meeting instead
    pg.evaluate("window.open=()=>{}")
    pg.click("#qa-title"); pg.fill("#qa-title", "ميتنج مع سارة"); pg.wait_for_timeout(150)
    ok(pg.locator("#qa-meet [data-calsetup]").count() == 0 and "Save" in pg.inner_text("#qa-meet"), "meeting line: no calendar link-up link, says to press Save in Google Calendar")
    pg.fill("#qa-title", "ميتنج مع سارة بكره الساعة 5"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2200)
    ok(any(v.get("title") == "ميتنج مع سارة" and v.get("time") == "17:00" for v in sb.rows_of(A, "meetings").values()), "the meeting reaches the database")
    href = pg.get_attribute(".meets .meet-cal", "href") or ""
    ok(href.startswith("https://calendar.google.com/calendar/render?") and "action=TEMPLATE" in href and "T170000" in href, "each meeting has a Google Calendar button: " + href[:90])
    pg.locator(".meets").screenshot(path="beta_meet.png")
    # reload: session kept, no login, no second welcome, data back
    pg.reload(); pg.wait_for_timeout(1500)
    ok(not pg.is_visible("#bt-login") and pg.locator("#wl-form").count() == 0 and pg.locator("#tour").count() == 0, "reload: no login, no welcome, no tour again")
    ok("تاسك سارة الجديد" in pg.inner_text("#view"), "reload: the task is back on screen")

    # ---------- user B in another browser: sees nothing of A
    b2, ctx2, pg2 = ctx_for(p)
    pg2.goto(SITE); pg2.wait_for_timeout(600); login(pg2, "omar@example.com", "pass-b-456"); pg2.wait_for_timeout(800)
    ok(pg2.is_visible("#wl-form"), "B: its own welcome")
    pg2.click("#wl-form button[type=submit]"); pg2.wait_for_timeout(900); pg2.keyboard.press("Escape"); pg2.wait_for_timeout(700)
    ok("تاسك سارة" not in pg2.inner_text("#view") and "سارة" not in pg2.inner_text("#app-name"), "B sees nothing of A")
    pg2.click("#qa-title"); pg2.fill("#qa-title", "تاسك عمر"); pg2.press("#qa-title", "Enter"); pg2.wait_for_timeout(2200)
    ok(len(sb.rows_of(B, "tasks")) == 1 and list(sb.rows_of(B, "tasks").values())[0]["title"] == "تاسك عمر", "B has only its own task in the database")
    ok(not any(v.get("title") == "تاسك عمر" for v in sb.rows_of(A, "tasks").values()), "A's rows did not change because of B")
    # same account on a second device: A sees A's data
    b3, ctx3, pg3 = ctx_for(p, 1280, 800)
    pg3.goto(SITE); pg3.wait_for_timeout(600); login(pg3, "sara@example.com", "pass-a-123"); pg3.wait_for_timeout(1500)
    ok(pg3.locator("#wl-form").count() == 0 and "تاسك سارة الجديد" in pg3.inner_text("#view"), "A on a second device: same data, no welcome")
    # two devices, one stale: an edit from the stale one must not wipe what the other one saved
    tid = next(k for k, v in sb.rows_of(A, "tasks").items() if v.get("title") == "تاسك سارة الجديد")
    pg.evaluate(f"db.collection('tasks').doc('{tid}').update({{notes:'from device 1'}})"); pg.wait_for_timeout(2200)
    pg3.evaluate(f"db.collection('tasks').doc('{tid}').update({{pri:'red'}})"); pg3.wait_for_timeout(2200)
    dd = sb.rows_of(A, "tasks")[tid]
    ok(dd.get("notes") == "from device 1" and dd.get("pri") == "red", "two devices: a stale device's edit keeps the other device's change: " + str({k: dd.get(k) for k in ("notes", "pri")}))
    b3.close(); b2.close()

    # ---------- a failing re-read stops the write and it is retried (12 Dec, review 7.10: it used to send the local copy anyway, see t_beta_store);
    # a failing save explains itself on the red pill
    sb.fail_rebase = True
    pg.click("#qa-title"); pg.fill("#qa-title", "رغم فشل القراءة"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2300)
    ok(not any(v.get("title") == "رغم فشل القراءة" for v in sb.rows_of(A, "tasks").values()) and "مش متصل" in pg.inner_text("#sync") and "رغم فشل القراءة" in pg.inner_text("#view"), "re-read fails: nothing is written yet, the pill says not connected, the task stays on screen")
    sb.fail_rebase = False; pg.wait_for_timeout(6000)
    ok(any(v.get("title") == "رغم فشل القراءة" for v in sb.rows_of(A, "tasks").values()), "re-read works again: the task is saved by the retry")
    sb.fail_post = True
    pg.click("#qa-title"); pg.fill("#qa-title", "هيفشل حفظه"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2300)
    ok("مش متصل" in pg.inner_text("#sync"), "save fails: the pill says not connected")
    pg.click("#sync"); pg.wait_for_timeout(200)
    ok("http 500" in pg.inner_text("#toast") and "post boom" in pg.inner_text("#toast"), "clicking the pill shows the reason: " + pg.inner_text("#toast")[:80])
    ok(pg.locator("#gh-form").count() == 0 and "وصّل الدفتر" not in pg.inner_text("body"), "the pill does not open the GitHub connect screen")
    sb.fail_post = False; pg.wait_for_timeout(9000)
    ok(any(v.get("title") == "هيفشل حفظه" for v in sb.rows_of(A, "tasks").values()), "the failed save is retried and lands when the server is back")
    # ---------- feedback
    pg.click('[data-bt="feedback"]'); pg.fill("#bt-msg", "الدفتر حلو بس عايز لون تاني"); pg.click("#bt-send"); pg.wait_for_timeout(600)
    ok(len(sb.feedback) == 1 and sb.feedback[0]["email"] == "sara@example.com" and "لون" in sb.feedback[0]["message"] and sb.feedback[0]["user_id"] == A, "feedback is saved with the sender's email")
    pg.wait_for_timeout(1700)

    # ---------- token refresh, forced re-login without losing changes
    pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('daftar-beta-session'));s.expires_at=0;localStorage.setItem('daftar-beta-session',JSON.stringify(s));sbSess.expires_at=0})()")
    n0 = sb.refresh_calls
    pg.click("#qa-title"); pg.fill("#qa-title", "بعد التجديد"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2200)
    ok(sb.refresh_calls == n0 + 1 and any(v.get("title") == "بعد التجديد" for v in sb.rows_of(A, "tasks").values()), "expired token is refreshed quietly and the change is saved")
    sb.revoke_refresh(); sb.expire_access()
    pg.click("#qa-title"); pg.fill("#qa-title", "وانا مفصول"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(2500)
    ok(pg.is_visible("#bt-login"), "session gone: the login screen comes back")
    ok("وانا مفصول" in pg.inner_text("#view") and not any(v.get("title") == "وانا مفصول" for v in sb.rows_of(A, "tasks").values()), "the change is kept on screen, not lost")
    pg.screenshot(path="beta_relogin.png")
    login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(2500)
    ok(any(v.get("title") == "وانا مفصول" for v in sb.rows_of(A, "tasks").values()), "after signing in again the waiting change is sent")

    # ---------- offline
    sb.offline = True; pg.click("#qa-title"); pg.fill("#qa-title", "بدون نت"); pg.press("#qa-title", "Enter"); pg.wait_for_timeout(1500)
    ok("بدون نت" in pg.inner_text("#view") and not any(v.get("title") == "بدون نت" for v in sb.rows_of(A, "tasks").values()), "offline: shown at once, not yet sent")
    sb.offline = False; pg.wait_for_timeout(9000)
    ok(any(v.get("title") == "بدون نت" for v in sb.rows_of(A, "tasks").values()), "back online: sent by itself")

    # ---------- account: password, export, delete
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(200); pg.screenshot(path="beta_account.png")
    pg.click('[data-bt="tour"]'); pg.wait_for_timeout(300)
    ok(pg.is_visible("#tour") and pg.locator("#bt-acc").count() == 0, "«حسابي» can replay the tour")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(150); pg.click('[data-bt="account"]'); pg.wait_for_timeout(200)
    pg.fill("#bt-newpw", "12345"); pg.click('[data-bt="chpw"]'); pg.wait_for_timeout(300)
    ok("6 حروف" in pg.inner_text("#bt-ae"), "short password is refused with a message")
    pg.fill("#bt-newpw", "new-pass-789"); pg.click('[data-bt="chpw"]'); pg.wait_for_timeout(500)
    ok(sb.users["sara@example.com"]["password"] == "new-pass-789", "password changed")
    with pg.expect_download() as dl: pg.click('[data-bt="export"]')
    j = json.load(open(dl.value.path(), encoding="utf8"))
    ok(j["email"] == "sara@example.com" and len(j["data"]["tasks"]) >= 3 and not any("عمر" in json.dumps(v, ensure_ascii=False) for v in j["data"]["tasks"].values()), "export has A's tasks and nothing of B")
    # import: adds new rows, never overwrites an existing id, skips config/app (26 Nov)
    old_id = next(iter(sb.rows_of(A, "tasks"))); old = json.dumps(sb.rows_of(A, "tasks")[old_id], ensure_ascii=False)
    imp = {"data": {"tasks": {"timp1": {"title": "من الملف", "area": "work", "pri": "red", "status": "open", "planDate": "", "createdAt": 1}, old_id: {"title": "لازم ميتكتبش"}},
                    "config": {"app": {"name": "غلط"}}, "evil": {"x": {"a": 1}}}}
    open("beta_imp.json", "w", encoding="utf8").write(json.dumps(imp, ensure_ascii=False))
    pg.set_input_files("#bt-imp", "beta_imp.json"); pg.wait_for_timeout(2500)
    ok(sb.rows_of(A, "tasks").get("timp1", {}).get("title") == "من الملف", "import adds new tasks")
    ok(json.dumps(sb.rows_of(A, "tasks")[old_id], ensure_ascii=False) == old and (sb.rows_of(A, "config").get("app") or {}).get("name") != "غلط" and not sb.rows_of(A, "evil"), "import keeps existing ids, skips config/app and unknown collections")
    # 22 Dec: the import no longer reloads the page, the account window is still open
    # 15 Dec (#90): a double tap used to delete everything. Now the first tap only opens a confirm box where the word «امسح»
    # must be typed before a separate button works.
    pg.dblclick('[data-bt="del"]'); pg.wait_for_selector("#bt-delw", state="visible"); pg.wait_for_timeout(300)
    ok("sara@example.com" in sb.users, "a double tap on delete deletes nothing")
    ok(pg.locator('[data-bt="del"]').is_hidden() and pg.locator('[data-bt="del-go"]').is_disabled(), "delete opens a confirm box in place of the button; its button is off until the word is typed")
    pg.fill("#bt-delw", "امس"); ok(pg.locator('[data-bt="del-go"]').is_disabled(), "a wrong word keeps the delete button off")
    pg.fill("#bt-delw", "إمسح"); ok(pg.locator('[data-bt="del-go"]').is_enabled(), "«إمسح» (hamza) also counts as the word")
    pg.click('[data-bt="del-no"]'); pg.wait_for_selector("#bt-delw", state="hidden")
    ok("sara@example.com" in sb.users, "«لا، خلاص» closes the box and keeps the account")
    pg.click('[data-bt="del"]'); pg.wait_for_selector("#bt-delw", state="visible")
    ok(pg.input_value("#bt-delw") == "" and pg.locator('[data-bt="del-go"]').is_disabled(), "reopening the box starts empty, with the delete button off")
    # a failed delete keeps the account, says so inside the box, and lets the user try again
    sb.fail_delete = True; pg.fill("#bt-delw", " امسح ")
    ok(pg.locator('[data-bt="del-go"]').is_enabled(), "typing «امسح» turns the delete button on")
    pg.click('[data-bt="del-go"]'); pg.wait_for_function("document.getElementById('bt-dele').textContent.length>0", timeout=10000)
    ok("sara@example.com" in sb.users and pg.locator("#bt-dele").is_visible() and pg.locator('[data-bt="del-go"]').is_enabled(), "a failed delete: account kept, message in the box, button back on")
    sb.fail_delete = False
    pg.click('[data-bt="del-go"]'); pg.wait_for_function("!document.getElementById('bt-acc')", timeout=10000)
    ok("sara@example.com" not in sb.users and not sb.rows_of(A) and sb.rows_of(B, "tasks"), "delete account: A and all of A's rows are gone, B untouched")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
print(len(fails), "failures")
