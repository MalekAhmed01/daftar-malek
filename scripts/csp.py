# The Content-Security-Policy of the built pages (#47). wrap.py puts it in every page as a <meta>.
# Only the page's one script (by its hash) and the pinned mammoth file may run, and the page talks only to the places below:
# an HTML hole that slips past esc() can then neither run a script nor make a background request elsewhere with the GitHub key or the
# account's session. (A <meta> policy does not stop a link or a redirect from leaving the page.)
# A new outside address in src/ has to be added here, or the browser refuses it.
import base64, hashlib, json, re
from urllib.parse import urlsplit

MAMMOTH = "https://cdn.jsdelivr.net/npm/mammoth@1.8.0/mammoth.browser.min.js"   # .docx files, loaded on first use (06_markdown_journal.js)
VENDOR = "https://malekahmed01.github.io/daftar-malek/"   # pdf.js and CodeMirror, files next to each copy and preview (src/vendor/, 40_book_reader.js, 47_md_editor.js)
APPS = ["https://script.google.com", "https://script.googleusercontent.com"]   # Calendar, sleep and demo assistant scripts (the answer comes from the second)
CONNECT = ["'self'",                                   # the «new version» check reads the page itself
           "https://api.github.com",                   # the notebook's data (owner and trial)
           *APPS,
           "https://www.youtube.com",                  # a video's title (50_watch.js)
           "https://open.spotify.com",                 # a Spotify link's title and picture
           "https://generativelanguage.googleapis.com", "https://openrouter.ai"]  # the assistant
SLOT = "'sha256-SCRIPT'"
# links that come from a private file or a secret at build time (build.py, patch_demo.py): a host the policy does not list would be refused
SCRIPT_LINKS = {"SL_URL": "APPSCRIPT_SLEEP_URL (appscript/sleep_url.txt)", "DEMO_AI_URL": "APPSCRIPT_DEMO_URL (appscript/demo_url.txt)"}

def value(page, name):
    """The string a build step wrote as `const NAME="..."`, or None."""
    m = re.search(r'const %s=("(?:[^"\\\n]|\\.)*")' % name, page)
    return json.loads(m[1]).strip() if m else None

def supabase(page):
    """The project of the beta and of the shared clients. The address is typed into a secret by hand, and the page adds /auth/v1/... to it: with anything but the plain
    address the site would be published and nobody could sign in."""
    url = value(page, "SB_URL")
    if not url: return []   # a page without the shared clients (build.py)
    u = urlsplit(url)
    if url.rstrip("/").lower() != ("%s://%s" % (u.scheme, u.netloc)).lower() or not re.fullmatch(r"[A-Za-z0-9._:-]+", u.netloc) \
            or not (u.scheme == "https" or (u.scheme == "http" and u.hostname in ("localhost", "127.0.0.1"))):
        raise SystemExit("csp.py: DAFTAR_SB_URL must be the project's address alone, like https://name.supabase.co")
    return ["%s://%s" % (u.scheme, u.netloc)]

def template(page):
    """The policy of this page, with a placeholder where the script's hash goes."""
    for name, secret in SCRIPT_LINKS.items():
        url = value(page, name)
        if url and not any(url.startswith(h + "/") for h in APPS):
            raise SystemExit("csp.py: %s must start with https://script.google.com/" % secret)
    return "; ".join(["default-src 'none'",
        "script-src %s %s %s" % (SLOT, MAMMOTH, VENDOR),
        "style-src 'unsafe-inline' https://fonts.googleapis.com",   # the page writes style="..." attributes
        "font-src https://fonts.gstatic.com data:",
        "img-src 'self' data: blob: https://i.ytimg.com https://i.scdn.co https://mosaic.scdn.co https://*.spotifycdn.com",   # the watch page's pictures (50_watch.js)
        "connect-src " + " ".join(CONNECT + supabase(page)),
        "frame-src blob: https://www.youtube-nocookie.com https://open.spotify.com",   # the players (52_player.js)
        "object-src blob:",          # a PDF from the library, in the browser's own viewer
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
