import re
import json, glob, os, contextlib
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
import testclock
S=os.path.dirname(os.path.abspath(__file__))
SITE="https://malekahmed01.github.io/daftar-malek/test/"
fails=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
@contextlib.contextmanager
def page(w=400,h=900,scheme="light",init=None,motion="reduce",build="stage_full.html",site=None,news="seen"):
    SITE_=site or SITE
    testclock.fresh()
    HTML=open("../"+build,encoding="utf8").read()
    HTML=re.sub(r's\.integrity="sha384-[^"]*";s\.crossOrigin="anonymous";',"",HTML)  # tests serve the npm copy of mammoth, whose bytes differ from the CDN file the hash was made for
    data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine","clients","focus"]}
    # the «جديد في دفترك» card counts as read, so it does not sit on top of what a test clicks; news=None is a notebook that has not read it
    ids=re.findall(r'\{id:"(\d{4}-\d\d-\d\d[a-z]?)",items:',HTML)
    if news and ids: data["config"]={"app":{"seenRelease":ids[-1]}}
    gh=FakeGitHub(); gh.seed(data)
    with sync_playwright() as p:
        b=p.chromium.launch(); ctx=b.new_context(viewport={"width":w,"height":h},color_scheme=scheme,reduced_motion=motion,timezone_id=testclock.TZ)
        testclock.install(ctx)
        ctx.route("https://api.github.com/**",gh.handle)
        if init: ctx.add_init_script(init)
        ctx.route("https://cdn.jsdelivr.net/npm/mammoth@1.8.0/**",lambda r:r.fulfill(status=200,content_type="application/javascript",body=open(f"{S}/npmm/node_modules/mammoth/mammoth.browser.min.js","rb").read()))
        ctx.route(SITE_+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
        ctx.route("https://fonts.googleapis.com/**",lambda r:r.fulfill(status=200,content_type="text/css",body='@font-face{font-family:"IBM Plex Sans Arabic";src:url("https://fonts.gstatic.com/r.ttf");font-weight:100 900}'))
        ctx.route("https://fonts.gstatic.com/**",lambda r:r.fulfill(status=200,content_type="font/ttf",body=open(f"{S}/fonts/ReadexPro.ttf","rb").read()))
        pg=ctx.new_page(); pg.errs=[]; pg.on("pageerror",lambda e:pg.errs.append(str(e)))
        pg.goto(SITE_); pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))")
        pg.reload(); pg.wait_for_timeout(900)
        pg.tab=lambda v:(pg.evaluate(f"goView('{v}')"),pg.wait_for_timeout(150))
        pg.gh=gh
        yield pg
        ok(pg.errs==[],"no script errors "+str(pg.errs))
        b.close()
def until(pg,js,timeout=5000):
    """Wait until the JS expression is truthy; False on timeout. Use it instead of a fixed sleep: tests run several at once
    (suite.sh JOBS), and under load a fixed sleep is too short."""
    try: pg.wait_for_function(js,timeout=timeout); return True
    except Exception: return False
def done(): print(len(fails),"failures")
