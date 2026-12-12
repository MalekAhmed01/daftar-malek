#!/bin/sh
# Runs the test list and reports one line per test. A test passes only when it exits 0 AND prints "0 failures"
# with no FAIL line: a crash, a timeout, a missing file or a missing summary line is a failure.
# The script exits 1 when anything failed.
#   sh suite.sh                  the whole list
#   sh suite.sh t_fold t_days    only these
#   PYTHON=../../venv/bin/python T=180 sh suite.sh     another interpreter / per-test timeout in seconds
#   STRICT=1 sh suite.sh         a skipped test counts as a failure (use it where every dependency is installed)
#   NO_BUILD=1 sh suite.sh       do not rebuild the pages first
#   SHARD=2/4 sh suite.sh        run only every 4th test of the list, starting at the 2nd (CI splits the list over parallel jobs)
# Needs: python3 with playwright, node (for "parser"), and GNU timeout (macOS: brew install coreutils gives gtimeout).
# t_demo is back in the list (11 Dec 2026): its two races are fixed. It still tests the retired demo build; drop it when patch_demo.py goes.
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"; T="${T:-120}"
if command -v timeout >/dev/null 2>&1; then TO=timeout
elif command -v gtimeout >/dev/null 2>&1; then TO=gtimeout
else echo "suite.sh: no 'timeout' or 'gtimeout' command found (macOS: brew install coreutils)"; exit 1; fi
LIST="t_fold t_days t_pomo_btn t_pomo2 t_pick t_cal t_notes t_cl t_promote t_set t_over t_ux t_partial t_rep t_ai t_demo t_demo_ai t_areas t_edge t_ux2 t_kind stage_test t_v3a t_course2 t_goals t_secs t_lib t_shell t_today4 t_donedate t_fixes25 t_search t_books t_team t_lesfix t_keepdrag t_keep2 t_projpage t_projmeta t_worktabs t_resp t_keep3 t_routes t_ios t_calm t_detail t_longlists t_lighter t_beta t_tour t_dock t_beta_views t_sidefold t_edmore t_cleanup1 t_nov26 t_taskfix t_content t_hierfix t_undo t_harden t_harden_beta t_whatsnew t_menu t_barfix t_dayother t_pomosub t_pomoretask t_eventlog t_silent t_evui t_evmain t_evmain_guard t_theme t_menuall t_a11y t_aiauth t_dsheet t_sleepcal t_habits t_money t_newver t_sec_esc t_sec_import t_sec_md t_sec_docx t_sec_urls t_sec_aikey t_sync_404 t_sync_errors t_sync_flow t_sync_ghost t_sync_repo t_sync_tabs t_sync_slowput gh parser"
[ $# -gt 0 ] && LIST="$*"
if [ -n "$SHARD" ]; then
  k=${SHARD%/*}; n=${SHARD#*/}; i=0; picked=""
  for t in $LIST; do i=$((i+1)); [ $(( (i-1) % n + 1 )) = "$k" ] && picked="$picked $t"; done
  LIST="$picked"
fi
# always test fresh pages: a stale stage_full.html would hide a broken source (set NO_BUILD=1 to skip)
if [ -z "$NO_BUILD" ]; then sh ../build_pages.sh || { echo "BUILD FAILED"; exit 1; }; fi
pass=0; bad=""; skipped=""
for t in $LIST; do
  case "$t" in
    gh)     out=$("$TO" "$T" "$PY" gh_test.py ../site2.html 2>&1); code=$? ;;
    parser) out=$("$TO" "$T" node meet_t.js 2>&1); code=$? ;;
    *)      out=$("$TO" "$T" "$PY" "$t.py" 2>&1); code=$? ;;
  esac
  sum=$(printf '%s\n' "$out" | grep -E '^[0-9]+ failures$' | tail -1)
  nfail=$(printf '%s\n' "$out" | grep -c '^FAIL')
  # a skip is only a skip when nothing ran: one SKIP line, no PASS and no FAIL line, exit 0
  if [ "$code" = 124 ]; then st="TIMEOUT after ${T}s"
  elif [ "$code" = 0 ] && [ "$nfail" = 0 ] && printf '%s\n' "$out" | grep -q '^SKIP' && ! printf '%s\n' "$out" | grep -q '^PASS'; then st="SKIP"
  elif [ "$code" != 0 ]; then st="CRASH (exit $code)"
  elif [ -z "$sum" ]; then st="NO RESULT (no 'N failures' line)"
  elif [ "$sum" != "0 failures" ] || [ "$nfail" != 0 ]; then st="FAIL"
  else st="ok"; fi
  case "$st" in
    ok)   pass=$((pass+1)); echo "$t: ok" ;;
    SKIP) skipped="$skipped $t"; echo "$t: $(printf '%s\n' "$out" | grep '^SKIP' | head -1)" ;;
    *)    bad="$bad $t"
          why=$(printf '%s\n' "$out" | grep -E '^FAIL|Error' | head -4 | cut -c1-200 | tr '\n' ' ')
          # no FAIL or Error line: show the last lines so the reason is never empty
          [ -z "$why" ] && why=$(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -3 | cut -c1-200 | tr '\n' ' ')
          echo "$t: $st ${why:-(no output)}" ;;
  esac
done
echo "---"
echo "$pass passed"
[ -n "$skipped" ] && echo "SKIPPED (not run, not counted as passed):$skipped"
if [ -n "$skipped" ] && [ -n "$STRICT" ]; then bad="$bad$skipped"; fi
if [ -n "$bad" ]; then echo "FAILED:$bad"; exit 1; fi
