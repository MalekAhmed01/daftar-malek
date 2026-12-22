#!/bin/sh
# Builds every page the tests open. Runs from any folder (sh build_pages.sh). All outputs are git-ignored names.
# The outputs are fixed shared names, so never run two of these at the same time in one checkout.
set -e
cd "$(dirname "$0")"
# trial build (harness.py default)                       -> stage.html, stage_full.html
./build.sh stage.html test >/dev/null
python3 wrap.py stage.html stage_full.html
# plain build, no owner parts (t_evmain, t_evmain_guard) -> site.html, site_full.html
env -u DAFTAR_OWN ./build.sh site.html >/dev/null
python3 wrap.py site.html site_full.html
# plain build, unwrapped fragment (suite.sh "gh": gh_test.py ../site2.html wraps it itself)
cp site.html site2.html
# retired demo = plain build + patch_demo (t_demo, t_demo_ai) -> demo.html, demo_full.html
python3 patch_demo.py site.html demo.html >/dev/null
python3 wrap.py demo.html demo_full.html
# friends' beta = demo + patch_beta (t_beta, t_beta_views, t_harden_beta, t_whatsnew, t_aiauth) -> beta_full.html
# The tests expect the placeholder Supabase URL/key that patch_beta.py uses by default, so the real ones must not leak in.
env -u DAFTAR_SB_URL -u DAFTAR_SB_KEY python3 patch_beta.py demo.html _sbeta.html >/dev/null
python3 wrap.py _sbeta.html beta_full.html
rm -f _sbeta.html
# the shared space (t_space), with the same placeholder project                                -> space_full.html
env -u DAFTAR_SB_URL -u DAFTAR_SB_KEY python3 build_space.py space_full.html
