## Executive Summary

This change adds GitHub Actions CI/CD workflows and a pinned two-stage Fedora 44 toolchain container to run `verify.sh` reproducibly without mutating `verification/toolchain.lock`, `WS-000.md`, `WS-001.md`, `vanguard.toml`, or compiler sources. All three CI files (`.github/workflows/ci-image.yml`, `.github/workflows/verify.yml`, and `docker/ci.Dockerfile`) are explicitly traced under clause `18` in `verification/inventory.toml` to preserve zero-orphan inventory closure under `verification/standard.py`.

## CI/CD Architecture

The pipeline separates toolchain image publication from pull-request and branch verification so that tool digests remain explicitly reviewed by humans rather than silently refreshed in CI.

```mermaid
flowchart TD
    D["docker/ci.Dockerfile (Fedora 44, syster 0.5.1-alpha, Z3, TLC)"] --> B[".github/workflows/ci-image.yml"]
    B --> I["ghcr.io/jnuk-ai/warspite-ci:{sha,latest}"]
    B --> L["$GITHUB_STEP_SUMMARY (container toolchain.lock for review)"]
    I --> F[".github/workflows/verify.yml: fast-gates (format, ste100, code-standards, dag, commit-report)"]
    F --> V[".github/workflows/verify.yml: verify-full (WARSPITE_SANITISE=ON sh verify.sh)"]
    V --> A["Uploaded artefacts (build/verification/, 30 d retention)"]
```

## Formal Model and Invariants

Let $T = \{\text{syster}, \text{z3}, \text{tlc}\}$ denote the pinned verification tools verified by `sysml-verify` inside `verify.sh`. Each CI run succeeds only when every tool binary digest matches the repository lock file:

$$
\forall t \in T,\quad H_{\text{CI}}(t) = H_{\text{lock}}(t)
$$

Job execution time budgets are bounded explicitly in `.github/workflows/verify.yml`, with `verify-full` providing substantial headroom over the observed local runtime of `233 s` (`3 min 53 s`):

$$
T_{\text{fast}} = 600\,\text{s}, \quad T_{\text{full}} = 1200\,\text{s}, \quad T_{\text{total}} = T_{\text{fast}} + T_{\text{full}} = 1800\,\text{s}
$$

Inventory completeness requires every non-Markdown repository file outside excluded directories to be traced in `verification/inventory.toml`:

$$
|I_{\text{CI}}| = 3, \quad I_{\text{CI}} \subseteq \text{inventory}[\text{clause } 18]
$$

## Quantitative Results

```mermaid
xychart-beta
    title "CI Verification Time Budgets and Local Baseline (s)"
    x-axis ["Local verify.sh", "ws000.py Z3", "fast-gates cap", "verify-full cap"]
    y-axis "Seconds (s)" 0 --> 1250
    bar [233, 67, 600, 1200]
```

| Artefact or Gate | Metric | Notes |
| --- | --- | --- |
| `docker/ci.Dockerfile` | `2` stages (`fedora:44`) | Builds `syster-cli 0.5.1-alpha` (`--locked`) and provisions `Z3` and `TLC` |
| `.github/workflows/ci-image.yml` | `1` job (`1800 s` cap) | Publishes `ghcr.io/jnuk-ai/warspite-ci:{sha,latest}` and prints `toolchain.lock` |
| `.github/workflows/verify.yml` | `2` jobs (`fast-gates`, `verify-full`) | Uses `submodules: recursive`, `ASAN_OPTIONS=detect_leaks=0`, `30 d` artefact retention |
| `verification/inventory.toml` | `+3` files traced (clause `18`) | Preserves strict inventory closure |
| `tests/ws000_cases_e.py` (`test_15_p01`) | Copies `.github` and `docker` | Keeps temporary `standard.audit()` fixture aligned with `inventory.toml` |
| `yaml.safe_load` validation | `2/2` workflows valid | `ci-image.yml` and `verify.yml` parsed cleanly |
| `verification.standard --check` | `384` linked tests | `[PASS]` |
| `verification.test_standard` | `7/7` tests passed | `1.829 s` |
| `vanguard.py hook-run pre-commit` | `4/4` gates passed | `format` (`3`), `ste100` (`38` files, `2160` sentences), `code-standards` (`findings=0`), `dag` |

## Verification Evidence

- **No compiler or specification drift**: `WS-000.md`, `WS-001.md`, `verification/toolchain.lock`, `vanguard.toml`, and `src/` remain unchanged.
- **Note on next run**: Because `verification/inventory.toml` is included in the `verify.sh` input snapshot, the next full `verify.sh` run will re-bind `build/verification/ws000-evidence.json` to the updated inventory digest.
- **Operational note**: `verification/smt/ws000.py` takes `67 s` to `71 s` locally against the `90 s` cap in `vanguard.toml`; GitHub-hosted runner CPU performance should be observed on the first live workflow run.
