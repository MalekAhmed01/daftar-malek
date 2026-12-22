import testclock  # fixed 12:00 Cairo clock, see testclock.py
from playwright.sync_api import sync_playwright
import json
SITE="https://malekahmed01.github.io/daftar-malek/demo/"
HTML=open("../build/demo_full.html",encoding="utf8").read()
fails=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(timezone_id=testclock.TZ, viewport={"width":420,"height":900}); testclock.install(ctx)
    # The app opens the guided tour by itself 900 ms after a page load once the welcome is done (and only once: demo:toured).
    # This test never looks at the tour, and its fixed waits raced that timer: when the tour won the race it covered the page
    # and the next click timed out (the "passes 1 run in 2" flake). Mark the tour as seen, as t_demo_ai.py does.
    ctx.add_init_script("localStorage.setItem('demo:toured','1')")
    gh=[]; ctx.route("https://api.github.com/**",lambda r:(gh.append(r.request.url),r.abort()))
    ctx.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
    ctx.route("https://fonts.**",lambda r:r.abort())
    pg=b.new_page() if False else ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(600)
    ok(pg.is_visible(".welcome"),"welcome shows on first visit")
    pg.fill("#wl-name","سارة"); pg.click(".wl-card button[type=submit]"); pg.wait_for_timeout(800)
    ok(not pg.is_visible(".welcome") and pg.inner_text("#app-name")=="دفتر سارة" and "دفتر سارة" in pg.title(),"name applied: "+pg.inner_text("#app-name")+" / "+pg.title())
    v=pg.inner_text("#view")
    ok("تسليم فيديو الإعلان للعميل" in v and "الميتنجات" in v,"opens straight into sample tasks, no GitHub screen")
    ok(pg.is_visible("#hd-more") and "نسخة تجربة" in pg.inner_text("body"),"phone: the ⋯ (settings live in it) and the demo banner are visible")
    pg.fill("#qa-title","تاسك من صاحبي"); pg.press("#qa-title","Enter"); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_timeout(500); ok("تاسك من صاحبي" in pg.inner_text("#view"),"changes kept in this browser after reload")
    ok(not gh,"never calls GitHub "+str(gh[:2]))
    keys=pg.evaluate("Object.keys(localStorage)"); ok(all(k.startswith("demo:") for k in keys),"all storage under demo:")
    for t in ["focus","all","clients","notes","week"]:
        pg.evaluate(f"goView('{t}')"); pg.wait_for_timeout(120)
    pg.evaluate("document.getElementById('open-settings').click()"); pg.wait_for_timeout(100); ok("GitHub" not in pg.inner_text("#view"),"no GitHub in settings")
    pg.evaluate("goView('today')"); pg.click("[data-demoreset]"); pg.click("[data-demoreset]"); pg.wait_for_timeout(600)
    ok(pg.is_visible(".welcome"),"reset shows the welcome again"); pg.screenshot(path="welcome.png")
    pg.click(".wl-card button[type=submit]"); pg.wait_for_timeout(800)
    ok("تاسك من صاحبي" not in pg.inner_text("#view") and "تسليم فيديو الإعلان" in pg.inner_text("#view"),"ابدأ من الأول resets to samples")
    pg.screenshot(path="demo.png")
    pg.click("[data-demoreset]"); pg.click("[data-demoreset]"); pg.wait_for_timeout(600)
    pg.check('input[value=empty]'); pg.click(".wl-card button[type=submit]"); pg.wait_for_timeout(800)
    pg.wait_for_function("typeof tasks!=='undefined'&&document.readyState==='complete'")  # the empty start reloads the page; under load the fixed 800 ms ended mid-reload ("tasks is not defined")
    ok(pg.evaluate("tasks.length")==0 and pg.inner_text("#app-name")=="دفتري","empty start: no tasks, default name")
    ok(errs==[],"no errors "+str(errs))
    b.close()
print(len(fails),"failures")
