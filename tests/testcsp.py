# The tests serve the built pages under their real Content-Security-Policy (scripts/csp.py, #47), with three changes made here, in the one place
# every test's page goes through (Route.fulfill; testclock imports this, and every test imports testclock):
#   * the script's hash is computed again, because several tests change the script (a fake Apps Script link, a fixed news list)
#   * 'unsafe-eval' is added, because Playwright's wait_for_function needs it
#   * the two font hosts are added to connect-src: axe reads the stylesheets with XHR, and t_offline asks for a font with fetch
# Everything else (which scripts and places are allowed) is what people get. t_csp sets strict=True to run the page with no eval.
# What the browser refuses is noticed on every page a test opens, whatever harness made it (new_page), and fails the test when it ends.
# A test that provokes refusals sets pg.csp_expected = True first.
import atexit, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import csp
from playwright.sync_api import BrowserContext, Route
strict = False
refused = []   # what the browser refused in this test and nobody expected
_new_page = BrowserContext.new_page
def new_page(self, *args, **kw):
    pg = _new_page(self, *args, **kw); pg.csp_expected = False
    pg.on("console", lambda m: refused.append(m.text[:300]) if "Content Security Policy" in m.text and not pg.csp_expected else None)
    return pg
BrowserContext.new_page = new_page
@atexit.register
def told():   # a FAIL line fails the test (run_one.sh), also after its own «0 failures»
    if refused: print("FAIL the page's policy refused something (scripts/csp.py): %s" % refused[:3], flush=True)
_fulfill = Route.fulfill
def serve(html):
    """The page as a test serves it. For a test with its own web server; pages served through a route come here by themselves."""
    # strict: exactly the published bytes. The shared-countdown page keeps its own policy and hash (build_share.py), so its tests check them
    if strict or 'name="share-version"' in html or 'http-equiv="Content-Security-Policy" content="default-src' not in html or "<script>" not in html: return html
    html = csp.rehash(html).replace("script-src ", "script-src 'unsafe-eval' ", 1).replace("connect-src ", "connect-src https://fonts.googleapis.com https://fonts.gstatic.com ", 1)
    return html
def fulfill(self, *args, **kw):
    if isinstance(kw.get("body"), str): kw["body"] = serve(kw["body"])
    return _fulfill(self, *args, **kw)
Route.fulfill = fulfill
