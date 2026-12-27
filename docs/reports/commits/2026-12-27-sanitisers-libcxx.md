## Executive Summary

This commit switches Clang's `[sanitisers]` test and fuzz targets (`warspite_host` and `warspite_fuzz`) to LLVM `libc++` (`-stdlib=libc++`), installs `libcxx-devel` in both container recipes, and updates the pinned offline Podman verification image to `localhost/warspite-verify@sha256:10e2e2115d7ccd0fb1af4c737fb5912a0879dfce48bed565bcea86662975a3d6`. This resolves the host GCC 16 `libstdc++` intentional unsigned-wraparound incompatibility under `-fsanitize=unsigned-integer-overflow -fno-sanitize-recover=all` without adding any suppression, ignorelist, or waiver. Full `sysml-verify` now exits `0` across all `19` SMT proofs, `19/19` test-matrix gates, and `11/11` testing categories (`waivers=0`). The open WS-000 Issue 0.16 human-review hold remains intact.

## Architecture and Behaviour

Two distinct GCC 16 `libstdc++` system headers intentionally rely on modulo-$2^w$ unsigned wraparound: `ext/atomicity.h:120:9` (`2u + 4294967295u` in single-threaded atomic decrement) and `bits/stl_uninitialized.h:491:17` (`for (; __n--; ++__first)` in `std::__do_uninit_fill_n`). Although unsigned wraparound is well defined in C++, Clang's `-fsanitize=unsigned-integer-overflow -fno-sanitize-recover=all` traps on every occurrence including inlined system headers.

Switching both `[sanitisers]` targets in `vanguard.toml` (and their mirrored expectation in `verification/ws000_audit.py`) to `-stdlib=libc++` preserves full unsigned-integer-overflow checking across Warspite and standard-library code without modifying `src/compiler/vm_stdio.hpp` or weakening coverage denominators (`4978/314/11681`). Both `docker/podman.Containerfile` and `docker/ci.Dockerfile` now install `libcxx-devel` (`22.1.8-4.fc44`).

```mermaid
flowchart TD
    L["GCC 16 libstdc++ intentional wraparound"] --> F["Traps under Clang unsigned-integer-overflow"]
    C["LLVM libc++ (-stdlib=libc++)"] --> T["warspite_host and warspite_fuzz"]
    D["docker/podman.Containerfile and ci.Dockerfile"] --> I["localhost/warspite-verify@sha256:10e2e211..."]
    T --> S["compiler_sanitisers PASS (zero suppressions)"]
    I --> V["vanguard.toml [environment] and ws000_audit.py"]
    S --> M["sysml-verify PASS (19/19 gates, 11/11 categories)"]
    V --> M
```

## Formal Model and Analysis

For an unsigned $w$-bit integer operand $u \in [0, 2^w - 1]$, C++ specifies modular arithmetic:

$$
u \ominus_w 1 \equiv (u - 1) \bmod 2^w
$$

In `std::__do_uninit_fill_n`, evaluating `__n--` when $u = 0$ yields $2^w - 1$, which is valid modular arithmetic but violates Clang's non-UB overflow check. Using LLVM `libc++` preserves exact C++23 semantics across all Warspite headers while keeping the strict sanitiser predicate unchanged:

$$
\text{flags} = \{\text{-std=c++23},\; \text{-stdlib=libc++},\; \text{-fsanitize=address,undefined,unsigned-integer-overflow},\; \text{-fno-sanitize-recover=all}\}
$$

The staged non-report line delta measured by `git diff --cached --numstat` across $5$ files (excluding this report) is:

$$
\Delta L = L_{\text{added}} - L_{\text{deleted}} = 26 - 6 = 20
$$

Total non-report churn is $L_{\text{added}} + L_{\text{deleted}} = 26 + 6 = 32$ lines.

## Quantitative Results

```mermaid
xychart-beta
    title "Staged non-report line changes"
    x-axis ["Added", "Deleted", "Total churn"]
    y-axis "Lines" 0 --> 40
    bar [26, 6, 32]
```

| Metric | Measured result | Status |
| --- | --- | --- |
| Non-report diff | `5` files, `+26`/`-6`, `32` total lines | Recorded from Git numstat |
| Standard inventory | `408` linked tests | Pass |
| Standard unit tests | `12` tests (`9.265 s`) | Pass |
| WebKit format | `22` files | Pass |
| ASD-STE100 | `86` files, `4153` sentences | Pass |
| Code standards | `python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0` | Pass |
| DAG check | Module and library isolation verified | Pass |
| Environment check | `provider=oci`, `4` tools pinned, Podman `5.8.11` | Pass |
| Sanitisers (`libc++`) | `warspite_fuzz` (`5000` runs) and `warspite_host` | Pass |
| SMT proofs | `19/19` passed (`ws000.py` in `133.536 s`) | Pass |
| Full test matrix | `profile=full`, `gates=19`, `categories=11/11`, `waivers=0` | Pass |
| `sysml-verify` | Exit `0` (`sysml_verify passed.`) | Pass |

## Verification Evidence

- `python3 tools/vanguard/vanguard.py sanitisers . build` exited `0`, passing `warspite_fuzz` (`-runs=5000 -max_len=512 -seed=9 -timeout=5`) and `warspite_host` (ASan+UBSan+unsigned-integer-overflow) with zero suppressions or waivers.
- `python3 -m verification.standard --check` passed (`408` linked tests) and `python3 -m unittest verification.test_standard -v` passed `12` tests (`9.265 s`).
- `format` (`22` files), `ste100` (`86` files, `4153` sentences), `code-standards` (`python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0`), `dag`, and `environment-check` (`provider=oci`, `4` tools pinned) all passed.
- `podman build` rebuilt `localhost/warspite-verify:local` (`34e158565223`, digest `localhost/warspite-verify@sha256:10e2e2115d7ccd0fb1af4c737fb5912a0879dfce48bed565bcea86662975a3d6`) with `libcxx-devel 22.1.8-4.fc44`; all five `SHA-256` checks passed.
- `VANGUARD_TOOLS_DIR=build/vanguard-tools python3 tools/vanguard/vanguard.py sysml-verify . build` exited `0`: `toolchain.lock` (`4` tools), `syster` (`8` files), `@NormativeRef` (`108` requirements, `100%`), zero-orphan (`27` files, `450` symbols), proof hygiene (`19` SMT scripts), all `19/19` SMT proofs, and `Test matrix passed (profile=full, gates=19, categories=11/11, waivers=0)` including `compiler_sanitisers` (`2` checks, `76.086 s`, `919720 kB` RSS).
- `evidence-check . build` cleared `test_matrix`, `STALE_PROVENANCE`, `RUN_MANIFEST_MISMATCH`, and `SOURCE_DRIFT_DETECTED`; only `MISSING_EVIDENCE_SECTION` for bundle-level `traceability`, `formal_verification`, and `negative_fixtures` remains without a release bundle.
- `src/compiler/vm_stdio.hpp` was reverted to `HEAD` so no speculative code change or coverage denominator update was needed. No waivers, ignorelists, or suppressions were introduced. The WS-000 Issue 0.16 human-review hold remains open.
