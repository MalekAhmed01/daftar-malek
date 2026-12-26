# Builds the app page from src/ into one HTML fragment (wrap.py makes it a full page). build.sh calls this.
#   python3 build.py OUT          the plain build: no owner-only parts (what the demo and the friends' beta start from)
#   DAFTAR_OWN=1 python3 build.py OUT    Malek's own notebook (the deployed live page): adds the owner-only parts
#   python3 build.py OUT test     the tests' copy of the notebook on GitHub: owner parts, its own title and banner, then patch_stage.py
#                                 (its own browser storage and the "test" data branch). Not published: the trial copy is patch_trial.py's
#
# src/index.html is the page. Three placeholders in it are filled in:
#   @@css/base.css@@, @@css/app.css@@   the two stylesheets in src/css/
#   @@js@@                              every src/js/NN_name.js, joined in name order (01_core.js, 02_meet.js, ...)
# Files named NN_name.owner.js are only joined in the owner and test builds.
# A line can start with a marker; the marker is removed and the line is kept only in some builds:
#   @@owner@@   owner and test builds      @@test@@   test build only      @@notest@@   every build except test
# "@@" anywhere else stops the build (write "@"+"@" in code that really needs it).
# A line that is only @@news@@ (26_news.js) becomes one release per file in changes/: see changes/README.md.
# Owner and test builds also get the sleep script link from appscript/sleep_url.txt (git-ignored; optional).
# DAFTAR_SB_URL and DAFTAR_SB_KEY (optional, together): the Supabase project of the shared clients.
import os, re, sys, json, glob, datetime, subprocess
D = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(D)
S = os.path.join(ROOT, "src")

def fail(msg): sys.exit("build.py: " + msg)
def rd(p):
    with open(p, encoding="utf8") as f: return f.read()

if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "test"):
    fail("usage: build.py OUT [test]  (got: %s)" % " ".join(sys.argv[1:]))
out = sys.argv[1]
# a failed build must not leave the previous page behind for a caller to publish by mistake
if os.path.exists(out): os.remove(out)
test = len(sys.argv) == 3
if os.environ.get("DAFTAR_OWN", "") not in ("", "1"):
    fail("DAFTAR_OWN must be 1 or unset (got %r)" % os.environ["DAFTAR_OWN"])
owner = test or os.environ.get("DAFTAR_OWN") == "1"
MARK = {"@@owner@@": owner, "@@test@@": test, "@@notest@@": not test}
PLACE = re.compile(r"@@(css/(base|app)\.css|js)@@")

def news():
    """The releases of «جديد في دفترك» that changes/*.md announce, as lines of the NEWS list. Every file is checked, also in builds that leave
    it out. One file per change: pull requests that announce something never touch the same line."""
    out_ = []; C = os.path.join(ROOT, "changes")
    # sorted without «.md»: that is the id, and «a-b.md» sorts before «a.md» but «a-b» after «a»
    for name in sorted(os.listdir(C) if os.path.isdir(C) else [], key=lambda n: n.removesuffix(".md")):
        if name == "README.md" or name.startswith("."): continue
        bad = lambda why: fail("changes/%s: %s (see changes/README.md)" % (name, why))
        if not re.fullmatch(r"\d{4}-\d\d-\d\d-[a-z0-9-]{1,60}\.md", name): bad("the name must be YYYY-MM-DD-short-name.md")
        try: day = datetime.date.fromisoformat(name[:10])
        except ValueError: bad("%s is not a day" % name[:10])
        if day < datetime.date(2026, 12, 23): bad("the day must be 2026-12-23 or later: an earlier one sorts before news people have already read")
        text = rd(os.path.join(C, name)); m = re.search(r"^## news(: owner)?\n(.*)\Z", text, re.S | re.M)
        if not m:
            if not re.search(r"^no news: \S", text, re.M): bad("say what is new for users under «## news», or «no news: why»")
            continue
        items = [l for l in m[2].split("\n") if l.strip()]
        if not items or not all(re.match(r"- \S", l) for l in items): bad("under «## news» every line is a sentence that starts with «- »")
        if "@@" in text: bad("no build markers here")
        if m[1] and not owner: continue
        line = ",{id:%s,items:%s}" % (json.dumps(name[:-3]), json.dumps([l[2:].strip() for l in items], ensure_ascii=False, separators=(",", ":")))
        out_.append(line.replace("<", "\\u003c"))   # «<!--» or «</script» in the text must not reach the page's script tag
    return out_

def lines_of(rel):
    """Read src/<rel>, apply the line markers, refuse any other "@@" (named by file:line).
    Only index.html may hold the placeholders."""
    body = rd(os.path.join(S, rel)); kept = []
    for n, line in enumerate(body.split("\n"), 1):
        if line == "@@news@@" and rel.startswith("js"): kept += news(); continue
        m = next((m for m in MARK if line.startswith(m)), None)
        if m:
            if not MARK[m]: continue
            line = line[len(m):]
        if "@@" in (PLACE.sub("", line) if rel == "index.html" else line):
            fail("%s:%d: \"@@\" outside a marker at the start of the line: %s" % (rel, n, line.strip()[:120]))
        kept.append(line)
    return "\n".join(kept)

# the private links used to be in dev/appscript/: a build that finds them only there would silently lose the features that need them
if os.path.isdir(os.path.join(ROOT, "dev", "appscript")) and not os.path.isdir(os.path.join(ROOT, "appscript")):
    fail("dev/appscript/ moved to appscript/ at the top of the repo: move your folder there")

js = ""; used = {}
for f in sorted(glob.glob(os.path.join(S, "js", "*"))):
    name = os.path.basename(f)
    if not re.fullmatch(r"\d\d_[a-z0-9_]+(\.owner)?\.js", name):
        fail("js/%s: script files are named NN_name.js or NN_name.owner.js (two digits)" % name)
    if name[:2] in used: fail("js/%s and js/%s have the same number: the number is the order they run in, so give each its own" % (used[name[:2]], name))
    used[name[:2]] = name
    if name.endswith(".owner.js") and not owner: continue
    body = rd(f)
    if not body.endswith("\n"):
        fail("js/%s: must end with a newline (files are joined as they are)" % name)
    js += lines_of(os.path.join("js", name))
# 02_meet.js ends with a node hook so tests/meet_t.js can require() it; the page never needs it
HOOK = 'if(typeof module!=="undefined")module.exports={parseMeet};\n'
if js.count(HOOK) != 1: fail("expected the meet.js node hook once in src/js, found %d" % js.count(HOOK))
js = js.replace(HOOK, "")

page = lines_of("index.html")
parts = {"@@css/base.css@@": lines_of("css/base.css"), "@@css/app.css@@": lines_of("css/app.css"), "@@js@@": js}
for ph in parts:
    if page.count(ph) != 1: fail("index.html must hold %s exactly once (found %d)" % (ph, page.count(ph)))
page = PLACE.sub(lambda m: parts[m.group(0)], page)   # one pass: inserted text is never searched again

if owner:
    p = os.path.join(ROOT, "appscript", "sleep_url.txt")
    url = rd(p).strip() if os.path.exists(p) else ""
    if page.count('const SL_URL="";') != 1: fail('owner build: expected const SL_URL=""; once in src/js')
    page = page.replace('const SL_URL="";', "const SL_URL=" + json.dumps(url).replace("</", "<\\/") + ";")

# the Supabase project of the shared clients (43_account.js). Without it the page has no shared section
SB = 'const SB_URL="", SB_KEY="",'
sb = [os.environ.get(k, "").strip() for k in ("DAFTAR_SB_URL", "DAFTAR_SB_KEY")]
if any(sb):
    if page.count(SB) != 1: fail("expected %s once in src/js" % SB)
    if not all(sb): fail("DAFTAR_SB_URL and DAFTAR_SB_KEY go together: one of them is empty")
    page = page.replace(SB, "const SB_URL=%s, SB_KEY=%s," % tuple(json.dumps(x).replace("</", "<\\/") for x in (sb[0].rstrip("/"), sb[1])))

if not test:
    with open(out, "w", encoding="utf8") as f: f.write(page)
else:
    tmp = out + ".pre-stage"
    with open(tmp, "w", encoding="utf8") as f: f.write(page)
    try:
        r = subprocess.run([sys.executable, os.path.join(D, "patch_stage.py"), tmp, out], stdout=subprocess.DEVNULL)
    finally:
        os.remove(tmp)
    if r.returncode: fail("patch_stage.py failed")
