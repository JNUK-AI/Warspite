## Executive Summary

This commit implements the runtime correctness work packages, adopts reviewed Vanguard `978aa0b14c56adda93a639ea86fd8db14dc81cad`, enables SVG accessibility checking, and reorganises the README around a quick start and two accessible diagrams. It also moves `WS-001-REVIEW.md` into `docs/reviews`, corrects SysML ownership with atomic JSON scanner and output requirements, synchronises expanded verification observations, and isolates the benchmark missing-tool fixture. Existing normative requirements and expected runtime outcomes are preserved. Every pre-push gate now passes except the independently reproduced host libstdc++ sanitiser incompatibility; full release verification and the open human-review hold remain unresolved.

## Architecture and Behaviour

The runtime corrections cover structural equality, typed bytecode verification, immutable value storage, exact resource accounting, deterministic generated differential testing, and performance regressions. The JavaScript and bytecode backends remain subject to the same normative requirements and comparison evidence. Atomic JSON scanner and host-output leaves now have exact component ownership without changing existing requirement sentences. Vanguard checks the registered SVG diagrams for accessibility, while the README presents the compiler paths and verification flow before the detailed contributor references.

```mermaid
flowchart TD
    S["Normative standards"] --> C["Compiler and runtime corrections"]
    C --> B["JavaScript and bytecode backends"]
    B --> D["Differential and boundary regressions"]
    V["Reviewed Vanguard 978aa0b"] --> G["Format, STE100, code standards, and DAG"]
    D --> G
    G --> R["Evidence and remaining blockers"]
```

The storage migration keeps consumer access const and uses whole-value mutation. Resource accounting retains the specified evaluation order and invocation budget. No requirement, expected outcome, or verification coverage was weakened to obtain a pass.

## Formal Model and Analysis

Let $C$ denote the executed comparable cases. The differential evidence requires each observed value, category, budget, and transcript to match its independent expectation:

$$
\forall c \in C,\quad \text{observed}(c)=\text{expected}(c)
$$

The staged non-report line delta is calculated from the Git numstat evidence, excluding engineering reports:

$$
\Delta L=L_{\text{added}}-L_{\text{deleted}}=6802-1673=5129
$$

The total non-report churn is $6802+1673=8475$ lines across $57$ files. These measurements describe the complete change from the baseline; they do not claim that the external verification blockers have been resolved.

## Quantitative Results

```mermaid
xychart-beta
    title "Non-report line changes from baseline"
    x-axis ["Added", "Deleted", "Total churn"]
    y-axis "Lines" 0 --> 9000
    bar [6802, 1673, 8475]
```

| Metric | Measured result | Status |
| --- | --- | --- |
| Non-report diff | `57` files, `+6802`/`-1673`, `8475` total lines | Recorded from Git numstat |
| Standard inventory | `408` linked tests | Pass |
| SysML traceability | `108` requirements, `450` symbols, zero orphans | Pass |
| Pre-push gates | All listed gates pass except `compiler_sanitisers` | Blocked |
| ASD-STE100 | `86` files, `4153` sentences | Pass |
| Focused CTest gates | `4/4` passed | Pass |
| SVG accessibility | `2` checks; both direct audits report `issues=0` | Pass |
| Stateful differential fuzz | `5000` runs | Pass |
| Generated Release profile | `100000` cases | Pass |
| README | `909` words and `2` registered SVG diagrams | Complete |

## Verification Evidence

- `python3 -m verification.standard --check` passed with `408` linked tests.
- `ctest --test-dir build -R '^(webkit_format_check|ste100_style_check|code_standards_check|module_dag_check)$' --output-on-failure` passed all four gates.
- `python3 build/verification/svg_check.py` reported `issues=0` for both diagrams. The actual CTest matrix also passed `accessibility_svg_diagrams` with two checks.
- `python3 -m unittest test_ws000.Rules.test_review_files -v` passed. The relocated review has `69` resolving local links and no root-level copy.
- `cmake --build build -j2` and `git diff --check` passed. The Git pre-commit hook passed format, STE100, code standards, and DAG checks.
- Managed root pre-push process `process-d63534a7dc66-eb855b5b170d5bcb3cc6243f` used the provisioned `build/vanguard-tools`. All four tool pins passed. SysML validation passed eight files, normative references covered `108` requirements, and the zero-orphan audit checked `27` files and `450` symbols without component, binding, or fan-out violations.
- The same process passed all `19` SMT scripts and `373` WS-000 tests. It also passed SVG accessibility, benchmark coverage and system gates with `15` checks each, benchmark runtime smoke, compiler system with `20` checks, compiler CTest, and compiler coverage with `18` checks.
- The only failed pre-push gate was `compiler_sanitisers`, which exited `1` at GCC 16 libstdc++ `ext/atomicity.h:120`. Neither remote was updated. A minimal `std::make_shared` probe with identical Clang and sanitiser flags reproduced the same header, expression, and summary, isolating the failure to the host standard-library/sanitiser combination.
- The provisioned `syster` digest matches the lock and the pinned TypeScript bundle is present. The benchmark missing-tool regression now uses an empty mocked tools directory and passes in both host and provisioned environments.
- The latest complete normal and sanitised root profiles have not been rerun after these corrections. The WS-000 Issue 0.16 human-review hold remains open. No waiver, suppression, ownership rewrite, or altered expected outcome was introduced; the complete root conformance claim remains withheld.
