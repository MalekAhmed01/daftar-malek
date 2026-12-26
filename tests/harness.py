import email.utils   # the site's Date header, as GitHub Pages sends it
import fontmock
import re
import json, glob, os, contextlib, collections.abc
from playwright.sync_api import sync_playwright
from gh_mock import FakeGitHub
import testclock
S=os.path.dirname(os.path.abspath(__file__))
SITE="https://malekahmed01.github.io/daftar-malek/test/"
fails=[]
# editing keys differ on a Mac: Ctrl+A and Ctrl+End do nothing in a box there. (The app's own shortcuts, like Ctrl+K, work with Control everywhere.)
import sys
SELECT_ALL="ControlOrMeta+a"; TO_END="Meta+ArrowDown" if sys.platform=="darwin" else "Control+End"
# the site's clock is the tests' clock (12:00 Cairo), or every page would look hours wrong
def site_date(): return email.utils.formatdate(testclock.noon().timestamp(),usegmt=True)
# the notes' and the journal's textareas lie under the editor drawn over them (47_md_editor.js): a click on one is a click on its editor.
# fill() and input_value() need no help: the textarea still has the words, and hands its focus to the editor
from playwright.sync_api import Page
_click=Page.click
def _on_box(pg,sel,**k):
    over=f'.mdx-box[data-md="{sel[1:]}"] .cm-content' if sel in ("#j-text","#n-text","#km-text","#w-text") else ""
    return _click(pg,over if over and pg.locator(over).count() else sel,**k)
Page.click=_on_box
def ok(c,m): print(("PASS " if c else "FAIL ")+m); c or fails.append(m)
SB_BUILD="beta_full.html"   # page(build=SB_BUILD) opens the same notebook in an account (Supabase) instead of the GitHub store
class SbNotebook:
    """pg.gh for an account: the calls the daily sheet tests make to the fake GitHub, on the rows of one account in the fake Supabase"""
    def __init__(self,sb,uid): self.sb,self.uid=sb,uid; self.files=SbFiles(self); self.shas=collections.defaultdict(str)
    offline=property(lambda s:s.sb.offline,lambda s,v:setattr(s.sb,"offline",v))
    def load_json(self,name): return self.sb.rows_of(self.uid,name)
    def put_text(self,path,text,message=""):
        col=path[5:-5]; new=json.loads(text); old=self.load_json(col)
        if col=="config": new={**{k:v for k,v in old.items() if k=="app"},**new}
        for i in old:
            if i not in new: self.sb.drop(self.uid,col,i)
        for i,d in new.items():
            if old.get(i)!=d: self.sb.put(self.uid,col,i,d)
    def fail(self,status,method="PUT",path="",times=1): self.sb.forced.append([status,path,times])
class SbFiles(collections.abc.MutableMapping):
    def __init__(self,nb): self.nb=nb
    def __iter__(self): return iter(sorted({"data/%s.json"%k[1] for k in self.nb.sb.docs if k[0]==self.nb.uid}))
    def __len__(self): return len(list(iter(self)))
    def __getitem__(self,p): return json.dumps(self.nb.load_json(p[5:-5]),ensure_ascii=False)
    def __setitem__(self,p,t): self.nb.put_text(p,t)
    def __delitem__(self,p): self.nb.put_text(p,"{}")
@contextlib.contextmanager
def sb_page(w,h,scheme,init,motion):
    from sb_mock import FakeSupabase
    testclock.fresh()
    HTML=open("../build/"+SB_BUILD,encoding="utf8").read()
    HTML=re.sub(r's\.integrity="sha384-[^"]*";s\.crossOrigin="anonymous";',"",HTML); sb=FakeSupabase("sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS")
    uid=sb.add_user("sara@example.com","pass-a-123"); site="https://malekahmed01.github.io/daftar-malek/beta/"
    for c in ["tasks","notes","routine","clients","focus"]:
        for f in glob.glob(f"{S}/db_live/{c}/*.json"): sb.put(uid,c,os.path.basename(f)[:-5],json.load(open(f)))
    last=re.findall(r'\{id:"(\d{4}-\d\d-\d\d[0-9a-z-]*)",items:',HTML)[-1]
    sb.put(uid,"config","app",{"name":"دفتر تجربة","welcomed":True,"introDone":True,"seenRelease":last})
    sb.put(uid,"config","routine",{"items":[{"id":"ward","t":"الورد"},{"id":"sabah","t":"أذكار الصباح"}]})
    sb.put(uid,"config","eventlog",{"since":testclock.today().isoformat(),"reasons":[],"hardDays":{}})   # as a moved notebook: the switch is on
    with sync_playwright() as p:
        b=p.chromium.launch(); ctx=b.new_context(viewport={"width":w,"height":h},color_scheme=scheme,reduced_motion=motion,timezone_id=testclock.TZ); testclock.install(ctx)
        ctx.route("https://*.supabase.co/**",sb.handle); ctx.route(site+"**",lambda r:r.fulfill(status=200,headers={"content-type":"text/html; charset=utf-8","date":site_date()},body=HTML)); fontmock.install(ctx)
        ctx.route(site+"vendor/**",lambda r:r.fulfill(status=200,content_type="application/javascript",body=open("../src/"+r.request.url[len(site):],"rb").read()))
        ctx.route("https://cdn.jsdelivr.net/npm/mammoth@1.8.0/**",lambda r:r.fulfill(status=200,content_type="application/javascript",body=open(f"{S}/npmm/node_modules/mammoth/mammoth.browser.min.js","rb").read()))
        # always signed in, also after a test empties the browser storage
        ctx.add_init_script("if(!localStorage.getItem('daftar-beta-session'))localStorage.setItem('daftar-beta-session',%s)"%json.dumps(json.dumps(sb._session(uid,"sara@example.com"))))
        if init: ctx.add_init_script(init)
        pg=ctx.new_page(); pg.errs=[]; pg.on("pageerror",lambda e:pg.errs.append(str(e))); pg.on("dialog",lambda d:d.accept())
        pg.goto(site); pg.wait_for_timeout(900)
        pg.tab=lambda v:(pg.evaluate(f"goView('{v}')"),pg.wait_for_timeout(150)); pg.gh=SbNotebook(sb,uid)
        yield pg
        ok(pg.errs==[],"no script errors "+str(pg.errs)); b.close()
@contextlib.contextmanager
def page(w=400,h=900,scheme="light",init=None,motion="reduce",build=os.environ.get("DAFTAR_BUILD","stage_full.html"),site=None,news="seen"):
    if build==SB_BUILD and not site:
        with sb_page(w,h,scheme,init,motion) as pg: yield pg
        return
    SITE_=site or SITE
    testclock.fresh()
    HTML=open("../build/"+build,encoding="utf8").read()
    data={c:{os.path.basename(f)[:-5]:json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks","notes","routine","clients","focus"]}
    # the «جديد في دفترك» card counts as read, so it does not sit on top of what a test clicks; news=None is a notebook that has not read it
    ids=re.findall(r'\{id:"(\d{4}-\d\d-\d\d[0-9a-z-]*)",items:',HTML)
    if news and ids: data["config"]={"app":{"seenRelease":ids[-1]}}
    gh=FakeGitHub(); gh.seed(data)
    with sync_playwright() as p:
        b=p.chromium.launch(); ctx=b.new_context(viewport={"width":w,"height":h},color_scheme=scheme,reduced_motion=motion,timezone_id=testclock.TZ)
        testclock.install(ctx)
        ctx.route("https://api.github.com/**",gh.handle)
        if init: ctx.add_init_script(init)
        ctx.route("https://cdn.jsdelivr.net/npm/mammoth@1.8.0/**",lambda r:r.fulfill(status=200,content_type="application/javascript",headers={"access-control-allow-origin":"*"},body=open(f"{S}/npmm/node_modules/mammoth/mammoth.browser.min.js","rb").read()))
        ctx.route(SITE_+"**",lambda r:r.fulfill(status=200,headers={"content-type":"text/html; charset=utf-8","date":site_date()},body=HTML))
        ctx.route(SITE_+"vendor/**",lambda r:r.fulfill(status=200,content_type="application/javascript",body=open("../src/"+r.request.url[len(SITE_):],"rb").read()))
        fontmock.install(ctx)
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
