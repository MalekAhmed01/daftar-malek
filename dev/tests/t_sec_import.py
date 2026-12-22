# 12 Dec 2026: review 1.1 (beta import) + 6.9. «رجّع داتا من ملف» took any object as a row, so a crafted file could store
# HTML in the fields the page treats as enums or dates (task pri, note colour, meeting date/time) and wrong types in text fields.
# After the fix (patch_beta.py, BT_ROW): such rows are refused; rows with HTML inside ordinary TEXT still come in and are shown as text.
# The "refused" and "nothing runs" checks FAILED on the build before the fix.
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
XA = '<img src=x onerror="window.__xss=(window.__xss||0)+1">'
XB = '"><svg onload="window.__xss=(window.__xss||0)+1">'
TODAY = testclock.today().isoformat()   # the test browser's day, not the machine's
def leaked(pg):
    pg.wait_for_timeout(350)
    return pg.evaluate("()=>({x:window.__xss||0,img:document.querySelectorAll('img[src=\"x\"]').length,svg:document.querySelectorAll('svg[onload]').length,att:[...document.querySelectorAll('[onerror],[onload]')].length})")
def clean(r): return r["x"] == 0 and r["img"] == 0 and r["svg"] == 0 and r["att"] == 0

sb = FakeSupabase(KEY)
A = sb.add_user("nour@example.com", "pass-n-123")

with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": 400, "height": 860}, reduced_motion="reduce"); testclock.install(ctx)
    ctx.route("https://*.supabase.co/**", sb.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body='@font-face{font-family:"IBM Plex Sans Arabic";src:url("https://fonts.gstatic.com/r.ttf")}'))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.fulfill(status=200, content_type="font/ttf", body=open(f"{S}/fonts/ReadexPro.ttf", "rb").read()))
    ctx.route("https://script.google.com/**", lambda r: r.abort())
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(700)
    pg.fill("#bt-email", "nour@example.com"); pg.fill("#bt-pw", "pass-n-123"); pg.click("#bt-go"); pg.wait_for_timeout(800)
    pg.fill("#wl-name", "نور"); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(2200)
    while pg.locator("#tour").count() and "يلا نبدأ" not in pg.inner_text(".tour-next"): pg.click(".tour-next"); pg.wait_for_timeout(60)
    pg.click(".tour-next"); pg.wait_for_timeout(1500)

    T = lambda title, **k: dict({"title": title, "area": "work", "pri": "blue", "status": "open", "planDate": TODAY, "createdAt": 1}, **k)
    imp = {"data": {
        "tasks": {"tok1": T("تاسك عادي من الملف", pri="red"),
                  "ttext": T("تاسك فيه " + XA, notes=XB, client=XB),          # HTML in ordinary text: allowed, shown as text
                  "tpri": T("لون مش لون", pri=XB),
                  "tpri2": T("لون مصفوفة", pri=["red"]),
                  "ttitle": T({"a": 1}),
                  "tnotes": T("ملاحظات مش نص", notes=[XA]),
                  "tyel": T("لون قديم", pri="yellow"),                                  # the old name for blue: accepted
                  "tnest": T("كورس فيه رقم غريب", course={"chapters": [{"id": XB, "t": "فصل", "lessons": []}]}),
                  "tbook": T("كتاب صفحاته مش رقم", book={"total": XB, "page": 1})},
        "notes": {"nok1": {"text": "نوت عادية من الملف", "color": "mint", "createdAt": 1, "d": TODAY},
                  "ntext": {"text": "نوت فيها " + XA + XB, "labels": [XA], "createdAt": 1, "d": TODAY},
                  "ncol": {"text": "لون مش من الألوان", "color": XB, "createdAt": 1, "d": TODAY},
                  "ntxt": {"text": 42, "createdAt": 1, "d": TODAY},
                  "nlab": {"text": "ليبلز مش نص", "labels": [{"x": 1}], "createdAt": 1, "d": TODAY},
                  "nitem": {"text": "قايمة", "items": [{"id": XB, "t": "بند", "done": False}], "createdAt": 1, "d": TODAY},
                  "nitemok": {"text": "قايمة عادية", "items": [{"id": "i1", "t": "بند", "done": False}], "createdAt": 1, "d": TODAY}},
        "meetings": {"mok1": {"title": "ميتنج عادي من الملف", "date": TODAY, "time": "23:30", "createdAt": 1},
                     "mdate": {"title": "تاريخ مش تاريخ", "date": TODAY + "-" + XB, "time": "23:30", "createdAt": 1},
                     "mtime": {"title": "ساعة مش ساعة", "date": TODAY, "time": "23:30:" + XB, "createdAt": 1}},
        "clients": {"cok1": {"name": "عميل " + XA, "mode": "single", "createdAt": 1},
                    "cname": {"name": {"x": XA}, "mode": "single", "createdAt": 1}},
    }}
    open("beta_imp_sec.json", "w", encoding="utf8").write(json.dumps(imp, ensure_ascii=False))
    pg.click('[data-bt="account"]'); pg.wait_for_timeout(300)
    pg.set_input_files("#bt-imp", "beta_imp_sec.json")
    try: pg.wait_for_function("(document.getElementById('bt-ae')||{}).textContent?.includes('اتساب')", timeout=4000, polling=50); said = True
    except Exception: said = False
    pg.wait_for_timeout(2400)
    os.remove("beta_imp_sec.json")
    t, n, m, c = sb.rows_of(A, "tasks"), sb.rows_of(A, "notes"), sb.rows_of(A, "meetings"), sb.rows_of(A, "clients")
    ok(t.get("tok1", {}).get("pri") == "red" and n.get("nok1", {}).get("color") == "mint" and m.get("mok1", {}).get("time") == "23:30", "import: normal rows come in with their colour and time")
    ok("ttext" in t and "ntext" in n and "cok1" in c, "import: rows with HTML inside ordinary text still come in (it is only text)")
    ok("tpri" not in t and "tpri2" not in t, "import: a task whose pri is not red/blue/black (or the old yellow) is refused " + str(sorted(t)))
    ok("tyel" in t, "import: the old pri name yellow is still accepted " + str(sorted(t)))
    ok("tnest" not in t and "nitem" not in n, "import: a row with a nested id that is not a plain id is refused " + str(sorted(t)) + str(sorted(n)))
    ok("nitemok" in n, "import: a checklist with plain item ids comes in " + str(sorted(n)))
    ok("tbook" not in t, "import: a book whose total is not a number is refused " + str(sorted(t)))
    ok(said, "import: the message says some rows were skipped")
    ok("ttitle" not in t and "tnotes" not in t, "import: a task whose title or notes is not text is refused " + str(sorted(t)))
    ok("ncol" not in n, "import: a note whose colour is not in the palette is refused " + str(sorted(n)))
    ok("ntxt" not in n and "nlab" not in n, "import: a note whose text or labels are not text is refused " + str(sorted(n)))
    ok("mdate" not in m and "mtime" not in m, "import: a meeting whose date or time has the wrong shape is refused " + str(sorted(m)))
    ok("cname" not in c, "import: a client whose name is not text is refused " + str(sorted(c)))
    # the page after the import: nothing from the file runs or becomes an element
    for v in ["today", "all", "week", "clients", "notes"]:
        pg.evaluate("window.__xss=0"); pg.evaluate(f"goView('{v}')"); r = leaked(pg)
        ok(clean(r), f"after import, the file's text is shown as text in: {v} {'' if clean(r) else r}")
    ok(pg.evaluate("tasks.some(t=>t.id==='ttext')"), "setup: the imported task is on the page")
    ok(pg.errs == [], "no script errors " + str(pg.errs))
    b.close()
print(len(fails), "failures")
