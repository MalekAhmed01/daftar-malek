# 19 Dec 2026 (#46): the page is built from src/ by scripts/build.py. Two things to guard:
# 1. Owner-only code (src/js/*.owner.js and @@owner@@ lines; and the private sleep-script link) reaches only Malek's own copies,
#    and the lines for the tests' own copy of the GitHub notebook (stage.html) only that one. Checked on the pages build_pages.sh made.
# 2. build.py refuses broken sources loudly (a missing final newline, a misplaced marker, a badly named file, an unknown mode)
#    and names the file and line. Checked on a tiny fake src/ in a temporary folder, so nothing here touches the real one.
import os, re, shutil, subprocess, sys, tempfile
D = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(D); SCR = f"{ROOT}/scripts"
fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
rd = lambda p: open(p, encoding="utf8").read()

# ---- 1. the built pages
site, stage, beta, demo, trial = (rd(f"{ROOT}/build/{f}") for f in ("site.html", "stage.html", "beta_full.html", "demo.html", "trial_full.html"))
# every owner-only line in src/ (a *.owner.js file, or a line after @@owner@@), and every line of the tests' copy (@@test@@)
SRC = f"{ROOT}/src"; owner_lines, test_lines = [], []
PAGE = [f"{SRC}/index.html"] + [os.path.join(SRC, d, f) for d in ("css", "js") for f in sorted(os.listdir(f"{SRC}/{d}"))]   # what build.py joins
for root, fn in map(os.path.split, PAGE):
    for line in rd(os.path.join(root, fn)).split("\n"):
        if fn.endswith(".owner.js"): owner_lines.append(line)
        elif line.startswith("@@owner@@"): owner_lines.append(line[len("@@owner@@"):])
        elif line.startswith("@@test@@"): test_lines.append(line[len("@@test@@"):])
# only lines distinctive enough to search for: long, and not also found in the shared (non-owner) source
shared = "".join(rd(f) for f in PAGE if not f.endswith(".owner.js"))
distinct = lambda ls: [l for l in ls if len(l.strip()) >= 25 and shared.count(l) <= 1]
OWN, TST = distinct(owner_lines), distinct(test_lines)
# 25 Dec (#45): the two .owner.js files became general, so only the @@owner@@ lines are left to look for
ok(len(OWN) >= 3 and len(TST) >= 2, "found owner-only (%d) and test-only (%d) lines to look for" % (len(OWN), len(TST)))
# Malek's own notebook (the deployed live page): owner parts, no test parts. Built here into a temporary folder.
t = tempfile.mkdtemp()
try:
    subprocess.run([sys.executable, f"{SCR}/build.py", f"{t}/own.html"], check=True, env={**os.environ, "DAFTAR_OWN": "1"})
    own = rd(f"{t}/own.html")
finally: shutil.rmtree(t)
for name, page in (("plain build", site), ("demo", demo), ("beta", beta), ("trial", trial)):
    # named by hand too: if a marker or a .owner suffix is lost, the source no longer says the line is owner-only
    # the sleep calendar is for every account (25 Dec, #45); the owner's own script address stays in his builds
    ok('const SL_URL="";' in page, f"{name}: no private sleep-script address")
    ok('class="test-flag" title=' not in page and "دفتر مالك تجربة" not in page, f"{name}: no banner or title of the tests' copy")
    leak = [l for l in OWN if l in page]
    ok(not leak, f"{name}: no owner-only line" + (": " + leak[0].strip()[:80] if leak else ""))
for name, page in (("plain build", site), ("demo", demo), ("beta", beta), ("trial", trial), ("owner build", own)):
    leak = [l for l in TST if l in page]
    ok(not leak, f"{name}: no test-only line" + (": " + leak[0].strip()[:80] if leak else ""))
ok(all(l in own for l in OWN), "owner build: has every owner-only line")
ok("slSettingsRow()," in stage and 'const SL_URL=' in stage, "stage: has the owner-only code")
ok('class="test-flag" title=' in stage and "<title>دفتر مالك تجربة</title>" in stage, "stage: has its banner and title")
ok('branch:"test"' in stage, "stage: reads the test data branch")
ok("<title>دفتر مالك</title>" in site and "<title>دفتر مالك</title>" in own, "plain and owner builds: normal title")
for name, page in (("plain build", site), ("owner build", own), ("stage", stage), ("beta", beta), ("trial", trial)):
    ok("@@" not in page, f"{name}: no build marker left")
    ok("module.exports" not in page, f"{name}: no node test hook")

# ---- 2. build.py on a fake src/
def fake(files, args=(), env=None, old_out=False):
    t = tempfile.mkdtemp(); os.makedirs(t + "/scripts")
    try:
        if old_out: open(f"{t}/out.html", "w").write("OLD PAGE")
        shutil.copy(f"{SCR}/build.py", t + "/scripts"); shutil.copy(f"{SCR}/patch_stage.py", t + "/scripts")
        for p, body in files.items():
            os.makedirs(os.path.dirname(f"{t}/src/{p}"), exist_ok=True); open(f"{t}/src/{p}", "w", encoding="utf8").write(body)
        e = {k: v for k, v in os.environ.items() if k != "DAFTAR_OWN"}; e.update(env or {})
        r = subprocess.run([sys.executable, f"{t}/scripts/build.py", f"{t}/out.html", *args], capture_output=True, text=True, env=e)
        out = rd(f"{t}/out.html") if os.path.exists(f"{t}/out.html") else None
        return r.returncode, r.stdout + r.stderr, out, os.listdir(t)
    finally: shutil.rmtree(t)
STAGE_NEEDS = '<script id="look">\n</script>constructor(cfg){this.cfg=cfg;<meta name="apple-mobile-web-app-title" content="دفتر مالك"><link rel="manifest" href="manifest.webmanifest">' + 'localStorage.a;' * 11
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
ok(out == "<title>A</title>\n<style>b{}</style><style>a{}</style>\n<script>\nlet one=1;\nlet three=3;\n</script>\n", "plain build: exact output %r" % out[:200])
ok("<title>A</title>" in out and "<title>B</title>" not in out, "plain build: @@notest@@ line kept, @@test@@ line dropped")
ok("own=1" not in out and "SL_URL" not in out, "plain build: no @@owner@@ line, no *.owner.js file")
ok("module.exports" not in out and "let three=3;\n</script>" in out, "the node test hook is dropped")
# news of each change comes from its own file in changes/ (22 Dec: pull requests no longer meet on one line)
NEWS = {**BASE, "js/04_news.js": "const NEWS=[{id:\"2026-12-22g\"}\n@@news@@\n];\n",
        "../changes/2026-12-24-b.md": "- **B.** text\n\n## news\n- جملة «ب» \"هنا\"\n- جملة تانية\n", "../changes/2026-12-23-a.md": "- **A.**\n\n## news: owner\n- للمالك بس\n",
        "../changes/2026-12-25-c.md": "- **C.**\n\nno news: tests only\n", "../changes/README.md": "about this folder\n"}
code, msg, out, _ = fake(NEWS)
ok(code == 0 and '\n,{id:"2026-12-24-b",items:["جملة «ب» \\"هنا\\"","جملة تانية"]}\n];' in (out or "") and "2026-12-23-a" not in (out or "") and "2026-12-25" not in (out or ""), "news: each file is a release, owner ones stay out of the plain build %s" % (msg or out or "")[-300:])
code, msg, out, _ = fake(NEWS, env={"DAFTAR_OWN": "1"}); o = out or ""
ok(0 < o.find('id:"2026-12-23-a"') < o.find('id:"2026-12-24-b"'), "news: in the order of the days, owner ones in the owner build")
code, msg, out, _ = fake({**NEWS, "../changes/2026-12-24-b-more.md": "x\n\n## news\n- <!-- <script> </script>\n", "../changes/2026-12-26-crlf.md": "x\r\n\r\n## news\r\n- سطر\r\n"}); o = out or ""
ok(code == 0 and re.findall(r'\{id:"(2026-12-2[4-9][^"]*)"', o) == ["2026-12-24-b", "2026-12-24-b-more", "2026-12-26-crlf"], "news: in the order of the ids, not of the file names; Windows line ends are fine %s" % msg[-200:])
ok("\\u003c!-- \\u003cscript> \\u003c/script>" in o and "<!--" not in o, "news: text that looks like tags cannot break the page's script")
for name, body, want in (("2026-12-22-old.md", "x\n\n## news\n- a\n", "2026-12-23 or later"), ("2026-13-45-x.md", "x\n\n## news\n- a\n", "not a day"), ("2026-12-24-x.txt", "x\n", "2026-12-24-x.txt"), ("2026-12-24 b.md", "x\n\n## news\n- a\n", "changes/2026-12-24 b.md"), ("2026-12-24-x.md", "- X.\n", "2026-12-24-x.md"), ("2026-12-24-x.md", "- X.\n\n## news\n", "2026-12-24-x.md"), ("2026-12-24-x.md", "- X.\n\n## news\nمن غير شرطة\n", "2026-12-24-x.md"), ("2026-12-24-x.md", "- X.\n\n## news\n- a @@owner@@ b\n", "2026-12-24-x.md")):
    code, msg, out, _ = fake({**NEWS, "../changes/" + name: body}); ok(code != 0 and out is None and want in msg, f"refused: a change file that is not right ({msg.strip()[-140:]})")
code, msg, out, _ = fake(BASE, env={"DAFTAR_OWN": "1"})
out = out or ""
ok(code == 0 and "let own=1;" in out and 'const SL_URL="";' in out and "<title>A</title>" in out, "DAFTAR_OWN=1: owner parts in, no test title")
tb = dict(BASE); tb["index.html"] = BASE["index.html"].replace("<script>", STAGE_NEEDS + "<script>")
code, msg, out, left = fake(tb, ("test",))
out = out or ""
ok(code == 0 and "<title>B</title>" in out and "<title>A</title>" not in out and "let own=1;" in out, "test: its title and owner parts: " + msg[-200:])
ok('branch:"test"' in out and "LS." in out, "test: patch_stage.py ran (its own storage and data branch)")
ok(sorted(left) == ["out.html", "scripts", "src"], "test: no temporary file left behind: %s" % sorted(left))

def refused(files, args, want, label, env=None, old_out=False):
    code, msg, out, _ = fake(files, args, env, old_out)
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
refused({**BASE, "../dev/appscript/sleep_url.txt": "x"}, (), ["dev/appscript/ moved"], "private links only in the old folder")
refused({**BASE, "js/03_again.js": "let again=1;\n"}, (), ["03_again.js", "03_three.js"], "two files with the same number")
refused(BASE, ("tset",), ["tset"], "an unknown build mode")
nosl = dict(BASE); del nosl["js/02_two.owner.js"]
refused(nosl, (), ["SL_URL"], "an owner build with no SL_URL slot", env={"DAFTAR_OWN": "1"})
for f in ("build.py", "patch_stage.py", "patch_demo.py", "patch_beta.py", "patch_trial.py", "wrap.py"):
    ok(not re.search(r"\bassert\b", rd(f"{SCR}/{f}")), f"{f} does not rely on assert (python -O drops them)")
# a page without the marks patch_trial.py looks for must stop the build, not become a trial copy that is half the real page
with tempfile.TemporaryDirectory() as t:
    for name, text in (("not the accounts page", site), ("a mark that moved", beta.replace("const sbFetch=", "const sbFetch2="))):
        open(f"{t}/in.html", "w", encoding="utf8").write(text); r = subprocess.run([sys.executable, f"{SCR}/patch_trial.py", f"{t}/in.html", f"{t}/out.html"], capture_output=True, text=True)
        ok(r.returncode != 0 and "patch_trial.py:" in r.stderr and not os.path.exists(f"{t}/out.html"), f"patch_trial.py stops on {name}: {r.stderr.strip()[:120]}")
refused(BASE, ("test",), ["patch_stage.py"], "a stage build whose patch_stage.py step fails")
code, msg, out, left = fake(BASE, ("test",))
ok(sorted(left) == ["scripts", "src"], "failed stage build leaves no file behind: %s" % sorted(left))
nh = dict(BASE); nh["js/03_three.js"] = "let three=3;\n"
refused(nh, (), ["node hook"], "the meet.js node hook missing")
refused(nh, (), ["node hook"], "a failed build removes the old output, so no stale page is used", old_out=True)
refused(BASE, ("test",), ["patch_stage.py"], "a failed stage build removes the old output too", old_out=True)
# the shared clients' Supabase project (43_account.js) comes from the environment, both parts or none
ACC = {**BASE, "js/04_account.js": 'const SB_URL="", SB_KEY="", SB_SESS="s";\n'}; PROJ = {"DAFTAR_SB_URL": "https://x.supabase.co/", "DAFTAR_SB_KEY": "k"}
code, msg, out, _ = fake(ACC); ok(code == 0 and 'SB_URL="", SB_KEY=""' in out, "no project given: the page has none " + msg[-100:])
code, msg, out, _ = fake(ACC, env=PROJ); ok(code == 0 and 'const SB_URL="https://x.supabase.co", SB_KEY="k", SB_SESS' in out, "a project given: it is in the page " + msg[-100:])
refused(ACC, (), ["DAFTAR_SB_KEY"], "an address with no key", env={**PROJ, "DAFTAR_SB_KEY": ""})
refused(BASE, (), ["SB_URL"], "a project with no place for it", env=PROJ)
site_sh = open(f"{SCR}/build_site.sh", encoding="utf8").read()
ok("stage" not in site_sh, "the copy that saves in the data repo's test branch is for the tests: it is not published")
refused(BASE, (), ["DAFTAR_OWN"], "DAFTAR_OWN set to something other than 1", env={"DAFTAR_OWN": "true"})
dh = dict(BASE); dh["js/04_four.js"] = BASE["js/03_three.js"]
refused(dh, (), ["node hook"], "the meet.js node hook twice")
for p, body in (("js/04_four.js", 'let s="@@js@@";\n'), ("js/04_four.js", 'let s="@@css/app.css@@";\n'), ("css/app.css", "/* @@css/base.css@@ */")):
    st = dict(BASE); st[p] = body
    refused(st, (), [p.split("/")[-1] + ":1"], f"a placeholder outside index.html ({p})")
ph = dict(BASE); ph["index.html"] = BASE["index.html"] + "@@js@@\n"
refused(ph, (), ["index.html", "@@js@@"], "a placeholder twice in index.html")
print(len(fails), "failures")
