# WS-02 history host verification

This record covers the [history profile](../../verification/history-profile.md) against Warspite `7de0b94`.
The reviewed Vanguard revision was `4aaa70e59005e1c3584669ef3e1dd5796cb43840`.
The VictoriOS JSON library tree was `d7961f735befce3a95a2e24eac5165aa358404a9`.
The local copy of the Vanguard input corpus matched blob `5fe163d5464e71080bc50232df6e2fc1ddb80732`.
The routing policy covers fixture generation for VG-01 and VO-01 only. This run reused the approved inputs.

## Reproduction

Use Linux with Node.js 22. Follow the [pilot instructions](../../README.md#read-an-assurance-history-directory-ws-02).
Run both verification profiles from the Warspite root with the pinned toolchain.

```sh
export VANGUARD_DIR="$PWD/tools/vanguard"
export VANGUARD_TOOLS_DIR="$PWD/build/vanguard-tools"
sh examples/build-history.sh
sh verify.sh
WARSPITE_SANITISE=ON sh verify.sh
node tests/history.mjs build/sanitised/warspite build/history-json
```

## Evidence

| Run | Result |
| --- | --- |
| Normal `6cfe2f252057482ea4e9d0e96299e60b` | 408 conformance tests passed |
| Sanitised `b99412f1ef2649c5aacd3fecd1f43fab` | 408 conformance tests passed under instrumentation |
| Each test matrix | 20 gates, 11 categories, no waivers and 96 measured history calls |
| Additional codec run | All 96 calls passed with the helper and JSON sources built with Clang address and undefined behaviour sanitisers |
| Additional permission check | 100 calls on an unreadable regular file returned denied with no growth in the descriptor count |

The seven runtime traces use the history integration gate.
The original 16-state memory model checks one authorised read and detects an omitted permission check.
The Linux tests exercise actual grants, replacement after open, return and trap expiry, bounds and repeated errors.
Both matrices ran with the sibling JSON library present. The process checks covered success, denial and syntax errors.

The compiler inventory remains 22 C++ files with libclang and 50 Python files.
The example codec builds separately with strict C++23 warnings. The compiler inventory does not cover the helper.
The model does not prove filesystem isolation. The host assumes a trusted launcher, a stable working directory and Linux descriptor paths.
The snapshot freezes data before returning names. It does not provide a transaction across concurrent writers.
The next report package owns identity, metrics and exact diagnostic wording.
The technical run passed. Human release review remains outstanding.
