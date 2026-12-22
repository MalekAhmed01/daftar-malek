# 22 Dec 2026: suite.sh finds the tests by itself (a new t_*.py needs no line anywhere) and splits them over CI's machines by how long they take.
import glob, os, re, subprocess
S = os.path.dirname(os.path.abspath(__file__)); fails = []
def ok(c, m): print(("PASS " if c else "FAIL ") + m); c or fails.append(m)
def plan(**env): return subprocess.run(["sh", f"{S}/suite.sh"], env={**os.environ, "PLAN": "1", **env}, capture_output=True, text=True).stdout.split()
whole = plan(SHARD=""); files = {os.path.basename(f)[:-3] for f in glob.glob(f"{S}/t_*.py")}
ok(files - set(whole) == {"t_metrics"} and {"stage_test", "gh", "parser"} <= set(whole) and len(whole) == len(set(whole)), "every t_*.py is in the list, once %s" % sorted(files - set(whole)))
ci = open(f"{S}/../../.github/workflows/ci.yml", encoding="utf8").read(); shards = re.search(r"shard: \[([\d, ]+)\]", ci)[1].split(", "); n = len(shards)
ok(shards == [str(i + 1) for i in range(n)] and ci.count(f"/{n}") >= 2 and "/4" not in ci.replace("4 at a time", ""), "ci.yml: %d machines, named the same everywhere" % n)
parts = [plan(SHARD=f"{k}/{n}") for k in shards]
ok(sorted(sum(parts, [])) == sorted(whole), "the machines together run every test exactly once")
t = {b: int(a) for a, b in (l.split() for l in open(f"{S}/times.txt", encoding="utf8") if l.strip() and l[0] != "#")}; w = lambda x: t.get(x, 30)
load = [sum(map(w, p)) for p in parts]; ok(max(load) <= min(load) * 1.15, "about the same work on each: %s" % load)
ok(all([w(x) for x in p] == sorted((w(x) for x in p), reverse=True) for p in parts), "the longest start first")
empty = subprocess.run(["sh", f"{S}/suite.sh"], env={**os.environ, "PLAN": "1", "SHARD": f"{n + 1}/{n}"}, capture_output=True, text=True)
ok(empty.returncode == 1 and "no tests" in empty.stdout, "a list that comes out empty is a failure, not a pass")
# the shared harness counts the newest release as read, also with an id from changes/: or the news card covers what every other test clicks
pat = re.search(r"ids=re\.findall\(r'([^']+)'", open(f"{S}/harness.py", encoding="utf8").read())[1]
ok(re.findall(pat, 'NEWS=[{id:"2026-12-22g",items:[]}\n,{id:"2026-12-24-undo-team",items:[]}')[-1:] == ["2026-12-24-undo-team"], "the harness knows the ids of changes/")
print(len(fails), "failures")
