#!/bin/sh
# Builds the deployable site into one folder, laid out exactly like the published URLs.
#   sh build_site.sh OUT            the full site: / (live), /test/ (trial copy), /beta/ (friends' beta), /space/ (the shared space)
#   sh build_site.sh OUT preview    one trial build only (for a pull-request preview)
# Private inputs, all optional (a missing one only turns that feature off):
#   appscript/demo_url.txt, appscript/sleep_url.txt   Apps Script links (written from CI secrets in the pipeline)
#   DAFTAR_SB_URL, DAFTAR_SB_KEY                     the Supabase project of the beta and the shared space
# The live page is built with DAFTAR_OWN=1 (the owner's own notebook gets the sleep calendar); beta never is.
# This script uses fixed temporary names (_live.html, _site.html, ...), so never run two at the same time in one checkout.
set -e
OUT="${1:?usage: sh build_site.sh OUT [preview]}"; MODE="${2:-full}"
# a relative OUT is relative to where the script was called from, so resolve it before changing folder
case "$OUT" in /*) ;; *) OUT="$(pwd)/$OUT" ;; esac
cd "$(dirname "$0")"
rm -rf "$OUT"; mkdir -p "$OUT"
assets() { cp pwa/"$1"/icon-180.png pwa/"$1"/icon-192.png pwa/"$1"/icon-512.png pwa/"$1"/manifest.webmanifest "$2"/; }

# trial copy: data from the "test" branch of the data repo, its own browser storage (patch_stage.py)
./build.sh stage.html test >/dev/null
if [ "$MODE" = preview ]; then
  python3 wrap.py stage.html "$OUT/index.html"; assets test "$OUT"; python3 build_share.py "$OUT/c/index.html"; touch "$OUT/.nojekyll"
  echo "built preview into $OUT"; exit 0
fi
mkdir -p "$OUT/test" "$OUT/beta"
python3 wrap.py stage.html "$OUT/test/index.html"; assets test "$OUT/test"

# live notebook
DAFTAR_OWN=1 ./build.sh _live.html >/dev/null
python3 wrap.py _live.html "$OUT/index.html"; assets live "$OUT"

# the shared-countdown page, next to each copy: its links are relative to the notebook that made them
for d in "$OUT" "$OUT/test" "$OUT/beta"; do python3 build_share.py "$d/c/index.html"; done

# friends' beta = live build (without the owner's extras) + demo + beta (Supabase)
env -u DAFTAR_OWN ./build.sh _site.html >/dev/null
python3 patch_demo.py _site.html _demo.html >/dev/null
python3 patch_beta.py _demo.html _beta.html >/dev/null
python3 wrap.py _beta.html "$OUT/beta/index.html"; assets beta "$OUT/beta"

# the shared space (#115). It knows nothing about the address it is on, so moving it is only this folder and a new link. Not in previews:
# they have no Supabase project
python3 build_space.py "$OUT/space/index.html"

rm -f _live.html _site.html _demo.html _beta.html
touch "$OUT/.nojekyll"
echo "built site into $OUT"
