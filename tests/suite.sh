#!/bin/sh
# Runs the test list and reports one line per test. A test passes only when it exits 0 AND prints "0 failures"
# with no FAIL line: a crash, a timeout, a missing file or a missing summary line is a failure.
# The script exits 1 when anything failed.
#   sh tests/suite.sh                  the whole list
#   sh tests/suite.sh t_fold t_days    only these
#   PYTHON=../venv/bin/python T=180 sh tests/suite.sh     another interpreter (from tests/) / per-test timeout in seconds
#   STRICT=1 sh tests/suite.sh         a skipped test counts as a failure (use it where every dependency is installed)
#   NO_BUILD=1 sh tests/suite.sh       do not rebuild the pages first
#   JOBS=4 sh tests/suite.sh           run 4 tests at once (default 1)
#   SHARD=2/6 sh tests/suite.sh        run the 2nd of 6 parts of about the same length (CI runs each part on its own machine)
# Needs: python3 with playwright, node (for "parser"), and GNU timeout (macOS: brew install coreutils gives gtimeout).
# t_demo is back in the list (11 Dec 2026): its two races are fixed. It still tests the retired demo build; drop it when patch_demo.py goes.
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"; T="${T:-120}"
if command -v timeout >/dev/null 2>&1; then TO=timeout
elif command -v gtimeout >/dev/null 2>&1; then TO=gtimeout
else echo "suite.sh: no 'timeout' or 'gtimeout' command found (macOS: brew install coreutils)"; exit 1; fi
# the list is every t_*.py here, plus three that are named otherwise. t_metrics only prints numbers. Longest first (times.txt): with several
# at once, one long test does not end up alone at the end.
secs() { awk 'NR==FNR{if($0!~/^#/&&NF==2)t[$2]=$1;next}{print ($1 in t)?t[$1]:30, $1}' times.txt -; }
LIST=$({ ls t_*.py | sed 's/\.py$//' | grep -vx t_metrics; printf 'stage_test\ngh\nparser\n'; } | secs | sort -k1,1nr -k2 | cut -d' ' -f2)
[ $# -gt 0 ] && LIST="$*"
# each test goes to the machine with the least work so far, so they all end at about the same time
if [ -n "$SHARD" ]; then
  LIST=$(printf '%s\n' $LIST | secs | awk -v k="${SHARD%/*}" -v n="${SHARD#*/}" '{m=1;for(i=2;i<=n;i++)if(w[i]+0<w[m]+0)m=i;w[m]+=$1;if(m==k)print $2}')
fi
# a list that came out empty (times.txt gone, a wrong SHARD) must not look like a pass
[ -n "$LIST" ] || [ $# -gt 0 ] || { echo "suite.sh: no tests to run"; exit 1; }
if [ -n "$PLAN" ]; then printf '%s\n' $LIST; exit 0; fi   # PLAN=1: only say what would run
# always test fresh pages: a stale stage_full.html would hide a broken source (set NO_BUILD=1 to skip)
if [ -z "$NO_BUILD" ]; then sh ../scripts/build_pages.sh || { echo "BUILD FAILED"; exit 1; }; fi
# JOBS>1 runs that many tests at once. Each test has its own browser and in-page fakes (no ports, no shared
# output files); the one shared input, db_live/, is refreshed here once so no two tests regenerate it together.
"$PY" -c 'import testclock; testclock.fresh()' || { echo "FIXTURES FAILED"; exit 1; }
[ -f sample.md ] || "$PY" make_fixtures.py >/dev/null || { echo "FIXTURES FAILED"; exit 1; }
RES=$(mktemp -d); trap 'rm -rf "$RES"' EXIT
export TO T PY RES
JOBS="${JOBS:-1}"
if [ "$JOBS" -gt 1 ]; then
  # each line is printed whole when its test ends, so lines come in finishing order, not list order
  for t in $LIST; do echo "$t"; done | xargs -P "$JOBS" -I{} sh run_one.sh {}
else
  for t in $LIST; do sh run_one.sh "$t"; done
fi
pass=0; bad=""; skipped=""
for t in $LIST; do
  case "$(cat "$RES/$t" 2>/dev/null)" in
    ok)   pass=$((pass+1)) ;;
    skip) skipped="$skipped $t" ;;
    *)    bad="$bad $t" ;;
  esac
done
echo "---"
echo "$pass passed"
[ -n "$skipped" ] && echo "SKIPPED (not run, not counted as passed):$skipped"
if [ -n "$skipped" ] && [ -n "$STRICT" ]; then bad="$bad$skipped"; fi
if [ -n "$bad" ]; then echo "FAILED:$bad"; exit 1; fi
