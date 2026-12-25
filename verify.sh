#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset WARSPITE_TEST_BINARY
export VANGUARD_DIR="${VANGUARD_DIR:-$PWD/tools/vanguard}"
export VANGUARD_TOOLS_DIR="${VANGUARD_TOOLS_DIR:-$PWD/../Vanguard/.cache/verify-tools}"
export CCACHE_DIR="${CCACHE_DIR:-$PWD/build/ccache}"
exec python3 -m verification.record run
