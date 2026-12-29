#!/bin/sh
# Runs one test for suite.sh and prints its result line. Needs TO, T, PY and RES from suite.sh; records the
# status (ok, skip or bad) in $RES/<test>. Kept in its own file so suite.sh can start several at once with xargs -P.
cd "$(dirname "$0")"
run_one() {
  t=$1
  case "$t" in
    gh)     out=$("$TO" "$T" "$PY" gh_test.py ../build/site2.html 2>&1); code=$? ;;
    parser) out=$("$TO" "$T" sh -c "node meet_t.js && node calscript_t.js" 2>&1); code=$? ;;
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
    ok)   echo ok > "$RES/$t"; echo "$t: ok" ;;
    SKIP) echo skip > "$RES/$t"; echo "$t: $(printf '%s\n' "$out" | grep '^SKIP' | head -1)" ;;
    *)    echo bad > "$RES/$t"
          why=$(printf '%s\n' "$out" | grep -E '^FAIL|Error' | head -4 | cut -c1-200 | tr '\n' ' ')
          # no FAIL or Error line: show the last lines so the reason is never empty
          [ -z "$why" ] && why=$(printf '%s\n' "$out" | grep -v '^[[:space:]]*$' | tail -3 | cut -c1-200 | tr '\n' ' ')
          echo "$t: $st ${why:-(no output)}" ;;
  esac
}
run_one "$1"
