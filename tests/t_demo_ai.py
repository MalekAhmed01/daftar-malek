import re
import testclock  # fixed 12:00 Cairo clock, see testclock.py
from playwright.sync_api import sync_playwright
import json
SITE="https://malekahmed01.github.io/daftar-malek/demo/"
HTML=open("../build/demo_full.html",encoding="utf8").read()
# The shared-assistant URL is baked in at build time from appscript/demo_url.txt, a private file that is not in the repo,
# so a fresh build has DEMO_AI_URL="" and no assistant. Put a fake script URL in the served page, exactly where the build would.
_E=re.compile(r'const DEMO_AI_URL="[^"]*";'); assert len(_E.findall(HTML))==1, "build changed: DEMO_AI_URL line not found"
HTML=_E.sub('const DEMO_AI_URL="https://script.google.com/macros/s/TEST/exec";',HTML)   # also replaces a real URL baked in on the owner's machine
fails=[];CALLS=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
def gs(route):
    r=route.request; h={"access-control-allow-origin":"*","content-type":"application/json"}
    CALLS.append((r.headers.get("content-type"),json.loads(r.post_data)))
    out={"reply":"ابدأ بفيديو الإعلان.","actions":[{"type":"pri","id":"t2","pri":"red"}]}
    route.fulfill(status=200,headers=h,body=json.dumps({"ok":True,"text":json.dumps(out,ensure_ascii=False)}))
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(timezone_id=testclock.TZ, viewport={"width":420,"height":900}); testclock.install(ctx);ctx.add_init_script("localStorage.setItem('demo:welcomed','1');localStorage.setItem('demo:toured','1')")
    ctx.route("https://script.google.com/**",gs)
    ctx.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
    ctx.route("https://fonts.**",lambda r:r.abort())
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(SITE); pg.wait_for_timeout(500)
    pg.click("#ai-fab"); pg.wait_for_timeout(100)
    ok(pg.is_visible("#ai-text") and pg.locator("#ai-key").count()==0,"friend opens assistant: ready, no key asked")
    pg.click("[data-aiq]"); pg.wait_for_timeout(500)
    ok(CALLS and CALLS[0][0].startswith("text/plain") and CALLS[0][1]["action"]=="ai","talks to the script with a simple request")
    ok("ابدأ بفيديو الإعلان" in pg.inner_text("#ai-ov"),"reply shows")
    pg.click("[data-aiapply]"); pg.wait_for_timeout(200)
    ok(pg.evaluate("tasks.find(t=>t.id==='t2').pri")=="red","proposal applied in friend's browser")
    ok(errs==[],"no errors "+str(errs))
    b.close()
print(len(fails),"failures")
