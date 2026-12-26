# 26 Dec 2026 (#45): the accounts page moves from /beta/ to /, and the GitHub notebook from / to /old/. What each kept on the device under its address stays its own:
# the books' PDFs, the reader's look, a note not finished, the Obsidian folder. Also a session of the shared clients, late edits and the owner's look.
from beta_harness import *
MAIN = SITE[:-len("beta/")]; OLD = MAIN + "old/"
GH = open("../build/site_full.html", encoding="utf8").read()
A = user("sara@example.com", "pass-a-123")
def pages(ctx):
    html = lambda t: lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=t)
    ctx.route(MAIN, html(HTML)); ctx.route(OLD, html(GH)); ctx.route("https://api.github.com/**", lambda r: r.abort())
def at(ctx, url):
    pg = ctx.new_page(); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e))); pg.goto(url); pg.wait_for_timeout(700); return pg
BOOK = {"book": {"total": 10, "page": 1, "notes": []}}
PDF = "new File(['%PDF-1.4 x'],'كتاب.pdf',{type:'application/pdf'})"
PUT = "(rows)=>bkStore('readwrite',s=>{for(const [id,of] of rows)s.put({name:id+'.pdf',blob:new Blob(['%PDF-1.4']),at:'1',of},id)})"
ghcfg = lambda ctx: ctx.add_init_script("localStorage.setItem('gh-cfg',JSON.stringify({repo:'Me/data',token:'x'}))")

def kept_from_beta(ctx):
    pages(ctx); sb.put(A, "tasks", "b1", T("كتاب", **BOOK)); pg = at(ctx, SITE); login(pg, "sara@example.com", "pass-a-123")
    pg.evaluate("async()=>{await bkUpload('b1',%s);localStorage.setItem('beta:'+BK_LOOK,'night');kc={open:true,title:'',text:'نوت لم تكتمل',list:false,items:[],color:'',pinned:false,area:''};lwKeep();kc={...kc,open:false};await idbSet(VKEY,'folder');await idbSet(V_OF,vOwner());await idbSet(J_FILES,{x:{t:'نص',m:1}});LS.setItem(J_WAIT,'[\"2026-12-20\"]')}" % PDF); pg.close()
    pg = at(ctx, MAIN); loaded(pg); ok(pg.locator("#bt-email").count() == 0, "/ after /beta/: still signed in")
    ok(pg.evaluate("bkGet('b1').then(f=>f&&f.name)") == "كتاب.pdf" and pg.evaluate("bkTheme()") == "night", "the book has its file, and the reader its look")
    ok(pg.evaluate("(lwRead()||{kc:{}}).kc.text") == "نوت لم تكتمل", "a note not finished is still kept")
    pg.evaluate("goView('journal')"); pg.wait_for_timeout(800); ok(pg.evaluate("[vault,[...jWait]]") == ["folder", ["2026-12-20"]], "the Obsidian folder, and the day that waits for it: %s" % pg.evaluate("[vault,[...jWait]]"))
    pg.evaluate("()=>{btWipeLocal();return jForget()}"); ok(pg.evaluate("Promise.all([idbGet(VKEY),idbGet(J_FILES)])") == [None, None], "signing out at / takes the folder and the journal's text off the device"); ok(pg.errs == [], "no errors %s" % pg.errs)

def the_github_notebooks_own(ctx):
    pages(ctx); ghcfg(ctx); sb.put(A, "tasks", "b1", T("كتاب", **BOOK)); sb.put(A, "tasks", "b2", T("كتاب ثانٍ", **BOOK)); old = at(ctx, OLD); ok(old.evaluate("AT") == "/daftar-malek/", "/old/ keeps the names it had at /: " + old.evaluate("AT"))
    old.evaluate(PUT, [["b1", ""], ["b2", "someone"], ["gone", ""]]); old.evaluate("Promise.all([idbSet(VKEY,'github folder'),idbSet(V_OF,'me/data')])")
    pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); ok(until(pg, lambda: pg.evaluate("bkGet('b1').then(f=>f&&f.of)") == A), "the owner's PDFs come with him: a book of his account has the file that was added in the GitHub notebook")
    ok(pg.evaluate("Promise.all(['b2','gone'].map(i=>bkGet(i).then(f=>!!f)))") == [False, False], "not another account's, and not one of a book the account does not have")
    pg.evaluate("bkStore('readwrite',s=>s.delete('b1'))"); pg.reload(); loaded(pg); pg.wait_for_timeout(1200); ok(not pg.evaluate("bkGet('b1').then(f=>!!f)"), "a file he took away does not come back")
    pg.evaluate("()=>{btWipeLocal();return jForget().then(()=>location.reload())}"); pg.wait_for_selector("#bt-email"); sb.put(A, "tasks", "b3", T("كتاب جديد", **BOOK)); old.evaluate(PUT, [["b3", ""]]); login(pg, "sara@example.com", "pass-a-123"); ok(until(pg, lambda: pg.evaluate("bkGet('b3').then(f=>!!f)")) and not pg.evaluate("bkGet('b1').then(f=>!!f)"), "also after signing out and in; a file that was added in the old notebook since then comes")
    pg.evaluate(PUT, [["b1", A]]); pg.evaluate("goView('journal')"); pg.wait_for_timeout(600); pg.evaluate("bkWipe(db.uid,new Set(['b1','b2','gone']))"); pg.evaluate("jForget()")
    ok(old.evaluate("Promise.all(['b1','b2','gone'].map(i=>bkGet(i).then(f=>!!f)))") == [True] * 3 and old.evaluate("idbGet(VKEY)") == "github folder", "deleting the account leaves the GitHub notebook's files and folder alone")

def slow_tasks(ctx):
    """the tasks come long after the settings: the books' files are copied when the books are known"""
    pages(ctx); ghcfg(ctx); sb.put(A, "tasks", "b1", T("كتاب", **BOOK)); old = at(ctx, OLD); old.evaluate(PUT, [["b1", ""]]); sb.hold = lambda m, path, q: m == "GET" and "col=eq.tasks" in q
    pg = at(ctx, MAIN); pg.fill("#bt-email", "sara@example.com"); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go"); pg.wait_for_timeout(2500); ok(len(sb.held) > 0 and not pg.evaluate("tasks.some(t=>t.id==='b1')"), "setup: the tasks have not come"); sb.release(); loaded(pg)
    ok(until(pg, lambda: pg.evaluate("bkGet('b1').then(f=>!!f)")), "the file is copied when they come")

SHARE = lambda uid, email: "if(!sessionStorage.getItem('s')){sessionStorage.setItem('s','1');localStorage.setItem('daftar-share-session',%s)}" % json.dumps(json.dumps(sb._session(uid, email)))
def a_partner(ctx):
    """someone who had only the shared clients at /, signed in there"""
    n = sb.add_user("nour@example.com", "pass-n-123"); pages(ctx); ctx.add_init_script(SHARE(n, "nour@example.com"))
    pg = at(ctx, MAIN); pg.wait_for_selector("#wl-form", timeout=8000); ok(pg.locator("#bt-email").count() == 0, "signed in at / before: no sign-in again")
    ok(pg.evaluate("[localStorage.getItem('daftar-share-session'),!!localStorage.getItem('daftar-beta-session')]") == [None, True], "the session is moved, not copied")
    pg.reload(); pg.wait_for_selector("#wl-form", timeout=8000); pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(700); pg.keyboard.press("Escape"); ok(until(pg, lambda: pg.evaluate("view") == "shared"), "after the welcome they are at their shared clients, also when the page was closed before: " + pg.evaluate("view"))
    until(pg, lambda: sb.rows_of(n, "config").get("app", {}).get("introDone")); pg.goto("about:blank"); pg.goto(MAIN); loaded(pg); ok(pg.evaluate("view") == "shared", "and the next day too: the page opens where they were: " + pg.evaluate("view")); pg.evaluate("goView('notes')"); pg.goto("about:blank"); pg.goto(MAIN); loaded(pg); ok(pg.evaluate("view") == "notes", "unless they went elsewhere")
def a_shared_link(ctx):
    sb.add_user("lina@example.com", "pass-l-123"); pages(ctx); pg = at(ctx, MAIN + "#/shared/abc"); pg.fill("#bt-email", "lina@example.com"); pg.fill("#bt-pw", "pass-l-123"); pg.click("#bt-go"); pg.wait_for_selector("#wl-form", timeout=8000)
    pg.click("#wl-form button[type=submit]"); pg.wait_for_timeout(700); pg.keyboard.press("Escape"); ok(until(pg, lambda: pg.evaluate("view") == "shared"), "a link to a shared client, new here: after the welcome they are there: " + pg.evaluate("view"))
def two_sessions(ctx):
    n = sb.add_user("omar@example.com", "pass-o-123"); pages(ctx); pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); pg.evaluate("s=>localStorage.setItem('daftar-share-session',s)", json.dumps(sb._session(n, "omar@example.com")))
    pg.reload(); loaded(pg); ok(pg.evaluate("[db.uid,localStorage.getItem('daftar-share-session')]") == [A, None], "a notebook that is signed in stays, and the other session does not stay behind")

def late_edits(ctx):
    pages(ctx); ghcfg(ctx); ctx.add_init_script("if(!sessionStorage.getItem('s')){sessionStorage.setItem('s','1');localStorage.setItem('gh-late',JSON.stringify([{c:'meetings',id:'m1',t:'اجتماع المورد',del:true},{c:'tasks',id:'t1',t:'<img src=x onerror=\"window.__xss=1\">'}]))}")
    pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); c = pg.locator("#bt-late"); c.wait_for(timeout=5000); ok("حذف اجتماع اجتماع المورد" in " ".join(c.inner_text().split()) and "<img" in c.inner_text() and not pg.evaluate("window.__xss"), "edits that reached the old notebook late are named at /: " + c.inner_text())
    pg.keyboard.press("Escape"); pg.reload(); loaded(pg); pg.locator("#bt-late").wait_for(timeout=5000); pg.evaluate("localStorage.setItem('gh-late',JSON.stringify([...JSON.parse(localStorage.getItem('gh-late')),{c:'notes',id:'n9',t:'وصل الآن'}]))"); pg.click('[data-bt="late-done"]'); ok(pg.locator("#bt-late").count() == 0, "until they are ticked off"); pg.reload(); loaded(pg); pg.locator("#bt-late").wait_for(timeout=5000)
    ok(pg.locator("#bt-late li").count() == 1 and "وصل الآن" in pg.inner_text("#bt-late"), "one that came meanwhile stays"); ok("GitHub" in pg.inner_text("#bt-late") and "sara@example.com" in pg.inner_text("#bt-late"), "it says where they come from, and which account may lack them: " + pg.inner_text("#bt-late")); pg.click('[data-bt="late-done"]')
    user("omar@example.com", "pass-o-123"); pg.evaluate("()=>{btWipeLocal();location.reload()}"); pg.wait_for_selector("#bt-email"); login(pg, "omar@example.com", "pass-o-123"); pg.locator("#bt-late").wait_for(timeout=5000); ok(pg.locator("#bt-late li").count() == 3 and pg.evaluate("JSON.parse(localStorage.getItem('gh-late')).length") == 3, "ticked off by one account: the list itself stays, for the owner")
def waiting_edits(ctx):
    pages(ctx); ghcfg(ctx); ctx.add_init_script("localStorage.setItem('gh-pending',JSON.stringify({tasks:[{k:1,id:'q1',t:'set',d:{}},{k:2,id:'q1',t:'update',d:{}}],'events-2026-12-abc':[{k:3,id:'e',t:'set',d:{}}]}));localStorage.setItem('gh-patches:me/data',JSON.stringify({journal:[{k:4,id:'2026-12-26',t:'patch',patch:{}}]}));localStorage.setItem('gh-late',JSON.stringify([{c:'notes',id:'n1',t:'نوت'}]))")
    pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); pg.locator("#bt-old").wait_for(timeout=5000); t = pg.inner_text("#bt-old"); ok("أضفها" in t and "العدد: 2" in t, "edits not sent: as many as the old notebook will name, and sending them there does not bring them here: " + t)
    ok(pg.evaluate("getComputedStyle(document.querySelector('#bt-old a')).textDecorationLine") == "none", "the link looks like a button"); pg.click('[data-bt="old-later"]'); pg.locator("#bt-late").wait_for(timeout=3000); ok(True, "«later» goes on to the late ones")
def only_the_log(ctx):
    pages(ctx); ghcfg(ctx); ctx.add_init_script("localStorage.setItem('gh-pending',JSON.stringify({'events-2026-12-abc':[{k:3,id:'e',t:'set',d:{}}]}))"); pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(900); ok(pg.locator("#bt-old").count() == 0, "rows the page wrote by itself are no edits")

def his_look(ctx):
    pages(ctx); ghcfg(ctx); ctx.add_init_script("if(!sessionStorage.getItem('s')){sessionStorage.setItem('s','1');localStorage.setItem('daftar-dark','x1');localStorage.setItem('jFolder','Daily')}")
    pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); ok(pg.evaluate("[LS.getItem('daftar-dark'),jFolder()]") == ["x1", "Daily"], "the owner's look and journal folder name come from the GitHub notebook"); pg.evaluate("LS.removeItem('daftar-dark')"); pg.reload(); loaded(pg); ok(pg.evaluate("LS.getItem('daftar-dark')") is None, "once: what he changes after that stays"); pg.evaluate("()=>{btWipeLocal();location.reload()}"); pg.wait_for_selector("#bt-email"); ok(pg.evaluate("LS.getItem('daftar-dark')") is None, "and it is not put on whoever signs in after him")
def a_friend(ctx):
    pages(ctx); ctx.add_init_script("localStorage.setItem('daftar-dark','x1')"); pg = at(ctx, MAIN); login(pg, "sara@example.com", "pass-a-123"); pg.wait_for_timeout(800); ok(pg.evaluate("LS.getItem('daftar-dark')") is None and pg.evaluate("indexedDB.databases().then(l=>l.map(d=>d.name).filter(n=>n==='daftar-books:/daftar-malek/'))") == [], "a browser without the GitHub notebook: nothing is taken, or made, under its names")
run_parts([kept_from_beta, the_github_notebooks_own, slow_tasks, a_partner, a_shared_link, two_sessions, late_edits, waiting_edits, only_the_log, his_look, a_friend])
