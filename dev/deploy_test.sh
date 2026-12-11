#!/bin/sh
# every change goes to the TRIAL copy first (test/, Malek's data on the test branch). Friends' beta (beta/) only changes with ./deploy_beta.sh,
# and the real notebook (index.html) only when Malek says so -> deploy_live.sh. The old friends demo (demo/) was retired on 1 Nov 2026.
# usage: ./deploy_test.sh "وصف التعديل"     (SITE_REPO = clone of MalekAhmed01/daftar-malek, default ../../daftar-malek)
set -e
cd "$(dirname "$0")"; DEV="$(pwd)"; SITE="${SITE_REPO:-$DEV/..}"
./build.sh stage.html test >/dev/null && python3 wrap.py stage.html stage_full.html
cd "$SITE" && git pull -q && cp "$DEV/stage_full.html" test/index.html
cp "$DEV"/pwa/test/icon-*.png "$DEV"/pwa/test/manifest.webmanifest test/
git add test && git commit -qm "تجربة: $1" && git push -q && git log --oneline -1
