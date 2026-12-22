#!/bin/sh
# sh scripts/build.sh OUT [test]: src/ -> one page fragment at OUT (a relative OUT goes in build/). build.py explains the modes and the src/ layout.
set -e
cd "$(dirname "$0")/.."
mkdir -p build
cd build
python3 ../scripts/build.py "$@"
