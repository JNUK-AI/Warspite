## Executive Summary

This change raises the outer wall-clock subprocess timeout for `[proofs]` in `vanguard.toml` from `90 s` to `180 s` so `verification/smt/ws000.py` completes reliably on GitHub-hosted CI runners. It updates the active operational limit in `verification/WS-000.md` and the manifest assertion in `verification/ws000_audit.py` whilst preserving the historical Issue `0.15` note (`90 s`), the `2000 ms` per-query `Z3` solver limit, all six proof scripts, every proof domain, and all `373` regression tests unchanged.

## Architecture and Timing Flow

On the canonical Fedora 44 CI container (`ghcr.io/jnuk-ai/warspite-ci:cd2e8de699079bb0c5bb2d6f432e84cb35ccd961`), `toolchain.lock`, `SysML` validation, traceability, orphan checks, proof hygiene, all five fast `Z3` proofs (`0.10 s` to `0.11 s`), and all five independent Vanguard checks (`format`, `doxygen`, `code-standards`, `coverage`, `sanitisers`) passed. Only `verification/smt/ws000.py` hit the `90.0 s` outer cap whilst running profiled regression tests alongside `Z3` queries.

```mermaid
flowchart TD
    V["vanguard.toml ([proofs].timeout_s = 180)"] --> S["vanguard.py sysml-verify"]
    G["verification/WS-000.md (active limit 180 s; Issue 0.15 historical 90 s)"] --> A["verification/ws000_audit.py (limits == ['180','90'])"]
    V --> A
    S --> P["verification/smt/ws000.py (325+ Z3 queries + 373 profiled tests)"]
    P --> Q["Per-query Z3 limit unchanged: 2000 ms"]
```

## Formal Timing Model

Let $t_{\text{local}}$ be the observed workstation wall-clock runtime of `verification/smt/ws000.py` and $t_{\text{query}}$ be the per-query `Z3` solver cap. Raising only the outer subprocess cap $T_{\text{proc}}$ preserves proof soundness:

$$
t_{\text{local}} \in [66.8\,\text{s},\, 74.3\,\text{s}], \quad t_{\text{query}} = 2000\,\text{ms}\text{ (unchanged)}
$$

$$
T_{\text{proc}}^{\text{old}} = 90\,\text{s} < t_{\text{CI}}, \quad T_{\text{proc}}^{\text{new}} = 180\,\text{s} \approx 2.4 \times \max(t_{\text{local}})
$$

## Quantitative Comparison

```mermaid
xychart-beta
    title "ws000.py Wall-Clock Runtime vs Outer Timeout (s)"
    x-axis ["Local min", "Local max", "Old cap", "New cap"]
    y-axis "Seconds (s)" 0 --> 200
    bar [66.8, 74.3, 90, 180]
```

| Parameter | Previous | Updated | Status |
| --- | --- | --- | --- |
| `[proofs].timeout_s` | `90 s` | `180 s` | Updated in `vanguard.toml` |
| Active guide limit (`verification/WS-000.md`) | `90 s` | `180 s` | Updated (Issue `0.15` note kept at `90 s`) |
| `Z3` per-query solver timeout | `2000 ms` | `2000 ms` | Unchanged |
| Proof scripts and domains | `6` scripts | `6` scripts | Unchanged |
| Profiled `test_ws000` assertions | `373` tests | `373` tests | Unchanged |

## Verification Evidence

- **Local negative and inventory checks**: `python3 -m verification.standard --check` and `python3 -m unittest -v test_ws000.Rules.test_15_f19` verify inventory closure and that changing the historical limit still raises `incorrect guide limit`.
- **Full `pre-push` gate**: `VANGUARD_TOOLS_DIR=.../build/vanguard-tools git push github main` executes `sysml-verify` across all six `Z3` scripts and all `15` test-matrix gates under the canonical CI container pins.
