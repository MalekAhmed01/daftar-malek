# The notebook as it will run on GitHub Pages, against a fake GitHub API seeded with the real (migrated) data.
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import json, glob, os, sys, datetime
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
S = os.path.dirname(os.path.abspath(__file__))
PAGE = sys.argv[1] if len(sys.argv) > 1 else "../build/site.html"
SITE = "https://malekahmed01.github.io/daftar-malek/"
testclock.fresh()
T = testclock.today().isoformat()
body = open(PAGE, encoding="utf8").read()
HTML = ('<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<style>:root{color-scheme:light;box-sizing:border-box}body{margin:0;font:14px sans-serif}[hidden]{display:none!important}</style></head><body>' + body + '</body></html>')
data = {c: {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks", "notes", "routine"]}
gh = FakeGitHub(); gh.seed(data)
fails = []
def ok(c, m):
    print(("PASS " if c else "FAIL ") + m)
    if not c: fails.append(m)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(timezone_id=testclock.TZ, viewport={"width": 400, "height": 900}, reduced_motion="reduce"); testclock.install(ctx)
    ctx.route("https://api.github.com/**", gh.handle)
    ctx.route(SITE + "**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=HTML))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(status=200, content_type="text/css", body=""))
    ctx.route("https://fonts.gstatic.com/**", lambda r: r.abort())
    pg = ctx.new_page()
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    view = lambda: pg.inner_text("#view")
    tab = lambda v: (pg.evaluate(f"goView('{v}')"), pg.wait_for_timeout(120))
    settle = lambda ms=1400: pg.wait_for_timeout(ms)

    # --- first open: connect screen
    pg.goto(SITE); pg.wait_for_timeout(300)
    ok(pg.is_visible("#gh-form") and pg.is_hidden("#tabs"), "first open shows the connect screen, tabs hidden")
    pg.fill("#gh-token", "wrong"); pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(300)
    ok("المفتاح غلط" in view(), "wrong token gives a clear message")
    pg.fill("#gh-repo", "MalekAhmed01/nope"); pg.fill("#gh-token", "good-token"); pg.click("#gh-form button[type=submit]"); pg.wait_for_timeout(300)
    ok("مش لاقي الريبو" in view(), "wrong repo gives a clear message")
    pg.fill("#gh-repo", "MalekAhmed01/daftar-malek-data"); pg.fill("#gh-token", "good-token"); pg.click("#gh-form button[type=submit]")
    pg.wait_for_load_state(); settle(800)
    ok(pg.inner_text("#view-title")=="اليوم" and pg.is_visible("#tabs"), "after connect the notebook loads")
    ok(pg.evaluate("localStorage.getItem('gh-cfg')").count("good-token") == 1, "token kept in this browser")
    ok("اتحفظ" in pg.inner_text("#sync"), "status shows saved")
    n_open = pg.evaluate("document.querySelectorAll('#view .task').length"); ok(n_open >= 3 and pg.locator('[data-toggle="d1018-3"]').count() == 1, f"the seeded tasks are on screen ({n_open}): the fixtures plan 3 open tasks today, and the late group is folded")

    # --- write: tick a task, one commit
    c0 = len(gh.commits)
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(100)
    ok("بيحفظ" in pg.inner_text("#sync"), "status shows saving right after a change")
    settle()
    ok(gh.load_json("tasks")["d1018-3"]["status"] == "done" and len([c for c in gh.commits[c0:] if "events-" not in c[0]]) == 1, "tick reaches GitHub in one commit (the event log file is a separate, expected commit)")
    ok("اتحفظ" in pg.inner_text("#sync"), "status back to saved")

    # --- several quick changes, one commit
    c0 = len(gh.commits)
    pg.fill("#qa-title", "تاسك فيه عربي و emoji 🎬 و \"علامات\""); pg.press("#qa-title", "Enter")
    pg.evaluate("folded.delete('t:done');render()")
    pg.evaluate("document.querySelector('#toast').hidden=true")   # the «added» message can lie over the row, and waiting for it would split the commit
    pg.click('[data-toggle="d1018-3"]')
    if not pg.locator('[data-rt="masaa"]').is_visible(): pg.click(".rt-strip .rt-l"); pg.wait_for_timeout(150)   # phone: routine is one pill since 1 Nov
    pg.click('[data-rt="masaa"]')
    settle()
    t = gh.load_json("tasks")
    new = [k for k, v in t.items() if v["title"].startswith("تاسك فيه عربي")]
    ok(new and t[new[0]]["title"] == "تاسك فيه عربي و emoji 🎬 و \"علامات\"", "Arabic, emoji and quotes survive the round trip")
    ok(t["d1018-3"]["status"] == "open", "untick saved")
    ok(len([c for c in gh.commits[c0:] if c[0] == "data/tasks.json"]) == 1, "quick changes to tasks go in one commit")
    ok(gh.load_json("routine")[T]["done"].get("masaa") is True, "routine saved to its own file")

    # --- Claude (or another device) changes the repo: page picks it up
    tt = gh.load_json("tasks"); tt["claude-1"] = {"title": "تاسك من كلود", "area": "work", "kind": "", "pri": "red", "client": "Acme", "due": "", "notes": "", "status": "open", "planDate": T, "createdAt": 1, "doneAt": None, "doneDate": None}
    gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "claude")
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); settle(700)
    ok("تاسك من كلود" in view(), "external change shows up when you come back to the tab")

    # --- conflict: repo changed behind the page's back, then the page writes
    tt = gh.load_json("tasks"); tt["claude-2"] = dict(tt["claude-1"], title="تاسك تاني من كلود")
    gh.put_text("data/tasks.json", json.dumps(tt, ensure_ascii=False, indent=1), "claude")
    pg.click('[data-toggle="claude-1"]'); settle(2000)
    tt = gh.load_json("tasks")
    ok("claude-2" in tt and tt["claude-1"]["status"] == "done", "conflict: both the outside change and ours are kept")
    ok("تاسك تاني من كلود" in view(), "conflict: screen shows the merged result")

    # --- offline: change, close, reopen offline, come back online
    gh.offline = True
    tab("all"); pg.locator('[data-plan="s08"]').first.dispatch_event('click'); settle(900)
    ok("مش متصل" in pg.inner_text("#sync"), "offline: status says not connected")
    ok("s08" in (pg.evaluate("localStorage.getItem('gh-pending')") or ""), "offline: the change is kept in the browser")
    pg.evaluate("window.onbeforeunload=null"); pg.reload(); settle(800)
    ok("سيشن مذاكرة كورس الإيديت" in view(), "offline reopen: notebook shows from the saved copy, with the change")
    gh.offline = False
    pg.reload(); settle(1600)
    ok(gh.load_json("tasks")["s08"]["planDate"] == T, "back online: the change reaches GitHub")
    ok(pg.evaluate("JSON.parse(localStorage.getItem('gh-pending')||'{}').tasks||[]") == [], "back online: nothing left waiting")

    # --- subtasks + resolver + project close on GitHub
    tab("all"); pg.click('#chips [data-area="side"]'); pg.click('[data-expand="pj-site"]')
    pg.click('[data-toggle="pj-site-s2"]'); pg.click('.task [data-toggle="pj-site"]'); pg.wait_for_timeout(150)
    pg.click('[data-rdone="pj-site-s3"]'); pg.wait_for_timeout(100); pg.click('[data-rdone="pj-site-s4"]'); settle(1600)
    t = gh.load_json("tasks")
    ok(t["pj-site"]["status"] == "done" and all(t[f"pj-site-s{i}"]["status"] == "done" for i in range(1, 5)), "closing a project with its steps is saved")

    # --- focus session + client package + note
    tab("focus"); pg.fill("#ma-min", "35"); pg.click("#f-manual button"); settle()
    ok(any(s["min"] == 35 for s in gh.load_json("focus").values()), "focus session saved to data/focus.json")
    tab("clients"); pg.click('[data-cledit="Acme"]'); pg.click('[data-clmode="package"]'); pg.fill("#cl-target", "8"); pg.click("[data-clsave2] button[type=submit]"); settle()
    ok(any(c.get("target") == 8 for c in gh.load_json("clients").values()), "client package saved to data/clients.json")
    tab("notes"); pg.click("[data-kcopen=text]"); pg.fill("#n-text", "نوت على GitHub"); pg.click("[data-kcclose]"); settle()
    ok(any(n["text"] == "نوت على GitHub" for n in gh.load_json("notes").values()), "note saved")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(150); pg.fill("#ps-focus", "45"); pg.dispatch_event("#ps-focus", "change"); settle()
    ok(gh.load_json("settings").get("pomo", {}).get("focus") == 45, "pomodoro settings saved")

    # --- token revoked
    gh.token = "rotated"
    ward0 = bool(gh.load_json("routine").get(T, {}).get("done", {}).get("ward"))
    tab("today")
    if not pg.locator('[data-rt="ward"]').is_visible(): pg.click(".rt-strip .rt-l"); pg.wait_for_timeout(150)
    pg.click('[data-rt="ward"]'); settle()
    ok("المفتاح مش شغال" in pg.inner_text("#sync"), "revoked token: status says the key stopped working")
    pg.click("#sync"); pg.wait_for_timeout(150)
    pg.fill("#gh-token", "rotated"); pg.click("#gh-form button[type=submit]"); pg.wait_for_load_state(); settle(1600)
    ok(bool(gh.load_json("routine")[T]["done"].get("ward")) != ward0, "new key: the change made while the key was broken is saved")
    ok("اتحفظ" in pg.inner_text("#sync"), "new key: waiting change is sent, status saved")

    # --- layout
    for scheme in ["light", "dark"]:
        pg.emulate_media(color_scheme=scheme)
        for v in ["today", "focus", "all", "clients", "notes", "week"]:
            tab(v); ok(not pg.evaluate("document.documentElement.scrollWidth>window.innerWidth"), f"no sideways scroll: {v} {scheme}")
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(100); pg.click("[data-ghset]"); pg.wait_for_timeout(100)
    ok(not pg.evaluate("document.documentElement.scrollWidth>window.innerWidth"), "connect screen fits a phone")
    pg.screenshot(path=f"{S}/gh-connect.png", full_page=True)
    ok(errs == [], "no script errors " + json.dumps(errs))
    print("API calls:", len(gh.calls), " commits:", len(gh.commits))
    b.close()
print("\n%d failures" % len(fails))
