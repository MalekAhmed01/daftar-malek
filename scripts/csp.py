# The Content-Security-Policy of the built pages (#47). wrap.py puts it in every page as a <meta>.
# Only the page's one script (by its hash) and the pinned mammoth file may run, and the page talks only to the places below:
# an HTML hole that slips past esc() can then neither run code nor send the GitHub key or the account's session anywhere.
# A new outside address in src/ has to be added here, or the browser refuses it.
import base64, hashlib, re

MAMMOTH = "https://cdn.jsdelivr.net/npm/mammoth@1.8.0/mammoth.browser.min.js"   # .docx files, loaded on first use (06_markdown_journal.js)
CONNECT = ["'self'",                                   # the «new version» check reads the page itself
           "https://api.github.com",                   # the notebook's data (owner and trial)
           "https://script.google.com", "https://script.googleusercontent.com",   # Calendar, sleep and demo assistant scripts
           "https://generativelanguage.googleapis.com", "https://openrouter.ai"]  # the assistant
SLOT = "'sha256-SCRIPT'"

def template(page):
    """The policy of this page, with a placeholder where the script's hash goes."""
    sb = re.findall(r'const SB_URL="(https?://[A-Za-z0-9.:-]+)/?"', page)   # the friends' beta only
    return "; ".join(["default-src 'none'",
        "script-src %s %s" % (SLOT, MAMMOTH),
        "style-src 'unsafe-inline' https://fonts.googleapis.com",   # the page writes style="..." attributes
        "font-src https://fonts.gstatic.com data:",
        "img-src 'self' data: blob:",
        "connect-src " + " ".join(CONNECT + sb[:1]),
        "frame-src blob:", "object-src blob:",          # a PDF from the library, in the browser's own viewer
        "worker-src 'self'", "manifest-src 'self'",
        "base-uri 'none'", "form-action 'none'"])

def script_hash(page):
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    if len(scripts) != 1: raise SystemExit("csp.py: the page must have exactly one <script>, found %d" % len(scripts))
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(scripts[0].encode("utf8")).digest()).decode()

def rehash(page):
    """A page whose script was changed after the build (the tests do this) gets the new script's hash."""
    new = script_hash(page)
    return re.sub(r"(http-equiv=\"Content-Security-Policy\" content=\"[^\"]*?script-src [^;\"]*?)'sha256-[^']*'", lambda m: m[1] + new, page, count=1)
