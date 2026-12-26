#!/bin/sh
# Builds the deployable site into one folder, laid out exactly like the published URLs.
#   sh scripts/build_site.sh OUT            the full site: / (accounts, for everyone), /old/ (the owner's notebook with its data in GitHub, until it is
#                                           retired), /test/ (trial copy), /beta/ and /demo/ (they only send to /)
#   sh scripts/build_site.sh OUT preview    one trial build only (for a pull-request preview)
# Private inputs, all optional (a missing one only turns that feature off):
#   appscript/demo_url.txt, appscript/sleep_url.txt   Apps Script links (written from CI secrets in the pipeline)
#   DAFTAR_SB_URL, DAFTAR_SB_KEY                     the Supabase project of the accounts, for / only
# /old/ is built with DAFTAR_OWN=1 (it carries the owner's sleep script address); the accounts page never is.
# This script uses fixed temporary names (_live.html, _site.html, ...), so never run two at the same time in one checkout.
set -e
OUT="${1:?usage: sh scripts/build_site.sh OUT [preview]}"; MODE="${2:-full}"
# a relative OUT is relative to where the script was called from, so resolve it before changing folder
case "$OUT" in /*) ;; *) OUT="$(pwd)/$OUT" ;; esac
cd "$(dirname "$0")/.."
case "$(pwd)/build/" in "$OUT"/*) echo "build_site.sh: OUT would delete build/ or the repo itself: $OUT"; exit 1;; esac
mkdir -p build
cd build
S=../scripts; A=../src/pwa
rm -rf "$OUT"; mkdir -p "$OUT"
assets() { cp "$A"/sw.js "$A/$1"/icon-180.png "$A/$1"/icon-192.png "$A/$1"/icon-512.png "$A/$1"/manifest.webmanifest "$2"/; cp -R ../src/vendor "$2"/; }

# trial copy: data from the "test" branch of the data repo, its own browser storage (patch_stage.py)
# no Supabase project: what is tried there must not reach the real shared clients
env -u DAFTAR_SB_URL -u DAFTAR_SB_KEY sh $S/build.sh stage.html test >/dev/null
if [ "$MODE" = preview ]; then
  python3 $S/wrap.py stage.html "$OUT/index.html"; assets test "$OUT"; python3 $S/build_share.py "$OUT/c/index.html"; touch "$OUT/.nojekyll"
  echo "built preview into $OUT"; exit 0
fi
mkdir -p "$OUT/test" "$OUT/old" "$OUT/beta" "$OUT/demo"
python3 $S/wrap.py stage.html "$OUT/test/index.html"; assets test "$OUT/test"

# the notebook that keeps its data in GitHub (#45): the same browser storage as when it was at /, so edits still waiting on a device are sent from here.
# No Supabase project: the shared clients are at / only
env -u DAFTAR_SB_URL -u DAFTAR_SB_KEY DAFTAR_OWN=1 sh $S/build.sh _live.html >/dev/null
python3 $S/wrap.py _live.html "$OUT/old/index.html"; assets live "$OUT/old"

# the shared-countdown page, next to each copy: its links are relative to the notebook that made them
for d in "$OUT" "$OUT/test" "$OUT/old" "$OUT/beta"; do python3 $S/build_share.py "$d/c/index.html"; done

# accounts = plain build (without the owner's extras) + demo + beta (Supabase). patch_beta.py puts the project in, so build.sh must not see it
env -u DAFTAR_OWN -u DAFTAR_SB_URL -u DAFTAR_SB_KEY sh $S/build.sh _site.html >/dev/null
python3 $S/patch_demo.py _site.html _demo.html >/dev/null
python3 $S/patch_beta.py _demo.html _beta.html >/dev/null
python3 $S/wrap.py _beta.html "$OUT/index.html"; assets beta "$OUT"
# the old addresses. /beta/ keeps its worker and icons: they are on people's devices already
cp "$A/moved.html" "$OUT/beta/index.html"; assets beta "$OUT/beta"; cp "$A/moved.html" "$OUT/demo/index.html"

rm -f _live.html _site.html _demo.html _beta.html
touch "$OUT/.nojekyll"
echo "built site into $OUT"
