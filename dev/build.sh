#!/bin/sh
# original.html -> every patch in order -> $1
# $2 = "test" adds the trial banner and title
set -e
cd "$(dirname "$0")"
python3 patch_subtasks.py original.html _s1.html $2
python3 patch_colors.py   _s1.html _s2.html
python3 patch_areas.py    _s2.html _s3.html
python3 patch_clients.py  _s3.html _s4.html
python3 patch_simplify.py _s4.html _s5.html
python3 patch_chart.py    _s5.html _s6.html
python3 patch_ui.py       _s6.html _s7.html
python3 patch_pomo.py     _s7.html _s8.html
python3 patch_polish.py   _s8.html _s9.html
python3 patch_next.py     _s9.html _s9b.html
python3 patch_v3.py       _s9b.html _s9c.html $2
python3 patch_github.py   _s9c.html _s10.html
if [ "$2" = "test" ]; then python3 patch_stage.py _s10.html "$1"; else cp _s10.html "$1"; fi
rm -f _s1.html _s2.html _s3.html _s4.html _s5.html _s6.html _s7.html _s8.html _s9.html _s9b.html _s9c.html _s10.html
