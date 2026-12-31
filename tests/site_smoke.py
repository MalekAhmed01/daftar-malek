"""Smoke check of a built site folder before it is published (used by the deploy and preview workflows).
Serves the folder on localhost with no outside network, opens each page and fails if a page does not load,
throws a script error, lacks its manifest or offline worker (sw.js), or does not show its first screen. A trial copy also fails when it asks any server for something.
  python3 site_smoke.py SITE_DIR            full site: /, /old/, /test/, and /beta/ and /demo/, which only send to /
  python3 site_smoke.py SITE_DIR preview    the trial copy at /
"""
import os, sys, threading, http.server, functools
from playwright.sync_api import sync_playwright
root = sys.argv[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
H = functools.partial(Quiet, directory=root)
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
bad = 0
# .nojekyll belongs at the root of the published branch only. In a preview's folder it stayed behind after the preview was removed (#50)
if os.path.exists(os.path.join(root, ".nojekyll")) == (sys.argv[2:] == ["preview"]): bad += 1; print("BAD .nojekyll: a full site has it, a preview does not")
with sync_playwright() as p:
    b = p.chromium.launch()
    # what each first screen shows: the sign-in, the GitHub key, and the examples of a trial copy
    PAGES = [("/", ".task")] if sys.argv[2:] == ["preview"] else [("/", "#bt-email"), ("/old/", "#gh-form"), ("/test/", ".task")]
    for path, want in PAGES:
        ctx = b.new_context(); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        # a script the policy refuses is no «pageerror»
        pg.on("console", lambda m: errs.append(m.text[:200]) if "Content Security Policy" in m.text and "script" in m.text.lower() else None)
        asked = []; ctx.route("https://**", lambda r: (asked.append(r.request.url), r.abort()))   # no outside network: only the page itself
        r = pg.goto(f"http://127.0.0.1:{port}{path}"); pg.wait_for_timeout(1500)
        man = pg.evaluate("(document.querySelector('link[rel=manifest]')||{}).href||''")
        mr = pg.request.get(man) if man else None
        shown = pg.locator(want).count() > 0
        if want == ".task": errs += ["asked " + u for u in asked if not u.startswith("https://fonts.googleapis.com/")]
        sw = pg.request.get(f"http://127.0.0.1:{port}{path}sw.js")   # without it this copy does not open offline (#42)
        lib = pg.request.get(f"http://127.0.0.1:{port}{path}vendor/pdfjs-6.5.438/pdf.min.mjs")
        ed = pg.request.get(f"http://127.0.0.1:{port}{path}vendor/codemirror-6.44.3/codemirror.min.mjs")
        ok = r.ok and lib.ok and ed.ok and not errs and shown and mr is not None and mr.ok and sw.ok
        bad += not ok
        print(("OK  " if ok else "BAD ") + path, "status", r.status, "errors", errs[:2], "manifest", mr.status if mr else None, "sw.js", sw.status, "first screen", shown)
        ctx.close()
    # the shared-countdown page, next to each copy: one good link must show its card (the policy blocks a changed script, which shows here)
    for path in ["/c/"] if sys.argv[2:] == ["preview"] else ["/c/", "/old/c/", "/test/c/", "/beta/c/"]:
        ctx = b.new_context(); pg = ctx.new_page(); errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        r = pg.goto(f"http://127.0.0.1:{port}{path}#eyJ2IjoxLCJ0Ijoic21va2UiLCJkIjoiMjAzMC0wMS0wMSJ9"); pg.wait_for_timeout(300)
        ok = r.ok and not errs and pg.locator("#t").inner_text() == "smoke" and pg.locator("#card").is_visible()
        bad += not ok; print(("OK  " if ok else "BAD ") + path, "status", r.status, "errors", errs[:2]); ctx.close()
    for path in [] if sys.argv[2:] == ["preview"] else ["/beta/", "/demo/"]:
        ctx = b.new_context(); ctx.route("https://**", lambda r: r.abort()); pg = ctx.new_page(); pg.goto(f"http://127.0.0.1:{port}{path}"); pg.wait_for_timeout(1500)
        ok = pg.url.split("#")[0] == f"http://127.0.0.1:{port}/" and "bt-email" in pg.content()
        bad += not ok; print(("OK  " if ok else "BAD ") + path, "goes to", pg.url); ctx.close()
    b.close()
srv.shutdown(); print(bad, "bad"); sys.exit(1 if bad else 0)
