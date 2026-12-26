# The iPhone engine (WebKit) as an iPhone 13: no page scrolls sideways, and no box makes the iPhone zoom in (text under 16px).
import testclock  # fixed 12:00 Cairo clock, see testclock.py
import os,sys,json,glob
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
S=os.path.dirname(os.path.abspath(__file__)); SITE="https://malekahmed01.github.io/daftar-malek/test/"
fails=[]
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
testclock.fresh()  # db_live is dated relative to the day it was made
HTML=open(f"{S}/../build/stage_full.html",encoding="utf8").read()
data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine","clients","focus"]}
gh=FakeGitHub(); gh.seed(data)
with sync_playwright() as p:
    try: b=p.webkit.launch()
    except Exception as e:
        # Only "WebKit is not installed / its system libraries are missing" is a skip; anything after a successful launch is a real result.
        m=str(e)
        if "missing dependencies" in m or "Executable doesn't exist" in m:
            libs=" ".join(w.strip("\\ ║") for w in m.split() if w.startswith("lib"))
            print("SKIP t_ios: WebKit cannot launch on this machine ("+("missing system libraries: "+libs if libs else "not installed: run python -m playwright install webkit")+")")
            print("0 failures"); sys.exit(0)
        raise
    ctx=b.new_context(timezone_id=testclock.TZ, **p.devices["iPhone 13"]); testclock.install(ctx)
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
    # the trial copy (patch_trial.py) has a store of its own in the browser, which is not the same code in every engine
    trial=open(f"{S}/../build/trial_full.html",encoding="utf8").read(); ctx.route(SITE+"trial/",lambda r:r.fulfill(status=200,content_type="text/html; charset=utf-8",body=trial))
    pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e))); pg.goto(SITE+"trial/"); pg.wait_for_function("tasks.length>10&&!db.busy()",timeout=10000)
    pg.evaluate("()=>write('t1',{title:'مثال معدّل'})"); pg.wait_for_function("!db.busy()",timeout=10000); pg.reload(); pg.wait_for_function("tasks.length>10",timeout=10000)
    ok(pg.evaluate("tasks.find(t=>t.id==='t1').title")=="مثال معدّل" and pg.locator(".task").count()>3,"the trial copy opens on its examples, and an edit survives a reload")
    ok(not errs,"trial copy: no script errors "+str(errs))
    b.close()
print(len(fails),"failures")
