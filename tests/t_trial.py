# 26 Dec 2026 (#45): the trial copy (/test/ and the preview of every pull request) is the page people use at /, with invented rows kept in this browser only.
# It has no server and no key, it does not touch what the other copies keep in the same browser, and nothing written in it is offered to an account.
from beta_harness import *
import subprocess, sys, tempfile
MAIN = SITE[:-len("beta/")]; TEST, PR7, PR8 = MAIN + "test/", MAIN + "pr-preview/pr-7/", MAIN + "pr-preview/pr-8/"
TRIAL = open(os.environ.get("TRIAL_HTML", "../build/trial_full.html"), encoding="utf8").read()
A = user("sara@example.com", "pass-a-123")
ROOT = os.path.dirname(S)
def pages(ctx):
    """every address of the site, and a list of every request that left it (the fonts are the page's look)"""
    ctx.asked = []
    def other(r):
        if "://fonts." in r.request.url or ".supabase.co/" in r.request.url: return r.fallback()   # the fake project writes down what it is asked (sb.reqs)
        ctx.asked.append(r.request.url); r.abort()
    ctx.route(lambda u: not u.startswith(MAIN) and u.startswith("http"), other)
    html = lambda t: lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=t)
    ctx.route(MAIN, html(HTML))
    for at in (TEST, PR7, PR8): ctx.route(at, html(TRIAL))
    ctx.route("**/vendor/**", lambda r: r.fulfill(status=200, content_type="application/javascript", body=open(ROOT + "/src/vendor/" + r.request.url.split("/vendor/")[1], "rb").read()))
def at(ctx, url, ready=True):
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.goto(url)
    if ready: loaded(pg)
    return pg
has = lambda pg, t: until(pg, lambda: pg.evaluate("t=>tasks.some(x=>x.title===t)", t))
# what the browser keeps for every copy but the trials: in localStorage, and the names of the databases
OTHERS = "()=>Object.fromEntries(Object.entries({...localStorage}).filter(([k])=>!k.startsWith('trial:')).sort())"
DBS = "()=>indexedDB.databases().then(l=>l.map(d=>d.name).filter(n=>!n.startsWith('trial:')).sort())"
KEEP = {"gh-cfg": json.dumps({"repo": "Me/data", "token": "x"}), "gh-pending": json.dumps({"tasks": [{"k": 1, "id": "q1", "t": "set", "d": {}}]}), "daftar-look": "sand",
        "daftar-share-session": json.dumps({"access_token": "a", "refresh_token": "r", "expires_at": 9e9, "user": {"id": "u1", "email": "sara@example.com"}}), "beta:view": "week", "demo:db:tasks": json.dumps({"zz1": T("من التجربة القديمة")})}
def keep(ctx):
    """another page of the site leaves what the notebook, the old notebook and the retired trial page keep"""
    ctx.route(MAIN + "blank", lambda r: r.fulfill(status=200, content_type="text/html", body="<title>x</title>"))
    pg = ctx.new_page(); pg.goto(MAIN + "blank"); pg.evaluate("d=>Object.entries(d).forEach(([k,v])=>localStorage.setItem(k,v))", KEEP)
    pg.evaluate("()=>new Promise(r=>{const o=indexedDB.open('daftar-cdn',1);o.onupgradeneeded=()=>o.result.createObjectStore('p').put('pic','k');o.onsuccess=()=>{o.result.close();r()}})"); return pg
FILE = "name=>fAdd([new File(['كلام الملف'],name,{type:'text/plain'})])"

def alone(ctx):
    """no key, no sign-in, no request to GitHub or Supabase, on every screen and after every kind of save"""
    pages(ctx); pg = at(ctx, TEST)
    ok(pg.locator("#bt-email,#gh-form").count() == 0 and pg.locator(".task").count() > 3, "it opens on the examples: no sign-in, no key")
    add_task(pg, "تاسك من التجربة", 900); pg.evaluate(FILE, "ملف.txt")
    ok(until(pg, lambda: pg.evaluate("lib.some(f=>f.name==='ملف.txt')")), "a file goes into the library")
    pg.evaluate("()=>{const r=db.collection('journal').doc(today());r.create({text:'يومية'});r.update({text:'يومية معدلة'})}")
    for v in ("today", "upcoming", "all", "clients", "shared", "proj", "notes", "content", "journal", "files", "habits", "money", "focus", "week", "analytics", "team", "settings"):
        pg.evaluate("v=>goView(v)", v); pg.wait_for_timeout(120)
    pg.evaluate("()=>db.poll()"); pg.wait_for_timeout(300)
    ok(ctx.asked == [], "nothing was asked of any server: %s" % ctx.asked[:3]); ok(sb.reqs == [], "nor of the accounts' project")
    pol = re.search(r'Content-Security-Policy" content="([^"]*)"', TRIAL).group(1); ok("api.github.com" not in pol and "supabase" not in pol, "and the page's own policy refuses both: " + pol.split("connect-src")[1].split(";")[0])
    ok("example-project" not in TRIAL and "sb_publishable" not in TRIAL, "the project's address and key are not in the page"); ok(pg.errs == [], "no page errors: %s" % pg.errs)

def survives(ctx):
    pages(ctx); pg = at(ctx, TEST); add_task(pg, "يبقى بعد إعادة الفتح", 100)
    pg.evaluate("()=>{const t=tasks.find(x=>x.id==='t1');write('t1',{title:'مثال معدّل'});db.collection('tasks').doc('t2').delete()}"); pg.evaluate(FILE, "ملف.txt")
    until(pg, lambda: pg.evaluate("lib.length")); loaded(pg); pg.reload(); loaded(pg)
    ok(has(pg, "يبقى بعد إعادة الفتح") and has(pg, "مثال معدّل"), "an added task and a changed one are there after a reload"); ok(not pg.evaluate("tasks.some(t=>t.id==='t2')"), "a deleted one is not")
    ok(pg.evaluate("blobGet(lib[0].path,'text/plain').then(b=>b.text())") == "كلام الملف", "the file's words too")
    pg.evaluate("()=>evTurn(true)"); loaded(pg); pg.reload(); loaded(pg); ok(until(pg, lambda: pg.evaluate("evOn()")), "the daily sheet can be turned on, as in an account, and stays on")
    ok(pg.evaluate("sbInsert([{user_id:db.uid,col:'tasks',id:'t1',data:{title:'x'}}],null).then(()=>db.fetchNew('tasks')).then(()=>tasks.find(t=>t.id==='t1').title)") == "مثال معدّل", "a row that is there is not made again")
    ok(pg.evaluate("sbReplace('tasks','t1',{title:'x'},'an older stamp')") == "miss", "a row changed since it was read is not written over"); ok(pg.errs == [], "no page errors: %s" % pg.errs)

def many_rows(ctx):
    """the store reads a thousand rows at a time"""
    pages(ctx); pg = at(ctx, TEST)
    pg.evaluate("()=>sbInsert(Array.from({length:1205},(_,i)=>({user_id:db.uid,col:'focus',id:'m'+i,data:{min:1,date:today()}})))"); pg.reload(); loaded(pg)
    ok(until(pg, lambda: pg.evaluate("sessions.filter(s=>s.id[0]==='m').length") == 1205), "more than a thousand rows are all read: %s" % pg.evaluate("sessions.length"))

def two_tabs_of_it(ctx):
    pages(ctx); one, two = at(ctx, TEST), at(ctx, TEST); add_task(one, "من التاب الأول", 100)
    ok(until(two, lambda: two.evaluate("tasks.some(t=>t.title==='من التاب الأول')"), 4000), "a second tab shows it without waiting for the minute's poll")

def own_names(ctx):
    """/test/ and two previews side by side, in a browser that has the real notebook"""
    pages(ctx); other = keep(ctx); was, dbs = other.evaluate(OTHERS), other.evaluate(DBS)
    for url in (TEST, PR7, PR8):
        pg = at(ctx, url); add_task(pg, "كُتب في " + url[len(MAIN):], 100); pg.evaluate(FILE, "ملف.txt"); until(pg, lambda: pg.evaluate("lib.length")); pg.evaluate("()=>{setNFilter('مالي');savePomo();goView('week')}"); loaded(pg); pg.close()
    for url in (TEST, PR7, PR8):
        pg = at(ctx, url); mine = pg.evaluate("tasks.map(t=>t.title).filter(t=>t.startsWith('كُتب في'))"); ok(mine == ["كُتب في " + url[len(MAIN):]] and pg.evaluate("lib.length") == 1, "%s has only its own: %s" % (url[len(MAIN):], mine)); pg.close()
    pg = at(ctx, TEST); pg.on("dialog", lambda d: d.accept())
    with pg.expect_navigation(): pg.click("[data-trialreset]")
    loaded(pg)
    ok(other.evaluate(OTHERS) == was, "what the other copies keep is as it was, also after starting over"); ok(other.evaluate(DBS) == dbs == ["daftar-cdn"], "and so are the databases: %s" % other.evaluate(DBS))

def not_offered(ctx):
    pages(ctx); pg = at(ctx, TEST); add_task(pg, "كلام للتجربة", 100); loaded(pg)
    page = at(ctx, MAIN, False); login(page, "sara@example.com", "pass-a-123"); page.wait_for_timeout(1500)
    ok(page.locator("#bt-demo,#bt-old,#bt-late").count() == 0, "the accounts page offers nothing from it"); ok("كلام للتجربة" not in titles(A), "and the account does not have it")

def start_over(ctx):
    pages(ctx); pg = at(ctx, TEST); add_task(pg, "سيُحذف", 100); pg.evaluate("()=>db.collection('tasks').doc('t1').delete()"); pg.evaluate(FILE, "ملف.txt"); until(pg, lambda: pg.evaluate("lib.length")); loaded(pg)
    path = pg.evaluate("lib[0].path"); said = []; no = lambda d: (said.append(d.message), d.dismiss())
    pg.on("dialog", no); pg.click("[data-trialreset]"); pg.wait_for_timeout(300); ok(len(said) == 1 and pg.evaluate("tasks.some(t=>t.title==='سيُحذف')"), "it asks first, and «no» keeps everything")
    pg.remove_listener("dialog", no); pg.on("dialog", lambda d: d.accept())
    with pg.expect_navigation(): pg.click("[data-trialreset]")
    loaded(pg); ok(until(pg, lambda: pg.evaluate("typeof tasks!=='undefined'&&tasks.some(t=>t.id==='t1')&&!tasks.some(t=>t.title==='سيُحذف')")), "then the examples are back and what was written is gone")
    ok(pg.evaluate("lib.length") == 0 and pg.evaluate("p=>blobGet(p,'text/plain').then(()=>'there',()=>'gone')", path) == "gone", "the file is gone too"); ok(pg.errs == [], "no page errors: %s" % pg.errs)

def big_page(ctx):
    """the shared-countdown page beside it finds the pictures under this copy's name"""
    out = tempfile.mkdtemp() + "/index.html"; subprocess.run([sys.executable, ROOT + "/scripts/build_share.py", out, "trial"], check=True)
    pages(ctx); ctx.route(PR7 + "c/", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=open(out, encoding="utf8").read()))
    pg = at(ctx, PR7); pg.evaluate("()=>cdnKeep('put','abcdef12',new Blob(['pic']))"); big = at(ctx, PR7 + "c/", False)
    ok(big.evaluate("cdnKeep('get','abcdef12').then(b=>b.text())") == "pic", "a picture added in the preview is on its big page")

def says_so(ctx):
    pages(ctx)
    for w in (400, 1280):
        pg = at(ctx, TEST); pg.set_viewport_size({"width": w, "height": 860}); flag = pg.locator(".test-flag"); t = flag.inner_text() if flag.count() else ""
        ok(flag.count() == 1 and flag.is_visible() and "تجربة" in t and "لا في أي حساب" in t, "%dpx: the page says that it is a trial and that nothing is saved to an account: %s" % (w, t))
        box = pg.locator("[data-trialreset]").bounding_box(); ok(pg.evaluate("document.documentElement.scrollWidth<=innerWidth") and box and box["width"] > 0, "%dpx: it fits" % w)
        pg.evaluate("()=>openHdMenu()"); ok(pg.locator("[data-bt=account],[data-bt=feedback]").count() == 0, "%dpx: no account to open and nobody to write to" % w); pg.close()
    ok("(تجربة)" in re.search("<title>(.*?)</title>", TRIAL).group(1), "the tab says it as well")

PARTS = (alone, survives, many_rows, two_tabs_of_it, own_names, not_offered, start_over, big_page, says_so)
if __name__ == "__main__":
    # python3 t_trial.py start_over: only these parts
    with sync_playwright() as p:
        for f in [f for f in PARTS if f.__name__ in sys.argv[1:] or not sys.argv[1:]]:
            sb.reqs.clear(); b, ctx = context(p, 1100)
            try: f(ctx)
            except Exception as e: ok(False, "%s: crashed: %s" % (f.__name__, str(e).splitlines()[0][:300]))
            b.close()
    done()
