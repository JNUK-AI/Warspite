#!/bin/sh
# REQ-HIST-007. Build the pilot without changing the compiler dependencies.
set -eu
cd "$(dirname "$0")/.."
json=${VICTORIOS_JSON_DIR:-../victorios/userspace/libs/json}
if [ "$#" -eq 0 ]; then
    cmake -S . -B build
    cmake --build build --target warspite
    set -- build/warspite
fi
"$1" examples/history.ws >build/history.mjs
"${CXX:-c++}" -std=c++23 -Wall -Wextra -Wpedantic -Werror -I"$json/include" \
    examples/history-json.cpp "$json/src/Parser.cpp" "$json/src/Value.cpp" \
    "$json/src/Serializer.cpp" -o build/history-json
