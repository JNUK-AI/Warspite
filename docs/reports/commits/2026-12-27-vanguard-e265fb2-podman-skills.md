## Executive Summary

This commit adopts reviewed Vanguard `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3`, wires all `15` Vanguard agent skills into workspace discovery through `.agents/skills.json`, fixes the uncommitted `CC-004` cyclomatic complexity regression and unsigned underflow risk in `src/compiler/vm_exec.hpp`, and provisions an offline rootless Podman verification image (`localhost/warspite-verify@sha256:57911ac0808fa424f875c96f77da2a3947a718b3854fc7c595d130874fab9ef4`). Existing normative requirements, expected runtime outcomes, Doxygen declaration counts, and coverage denominators remain unchanged. All `19` SMT proofs and every test-matrix gate through `compiler_coverage` pass; `compiler_sanitisers` and `evidence-check` remain blocked by the reproduced host GCC 16 libstdc++ unsigned-overflow finding and the open human-review hold.

## Architecture and Behaviour

Warspite pins the `tools/vanguard` submodule to `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3` and records the active revision in both `AGENTS.md` and `verification/ws000-register.json`. Historical registers and `history/` remain intact. Workspace discovery reads `.agents/skills.json`, which exposes all `15` Vanguard skills without altering tracked inventory counts because `.agents` is excluded by `verification/standard.py`.

The offline container image defined in `docker/podman.Containerfile` derives from `localhost/vanguard-full@sha256:cfdda24389296ca634a8735d16cd9f4b6927ab577be3e01a26419844e78eec22` (Fedora 44, `linux/amd64`), installs `nodejs22`, `nodejs22-bin`, and `coverage` (`7.18.0`), copies Warspite's locked `syster` binary and TypeScript `5.8.3` libraries, verifies five `SHA-256` digests, and executes as non-privileged user `65532:65532`. The `[environment]` section in `vanguard.toml` binds the immutable digest with `require_for_release = false` and is mirrored in `verification/ws000_audit.py`.

```mermaid
flowchart TD
    V["Vanguard e265fb2 submodule"] --> A["AGENTS.md and ws000-register.json"]
    V --> S[".agents/skills.json (15 skills)"]
    V --> P["docker/podman.Containerfile"]
    P --> I["localhost/warspite-verify@sha256:57911ac0..."]
    I --> E["vanguard.toml [environment] and ws000_audit.py"]
    C["vm_exec.hpp CC-004 fix"] --> G["Format, STE100, code standards, and DAG"]
    A --> G
    S --> G
    E --> G
    G --> R["Host and offline verification evidence"]
```

## Formal Model and Analysis

In `vmExecFrames`, the branch condition for jump opcodes `6U` and `7U` replaces `(ins.op == 6U) || (ins.op == 7U)` with `(static_cast<unsigned>(ins.op) / 2U) == 3U`. For any non-negative integer opcode $\text{op} \in \mathbb{N}_0$, integer floor division satisfies:

$$
\left\lfloor \frac{\text{op}}{2} \right\rfloor = 3 \iff 6 \le \text{op} \le 7 \iff \text{op} \in \{6, 7\}
$$

Unlike `(ins.op - 6U) <= 1U`, this form never performs unsigned subtraction when $\text{op} < 6$, eliminating unsigned-integer underflow while keeping McCabe cyclomatic complexity at $12$ (`<= 12` under `CC-004`).

The staged non-report line delta measured by `git diff --cached --numstat` across $10$ files (excluding this report) is:

$$
\Delta L = L_{\text{added}} - L_{\text{deleted}} = 123 - 6 = 117
$$

Total non-report churn is $L_{\text{added}} + L_{\text{deleted}} = 123 + 6 = 129$ lines.

## Quantitative Results

```mermaid
xychart-beta
    title "Staged non-report line changes"
    x-axis ["Added", "Deleted", "Total churn"]
    y-axis "Lines" 0 --> 150
    bar [123, 6, 129]
```

| Metric | Measured result | Status |
| --- | --- | --- |
| Non-report diff | `10` files, `+123`/`-6`, `129` total lines | Recorded from Git numstat |
| Standard inventory | `408` linked tests | Pass |
| Agent skill discovery | `15/15` skills validated | Pass |
| WebKit format | `22` files | Pass |
| ASD-STE100 | `86` files, `4153` sentences | Pass |
| Code standards | `python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0` | Pass |
| Doxygen | `137` HTML files, `48` XML files, `421` declarations (`100%`) | Pass |
| Host coverage | Lines `4734/4978` (`95.1%`), functions `314/314` (`100.0%`), branches `6694/11681` (`57.3%`) | Pass |
| SMT proofs | `19/19` passed (`ws000.py` in `110.382 s`) | Pass |
| Environment check (host) | `provider=oci`, `podman version 5.8.11`, `4` tools pinned | Pass |
| Offline Podman lock check | `4/4` tools verified (`--network=none --read-only`) | Pass |
| Sanitiser and evidence gates | `compiler_sanitisers` and `evidence-check` blocked | Blocked |

## Verification Evidence

- `python3 -m verification.standard --check` passed with `408` linked tests both on the host and inside the offline Podman container.
- `python3 -m unittest verification.test_standard -v` passed `12` tests (`4.645 s` after the `[environment]` audit mirror update).
- `python3 -m unittest tools/vanguard/tests/test_agent_skills.py -v` passed (`0.010 s`), confirming all `15` skill manifests are well formed and runtime-free.
- `format` (`22` files), `dag`, `ste100` (`86` files, `4153` sentences), and `code-standards` (`python=50`, `cpp=22`, `findings=0`) passed.
- `doxygen` verified `421` declarations (`100%` documented) and `coverage` preserved exact denominators `4978/314/11681`.
- `environment-check` passed with `VANGUARD_TOOLS_DIR=build/vanguard-tools` and wrote `build/verification/environment_inventory.json` (`cpus=4`, `memory_bytes=8000000000` (`8 GB`), `pids_limit=2048`).
- `escape-check` (`0` records), `assurance-history` (`0` observations, `11` metrics), and `assurance-debt` (`0` items, `blockers=0`) passed.
- Inside offline rootless Podman (`--pull=never --network=none --read-only --security-opt no-new-privileges --userns=keep-id:uid=65532,gid=65532 --security-opt label=disable`), `verify_toolchain_lock` verified `['sysml_validator', 'tlc', 'typescript', 'z3']`. Calling `vanguard.py environment-check /work` inside the container reported `'podman' not on PATH`, which is expected because nested Podman is absent.
- `sysml-verify` passed `toolchain.lock` (`4` tools), `syster` (`8` files), `@NormativeRef` traceability (`108` requirements), zero-orphan audit (`27` files, `450` symbols), proof hygiene (`19` SMT scripts), all `19` SMT proofs, and every test-matrix gate through `compiler_coverage` (`18` checks). It failed only at `compiler_sanitisers` (`warspite_host` ASan+UBSan) on the reproduced GCC 16 libstdc++ finding at `ext/atomicity.h:120:9` (`unsigned integer overflow: 2 + 4294967295`).
- `evidence-check` cleared `LEGACY_EVIDENCE_INCOMPLETE` for `coverage.meets_thresholds` and reported `7` blockers derived from the failed `sysml-verify` run (`MISSING_EVIDENCE_SECTION` for `test_matrix`, `traceability`, `formal_verification`, and `negative_fixtures`; `STALE_PROVENANCE`; `RUN_MANIFEST_MISMATCH`; and `SOURCE_DRIFT_DETECTED`).
- No waivers, suppressions, pushes, image publications, or modifications to `tools/vanguard` or `verification/toolchain.lock` were performed. The open WS-000 Issue 0.16 human-review hold remains intact.
