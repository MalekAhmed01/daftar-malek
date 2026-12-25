# 25 Dec 2026 (#45): a device that already has /beta/ open, or kept for no network, when /beta/ becomes src/pwa/moved.html. The open tab is told that there is
# a new version, and what is kept stays the notebook: the main address has not been opened on that device yet, so with no network the moved page leads nowhere.
# Also the Obsidian folder, which is kept by address: it follows from /beta/ to the main address.
import os
import functools, http.server, shutil, tempfile, threading
from playwright.sync_api import sync_playwright
import fontmock, testclock, testcsp
from sb_mock import FakeSupabase
S = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(S)
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
site = tempfile.mkdtemp(); main = os.path.join(site, "daftar-malek"); beta = os.path.join(main, "beta"); os.makedirs(beta)
page = testcsp.serve(open(os.path.join(ROOT, "build", "beta_full.html"), encoding="utf8").read())
def write(d, t): open(os.path.join(d, "index.html"), "w", encoding="utf8").write(t)
write(beta, page); shutil.copy(os.path.join(ROOT, "src/pwa/sw.js"), beta)
moved = open(os.path.join(ROOT, "src/pwa/moved.html"), encoding="utf8").read()
down = {"v": False}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if down["v"]: self.close_connection = True; return
        super().do_GET()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=site)); threading.Thread(target=srv.serve_forever, daemon=True).start()
MAIN = f"http://localhost:{srv.server_address[1]}/daftar-malek/"
sb = FakeSupabase("sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS")
def account(email):
    uid = sb.add_user(email, "pass-a-123"); sb.put(uid, "config", "app", {"welcomed": True, "introDone": True, "seenRelease": "9999"}); return uid
A = account("sara@example.com"); account("omar@example.com")
def login(pg, email):
    pg.wait_for_function("document.activeElement.id==='bt-email'")   # the page puts the focus there after a moment: typing before that mixes the two fields
    pg.fill("#bt-email", email); pg.fill("#bt-pw", "pass-a-123"); pg.click("#bt-go"); pg.wait_for_function("typeof db!=='undefined'&&db&&db.files&&db.files.tasks&&db.files.tasks.loaded", timeout=15000)
def until(pg, js, t=8000):
    try: pg.wait_for_function(js, timeout=t); return True
    except Exception: return False
KEPT = "caches.match('%sbeta/').then(r=>r?r.text():'').then(t=>t.includes('bt-email'))" % MAIN
with sync_playwright() as p:
    b = p.chromium.launch()
    def ctx():
        c = b.new_context(timezone_id=testclock.TZ); testclock.install(c, sw=True); c.route("https://*.supabase.co/**", sb.handle); fontmock.install(c); return c
    c = ctx(); pg = c.new_page(); pg.goto(MAIN + "beta/"); ok(until(pg, "!!navigator.serviceWorker.controller"), "setup: /beta/ has its worker"); pg.reload(); pg.wait_for_timeout(500)
    ok(pg.evaluate(KEPT), "setup: the notebook is kept for no network")
    write(main, page); shutil.copy(os.path.join(ROOT, "src/pwa/sw.js"), main); write(beta, moved)   # the publish
    pg.evaluate("nvCheck(true)"); ok(until(pg, "!!document.querySelector('#newver')"), "an open /beta/ tab says that there is a new version")
    pg.wait_for_timeout(500); ok(pg.evaluate(KEPT), "the check does not put the moved page in place of the notebook")
    pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.unregister())"); pg.evaluate("navigator.serviceWorker.register('sw.js').then(()=>navigator.serviceWorker.ready).then(()=>1)")
    pg.wait_for_timeout(700); ok(pg.evaluate(KEPT), "installing the worker again does not either")
    down["v"] = True; two = c.new_page(); two.goto(MAIN + "beta/"); ok(two.url.split("#")[0] == MAIN + "beta/" and two.locator("#bt-email").count() == 1, "no network: /beta/ still opens the notebook: " + two.url); two.close()
    down["v"] = False; pg.reload(); pg.wait_for_timeout(1000); ok(pg.url.split("#")[0] == MAIN, "with network it goes to the main address: " + pg.url)
    pg.goto(MAIN + "beta/"); pg.wait_for_timeout(1000); down["v"] = True; two = c.new_page(); two.goto(MAIN); ok(two.locator("#bt-email").count() == 1, "and from then on the main address opens with no network"); c.close(); down["v"] = False

    # the folder: linked at /beta/ by sara
    def folder(c, of, who):
        pg = c.new_page(); pg.goto(MAIN); pg.wait_for_selector("#bt-email")
        pg.evaluate("""async of=>{const o='/daftar-malek/beta/';await idbSet('vault:'+o,'folder');await idbSet('vaultof:'+o,of);await idbSet('jfiles:'+o,{x:{t:'نص',m:1}});localStorage.setItem('jwait:'+o,'["2026-12-20"]');
                          await idbSet(VKEY,'github folder');await idbSet(V_OF,null)}""", of)
        pg.reload(); pg.wait_for_selector("#bt-email"); login(pg, who); pg.evaluate("goView('journal')"); pg.wait_for_timeout(1500)   # the folder is read when the journal opens
        return pg, pg.evaluate("Promise.all([idbGet(VKEY),idbGet(V_OF),idbGet(J_FILES)]).then(r=>[...r,vault,[...jWait]])")
    c = ctx(); pg, r = folder(c, A, "sara@example.com")
    if not pg.evaluate("FS_OK"): print("FAIL this browser has no folder access, so nothing here was tested"); fails.append("fs")
    ok(r[:2] == ["folder", A.lower()] and r[3] == "folder" and r[2], "her folder is linked at the main address: %s" % r[:4]); ok(r[4] == ["2026-12-20"], "and the day waiting to be written still waits: %s" % r[4]); c.close()
    c = ctx(); pg, r = folder(c, A, "omar@example.com"); ok(r[0] is None and r[3] is None and r[4] == [], "another account gets neither her folder nor the GitHub notebook's: %s" % r); c.close()
    b.close()
srv.shutdown(); shutil.rmtree(site, ignore_errors=True)
print(len(fails), "failures")
