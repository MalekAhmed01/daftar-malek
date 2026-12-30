# 24 Dec (#42): the notebook opens with no network, after it was opened once. The worker is src/pwa/sw.js, next to index.html.
# A real local server stands for GitHub Pages (a worker does not run on the faked github.io pages of the other tests):
# "down" hangs up without an answer, "error" answers 503, "busy" 429, "slow" answers after 9 s,
# "cut" hangs up in the middle of the page and "stall" stops there for 9 s.
# 30 Dec (#278): a kept copy opens at once; the new page is fetched behind it and shown on the next open.
# "away" answers 302 to the other copy.
# "main slow" and "main gone": this copy's page comes at once, the main address above it after 9 s, or not at all.
import os
os.environ["PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS"] = "1"   # the worker's own requests (fonts) go to the fakes too
import glob, http.server, json, re, shutil, tempfile, threading, time
from playwright.sync_api import sync_playwright
import fontmock, testclock, testcsp
from gh_mock import FakeGitHub
S = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(S)
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)

testclock.fresh()
site = tempfile.mkdtemp(); base_dir = os.path.join(site, "daftar-malek"); os.makedirs(os.path.join(base_dir, "test"))
page_html = testcsp.serve(open(os.path.join(ROOT, "build", "stage_full.html"), encoding="utf8").read())
open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(page_html)
open(os.path.join(base_dir, "test", "index.html"), "w").write("<!doctype html><title>other copy</title><p id=other>other copy</p>")
for f in glob.glob(os.path.join(ROOT, "src", "pwa", "test", "*")): shutil.copy(f, base_dir)
if os.path.exists(os.path.join(ROOT, "src", "pwa", "sw.js")): shutil.copy(os.path.join(ROOT, "src", "pwa", "sw.js"), base_dir)
if os.path.exists(os.path.join(base_dir, "sw.js")):
    # full-all: nothing can be stored. full-page: only the page does not fit. slow-put: storing takes 700 ms
    open(os.path.join(base_dir, "sw.js"), "a").write("""
const put0 = Cache.prototype.put, open0 = caches.open.bind(caches);
self.addEventListener('message', e => {
  const m = e.data, no = () => Promise.reject(new Error('quota'));
  Cache.prototype.put = m === 'full-all' ? no : m === 'full-page' ? function (k, v) { return k === HOME ? no() : put0.call(this, k, v); }
    : m === 'slow-put' ? function (k, v) { return new Promise(ok => setTimeout(ok, 700)).then(() => put0.call(this, k, v)); } : put0;
  caches.open = m === 'hang-cache' ? () => new Promise(() => {}) : m === 'break-cache' ? () => Promise.reject(new Error('broken')) : open0;
  e.ports[0].postMessage(1);
});
""")

mode = {"v": "up"}
aged = {"days": 0}   # the server answers as if this many days ago
late = []   # one entry for each slow answer not sent yet
asked = []; answered = []   # requests for the page, and those the server is done with
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def date_time_string(self, timestamp=None): return super().date_time_string(time.time() - aged["days"] * 86400 if timestamp is None else timestamp)
    def do_GET(self):
        mine = self.path.split("?")[0] == "/daftar-malek/"
        if mine: asked.append(1)
        try: self.answer()
        finally:
            if mine: answered.append(1)
    def answer(self):
        if mode["v"] == "down": self.close_connection = True; return
        if mode["v"] == "away" and self.path.split("?")[0] == "/daftar-malek/":
            self.send_response(302); self.send_header("Location", "/daftar-malek/test/"); self.send_header("Content-Length", "0"); self.end_headers(); return
        if mode["v"] == "error": self.send_error(503); return
        if mode["v"] == "busy": self.send_error(429); return
        if mode["v"] == "gone": self.send_error(404); return
        if mode["v"] in ("cut", "stall") and self.path.split("?")[0] == "/daftar-malek/":
            body = open(os.path.join(base_dir, "index.html"), "rb").read()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers()
            self.wfile.write(body[:len(body) // 2]); self.wfile.flush()
            if mode["v"] == "stall": time.sleep(9)
            self.close_connection = True; return
        above = self.path.split("?")[0] == "/"
        if above and mode["v"] == "main gone": self.send_error(404); return
        slow = mode["v"] == "slow" or above and mode["v"] == "main slow"
        if slow: late.append(1); time.sleep(9)
        try: super().do_GET()
        except (BrokenPipeError, ConnectionResetError): pass
        finally:
            if slow: late.pop()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: H(*a, directory=site))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://localhost:{srv.server_address[1]}/daftar-malek/"

data = {c: {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(f"{S}/db_live/{c}/*.json")} for c in ["tasks", "notes", "routine", "clients", "focus"]}
gh = FakeGitHub(); gh.seed(data)
data_ok = {"v": True}
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 400, "height": 860}, timezone_id=testclock.TZ)
    testclock.install(ctx, sw=True)
    ctx.route("https://api.github.com/**", lambda r: gh.handle(r) if data_ok["v"] else r.abort())
    fontmock.install(ctx)
    ctx.route("https://fonts.g*.com/**", lambda r: r.fallback() if data_ok["v"] else r.abort())
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    def net(v): mode["v"] = v; data_ok["v"] = v == "up"
    def until(js, t=8000):
        try: pg.wait_for_function(js, timeout=t); return True
        except Exception: return False
    def open_(url=None):
        """Reload (or go to url); False when the browser could not load the page at all."""
        try: pg.goto(url, timeout=20000) if url else pg.reload(timeout=20000); return True
        except Exception as e:
            print("   load failed:", str(e).split("\n")[0])
            for _ in range(30):   # the browser's own error page arrives a moment later, and would interrupt the next load
                if pg.url.startswith("chrome-error:"): break
                pg.wait_for_timeout(100)
            return False
    def nv():
        try: return pg.evaluate("typeof NV_ID==='string'?NV_ID:''")
        except Exception: return ""
    def shows_tasks(): return until("typeof tasks!=='undefined'&&tasks.length>0&&!!document.querySelector('#view .task')")

    pg.goto(BASE); pg.evaluate("localStorage.setItem('gh-cfg',JSON.stringify({repo:'MalekAhmed01/daftar-malek-data',token:'good-token'}))")
    pg.reload(); ok(shows_tasks(), "online: the tasks show")
    ok(until("!!navigator.serviceWorker.controller"), "a worker controls the page after the first visit")
    n_tasks = pg.evaluate("tasks.length"); first = nv()

    net("down")
    ok(open_(), "no network: the page opens")
    ok(shows_tasks() and pg.evaluate("tasks.length") == n_tasks, "no network: the tasks kept on the device show")
    ok(until("(document.querySelector('#sync.err')||{}).textContent?.includes('مش متصل')"), "no network: the notebook says it is not connected")
    got = pg.evaluate("""Promise.all(['manifest.webmanifest','icon-192.png'].map(u=>fetch(u).then(r=>r.status,()=>0)))""")
    ok(got == [200, 200], f"no network: manifest and icon come from the device {got}")

    # a new version on the server: the bar still shows (the check is never answered from the device), and the new page is the one kept
    net("up")
    newer = testcsp.serve(page_html.replace('const NV_ID="%s"' % first, 'const NV_ID="222222222222"'))
    ok(newer != page_html, "test setup: the build id was replaced")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(newer)
    ok(open_(), "back online: reload works")
    ok(nv() == first, "online with a kept copy: it opens, without waiting for the server")
    kept = lambda: pg.evaluate("caches.match(location.origin+'/daftar-malek/').then(r=>r?r.text():'').then(t=>(t.match(/const NV_ID=\"(\\d+)\"/)||[])[1]||'')")
    def kept_is(v):
        for _ in range(60):
            if kept() == v: return True
            pg.wait_for_timeout(250)
        return False
    def publish(v): open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(testcsp.serve(page_html.replace('const NV_ID="%s"' % first, 'const NV_ID="%s"' % v)))
    # the worker's note to ask the network first on the next open
    ask_first = lambda: pg.evaluate("caches.match(location.origin+'/daftar-malek/ask-first').then(r=>!!r)")
    def ask_is(v):
        for _ in range(60):
            if ask_first() == v: return True
            pg.wait_for_timeout(250)
        return False
    size = lambda: pg.evaluate("caches.match(location.origin+'/daftar-malek/').then(r=>r?r.text():'').then(t=>t.length)")
    def say(m): pg.evaluate("m=>new Promise(ok=>{const c=new MessageChannel();c.port1.onmessage=ok;navigator.serviceWorker.controller.postMessage(m,[c.port2])}).then(()=>1)", m)
    def quiet():
        """Every request for the page was answered, and the worker had a moment to do something with it."""
        for _ in range(150):
            if len(asked) == len(answered): break
            pg.wait_for_timeout(100)
        pg.wait_for_timeout(300)
        return len(asked) == len(answered)
    ok(kept_is("222222222222"), "the newest page is fetched behind it and kept")
    ok(open_() and nv() == "222222222222", "and shown on the next open")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(testcsp.serve(page_html.replace('const NV_ID="%s"' % first, 'const NV_ID="333333333333"')))
    say("slow-put"); pg.evaluate("window.nvCheck&&nvCheck(true)")
    ok(until("!!document.querySelector('#newver')"), "a newer page on the server: the «نسخة جديدة» bar shows")
    ok(kept() == "333333333333", "the page the version check saw is the one kept, before «حدّث»"); say("normal")
    ok(open_(), "reload after the bar"); ok(nv() == "333333333333", "reload gets the new version")
    net("down"); ok(open_(), "no network again: opens"); ok(nv() == "333333333333", "and it is the last version seen, not an older one")

    fonts = pg.evaluate("fetch('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;500;600&display=swap',{mode:'no-cors'}).then(()=>true,()=>false)")
    ok(fonts, "no network: the font style sheet comes from the device")
    font = pg.evaluate("fetch('https://fonts.gstatic.com/arabic-500.woff2').then(r=>r.status,()=>0)")
    ok(font == 200, f"no network: a font file comes from the device ({font})")

    # written with no network, the app closed, opened again with network: sent, also in a section no screen opens by itself
    pg.evaluate("""db.collection('tasks').doc('off1').set({title:'من غير نت',area:'work',kind:'',pri:'blue',status:'open',createdAt:Date.now()});
                   db.collection('videoscripts').doc('off2').set({text:'من غير نت'})""")
    pg.wait_for_timeout(1500)
    ok(open_() and until("tasks.some(t=>t.id==='off1')"), "no network: an edit made offline is still there after the app is closed")
    net("up"); ok(open_(), "network back: opens")
    def sent(c, i): return i in gh.load_json(c)
    for _ in range(60):
        if sent("tasks", "off1") and sent("videoscripts", "off2"): break
        pg.wait_for_timeout(250)
    ok(sent("tasks", "off1"), "the task written offline is sent")
    ok(sent("videoscripts", "off2"), "an edit in a section that is not open is sent too")
    ok(until("!db.busy()"), "and nothing is left waiting")
    net("down"); open_()

    net("error"); ok(open_(), "server error: the page loads"); ok(nv() == "333333333333", "server answers 503: the kept notebook opens, not the error page")
    net("slow"); t = time.time(); r = open_(); took = time.time() - t
    ok(r and nv() == "333333333333" and took < 3.5, f"a server that does not answer: the kept notebook opens at once ({took:.1f}s)")

    whole = size()
    for v, what in (("busy", "server answers 429"), ("cut", "the connection drops in the middle of the page"), ("stall", "the page stops arriving half way")):
        net(v); t = time.time(); r = open_(); took = time.time() - t
        ok(r and nv() == "333333333333" and shows_tasks() and took < 3.5, f"{what}: the kept notebook opens at once ({took:.1f}s)")
        ok(quiet() and size() == whole and kept() == "333333333333", f"{what}: what is kept is still the whole notebook")

    net("gone"); ok(open_() and nv() == "333333333333", "a bad publish answers 404: the kept notebook opens, not GitHub's error page")
    ok(quiet() and size() == whole, "a bad publish answers 404: the kept notebook is not replaced")
    # a slow answer that arrives in the end is the page kept for next time.
    # A slow answer reads the file when it wakes, so the ones asked above must be gone before the file changes:
    # one that woke later sent the new page, and the worker had kept it before the reload below.
    for _ in range(150):
        if not late: break
        pg.wait_for_timeout(100)
    ok(not late, "test setup: no slow answer from the steps above is still on its way")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(testcsp.serve(page_html.replace('const NV_ID="%s"' % first, 'const NV_ID="444444444444"')))
    net("slow"); open_(); ok(nv() == "333333333333", "slow server: the kept page opens")
    for _ in range(60):
        if kept() == "444444444444": break
        pg.wait_for_timeout(250)
    ok(kept() == "444444444444", "and the new page that came late is kept"); net("down"); open_(); ok(nv() == "444444444444", "and shown next time")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(testcsp.serve(page_html.replace('const NV_ID="%s"' % first, 'const NV_ID="333333333333"'))); net("up"); open_()

    # the address becomes a page that only sends to another one (#45): what is kept stays the notebook
    was = open(os.path.join(base_dir, "index.html"), encoding="utf8").read()
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write('<!doctype html><meta charset="utf-8"><meta name="daftar-moved" content="1"><title>moved</title><p>moved</p>')
    pg.evaluate("nvCheck(true)"); ok(ask_is(True) and kept() == "333333333333", "a version check that sees a moved page does not keep it")
    open_(); pg.wait_for_timeout(700); ok(pg.locator("#view").count() == 0 and kept() == "333333333333", "opening it shows the moved page, and the kept one is still the notebook")
    for v, what in (("main slow", "a weak line: the moved page is small and comes at once, the page it sends to does not"), ("main gone", "the page it sends to is not there")):
        net(v); t = time.time(); open_(); took = time.time() - t; ok(nv() == "333333333333" and took < 8, f"{what}: the notebook that is kept opens ({took:.1f}s)")
    net("down"); open_(); ok(nv() == "333333333333", "no network: the notebook opens")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(was); net("up"); open_()

    # a moved page first seen by opening the notebook, not by the version check
    ok(ask_is(False), "the notebook is back at the address: the worker forgets that it moved")
    net("slow"); t = time.time(); open_(); took = time.time() - t; ok(nv() == "333333333333" and took < 3.5, f"and the kept notebook opens at once again ({took:.1f}s)")
    quiet(); net("up")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write('<!doctype html><meta charset="utf-8"><meta name="daftar-moved" content="1"><title>moved</title><p>moved</p>')
    open_(); ok(nv() == "333333333333", "a move not seen yet: the kept notebook opens")
    ok(ask_is(True), "the move is noted"); open_(); ok(pg.locator("#view").count() == 0, "and the next open goes to the moved page")
    open(os.path.join(base_dir, "index.html"), "w", encoding="utf8").write(was); open_(); ask_is(False)

    # the server sends the address to another one by a redirect (a new domain)
    net("away"); open_(); ok(nv() == "333333333333", "a redirect not seen yet: the kept notebook opens")
    ok(ask_is(True), "the redirect is noted"); open_(); ok(pg.url.split("#")[0] == BASE + "test/", "and the next open follows it: " + pg.url)
    net("down"); ok(open_(BASE) and nv() == "333333333333", "a redirect, then no network: the kept notebook opens")
    net("up"); open_(); ok(ask_is(False) and nv() == "333333333333", "the redirect is gone: the notebook opens as before")

    # no room to keep the new page: the old copy must not be shown for good, and must not be lost
    say("full-all"); publish("555555555555")
    pg.evaluate("nvCheck(true)"); ok(until("!!document.querySelector('#newver')"), "no room for anything: the new version is still announced")
    ok(open_() and nv() == "555555555555", "no room for anything: the reload gets the new version, not the old copy again")
    say("full-page"); open_(); ok(ask_is(True), "no room for the page: the worker notes to ask the network first")
    ok(open_() and nv() == "555555555555", "no room for the page: the next open gets the new version")
    net("down"); ok(open_() and nv() == "333333333333", "no room, then no network: the older notebook still opens")
    net("up"); say("normal"); open_(); ok(kept_is("555555555555") and ask_is(False), "room again: the new page is kept")
    publish("333333333333"); open_(); ok(kept_is("333333333333"), "test setup: back to the page of before"); open_()

    # a device that was not opened for weeks: its page can be many versions old, so the network is asked first
    for days, at_once in ((6, True), (8, False)):
        aged["days"] = days; publish("333333333333"); open_(); quiet(); aged["days"] = 0; publish("666666666666")
        open_(); ok(nv() == ("333333333333" if at_once else "666666666666"), f"kept {days} days ago: " + ("it opens at once" if at_once else "the new page opens"))
        quiet(); aged["days"] = days; publish("333333333333"); open_(); quiet(); open_(); quiet(); aged["days"] = 0
        if not at_once:
            net("slow"); t = time.time(); open_(); took = time.time() - t; ok(nv() == "333333333333" and 3 < took < 8, f"kept 8 days ago, a slow line: the kept page after 4 s ({took:.1f}s)"); quiet()
            for _ in range(150):
                if not late: break
                pg.wait_for_timeout(100)
            aged["days"] = 8; net("up"); open_(); quiet(); open_(); quiet(); net("down"); t = time.time(); open_(); took = time.time() - t
            ok(nv() == "333333333333" and took < 3.5, f"kept 8 days ago, no network: the kept page at once ({took:.1f}s)"); aged["days"] = 0; net("up")
    publish("333333333333"); open_(); quiet(); open_(); ok(nv() == "333333333333", "test setup: back to the page of before")

    # two tabs with no network: one edits a section the other never opened, and is closed; the network comes back
    net("down"); two = ctx.new_page(); two.goto(BASE); two.wait_for_function("typeof db!=='undefined'&&db&&db.files.tasks"); pg.wait_for_timeout(5500)
    two.evaluate("db.collection('videoscripts').doc('tab2').set({text:'من تاب تاني'})"); two.wait_for_timeout(300); two.close(); net("up"); pg.evaluate("dispatchEvent(new Event('online'))")
    for _ in range(50):
        if "tab2" in gh.load_json("videoscripts"): break
        pg.wait_for_timeout(250)
    ok("tab2" in gh.load_json("videoscripts"), "an edit from a tab that was closed is sent by the one still open")

    # the other copies under the same folder (/test/, /beta/, previews) are left alone
    net("up"); ok(open_(BASE + "test/") and pg.locator("#other").count() == 1, "another copy in a sub-folder loads from the server")
    keys = pg.evaluate("caches.keys().then(ks=>Promise.all(ks.map(k=>caches.open(k).then(c=>c.keys()).then(rs=>rs.map(r=>r.url))))).then(a=>a.flat())")
    ok(bool(keys) and not any("/daftar-malek/test/" in k for k in keys), "nothing of the other copy is kept")
    ok(not any("api.github.com" in k for k in keys), "no data answers are kept by the worker")
    net("down"); ok(not open_(BASE + "test/"), "no network: the root worker does not show its notebook in the other copy's place")

    net("up"); open_(BASE)
    say("break-cache")
    ok(open_() and nv() == "333333333333", "the browser's cache storage fails: the page still comes from the server")

    say("hang-cache"); t = time.time(); r = open_(); took = time.time() - t
    ok(r and nv() == "333333333333" and took < 7, f"the browser's cache storage never answers: the page still opens ({took:.1f}s)")
    # the off switch: published as sw.js, it takes itself and what it kept off the device
    c2 = b.new_context(); fontmock.install(c2); q = c2.new_page(); q.goto(BASE); q.wait_for_function("!!navigator.serviceWorker.controller"); q.evaluate("caches.open('daftar-offline:/daftar-malek/test/').then(()=>1)")
    had = q.evaluate("caches.keys()"); shutil.copy(os.path.join(ROOT, "src", "pwa", "sw-off.js"), os.path.join(base_dir, "sw.js")); q.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update()).then(()=>1)")
    for _ in range(50):
        if q.evaluate("caches.keys()") == ["daftar-offline:/daftar-malek/test/"]: break
        q.wait_for_timeout(200)
    ok(len(had) == 2 and q.evaluate("caches.keys()") == ["daftar-offline:/daftar-malek/test/"], "sw-off.js: what the worker kept is gone, another copy's is left: %s" % q.evaluate("caches.keys()"))
    c2.set_offline(True); 
    try: q.reload(timeout=8000); opened = True
    except Exception: opened = False
    ok(not opened, "and the worker does not answer any more"); c2.close()
    ok("/pr-preview/" in open(os.path.join(ROOT, "src", "js", "37_offline.js"), encoding="utf8").read(), "a preview registers no worker")
    ok('serviceWorker.register("sw.js")' in open(os.path.join(ROOT, "build", "beta_full.html"), encoding="utf8").read(), "the beta copy registers the worker too")
    ok(errs == [], "no script errors " + str(errs))
    b.close()
srv.shutdown(); shutil.rmtree(site, ignore_errors=True)
print(len(fails), "failures")
