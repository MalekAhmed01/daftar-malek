# 25 Dec 2026 (#45): a device that already has /beta/ open, or kept for no network, when /beta/ becomes src/pwa/moved.html. The open tab is told that there is
# a new version, and what is kept stays the notebook: the main address has not been opened on that device yet, so with no network the moved page leads nowhere.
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
    # a device whose old worker kept the notebook, from before the worker noted a move: the next worker must note it when it is installed
    ASK = "caches.match('%sbeta/ask-first').then(r=>!!r)" % MAIN
    pg.evaluate("caches.keys().then(ks=>Promise.all(ks.map(k=>caches.open(k).then(c=>c.delete('%sbeta/ask-first'))))).then(()=>1)" % MAIN)
    ok(not pg.evaluate(ASK), "setup: no note of the move"); open(os.path.join(beta, "sw.js"), "a").write("\n// the next worker\n")
    pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update()).then(()=>1)")
    for _ in range(40):
        if pg.evaluate(ASK): break
        pg.wait_for_timeout(200)
    ok(pg.evaluate(ASK) and pg.evaluate(KEPT), "a new worker on a moved address notes the move, and leaves the notebook kept")
    down["v"] = True; two = c.new_page(); two.goto(MAIN + "beta/"); ok(two.url.split("#")[0] == MAIN + "beta/" and two.locator("#bt-email").count() == 1, "no network: /beta/ still opens the notebook: " + two.url); two.close()
    down["v"] = False; pg.reload(); pg.wait_for_timeout(1000); ok(pg.url.split("#")[0] == MAIN, "with network it goes to the main address: " + pg.url)
    pg.goto(MAIN + "beta/"); pg.wait_for_timeout(1000); down["v"] = True; two = c.new_page(); two.goto(MAIN); ok(two.locator("#bt-email").count() == 1, "and from then on the main address opens with no network"); c.close(); down["v"] = False

    b.close()
srv.shutdown(); shutil.rmtree(site, ignore_errors=True)
print(len(fails), "failures")
