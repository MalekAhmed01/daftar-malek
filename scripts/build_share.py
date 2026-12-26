"""Builds the shared-countdown page (published as c/ next to every copy of the notebook).
  python3 scripts/build_share.py OUT.html [trial]     trial: the one next to a trial copy, whose pictures are under its own name (patch_trial.py)
The date code and the backgrounds come from the notebook's own source, so the two pages cannot drift apart:
  @@shared@@       src/js/29_countdown.js, between «share:start» and «share:end»
  @@backgrounds@@  src/css/app.css, between «share:start» and «share:end»: the pen colours and the small posters
  @@font@@         src/share/readex-pro.woff2, inside the page so it loads nothing: Readex Pro (SIL Open Font License 1.1,
                   github.com/ThomasJockin/readexpro), cut down to Arabic, basic Latin and digits with pyftsubset
  @@version@@      a hash of everything else in the page: an open page compares it to see that there is a new one
  @@hash@@         the hash of the page's one script, for its Content-Security-Policy
"""
import base64, hashlib, os, re, sys
src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
read = lambda p: open(os.path.join(src, p), encoding="utf8").read()
page = read("share/countdown.html")
shared = re.findall(r"/\* share:start \*/\n(.*?)/\* share:end \*/", read("js/29_countdown.js"), re.S)
assert len(shared) == 1, "build_share: share:start/share:end not found once in 29_countdown.js"
backgrounds = re.findall(r"/\* share:start \*/\n(.*?)/\* share:end \*/", read("css/app.css"), re.S)
assert len(backgrounds) == 1, "build_share: share:start/share:end not found once in app.css"
def put(page, mark, text):
    assert page.count(mark) == 1, f"build_share: {mark} must be there once"
    return page.replace(mark, text)
code = shared[0].strip()
if sys.argv[2:] == ["trial"]:
    assert code.count('"daftar-cdn"') == 1, "build_share: the store of the pictures must be named once"
    code = code.replace('"daftar-cdn"', '"trial:"+new URL("../",location.href).pathname+":daftar-cdn"')
page = put(page, "@@shared@@", code)
font = base64.b64encode(open(os.path.join(src, "share/readex-pro.woff2"), "rb").read()).decode()
page = put(page, "@@font@@", "data:font/woff2;base64," + font)
page = put(page, "@@backgrounds@@", backgrounds[0].strip())
script = re.findall(r"<script>(.*?)</script>", page, re.S)
assert len(script) == 1, "build_share: the page must have exactly one script"
page = put(page, "@@hash@@", "sha256-" + base64.b64encode(hashlib.sha256(script[0].encode()).digest()).decode())
page = put(page, "@@version@@", hashlib.sha256(page.encode()).hexdigest()[:12])
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], "w", encoding="utf8").write(page)
