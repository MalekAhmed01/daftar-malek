# 30 Nov 2026: beta hardening from the audit. These checks FAILED on the build before the fixes.
#  1. renaming the notebook keeps «welcomed» and «introDone» in config/app (it used .set and wiped them)
#  2. «رجّع داتا من ملف» brings back videos and videoscripts too, and refuses bad ids, arrays and oversized files
#  3. (22 Dec) a token the server refuses before its time (a phone with a slow clock) is renewed; it used to ask for the password
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os, json
from playwright.sync_api import sync_playwright
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__))
SITE = "https://malekahmed01.github.io/daftar-malek/beta/"
KEY = "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS"
HTML = open(os.environ.get("BETA_HTML", "../beta_full.html"), encoding="utf8").read()
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)

sb = FakeSupabase(KEY)
A = sb.add_user("sara@example.com", "pass-a-123")

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": 400, "height": 860}, reduced_motion="reduce", accept_downloads=True); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body='@font-face{font-family:"Readex Pro";src:url("https://fonts.gstatic.com/r.ttf")}'))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/ttf", body=open(f"{S}/fonts/ReadexPro.ttf", "rb").read()))
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(700)
    pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go"); pg.wait_for_timeout(800)
    pg.fill("#wl-name", "سارة"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(2200)
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    pg.click(".tour-next"); pg.wait_for_timeout(1500)
    app = sb.rows_of(A, "config").get("app", {})
    ok(app.get("welcomed") is True and app.get("introDone") is True, "setup: the account has welcomed and introDone")

    # ---------- 1. rename keeps welcomed / introDone
    pg.evaluate("goView('settings')"); pg.wait_for_timeout(300)
    pg.fill("#app-name-in", "دفتر جديد جدا"); pg.press("#app-name-in", "Tab"); pg.wait_for_timeout(2500)
    app = sb.rows_of(A, "config").get("app", {})
    ok(app.get("name") == "دفتر جديد جدا", "the new name is saved")
    ok(app.get("welcomed") is True and app.get("introDone") is True, "renaming keeps welcomed and introDone " + json.dumps(app, ensure_ascii=False))

    # ---------- 2. import
    pg.evaluate("goView('today')"); pg.wait_for_timeout(200)
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
    imp = {"data": {
        "tasks": {"tgood1": {"title": "تاسك كويس", "area": "work", "pri": "red", "status": "open", "planDate": "", "createdAt": 1},
                  'bad"id<x>': {"title": "id وحش"}, "has space": {"title": "فيه مسافة"}, "arr1": [1, 2, 3]},
        "videos": {"vimp1": {"title": "فيديو من الملف", "status": "idea", "order": 100, "f": {}, "createdAt": 1, "updatedAt": 1}},
        "videoscripts": {"vimp1": {"blocks": [{"id": "b1", "t": "p", "x": "سكريبت من الملف"}], "at": 1}},
        "notes": [{"text": "مصفوفة بدل object"}],
    }}
    open("beta_imp2.json", "w", encoding="utf8").write(json.dumps(imp, ensure_ascii=False))
    pg.set_input_files("#bt-imp", "beta_imp2.json"); pg.wait_for_timeout(2800)
    ok(sb.rows_of(A, "tasks").get("tgood1", {}).get("title") == "تاسك كويس", "import: a normal task comes in")
    ok(sb.rows_of(A, "videos").get("vimp1", {}).get("title") == "فيديو من الملف", "import: videos come back")
    ok("سكريبت من الملف" in json.dumps(sb.rows_of(A, "videoscripts").get("vimp1", {}), ensure_ascii=False), "import: video scripts come back")
    t = sb.rows_of(A, "tasks")
    ok('bad"id<x>' not in t and "has space" not in t and "arr1" not in t, "import: ids with quotes/brackets/spaces and array values are refused")
    ok(not sb.rows_of(A, "notes"), "import: a collection given as an array is skipped")
    # oversized file is refused before it is read
    open("beta_big.json", "w").write('{"data":{"tasks":{"tbig":{"title":"' + "x" * (5 * 1024 * 1024 + 10) + '"}}}}')
    # 22 Dec: the import no longer reloads the page, the account window is still open
    pg.set_input_files("#bt-imp", "beta_big.json"); pg.wait_for_timeout(1200)
    ok("tbig" not in sb.rows_of(A, "tasks") and "كبير" in pg.inner_text("body"), "import: a file over 5 MB is refused with a message")
    os.remove("beta_big.json")

    # ---------- 3. refused token, good refresh token: renew once, save, and never show the sign-in
    n = sb.refresh_calls; sb.expire_access()
    pg.evaluate("db.collection('tasks').doc('t401').set({title:'بعد الرفض',status:'open',area:'work'})"); pg.wait_for_timeout(2500)
    ok(sb.rows_of(A, "tasks").get("t401", {}).get("title") == "بعد الرفض", "a refused token is renewed and the change is saved")
    ok(sb.refresh_calls == n + 1 and pg.locator("#bt-login").count() == 0, "with one renewal, without asking for the password")
    # the password change goes to another address, with the same rule; and an answer that never comes ends by itself
    if not pg.locator("#bt-newpw").count(): pg.click('[data-bt="account"]')
    sb.expire_access(); pg.fill("#bt-newpw", "pass-a-456"); pg.click('[data-bt="chpw"]'); pg.wait_for_timeout(1500)
    ok(sb.users["sara@example.com"]["password"] == "pass-a-456", "a refused token does not stop a password change")
    ok(pg.evaluate("""async()=>{const f=window.fetch,o=AbortSignal.timeout.bind(AbortSignal);AbortSignal.timeout=ms=>o(ms/50);
        window.fetch=(u,x)=>new Promise((_,no)=>{if(x.signal)x.signal.addEventListener('abort',()=>no(new Error('late')))});
        try{return await Promise.race([sbAuthReq('token').then(()=>'answered',()=>'gave up'),new Promise(r=>setTimeout(()=>r('still waiting'),3000))])}finally{window.fetch=f;AbortSignal.timeout=o}}""") == "gave up", "a sign-in or renewal that is never answered gives up after 15 seconds")
    ok(pg.evaluate("""async()=>{const f=window.fetch,keep=sbSess,ls=localStorage.getItem(SB_SESS);let n=0;
        window.fetch=async(u)=>{if(String(u).includes('/token'))return new Response('{}',{status:400});await new Promise(r=>setTimeout(r,100*n++));return new Response('{}',{status:401})};
        try{return (await Promise.allSettled([sbRest('docs'),sbRest('docs')])).map(r=>r.reason&&r.reason.message)}finally{window.fetch=f;sbSess=keep;localStorage.setItem(SB_SESS,ls)}}""") == ["auth", "auth"], "two requests refused together both say the session is over")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
print(len(fails), "failures")
