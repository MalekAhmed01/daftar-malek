import testclock  # fixed 12:00 Cairo clock, see testclock.py
import json, glob, os, sys
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
S=os.path.dirname(os.path.abspath(__file__))
SITE="https://malekahmed01.github.io/daftar-malek/test/"
testclock.fresh()
HTML=open("../build/stage_full.html",encoding="utf8").read()
data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine"]}
gh=FakeGitHub(); gh.seed(data); puts=[]
def h(route):
    r=route.request
    if r.method=="PUT": puts.append(json.loads(r.post_data).get("branch"))
    if r.method=="GET" and "/contents/" in r.url: puts.append("GET:"+("ref=test" in r.url and "test" or r.url))
    return gh.handle(route)
fails=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(timezone_id=testclock.TZ, viewport={"width":400,"height":900}); testclock.install(ctx)
    ctx.route("https://api.github.com/**",h)
    ctx.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
    ctx.route("https://fonts.**",lambda r:r.abort())
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(SITE); pg.evaluate("""localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token',branch:'main'}));localStorage.setItem('view','week');localStorage.setItem('pomo','{"live":1}')""")
    pg.reload(); pg.wait_for_timeout(900)
    ok("نسخة التجربة" in pg.inner_text("body") and pg.inner_text("#view-title")=="النهارده","trial page opens with the shared key, on today (not the live 'week' view)")
    pg.click('[data-toggle="d1018-3"]'); pg.wait_for_timeout(1400)
    ok(puts and all(x in ("test","GET:test") for x in puts),"every read and write goes to the test branch "+str(set(puts)))
    keys=pg.evaluate("Object.keys(localStorage)")
    ok("gh-cache" not in keys and "test:gh-cache" in keys,"cache stored under test: prefix")
    ok(pg.evaluate("localStorage.getItem('pomo')")=='{"live":1}' and pg.evaluate("localStorage.getItem('view')")=="week","live browser settings untouched")
    ok(errs==[],"no errors "+str(errs))
    b.close()
print(len(fails),"failures")
