"""Smoke check of a built site folder before it is published (used by the deploy and preview workflows).
Serves the folder on localhost with no outside network, opens each page and fails if a page does not load,
throws a script error, lacks its manifest, or does not show its first screen.
  python3 site_smoke.py SITE_DIR            full site: /, /test/, /beta/, /space/
  python3 site_smoke.py SITE_DIR preview    one trial build at /
"""
import sys, threading, http.server, functools
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Quiet, directory=root)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    PAGES = [("/", "github")] if sys.argv[2:] == ["preview"] else [("/", "github"), ("/test/", "github"), ("/beta/", "bt-email")]
    for path, want in PAGES:
        ctx = b.new_context(); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        ctx.route("https://**", lambda r: r.abort())   # no outside network: only the page itself
        r = pg.goto(f"http://127.0.0.1:{port}{path}"); pg.wait_for_timeout(1500)
        man = pg.evaluate("(document.querySelector('link[rel=manifest]')||{}).href||''")
        mr = pg.request.get(man) if man else None
        html = pg.content()
        ok = r.ok and not errs and (want in html) and mr is not None and mr.ok
        bad += not ok
        print(("OK  " if ok else "BAD ") + path, "status", r.status, "errors", errs[:2], "manifest", mr.status if mr else None, "screen-marker", want in html)
        ctx.close()
    # the shared-countdown page, next to each copy: one good link must show its card (the policy blocks a changed script, which shows here)
    for path in ["/c/"] if sys.argv[2:] == ["preview"] else ["/c/", "/test/c/", "/beta/c/"]:
        ctx = b.new_context(); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        r = pg.goto(f"http://127.0.0.1:{port}{path}#eyJ2IjoxLCJ0Ijoic21va2UiLCJkIjoiMjAzMC0wMS0wMSJ9"); pg.wait_for_timeout(300)
        ok = r.ok and not errs and pg.locator("#t").inner_text() == "smoke" and pg.locator("#card").is_visible()
        bad += not ok; print(("OK  " if ok else "BAD ") + path, "status", r.status, "errors", errs[:2]); ctx.close()
    # the shared space: its sign-in shows, under its own policy (a changed script would be blocked and leave «بيفتح…»)
    if sys.argv[2:] != ["preview"]:
        ctx = b.new_context(); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        r = pg.goto(f"http://127.0.0.1:{port}/space/"); pg.wait_for_timeout(500)
        ok = r.ok and not errs and pg.locator("#f-login [name=email]").is_visible()
        bad += not ok; print(("OK  " if ok else "BAD ") + "/space/", "status", r.status, "errors", errs[:2]); ctx.close()
    b.close()
srv.shutdown(); print(bad, "bad"); sys.exit(1 if bad else 0)
