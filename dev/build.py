# Builds the app page from dev/src/ into one HTML fragment (wrap.py makes it a full page).
#   python3 build.py OUT          the live build (what friends' demo/beta start from)
#   python3 build.py OUT test     the trial build, before patch_stage.py (build.sh runs both)
#   DAFTAR_OWN=1 python3 build.py OUT    Malek's own notebook: adds the owner-only parts (the sleep calendar)
#
# src/index.html is the page. Three placeholders in it are filled in:
#   @@css/base.css@@, @@css/app.css@@   the two stylesheets in src/css/
#   @@js@@                              every src/js/*.js, joined in name order (01_core.js, 02_meet.js, ...)
# Files named *.owner.js are only joined in the owner and trial builds.
# A line can start with a marker; the marker is removed and the line is kept only in some builds:
#   @@owner@@   owner and trial builds      @@test@@   trial build only      @@notest@@   every build except trial
# Owner and trial builds also get the sleep script link from appscript/sleep_url.txt (git-ignored; optional).
import os, sys, json, glob
D = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(D, "src")
out = sys.argv[1]
test = len(sys.argv) > 2 and sys.argv[2] == "test"
owner = test or os.environ.get("DAFTAR_OWN") == "1"
rd = lambda p: open(p, encoding="utf8").read()

page = rd(os.path.join(S, "index.html"))
for name in ("base", "app"):
    ph = "@@css/%s.css@@" % name
    assert page.count(ph) == 1, ph
    page = page.replace(ph, rd(os.path.join(S, "css", name + ".css")))
js = ""
for f in sorted(glob.glob(os.path.join(S, "js", "*.js"))):
    if f.endswith(".owner.js") and not owner: continue
    js += rd(f)
# meet.js-style node hooks let tests/meet_t.js require() a file; the page never needs them
js = js.replace('if(typeof module!=="undefined")module.exports={parseMeet};\n', "")
assert page.count("@@js@@") == 1
page = page.replace("@@js@@", js)

keep = {"@@owner@@": owner, "@@test@@": test, "@@notest@@": not test}
lines = []
for line in page.split("\n"):
    for m, on in keep.items():
        if line.startswith(m):
            line = line[len(m):] if on else None
            break
    if line is not None: lines.append(line)
page = "\n".join(lines)
assert "@@" not in page, page[page.index("@@") - 80:page.index("@@") + 80]

if owner:
    p = os.path.join(D, "appscript", "sleep_url.txt")
    url = rd(p).strip() if os.path.exists(p) else ""
    assert page.count('const SL_URL="";') == 1
    page = page.replace('const SL_URL="";', "const SL_URL=" + json.dumps(url) + ";")

open(out, "w", encoding="utf8").write(page)
