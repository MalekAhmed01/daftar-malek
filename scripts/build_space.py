"""Builds the shared-space page (#115): one self-contained file that does not know its own address, so it can move (docs/development.md, Shared space).
  python3 scripts/build_space.py OUT.html  DAFTAR_SB_URL and DAFTAR_SB_KEY name the Supabase project, as in patch_beta.py
Joins src/space/index.html, space.css, space.js and the font. @@session@@ is the sign-in code of the friends' beta (patch_beta.py, between
«share:start» and «share:end»), so token handling lives in one place. The page's policy (CSP) allows its own script and style by hash,
and one address to talk to. IBM Plex Sans Arabic is under the SIL Open Font License (src/space/fonts/OFL.txt).
"""
import base64, hashlib, json, os, re, sys
from urllib.parse import urlsplit
here = os.path.dirname(os.path.abspath(__file__)); page_dir = os.path.join(here, "../src/space")
read = lambda p: open(os.path.join(here, p), encoding="utf8").read()
url = os.environ.get("DAFTAR_SB_URL", "https://example-project.supabase.co").rstrip("/")
key = os.environ.get("DAFTAR_SB_KEY", "sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS")   # publishable: row level security protects the data
parts = urlsplit(url)
assert parts.scheme in ("https", "http") and url == f"{parts.scheme}://{parts.netloc}" and re.fullmatch(r"[A-Za-z0-9.:-]+", parts.netloc), "build_space: DAFTAR_SB_URL must be a plain address"
assert parts.scheme == "https" or parts.hostname in ("localhost", "127.0.0.1"), "build_space: DAFTAR_SB_URL must be https"

def put(text, mark, value):
    assert text.count(mark) == 1, f"build_space: {mark} must be there once"
    return text.replace(mark, value)
session = re.findall(r"/\* share:start [^\n]*\*/\n(.*?)/\* share:end \*/", read("patch_beta.py"), re.S)
assert session, "build_space: share:start/share:end not found in patch_beta.py"

RANGE = {"arabic": "U+0600-06FF,U+0750-077F,U+0870-08FF,U+200C-200E,U+2010-2011,U+FB50-FDFF,U+FE70-FEFC", "latin": "U+0000-00FF,U+2000-200B,U+2012-206F,U+20AC,U+2122,U+2212"}
def font(script, weight):
    data = base64.b64encode(open(os.path.join(here, f"{page_dir}/fonts/{script}-{weight}.woff2"), "rb").read()).decode()
    return f'@font-face{{font-family:"IBM Plex Sans Arabic";font-weight:{weight};src:url(data:font/woff2;base64,{data}) format("woff2");unicode-range:{RANGE[script]}}}'
css = "\n" + "\n".join(font(s, w) for w in (400, 500, 600) for s in RANGE) + "\n" + read("../src/space/space.css")
js = put(put(put(read("../src/space/space.js"), "@@url@@", json.dumps(url)), "@@key@@", json.dumps(key)), "@@session@@", "".join(session).strip())
assert "</script" not in js.lower() and "</style" not in css.lower(), "build_space: a closing tag inside the script or the style"
sha = lambda t: "sha256-" + base64.b64encode(hashlib.sha256(t.encode()).digest()).decode()
page = read("../src/space/index.html")
for mark, value in [("@@js-hash@@", sha(js)), ("@@css-hash@@", sha(css)), ("@@api@@", url), ("@@css@@", css), ("@@js@@", js)]: page = put(page, mark, value)
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], "w", encoding="utf8").write(page)
