#!/bin/sh
# t_demo was taken out on 9 Dec 2026: it tests the retired 1-Nov demo build (stale demo_full.html) and is flaky (passes ~1 run in 2 on the same file). File kept.
cd "$(dirname "$0")"
for t in t_fold t_days t_pomo_btn t_pomo2 t_pick t_cal t_notes t_cl t_promote t_set t_over t_ux t_partial t_rep t_ai t_demo_ai t_areas t_edge t_ux2 t_kind stage_test t_v3a t_course2 t_goals t_secs t_lib t_shell t_today4 t_donedate t_fixes25 t_search t_books t_team t_lesfix t_keepdrag t_keep2 t_projpage t_projmeta t_worktabs t_resp t_keep3 t_routes t_ios t_calm t_detail t_longlists t_lighter t_beta t_tour t_dock t_beta_views t_sidefold t_edmore t_cleanup1 t_nov26 t_taskfix t_content t_hierfix t_undo t_harden t_harden_beta t_whatsnew t_menu t_barfix t_dayother t_pomosub t_pomoretask t_eventlog t_silent t_evui t_evmain t_evmain_guard t_theme t_menuall t_a11y t_aiauth t_dsheet t_sleepcal t_habits t_money t_newver; do echo "$t: $(timeout 120 python3 $t.py 2>&1 | grep -E 'FAIL|failures|Error' | tr '\n' ' ')"; done
echo "gh: $(timeout 150 python3 gh_test.py ../site2.html 2>&1 | grep -E 'FAIL|failures|Error'| tr '\n' ' ')"
echo "parser: $(node meet_t.js | tail -1)"
