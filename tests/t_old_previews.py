# 27 Dec 2026: 34 closed pull requests still had their preview online: the job that removes one is dropped when a newer job waits for gh-pages, and does not
# run for a pull request closed with conflicts. The deploy takes them off (scripts/old_previews.sh). Tried here on a site of its own, in a temporary folder.
import os, subprocess, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
T = tempfile.mkdtemp(); SITE, REPO = T + "/site.git", T + "/repo"
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "t"), ("EMAIL", "t@example.com"))}}
def git(*a, at=REPO): return subprocess.run(["git", "-C", at, *a], check=True, capture_output=True, text=True, env=ENV).stdout.strip()
def clean(*a): return subprocess.run(["sh", ROOT + "/scripts/old_previews.sh", *a], cwd=REPO, capture_output=True, text=True, env=ENV)
site = lambda: git("ls-tree", "-r", "--name-only", "gh-pages", at=SITE).split("\n")
os.makedirs(SITE); os.makedirs(REPO); git("init", "-q", "--bare", at=SITE); git("init", "-q", "-b", "gh-pages"); git("remote", "add", "origin", SITE)
FILES = ["index.html", "old/index.html", "pr-preview/keep.html", "pr-preview/pr-1/index.html", "pr-preview/pr-12/c/index.html", "pr-preview/pr-12/index.html", "pr-preview/pr-120/index.html", "pr-preview/pr-2/index.html", "pr-preview/pr-20/.nojekyll"]
for f in FILES: os.makedirs(os.path.dirname(f"{REPO}/{f}"), exist_ok=True); open(f"{REPO}/{f}", "w").write(f)
git("add", "-A"); git("commit", "-q", "-m", "site"); git("push", "-q", "origin", "gh-pages")
git("switch", "-q", "--orphan", "main"); open(REPO + "/a.txt", "w").write("work"); git("add", "a.txt"); git("commit", "-q", "-m", "main"); open(REPO + "/a.txt", "w").write("not saved yet")

for bad in ((), ("12 x",), ("1", "12")):
    r = clean(*bad); ok(r.returncode != 0 and "old_previews.sh: " in r.stderr and site() == FILES, f"{bad}: refused, and nothing is removed: {r.stderr.strip()[:80]}")
r = clean("1\n12"); ok(r.returncode == 0, "it runs " + r.stderr[-200:])
ok(site() == [f for f in FILES if "pr-2" not in f and "pr-120" not in f], "only the previews of pull requests that are not open are gone: %s" % site())
ok(git("status", "--short") == "M a.txt" and git("branch", "--show-current") == "main", "the checkout it runs in is as it was: %s" % git("status", "--short"))
was = git("rev-parse", "gh-pages", at=SITE); r = clean("1 12"); ok(r.returncode == 0 and git("rev-parse", "gh-pages", at=SITE) == was, "with nothing to remove the site is not published again: " + r.stdout.strip())
clean(""); ok(site() == ["index.html", "old/index.html", "pr-preview/keep.html"], "with no open pull request every preview goes, and the rest of the site stays")

steps = open(ROOT + "/.github/workflows/deploy.yml", encoding="utf8").read()
ok(0 < steps.find("Publish to gh-pages") < steps.find("scripts/old_previews.sh") and "gh pr list" in steps and "pull-requests: read" in steps, "the deploy does it after publishing, and may ask which are open")
print(len(fails), "failures")
