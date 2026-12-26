# 25 Dec 2026 (#45): one address for everyone. / is the accounts page, /beta/ and /demo/ only send there (with what follows # and ?, which a sign-in
# or a shared link needs), and the notebook that keeps its data in GitHub stays at /old/ until the owner's data has been checked in the account.
import testclock, fontmock  # fixed 12:00 Cairo clock
import os, re, shutil, subprocess, sys, tempfile
from playwright.sync_api import sync_playwright
S = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(S)
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)

# build_site.sh writes into build/ with fixed names, and the other tests read build/: so it runs in a copy
tmp = tempfile.mkdtemp(); out = os.path.join(tmp, "site")
for d in ("src", "scripts", "changes"): shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, "repo", d))
# with a project (invented), as the deploy has it: without one, a build step that breaks on it would only be seen on the day it is published
env = {**{k: v for k, v in os.environ.items() if k != "DAFTAR_OWN"}, "DAFTAR_SB_URL": "https://inventedproject.supabase.co", "DAFTAR_SB_KEY": "sb_publishable_INVENTED"}
r = subprocess.run(["sh", os.path.join(tmp, "repo/scripts/build_site.sh"), out], capture_output=True, text=True, env=env)
ok(r.returncode == 0, "the site builds " + r.stderr[-300:])
def read(p):
    try: return open(os.path.join(out, p), encoding="utf8").read()
    except OSError: return ""
has = lambda p: os.path.exists(os.path.join(out, p))
ok("bt-email" in read("index.html") and "class SupabaseDB" in read("index.html"), "/ is the accounts page")
ok("class GitHubDB" in read("old/index.html") and "class SupabaseDB" not in read("old/index.html"), "/old/ is the notebook that keeps its data in GitHub")
ok('TRIAL="trial:"' in read("test/index.html") and "class SupabaseDB" in read("test/index.html"), "/test/ is the accounts page with its rows in the browser (t_trial)")
ok('"trial:"' in read("test/c/index.html") and '"trial:"' not in read("index.html") + read("old/index.html") + read("c/index.html"), "and nothing else is, but the countdown page beside it")
ok([p for p in ("", "old/", "test/") if "inventedproject.supabase.co" in read(p + "index.html")] == [""], "only / has the accounts' project: the shared clients of /old/ would be a second place to sign in")
tool = re.search(r'PAGE_URL = "https://malekahmed01.github.io/daftar-malek/([^"]*)"', open(os.path.join(ROOT, "scripts/daftar_tasks.py"), encoding="utf8").read()).group(1)
ok("sb_publishable_INVENTED" in read(tool + "index.html"), "the Mac's task tool reads the server's address from a page that has it: /" + tool)
for p in ("", "old/", "test/"): ok(has(p + "sw.js") and has(p + "manifest.webmanifest") and has(p + "c/index.html"), "/%s has its worker, manifest and shared countdown" % p)
ok(has("beta/c/index.html"), "countdown links shared from /beta/ still open")
ok(has("beta/sw.js"), "/beta/ keeps a worker, so the one already on people's devices is not left alone")

# the site's real address, every request answered from the build: the page's policy lets the editor's file load from there alone
SITE = "https://malekahmed01.github.io/daftar-malek/"
def serve(route):
    p = route.request.url.split("?")[0].split("#")[0][len(SITE):]
    f = os.path.join(out, p + "index.html" if p == "" or p.endswith("/") else p)
    if not os.path.isfile(f): return route.fulfill(status=404, body="")
    route.fulfill(status=200, content_type="text/html; charset=utf-8" if f.endswith(".html") else "text/javascript" if f.endswith((".js", ".mjs")) else "application/octet-stream", body=open(f, "rb").read())
with sync_playwright() as p:
    b = p.chromium.launch()
    def ctx(**k):
        c = b.new_context(timezone_id=testclock.TZ, **k); fontmock.install(c); c.route("https://*.supabase.co/**", lambda r: r.abort()); c.route(SITE + "**", serve); return c
    for old in ("beta/", "demo/"):
        c = ctx(); pg = c.new_page(); errs = []
        pg.on("console", lambda m: errs.append(m.text[:200]) if "Content Security Policy" in m.text else None)
        pg.goto(SITE + "test/"); before = pg.evaluate("history.length")
        pg.goto(SITE + old + "?a=1#/notes"); pg.wait_for_timeout(1200)
        ok(pg.url == SITE + "?a=1#/notes", "/%s goes to / with what follows it: %s" % (old, pg.url))
        ok(pg.locator("#bt-email").count() == 1 and not errs, "and the sign-in shows %s" % errs[:2])
        ok(pg.evaluate("history.length") == before + 1, "Back does not fall into the old address again")
        c.close()
        c = ctx(java_script_enabled=False); pg = c.new_page(); pg.goto(SITE + old); pg.wait_for_timeout(1200)
        ok(pg.url == SITE, "/%s goes there without scripts too: %s" % (old, pg.url)); c.close()
    # the sign-in and the unsent edits of someone who used /beta/ are in this browser under these names: another name signs everybody out
    for n in ('SB_SESS="daftar-beta-session"', '"sbdb:"+uid+":pending"', 'const k=x=>"beta:"+x'): ok(n in read("index.html"), "still the same name in the browser's storage: " + n)
    b.close()
shutil.rmtree(tmp, ignore_errors=True)
print(len(fails), "failures")
