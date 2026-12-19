# Builds the app page from dev/src/ into one HTML fragment (wrap.py makes it a full page). build.sh calls this.
#   python3 build.py OUT          the plain build: no owner-only parts (what the demo and the friends' beta start from)
#   DAFTAR_OWN=1 python3 build.py OUT    Malek's own notebook (the deployed live page): adds the owner-only parts
#   python3 build.py OUT test     the trial copy: owner parts, the trial title and banner, then patch_stage.py
#                                 (its own browser storage and the "test" data branch)
#
# src/index.html is the page. Three placeholders in it are filled in:
#   @@css/base.css@@, @@css/app.css@@   the two stylesheets in src/css/
#   @@js@@                              every src/js/NN_name.js, joined in name order (01_core.js, 02_meet.js, ...)
# Files named NN_name.owner.js are only joined in the owner and trial builds.
# A line can start with a marker; the marker is removed and the line is kept only in some builds:
#   @@owner@@   owner and trial builds      @@test@@   trial build only      @@notest@@   every build except trial
# "@@" anywhere else stops the build (write "@"+"@" in code that really needs it).
# Owner and trial builds also get the sleep script link from appscript/sleep_url.txt (git-ignored; optional).
import os, re, sys, json, glob, subprocess
D = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(D, "src")

def fail(msg): sys.exit("build.py: " + msg)
def rd(p):
    with open(p, encoding="utf8") as f: return f.read()

if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "test"):
    fail("usage: build.py OUT [test]  (got: %s)" % " ".join(sys.argv[1:]))
out = sys.argv[1]
test = len(sys.argv) == 3
owner = test or os.environ.get("DAFTAR_OWN") == "1"
MARK = {"@@owner@@": owner, "@@test@@": test, "@@notest@@": not test}
PLACE = re.compile(r"@@(css/(base|app)\.css|js)@@")

def lines_of(path, body):
    """Apply the line markers to one source file; refuse any other "@@" (named by file:line)."""
    rel = os.path.relpath(path, S); kept = []
    for n, line in enumerate(body.split("\n"), 1):
        m = next((m for m in MARK if line.startswith(m)), None)
        if m:
            if not MARK[m]: continue
            line = line[len(m):]
        if "@@" in PLACE.sub("", line):
            fail("%s:%d: \"@@\" outside a marker at the start of the line: %s" % (rel, n, line.strip()[:120]))
        kept.append(line)
    return "\n".join(kept)

js = ""
for f in sorted(glob.glob(os.path.join(S, "js", "*"))):
    name = os.path.basename(f)
    if not re.fullmatch(r"\d\d_[a-z0-9_]+(\.owner)?\.js", name):
        fail("js/%s: script files are named NN_name.js or NN_name.owner.js (two digits)" % name)
    if name.endswith(".owner.js") and not owner: continue
    body = rd(f)
    if not body.endswith("\n"):
        fail("js/%s: must end with a newline (files are joined as they are)" % name)
    js += lines_of(f, body)
# 02_meet.js ends with a node hook so tests/meet_t.js can require() it; the page never needs it
HOOK = 'if(typeof module!=="undefined")module.exports={parseMeet};\n'
if js.count(HOOK) != 1: fail("expected the meet.js node hook once in src/js, found %d" % js.count(HOOK))
js = js.replace(HOOK, "")

page = lines_of(os.path.join(S, "index.html"), rd(os.path.join(S, "index.html")))
for ph, text in (("@@css/base.css@@", lines_of(os.path.join(S, "css", "base.css"), rd(os.path.join(S, "css", "base.css")))),
                 ("@@css/app.css@@", lines_of(os.path.join(S, "css", "app.css"), rd(os.path.join(S, "css", "app.css")))),
                 ("@@js@@", js)):
    if page.count(ph) != 1: fail("index.html must hold %s exactly once" % ph)
    page = page.replace(ph, text)

if owner:
    p = os.path.join(D, "appscript", "sleep_url.txt")
    url = rd(p).strip() if os.path.exists(p) else ""
    if page.count('const SL_URL="";') != 1: fail('owner build: expected const SL_URL=""; once in src/js')
    page = page.replace('const SL_URL="";', "const SL_URL=" + json.dumps(url) + ";")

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
