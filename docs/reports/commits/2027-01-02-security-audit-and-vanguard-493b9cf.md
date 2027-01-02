# Warspite 2027 Security Audit and Vanguard cfc7e56 Adoption

## Executive Summary

This commit resolves eight security, reliability, and performance findings recorded as `ESC-2027-001` through `ESC-2027-008` (`WP-26`), preserves the earlier `WP-25` Vanguard `b74df42` adoption record, and adjudicates all `18` Warspite escape records while advancing the `tools/vanguard` submodule to `cfc7e56b6f378ab51d4478bdc4996069cebc5b77` (`WP-27`, merging `493b9cf` with upstream `8f48bb2`). Across `34` non-report files, the change adds `632` lines and removes `120` lines to harden bytecode verification, runtime and JSON boundary validation, LLVM `libc++` compatibility, sandboxed WS-002 benchmarking, and archive extraction safety. All applicable host verification gates pass with zero waivers, zero suppressions, and zero assurance-debt blockers, while preserving parent commit `ae84f45624e8d98b79db36c5c2a57114ac877969` and the open WS-000 Issue 0.16 human-review hold.

## Architecture and Behaviour

The changes span three coordinated layers without modifying historical standards drafts (`WS-000.md`, `WS-001.md`, `WS-002.md`, `history/**`), `vanguard.toml`, or `verification/toolchain.lock`:

- **Bytecode verifier and formal model (`ESC-2027-001`, `ESC-2027-002`, `ESC-2027-003`):** `src/compiler/bc_flow.hpp` and `src/compiler/bc_verify.hpp` enforce sum-kind checks on union tag instructions, reject refinement propagation across jump-join boundaries, and reject non-zero unused instruction operands. Matching SysML verification traces and three Z3 SMT proof obligations (`bc_unused_operands_zero`, `bc_tag_requires_sum_kind`, `bc_no_refinement_across_jump_join`) are added in `models/sysml/warspite_verification.sysml` and `verification/smt/bytecode_verifier.py`.
- **VM boundary, compiler portability, and host harness (`ESC-2027-004`, `ESC-2027-005`, `ESC-2027-008`):** `src/compiler/vm_exec.hpp`, `src/compiler/vm_stdio.hpp`, `src/compiler/vm_json_parse.hpp`, `src/compiler/vm_ops.hpp`, and `src/compiler/main.cpp` validate non-finite floating-point inputs, tighten scripted capability JSON protocol checks, and cache boundary clones to avoid redundant serialisation. `src/compiler/lexer.hpp` provides an LLVM 19 `libc++` fallback for floating-point parsing, and `test_warspite.py` adds a Node 20 `structuredClone` fallback.
- **WS-002 benchmark isolation, provisioning safety, and Vanguard `cfc7e56` (`ESC-2027-006`, `ESC-2027-007`, `WP-27`):** `benchmarks/runtime.py`, `benchmarks/runner.py`, and `benchmarks/corpus.py` isolate sandboxed benchmark execution and guard archive extraction against path traversal. The `tools/vanguard` submodule advances to `cfc7e56b6f378ab51d4478bdc4996069cebc5b77` (merging `493b9cf` with upstream `8f48bb2`), adding four reusable rules (`CPP_THROW_OBJECT_SLICING`, `PY_ARCHIVE_PATH_TRAVERSAL`, `PY_UNBOUNDED_NETWORK_CALL`, `ESCAPE_FILENAME_ID_MISMATCH`), hardened `SMT_TAUTOLOGICAL_PROVE_CALL`, a `30 s` download timeout in `provision_tools.py`, and full self-hosting closure (`40` rules, `40` paired corpus fixtures, `302` requirements).

```mermaid
flowchart TD
    Esc["18 Escape Records (ESC-2026-001..010, ESC-2027-001..008)"] --> BC["Bytecode Verifier and Z3 SMT (bc_flow.hpp, bc_verify.hpp)"]
    Esc --> VM["VM and JSON Boundary (vm_exec.hpp, vm_stdio.hpp, vm_json_parse.hpp)"]
    Esc --> BM["WS-002 Runner and Archive Safety (benchmarks/*.py)"]
    Esc --> VG["Vanguard cfc7e56 (40 rules, 40 fixtures, 302 reqs)"]
    BC --> G["Host Verification Gates (0 waivers, 0 blockers)"]
    VM --> G
    BM --> G
    VG --> G
    G --> H["Parent ae84f45 Preserved; Human-Review Hold Open"]
```

## Formal Model and Analysis

Let $C_{\text{4aaa70e}}$, $C_{\text{b74df42}}$, $C_{\text{493b9cf}}$, and $C_{\text{cfc7e56}}$ denote the previously pinned, intermediate, local rule, and merged Vanguard revisions. The submodule history preserves all prior revisions on the merged line:

$$
C_{\text{4aaa70e}} \prec C_{\text{b74df42}} \prec C_{\text{493b9cf}} \prec C_{\text{cfc7e56}}
$$

The `18` adjudicated escape records partition cleanly into rules already covered by `b74df42` (`ESC-2026-006`, `008`, `009`, `010`), project-local domain or harness semantics (`ESC-2026-001`..`005`, `007`; `ESC-2027-001`..`003`, `005`, `006`, `008`), and records that yielded new reusable Vanguard rules in `493b9cf` (`ESC-2027-004`, `ESC-2027-007`):

$$
|\mathcal{E}| = 4 + 12 + 2 = 18
$$

Across the `34` non-report files (`26` modified files and `8` new escape records of `22` lines each), the exact Git line delta and total churn are:

$$
\Delta L = L_{\text{added}} - L_{\text{deleted}} = 632 - 120 = 512, \qquad L_{\text{churn}} = L_{\text{added}} + L_{\text{deleted}} = 752
$$

## Quantitative Results

```mermaid
xychart-beta
    title "Non-report diff across 34 files"
    x-axis ["Added", "Deleted", "Net delta", "Total churn"]
    y-axis "Lines" 0 --> 800
    bar [632, 120, 512, 752]
```

| Metric | Measured result | Status |
| --- | --- | --- |
| Non-report diff | `34` files (`26` modified, `8` added), `+632`/`-120`, net `+512`, churn `752` lines | Recorded from Git numstat |
| Standard inventory | `408` linked tests (`verification.standard --check`) | Pass |
| Standard unit tests | `12/12` passed (`verification.test_standard`) | Pass |
| ASD-STE100 | `92` files, `4282` sentences | Pass |
| DAG check | Module and library isolation verified | Pass |
| Code standards | `python=50`, `cpp=22`, `libclang` AST backend, `findings=0` | Pass |
| Doxygen coverage | `421` declarations, `100%` documented | Pass |
| Escape registry | `18` records, `vanguard=cfc7e56b6f37` | Pass |
| Assurance debt | `18` items, `blockers=0` | Pass |
| Bytecode Z3 SMT proofs | `verification/smt/bytecode_verifier.py` (`3` new obligations added) | Pass |
| WS-000 test suite | `373/373` passed (`test_ws000`) | Pass |
| Compiler and foundation tests | `20/20` passed (`test_warspite`, `test_foundations`) | Pass |
| Benchmark tests | `12/15` native (`3` require offline TypeScript `5.8.3` tarball) | Recorded host limit |

## Verification Evidence

- Pre-commit and repository checks run cleanly against Vanguard `cfc7e56b6f378ab51d4478bdc4996069cebc5b77` with the `libclang` C++ AST backend (`python=50`, `cpp=22`, `findings=0`):
  - `python3 -m verification.standard --check` (`408` linked tests)
  - `python3 tools/vanguard/vanguard.py ste100 .` (`92` files, `4282` sentences)
  - `python3 tools/vanguard/vanguard.py dag .`
  - `python3 tools/vanguard/vanguard.py code-standards . build` (`findings=0`)
  - `python3 tools/vanguard/vanguard.py escape-check .` (`18` records, `vanguard=cfc7e56b6f37`)
  - `python3 tools/vanguard/vanguard.py assurance-debt .` (`18` items, `blockers=0`)
  - `python3 tools/vanguard/vanguard.py commit-report . --report-file docs/reports/commits/2027-01-02-security-audit-and-vanguard-493b9cf.md`
- Parent commit `ae84f45624e8d98b79db36c5c2a57114ac877969` is preserved unchanged in history because `ESC-2027-001.json` through `ESC-2027-008.json` reference it as `observed_revision`.
- Vanguard `cfc7e56b6f378ab51d4478bdc4996069cebc5b77` passed full self-hosting `python3 vanguard.py sysml-verify . build` (`302` requirements, `1187` symbols, `19/19` Z3 SMT, `TLC`, `11/11` test-matrix disciplines, `code-standards` `0` findings, `rule-audit` `40`, `rule-test` `40/40`, `commit-report --rev HEAD` PASS).
- Host environment limit: this offline Debian host runs Clang 19 and Node 20 without the offline TypeScript `5.8.3` tarball, accounting for the `3/15` skipped or failing TypeScript-dependent cases in `test_benchmarks.py` and the Clang 19 versus Clang 22 formatting difference relative to the pinned Fedora 44 CI container (`ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`).
- No waivers, ignorelists, suppressions, or attribution trailers were added. The open WS-000 Issue 0.16 human-review hold remains unchanged.
