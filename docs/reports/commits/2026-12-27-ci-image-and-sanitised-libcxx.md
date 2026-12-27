## Executive Summary

This commit resolves the GitHub Actions failure on `75bc67015f2f1b092f5dc3cb541c0c90525ac0c7` by pinning `.github/workflows/verify.yml` (and `AGENTS.md`) to the rebuilt `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7` image containing `libcxx-devel`, and by enabling `-stdlib=libc++` for the `WARSPITE_SANITISE` CMake build in `CMakeLists.txt`, `verification/record.py`, and `verification/ws000-register.json`. It also synchronises two stale register entries from commit `3766d57` (`test_07_four_target_benchmarks` script digest and `12` missing `--run-bc -` launches) and flushes the `WP-08` banner in `tests/warspite_gen.py`. The full `WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ sh verify.sh` suite now exits `0` across all `11/11` stages and all `5/5` independent Vanguard checks (`passed: true`, `complete: true`), while preserving the open human-review hold (`eligible: false`, `editor_blocked: true`).

## Architecture and Behaviour

The failed CI run used the previous container image (`ghcr.io/jnuk-ai/warspite-ci:cd2e8de699079bb0c5bb2d6f432e84cb35ccd961`), which lacked `libcxx-devel`. Inspecting the newly built `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7` image confirmed its `/opt/vanguard-tools/toolchain.lock` matches `verification/toolchain.lock` byte-for-byte.

A local probe of the `WARSPITE_SANITISE=ON` binary under Clang and GCC 16 `libstdc++` reproduced the same `ext/atomicity.h:120:9` unsigned-overflow trap on `test_06_bytecode_vm`. Adding `-stdlib=libc++` to `CMakeLists.txt` (compile and link options), `verification/ws000-register.json` (`instrumentation_options`), and `verification/record.py` (`len(options) != 3`) aligns the CMake sanitised build with Vanguard's `[sanitisers]` targets.

Running the full `verify.sh` suite then surfaced three follow-on defects masked by the earlier `sysml-verify` failure in commit `3766d57`:
- The `test_07_four_target_benchmarks` Node.js parity script digest in `verification/ws000-register.json` remained `f8c6e2a0…` after the `_VALUE_CODEC_JS` refactor in `benchmarks/runtime.py`; all `27` assertions remain identical.
- The `launches` array lacked the `12` `--run-bc -` executions inside `test_07_four_target_benchmarks` (`status: 0`, one per corpus task), bringing the total from `231` to `243` with all `222` prior and `9` subsequent entries unchanged.
- `tests/warspite_gen.py` printed the `WP-08 profile` banner without `flush=True`, causing buffered stdout to flush between `OK` and `WS-EXEC ` when `record.py` merges stderr and stdout.

```mermaid
flowchart TD
    I["ghcr.io/jnuk-ai/warspite-ci:75bc670..."] --> W[".github/workflows/verify.yml and AGENTS.md"]
    C["CMakeLists.txt -stdlib=libc++"] --> R["record.py and ws000-register.json"]
    B["test_07 digest + 12 launches"] --> R
    F["warspite_gen.py flush=True"] --> V["WARSPITE_SANITISE=ON sh verify.sh"]
    W --> V
    R --> V
    V --> D["11/11 stages + 5/5 independent checks PASS"]
```

## Formal Model and Analysis

For the compiler launch audit, let $L_{\text{obs}}$ be the sequence of observed compiler invocations and $L_{\text{reg}}$ the registered sequence. Partitioning around the `12` benchmark bytecode invocations yields:

$$
L_{\text{obs}}[1..222] = L_{\text{reg}}[1..222], \qquad |L_{\text{obs}}[223..234]| = 12, \qquad L_{\text{obs}}[235..243] = L_{\text{reg}}^{\text{old}}[223..231]
$$

Therefore $|L_{\text{obs}}| = 222 + 12 + 9 = 243$, preserving every prior and subsequent launch record verbatim.

The staged non-report line delta measured by `git diff --cached --numstat` across $7$ files (excluding this report) is:

$$
\Delta L = L_{\text{added}} - L_{\text{deleted}} = 222 - 53 = 169
$$

Total non-report churn is $L_{\text{added}} + L_{\text{deleted}} = 222 + 53 = 275$ lines.

## Quantitative Results

```mermaid
xychart-beta
    title "Staged non-report line changes"
    x-axis ["Added", "Deleted", "Total churn"]
    y-axis "Lines" 0 --> 300
    bar [222, 53, 275]
```

| Metric | Measured result | Status |
| --- | --- | --- |
| Non-report diff | `7` files, `+222`/`-53`, `275` total lines | Recorded from Git numstat |
| Standard inventory | `408` linked tests | Pass |
| Standard unit tests | `12` tests (`4.650 s`) | Pass |
| WebKit format | `22` files | Pass |
| ASD-STE100 | `86` files, `4153` sentences | Pass |
| Code standards | `python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0` | Pass |
| SMT proofs | `19/19` passed (`ws000.py` in `82.297 s`) | Pass |
| Full test matrix | `profile=full`, `gates=19`, `categories=11/11`, `waivers=0` | Pass |
| Compiler launches | `243/243` matched | Pass |
| Independent checks | `format`, `doxygen`, `code-standards`, `coverage`, `sanitisers` (`5/5` exit `0`) | Pass |
| Full `verify.sh` (`WARSPITE_SANITISE=ON`) | `11/11` stages exit `0` | Pass |
| Release decision | `passed: true`, `complete: true`, `eligible: false`, `editor_blocked: true` | Review hold preserved |

## Verification Evidence

- Pulled `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7` and confirmed `/opt/vanguard-tools/toolchain.lock` matches `verification/toolchain.lock` byte-for-byte.
- Quick gates passed: `standard` (`408` linked tests), `test_standard` (`12` tests), `ste100` (`86` files, `4153` sentences), `code-standards` (`python=50`, `cpp=22`, `findings=0`), `format` (`22` files), and `dag`.
- Full `WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ VANGUARD_TOOLS_DIR=build/vanguard-tools sh verify.sh` exited `0` in `7m51s`:
  - `toolchain.lock` (`4` tools), `syster` (`8` files), `@NormativeRef` (`108` requirements, `100%`), zero-orphan (`27` files, `450` symbols), proof hygiene (`19` SMT scripts), all `19/19` SMT proofs, and `Test matrix passed (profile=full, gates=19, categories=11/11, waivers=0)` including `compiler_sanitisers` (`2` checks, `49.319 s`, `920454 kB` RSS).
  - All `5/5` independent Vanguard checks returned `0`: `format`, `doxygen`, `code-standards`, `coverage`, and `sanitisers`.
  - Both `conformance` and `sanitised` passed all `408` tests and matched all `243` registered compiler launches.
  - `build/verification/ws000-decision.json` records `passed: true`, `complete: true`, `eligible: false`, `editor_blocked: true`, `priority: 2`.
- No waivers, ignorelists, suppressions, or changes to `verification/toolchain.lock` were introduced. The open WS-000 Issue 0.16 human-review hold remains intact.
