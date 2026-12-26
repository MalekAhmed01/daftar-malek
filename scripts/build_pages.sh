#!/bin/sh
# Builds every page the tests open. Runs from any folder (sh scripts/build_pages.sh). They go in build/, which git ignores.
# The outputs are fixed shared names, so never run two of these at the same time in one checkout.
set -e
cd "$(dirname "$0")/.."
mkdir -p build
cd build
S=../scripts
# the notebook on GitHub, for the tests only (harness.py default) -> stage.html, stage_full.html
# with the shared clients, on an invented Supabase project (sb_mock.py, shared_mock.py)
DAFTAR_SB_URL=https://example-project.supabase.co DAFTAR_SB_KEY=sb_publishable_EXAMPLE_KEY_REPLACE_WITH_YOURS sh $S/build.sh stage.html test >/dev/null
python3 $S/wrap.py stage.html stage_full.html
# plain build, no owner parts and no Supabase project (t_eventlog_live, t_eventlog_plain) -> site.html, site_full.html
env -u DAFTAR_OWN -u DAFTAR_SB_URL -u DAFTAR_SB_KEY sh $S/build.sh site.html >/dev/null
python3 $S/wrap.py site.html site_full.html
# plain build, unwrapped fragment (suite.sh "gh": gh_test.py ../build/site2.html wraps it itself)
cp site.html site2.html
# retired demo = plain build + patch_demo (t_demo, t_demo_ai) -> demo.html, demo_full.html
python3 $S/patch_demo.py site.html demo.html >/dev/null
python3 $S/wrap.py demo.html demo_full.html
# friends' beta = demo + patch_beta (t_beta, t_beta_views, t_harden_beta, t_whatsnew, t_aiauth) -> beta_full.html
# The tests expect the placeholder Supabase URL/key that patch_beta.py uses by default, so the real ones must not leak in.
env -u DAFTAR_SB_URL -u DAFTAR_SB_KEY python3 $S/patch_beta.py demo.html _sbeta.html >/dev/null
python3 $S/wrap.py _sbeta.html beta_full.html
# the trial copy (/test/ and previews) = that page with its rows in the browser -> trial_full.html (t_trial, t_csp, t_build)
python3 $S/patch_trial.py _sbeta.html _trial.html >/dev/null
python3 $S/wrap.py _trial.html trial_full.html
rm -f _sbeta.html _trial.html
