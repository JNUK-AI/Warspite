# Warspite workbench packages

Use the local changes on base 7de0b949540564188ad6406ad62866a3cda06def.
Use VictoriOS libraries on base 935db0a43f2a9fecf995baba2cb69cf0434f1292.
Vanguard owns the report on base 1cd4af6278d2a858c381fcbcb10ac9fa7e84941f.

| Package | Contract and evidence |
| --- | --- |
| WS-01 | [History profile](verification/history-profile.md). Version 0.1 describes grants, limits and errors. |
| WS-02 | [Host review](docs/reviews/WS-02-history.md). Exercise revocation, invalid text, denied paths and typed JSON fields. |
| WS-03 | [WSBC v1](verification/wsbc/v1/README.md). Two modules, 13 calls and nine invalid variants. |
| WS-04 | The linked stdin runner replays the corpus and conformance cases. Keep the in-tree reference for comparison. |
| WS-05 | [Scene grants](verification/scene-profile.md). The scene tests exercise all three grants. Orion replays seven transitions. |
| WS-06 | [Summary reducer](examples/scores.ws). Three saved inputs matched the Python summary tables. The host groups attempts and renders Markdown. |
| WS-07 | Defer direct WebAssembly emission. Retain ECMAScript for the browser. |

## Reproduction

Run from this checkout. Use the pinned Vanguard tools and the build instructions in the README.

```sh
cmake -S . -B build/linked -G Ninja -DCMAKE_CXX_COMPILER=/usr/bin/clang++ -DWARSPITE_WSBC_DIR="$PWD/../victorios/userspace/libs/wsbc"
cmake --build build/linked
ctest --test-dir build/linked -R '^(wsbc_parity|cart_module)$'
WARSPITE_TEST_BINARY="$PWD/build/linked/warspite" python3 -m verification.standard
node verification/wsbc/replay.mjs build/linked/warspite ../victorios/build/userspace/libs/wsbc/wsbc-run
sh verify.sh
WARSPITE_SANITISE=ON sh verify.sh
(cd ../Vanguard && sh scripts/history/build.sh && sh scripts/migration/build.sh && sh scripts/migration/clean.sh)
```

WS-06 uses a separate compiler built from the base revision. Compare both targets for six application sources.
The pinned compiler has a known empty default defect. Use explicit alternatives in the pilot.
The [incident](verification/escapes/ESC-2026-001.json) records the failure and correction.
[History tests](tests/history.mjs) exercise both branches with a deadline and check budget use.
Review the release decision separately. Automatic checks cannot supply editor appointments or human review.

## WS-07 measurement

Run `python3 -m tests.accept_explorer` from Vanguard.
The target is at most 16.7 ms at the 95th percentile for 100 paired scene updates.
The generated rule module must fit within 32 KiB. Exclude canvas painting from the rule measurement.
Use one warm-up batch and 50 measured batches with the actual Orion module.
Firefox 162 on Linux x86-64 measured 1 ms at the 95th percentile and 2 ms maximum.
The generated module occupied 26206 bytes. Both targets passed.
Defer WS-08 and VG-10. Repeat the measurement if the browser workload changes.
