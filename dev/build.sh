#!/bin/sh
# src/ -> one page fragment at $1 (relative to dev/). build.py explains the src/ layout and the build modes.
#   ./build.sh OUT                 plain build (no owner-only parts)
#   DAFTAR_OWN=1 ./build.sh OUT    Malek's own notebook (the deployed live page)
#   ./build.sh OUT test            the trial copy (owner parts, trial title and banner, patch_stage.py)
set -e
cd "$(dirname "$0")"
python3 build.py "$@"
