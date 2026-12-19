#!/bin/sh
# src/ -> one page fragment at $1 (relative to dev/). build.py explains the src/ layout.
# $2 = "test" makes the trial build: the trial title and banner, then patch_stage.py (its own storage and data branch).
# DAFTAR_OWN=1 adds the owner-only parts (Malek's own notebook). Writes only $1 (and _stage.html for a moment in test mode).
set -e
cd "$(dirname "$0")"
if [ "$2" = "test" ]; then
  python3 build.py _stage.html test
  python3 patch_stage.py _stage.html "$1"
  rm -f _stage.html
else
  python3 build.py "$1"
fi
