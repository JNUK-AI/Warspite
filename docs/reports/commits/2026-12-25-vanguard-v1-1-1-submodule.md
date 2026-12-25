## Executive Summary

This initial commit establishes the Warspite Git repository and integrates Vanguard `v1.1.1` (`eae7e342a2ea447452ddf55796b77f170fc13114`) as a Git submodule at `tools/vanguard`. It wires `VanguardGates.cmake` into CMake with compiler label isolation, installs the three Vanguard Git hooks, updates the verification runner and revision pins, and preserves the `WS-000` Issue 0.16 draft state. Full sanitised verification passed all automatic checks (`passed: true`, `complete: true`); release remains blocked at priority 2 awaiting human editor and independent reviewer decisions.

## Architecture and Gate Integration Flow

Warspite invokes the single pinned Vanguard submodule through three entry points without duplicating rules or creating recursive test execution. `CMakeLists.txt` registers `VanguardGates.cmake` while labelling `cart_module` as `compiler`, so `test-matrix` executes `ctest -L compiler` rather than re-entering `sysml_verify` or `test_matrix_check`. `verify.sh` delegates directly to `tools/vanguard/vanguard.py`, and the installed Git hooks enforce formatting, `ASD-STE100`, coding standards, commit engineering reports, and formal verification.

```mermaid
flowchart TD
    Repo["Warspite Repository (main)"] --> Sub["Git Submodule: tools/vanguard (v1.1.1)"]
    Sub --> CLI["tools/vanguard/vanguard.py"]
    Sub --> CMakeGate["tools/vanguard/cmake/VanguardGates.cmake"]
    CMake["CMakeLists.txt"] --> CMakeGate
    CMake --> Cart["CTest: cart_module (LABELS compiler)"]
    CMakeGate --> CTestGates["9 Vanguard CTest Gates"]
    Verify["verify.sh (WARSPITE_SANITISE=ON)"] --> CLI
    Hooks[".git/hooks/{pre-commit,commit-msg,pre-push}"] --> CLI
    Manifest["vanguard.toml (compiler_ctest label=compiler)"] --> Cart
    Manifest --> CLI
```

The `verification/standard.py` file audit accepts `.gitmodules` and external submodule files under `tools/vanguard/` while still rejecting stray untraced files anywhere else under `tools/` or `src/`. Historical archives under `history/` and review records under `docs/reviews/` remain byte-for-byte unchanged.

## Formal Verification Model

Requirement and symbol traceability closure requires every declared requirement in the `SysML` v2 model to resolve to a verified trace and every implementation symbol in `src/` and `verification/ws000.py` to satisfy at least one leaf requirement:

$$
|R| = 39, \quad |S_{\text{traced}}| = 140, \quad |S_{\text{orphan}}| = 0
$$

The `WS-000` Issue 0.16 `Z3` proof harness executes 66 primary decision queries and 259 auxiliary branch, partition, priority, and single-fault queries with a 2000 ms per-query limit:

$$
Q_{\text{total}} = Q_{\text{decision}} + Q_{\text{auxiliary}} = 66 + 259 = 325
$$

Release eligibility priority evaluates automatic evidence first (`e`), followed by complete human review (`r`), and open defects (`d`):

$$
p(e, r, d) = \begin{cases} 1 & \text{if } \neg e, \\ 2 & \text{if } e \land \neg r, \\ 3 & \text{if } e \land r \land d, \\ 4 & \text{if } e \land r \land \neg d. \end{cases}
$$

With all automatic checks green ($e = \text{true}$) and human approvals intentionally left empty in `verification/decisions.json` ($r = \text{false}$), the decision model yields $p = 2$.

## Quantitative Findings and Metrics

```mermaid
xychart-beta
    title "Executed Verification and Coverage Counts"
    x-axis ["Draft tests", "SMT searches", "Traced symbols", "Requirements", "Matrix gates", "CTest targets"]
    y-axis "Count" 0 --> 400
    bar [373, 325, 140, 39, 15, 10]
```

| Metric | Value | Notes |
| --- | --- | --- |
| Vanguard revision | `eae7e342a2ea447452ddf55796b77f170fc13114` | Tag `v1.1.1` at `tools/vanguard` |
| Python / C++23 coding inventory | 16 Python, 3 C++23 | 0 findings, 0 C++23 exemptions on both `libclang` and `json` backends |
| `ASD-STE100` prose check | 26 files, 2164 sentences | Passed |
| `Z3` `ws000.py` proof time | 77.973 s | Limit 90 s; 2000 ms per query |
| Full test matrix | 15 gates, 11/11 categories | 0 waivers; peak RSS 256160 kB (`compiler_sanitisers`) |
| Compiler test suites | 11 system + 1 CTest | Normal and sanitised builds passed 384 linked tests each |

## Verification Evidence

The `v1.1.0` to `v1.1.1` diff touched zero files in `rules/` or `cmake/`, resolving `MISRA-M23-023` cast/promotion and `MISRA-M23-019` implicit-`this` false positives with no normative conflict against `SPEC.md` or `WS-000.md`.

- **Support unit tests**: `python3 -m unittest -v verification.test_standard` passed 7/7 tests after confirming `test_untraced_header` failed before updating `verification/standard.py`.
- **Dual C++23 AST backend parity (`clang++` 22.1.8)**: Both `libclang` and `json` (with `clang_timeout_s = 120.0`, since the default 30 s timed out on full JSON AST dumps) reported `python=16, cpp=3, cpp23_exemptions=0, findings=0`.
- **CTest & Git hooks**: `ctest --test-dir build -N` registered 10 targets; `cart_module` (`-L compiler`), `webkit_format_check`, `ste100_style_check`, `module_dag_check`, `code_standards_check`, and `.git/hooks/pre-commit` all passed.
- **Full sanitised run**: `ASAN_OPTIONS=detect_leaks=0 WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ sh verify.sh` completed run `17b2b9e7d2fd4ce4a0cd9427e6f5b145` with exit status 0 and all five independent Vanguard checks (`format`, `doxygen`, `code-standards`, `coverage`, `sanitisers`) passing.
- **Review decision check**: `/home/jon/.venv/bin/python3 -m verification.record review` confirmed `passed: true`, `complete: true`, `eligible: false`, and `priority: 2` in `build/verification/ws000-decision.json`. Memory leak detection remained disabled (`ASAN_OPTIONS=detect_leaks=0`).
