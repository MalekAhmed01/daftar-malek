#!/bin/sh
# ./build.sh OUT [test]: src/ -> one page fragment at OUT (relative to dev/). build.py explains the modes and the src/ layout.
set -e
cd "$(dirname "$0")"
python3 build.py "$@"
