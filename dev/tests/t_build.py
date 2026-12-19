# 19 Dec 2026 (#46): the page is built from dev/src/ by dev/build.py. Two things to guard:
# 1. Owner-only code (src/js/*.owner.js, @@owner@@ lines: the sleep calendar and its link) reaches only Malek's own copies,
#    and the trial banner only the trial copy. Checked on the pages build_pages.sh made.
# 2. build.py refuses broken sources loudly (a missing final newline, a misplaced marker, a badly named file, an unknown mode)
#    and names the file and line. Checked on a tiny fake src/ in a temporary folder, so nothing here touches the real one.
import os, re, shutil, subprocess, sys, tempfile
D = os.path.dirname(os.path.abspath(__file__)); DEV = os.path.dirname(D)
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
rd = lambda p: open(p, encoding="utf8").read()

# ---- 1. the built pages
site, stage, beta = rd(f"{DEV}/site.html"), rd(f"{DEV}/stage.html"), rd(f"{DEV}/beta_full.html")
for name, page in (("live build", site), ("beta", beta)):
    ok("slSettingsRow" not in page and "SL_URL" not in page, f"{name}: no owner-only code (sleep calendar)")
    ok('class="test-flag" title=' not in page and "دفتر مالك تجربة" not in page, f"{name}: no trial banner or title")
ok("slSettingsRow()}" in stage and 'const SL_URL=' in stage, "trial: has the owner-only code")
ok('class="test-flag" title=' in stage and "<title>دفتر مالك تجربة</title>" in stage, "trial: has its banner and title")
ok("<title>دفتر مالك</title>" in site, "live build: normal title")
for name, page in (("live build", site), ("trial", stage), ("beta", beta)):
    ok("@@" not in page, f"{name}: no build marker left")
    ok("module.exports" not in page, f"{name}: no node test hook")

# ---- 2. build.py on a fake src/
def fake(files, args=(), env=None):
    t = tempfile.mkdtemp()
    try:
        shutil.copy(f"{DEV}/build.py", t); shutil.copy(f"{DEV}/patch_stage.py", t)
        for p, body in files.items():
            os.makedirs(os.path.dirname(f"{t}/src/{p}"), exist_ok=True); open(f"{t}/src/{p}", "w", encoding="utf8").write(body)
        e = {k: v for k, v in os.environ.items() if k != "DAFTAR_OWN"}; e.update(env or {})
        r = subprocess.run([sys.executable, f"{t}/build.py", f"{t}/out.html", *args], capture_output=True, text=True, env=e)
        out = rd(f"{t}/out.html") if os.path.exists(f"{t}/out.html") else None
        return r.returncode, r.stdout + r.stderr, out, os.listdir(t)
    finally: shutil.rmtree(t)
STAGE_NEEDS = 'constructor(cfg){this.cfg=cfg;<meta name="apple-mobile-web-app-title" content="دفتر مالك"><link rel="manifest" href="manifest.webmanifest">' + 'localStorage.a;' * 11
BASE = {
    "index.html": "@@notest@@<title>A</title>\n@@test@@<title>B</title>\n<style>@@css/base.css@@</style><style>@@css/app.css@@</style>\n<script>\n@@js@@</script>\n",
    "css/base.css": "b{}", "css/app.css": "a{}",
    "js/01_one.js": "let one=1;\n@@owner@@let own=1;\n",
    "js/02_two.owner.js": 'const SL_URL="";\n',
    "js/03_three.js": "let three=3;\nif(typeof module!==\"undefined\")module.exports={parseMeet};\n",
}
code, msg, out, _ = fake(BASE)
ok(code == 0 and out is not None, "fake src builds: " + msg[-200:])
out = out or ""
ok("<title>A</title>" in out and "<title>B</title>" not in out, "plain build: @@notest@@ line kept, @@test@@ line dropped")
ok("own=1" not in out and "SL_URL" not in out, "plain build: no @@owner@@ line, no *.owner.js file")
ok("module.exports" not in out and "let three=3;\n</script>" in out, "the node test hook is dropped")
code, msg, out, _ = fake(BASE, env={"DAFTAR_OWN": "1"})
out = out or ""
ok(code == 0 and "let own=1;" in out and 'const SL_URL="";' in out and "<title>A</title>" in out, "DAFTAR_OWN=1: owner parts in, no trial title")
tb = dict(BASE); tb["index.html"] = BASE["index.html"].replace("<script>", STAGE_NEEDS + "<script>")
code, msg, out, left = fake(tb, ("test",))
out = out or ""
ok(code == 0 and "<title>B</title>" in out and "<title>A</title>" not in out and "let own=1;" in out, "test: trial title and owner parts: " + msg[-200:])
ok('branch:"test"' in out and "LS." in out, "test: patch_stage.py ran (its own storage and data branch)")
ok(sorted(left) == ["build.py", "out.html", "patch_stage.py", "src"], "test: no temporary file left behind: %s" % sorted(left))

def refused(files, args, want, label, env=None):
    code, msg, out, _ = fake(files, args, env)
    ok(code != 0 and out is None and all(w in msg for w in want), f"refused: {label} ({msg.strip().splitlines()[-1][:160] if msg.strip() else 'no message'})")
nl = dict(BASE); nl["js/01_one.js"] = "let one=1;"
refused(nl, (), ["01_one.js", "newline"], "a JS file without a final newline")
mk = dict(BASE); mk["js/03_three.js"] = "let three=3;\n  @@owner@@let x=1;\n"
refused(mk, (), ["03_three.js:2"], "a marker that is not at the start of its line")
mk2 = dict(BASE); mk2["index.html"] = "  @@test@@<title>x</title>\n" + BASE["index.html"]
refused(mk2, (), ["index.html:1"], "a misplaced marker on the first line of index.html")
bad = dict(BASE); bad["js/100_x.js"] = "let x;\n"
refused(bad, (), ["100_x.js"], "a JS file not named NN_name.js")
cp = dict(BASE); cp["js/01_one copy.js"] = "let x;\n"
refused(cp, (), ["01_one copy.js"], "an editor's copy of a file")
refused(BASE, ("tset",), ["tset"], "an unknown build mode")
nosl = dict(BASE); del nosl["js/02_two.owner.js"]
refused(nosl, (), ["SL_URL"], "an owner build with no SL_URL slot", env={"DAFTAR_OWN": "1"})
ok(not re.search(r"\bassert\b", rd(f"{DEV}/build.py")), "build.py does not rely on assert (python -O drops them)")
print(len(fails), "failures")
