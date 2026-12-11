# The iPhone engine (WebKit) as an iPhone 13: no page scrolls sideways, and no box makes the iPhone zoom in (text under 16px).
import os,json,glob
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
S=os.path.dirname(os.path.abspath(__file__)); SITE="https://malekahmed01.github.io/daftar-malek/test/"
fails=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
HTML=open(f"{S}/../stage_full.html",encoding="utf8").read()
data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine","clients","focus"]}
gh=FakeGitHub(); gh.seed(data)
with sync_playwright() as p:
    b=p.webkit.launch(); ctx=b.new_context(**p.devices["iPhone 13"])
    ctx.route("https://api.github.com/**",gh.handle); ctx.route(SITE+"**",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML))
    ctx.route("https://fonts.googleapis.com/**",lambda r:r.fulfill(status=200,content_type="text/css",body=""))
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto(SITE); pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))"); pg.reload(); pg.wait_for_timeout(1200)
    for v in ["today","upcoming","all","clients","proj","focus","week","notes","journal","settings"]:
        pg.evaluate(f"goView('{v}')"); pg.wait_for_timeout(200)
        if v=="notes": pg.evaluate("kcOpen(false)"); pg.wait_for_timeout(100)
        r=pg.evaluate("""(()=>{scrollTo(400,0);const sx=scrollX;scrollTo(0,0);
          const small=[...document.querySelectorAll('input,textarea,select')].filter(e=>e.getBoundingClientRect().width>0&&!['checkbox','radio','range'].includes(e.type)&&parseFloat(getComputedStyle(e).fontSize)<16).map(e=>(e.id||e.className)+':'+getComputedStyle(e).fontSize);
          return {sx,small}})()""")
        ok(r["sx"]==0,f"{v}: doesn't scroll sideways")
        ok(not r["small"],f"{v}: no box under 16px {r['small'][:3]}")
    ok(not errs,"no script errors "+str(errs))
    b.close()
print(len(fails),"failures")
