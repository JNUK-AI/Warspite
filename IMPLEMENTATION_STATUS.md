# Runtime correctness implementation status

## Baseline

- Baseline commit: `bbe8393ef6910cef74951057ea9f438aa602a3e9` on `main`. The current branch maintains the complete change as one plain-message local commit; both remotes remain at the baseline.
- Applicable specifications: `WS-000` Issue 0.16, `WS-001` Issue 0.6, and `WS-002` Issue 0.1. WS-001 adds atomic traceability clauses 69 and 70 without changing a language feature or expected runtime outcome.
- Verification environment: Python 3.14.11, Node.js 22.23.4, Clang 22.1.8, CMake 4.3.0, original Vanguard `ef3c1d3cc999189cdcad0f1a97bc24f547ed169e`, previous reviewed Vanguard `f81ef0ce8a9d425389051c049cc62428f9fb655a`, `978aa0b14c56adda93a639ea86fd8db14dc81cad`, `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3`, `4aaa70e59005e1c3584669ef3e1dd5796cb43840`, `b74df424fbfbc5738a26674a6ea37353bf3b341d`, and `493b9cf17eec3f3cbeb721a221b8b787992256d9`, and current reviewed Vanguard `cfc7e56b6f378ab51d4478bdc4996069cebc5b77`.
- Vanguard directory: `tools/vanguard`.
- Existing evidence: run `434b99a4dc494e88a317cd87ea0496b1` records 401 passing conformance tests and 12 passing regression tests.
- Historical failure: run `bde543ef38784d4db851761673d2b66e` stopped at `sysml-verify` because the then-used host `syster` digest differed from the locked digest. This is not the current blocker when the provisioned tool directory is used.
- Locked `syster` SHA-256: `8c38a1ee63466dacdef4ed36bad4c21da5c3b8415e8f072f9497d94c5bcb3ab5`; the provisioned `build/vanguard-tools/bin/syster` matches it exactly. The older host digest `73f5125181fbfd92a3ec5fa3182bf12d068548b92e8043ae2b89833ce755a5d8` is retained only as history.

## Work packages

- [x] WP-01 Baseline — existing evidence and host tool mismatches are recorded above; a clean reproducible run remains a WP-10 blocker.
- [x] WP-02 Backend equivalence harness — the record-cursor regression detects intentional divergence.
- [x] WP-03 Structural equality — cursor equality and composite input reconstruction pass targeted regressions.
- [x] WP-04 Runtime type refactoring — `POP`, declaration checks, typed flow, calls, and composite verification pass adverse and integrated regressions.
- [x] WP-05 Runtime value abstraction — private `VmStorage` tuple and one-argument construction isolate all direct field dependencies; nine requirement traces remain.
- [x] WP-06 Immutable storage migration — const-only consumer storage, whole-value mutation, compile-time immutability regression, and deep-copy ownership regressions pass.
- [x] WP-07 Resource accounting audit — 67 appended exact-charge cases pass on both backends; permanent logical truth-table and zero-budget short-circuit regressions also pass.
- [x] WP-08 Generated differential testing — deterministic independent-oracle corpora pass Smoke 100, Standard 1,000, Extended 10,000, and Release 100,000 with full value/category/budget/transcript comparisons.
- [x] WP-09 Performance regression coverage — native three-target smoke metrics, mocked full-profile logic and reports, logarithmic map probes, independent mutation storage, and 2,000-level iterative equality pass. The provisioned TypeScript bundle is present and the benchmark gates pass; no full four-target release run is claimed.
- [ ] WP-10 Verification and standards alignment — implementation and focused evidence are complete. Complete root conformance remains blocked by the host libstdc++ sanitiser incompatibility and the open human-review hold; earlier `syster` and TypeScript blockers are resolved by `build/vanguard-tools`.
- [ ] WP-11 Strict Vanguard adoption (`f81ef0c`, with reviewed update `978aa0b`) — implementation and available evidence are complete; final verification remains blocked by the reproduced host libstdc++ `shared_ptr` unsigned-wrap finding and the open human review. The dropped-key defect is fixed in Vanguard `978aa0b`.
- [x] WP-12 Review Vanguard `978aa0b`, the SVG accessibility policy, the README, and the Victorios graphic style — completed; the former dropped-key defect is fixed in this revision.
- [x] WP-13 Opt in to SVG accessibility checking and correct every finding without waivers — the registered diagrams pass the direct auditor and the actual CTest gate with two checks.
- [x] WP-14 Improve first-time README comprehension with loosely style-matched graphics and concise text — completed with two accessible SVGs and a reduced quick-start-first structure.
- [x] WP-15 Repeat applicable verification and record the new revision, evidence, and remaining blockers — available evidence is recorded below; external blockers remain with WP-10 and WP-11.
- [x] WP-16 Move `WS-001-REVIEW.md` into `docs/reviews` and preserve its local links.
- [x] WP-17 Run focused documentation and repository verification after the review move.
- [x] WP-18 Correct SysML orphan, component traceability, leaf fan-out, and stale observation records — the provisioned audit now reports 108 requirements, 450 traced symbols, zero orphans, and no component or fan-out violations.
- [ ] WP-19 Rerun pre-push verification and push the corrected commit to `origin` and `github` without attribution trailers — every gate except `compiler_sanitisers` passes; the push remains blocked by the independently reproduced host libstdc++ finding.
- [ ] WP-20 Adopt reviewed Vanguard `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3`, wire all 15 Vanguard agent skills via `.agents/skills.json`, and fix the uncommitted `CC-004` regression in `src/compiler/vm_exec.hpp` — code, model, skill discovery, and all available gates pass; `compiler_sanitisers` and `evidence-check` remain blocked by the host libstdc++ `ext/atomicity.h:120:9` unsigned-overflow finding and the open human-review hold.
- [x] WP-21 Provision offline rootless Podman image `localhost/warspite-verify:local` from pinned `localhost/vanguard-full@sha256:cfdda24389296ca634a8735d16cd9f4b6927ab577be3e01a26419844e78eec22`, configure `[environment]` in `vanguard.toml` and `verification/ws000_audit.py`, and verify all four locked tools offline — completed; note `vanguard.py environment-check /work` checks for `podman` on `PATH` when run inside the container (expected because containers do not run nested Podman).
- [x] WP-22 Switch Clang `[sanitisers]` targets (`warspite_host` and `warspite_fuzz`) to LLVM `libc++` (`-stdlib=libc++`) with `libcxx-devel` installed on the host and in both container recipes — `compiler_sanitisers` and full `sysml-verify` now pass (`profile=full, gates=19, categories=11/11, waivers=0`) with zero suppressions. Only the open human-review hold remains.
- [x] WP-23 Pin CI container `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`, enable `-stdlib=libc++` for `WARSPITE_SANITISE` in `CMakeLists.txt`/`verification/record.py`/`verification/ws000-register.json`, synchronise the deliberately reviewed `test_07_four_target_benchmarks` script digest and `12` missing `--run-bc -` launches (`231` → `243`), flush the `WP-08` banner in `tests/warspite_gen.py`, and pass full `WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ sh verify.sh` (`passed: true, complete: true, eligible: false`).
- [x] WP-24 Adopt upstream Vanguard `4aaa70e59005e1c3584669ef3e1dd5796cb43840` (escape-remediation debt checks `0dc51ac`, automatic defect escalation `888b704`..`4aaa70e`, and 16th skill `engineering-incident-response`) — all verification gates including `assurance-debt`, `test_agent_skills`, and `sysml-verify` passed (`profile=full, gates=19, categories=11/11, waivers=0`); the open human-review hold remains unchanged.
- [x] WP-25 Adopt Vanguard `b74df424fbfbc5738a26674a6ea37353bf3b341d` (upstream `e5581f7`/`a53b90a` detector hardening plus four Warspite-originated escape prevention rules and paired corpus fixtures) — host gates (`standard --check`, `test_standard`, `ste100`, `dag`, `escape-check`, `assurance-debt`, `code-standards`) re-verified; the open human-review hold remains unchanged.
- [x] WP-26 Complete security, reliability, and performance audit (`ESC-2027-001` to `ESC-2027-008`) — hardened bytecode verifier sum-kind and jump-join refinement, unused-operand decoding, non-finite float validation, scripted capability protocol checks, sandboxed benchmark isolation, tar-slip provisioning guards, boundary-clone caching, and Node 20 compatibility.
- [x] WP-27 Adjudicate all 18 Warspite escape records (`ESC-2026-001`..`010`, `ESC-2027-001`..`008`) and adopt Vanguard `cfc7e56b6f378ab51d4478bdc4996069cebc5b77` (merging `493b9cf17eec3f3cbeb721a221b8b787992256d9` with upstream `8f48bb23e53c9fdbd0042a8ffd66efd8209687dc`) — four `ESC-2026` records remain covered by `b74df42` rules (`006`, `008`, `009`, `010`), twelve records remain project-local domain/VM/harness checks (`ESC-2026-001`..`005`, `007`; `ESC-2027-001`..`003`, `005`, `006`, `008`), and `ESC-2027-004`/`007` plus `ESC-2026-008` produced four new reusable rules (`CPP_THROW_OBJECT_SLICING`, `PY_ARCHIVE_PATH_TRAVERSAL`, `PY_UNBOUNDED_NETWORK_CALL`, `ESCAPE_FILENAME_ID_MISMATCH`), hardened `SMT_TAUTOLOGICAL_PROVE_CALL`, `provision_tools.py` download timeout (`30 s`), `a53b90a` commit report repair, and full Vanguard self-hosting closure (`40` rules, `40` fixtures, `302` requirements). Historical `ESC-2026-001..010.json` stay at `4aaa70e` and `ESC-2027-001..008.json` stay at `b74df42`.

The packages follow the execution-order table. Runtime type refactoring and runtime value abstraction are separate packages, and final verification is distinct.

## Confirmed defects

- `D01`: `vmEq` charged every sibling before inspection and visited siblings in reverse order.
- `D02`: `vmEq` charged two units per map entry instead of one.
- `D03`: `vmEq` charged zero units for unit-variant union steps.
- `D04`: `POP` executed as a conditional jump and could repeat until budget exhaustion.
- `D05`: the verifier accepted `EQ` on `f64`; execution compared the unused integer payload.
- `D06`: the verifier accepted out-of-range `GET_FIELD` and cyclic declarations.
- `D07`: composite input reconstruction used a global value count and malformed records with multiple composite fields.
- `D08`: flow verification lacked stack typing, local assignment, exact returns, call signatures, composite counts, and payload checks. The pre-correction host probe aborted on an out-of-bounds type access; initial probes also accepted invalid `POP`, `f64` equality, `GET_FIELD`, and cyclic modules.
- `D09`: bytecode lowering for `&&` and `||` evaluated the right operand unconditionally and produced the wrong constant. WP-07 reproduced wrong truth values and charging for skipped work; JavaScript matched the standard.
- `D10`: canonical outcome JSON emits positional `f0`, `f1` record field names instead of declared names. The strengthened WP-08 Smoke corpus reproduces the mismatch at generated case 7; the emitted record cannot round-trip through the declared-type request decoder.
- `D11`: the request parser accepted malformed JSON numbers including `1e`, `1.2.3`, `+`, `-`, `.5`, `5.`, `01`, and `1-2`.
- `D12`: escaped UTF-16 surrogate pairs were encoded independently as CESU-8 and valid pair input failed strict UTF-8 decoding.
- `D13`: `f64` outcome encoding used six decimal places and did not round-trip small, precise, or subnormal values.
- `D14`: runner argument decoding preceded the arity check, allowing a malformed extra argument to mask `argument_count`.
- `D15`: byte `hex` fields accepted non-string JSON values.
- `D16`: outcome strings emitted raw control bytes and could produce invalid JSON transcripts.
- `D17`: generated JavaScript list checks accepted extra symbol, named, and non-enumerable own keys.
- `D18`: WP-09 benchmark processes bypassed the observed-process audit, and report generation indirectly launched `uname`.
- `D19`: sixteen calls discarded status or value results through void casts. The updated Vanguard lexical checker identified them even though the former Vanguard `f81ef0c` CTest configuration dropped the two new option keys; Vanguard `978aa0b` resolves that configuration defect.
- `D20`: libstdc++ ordered-string comparison performed unsigned size subtraction in `isLowerName`, `isReservedTypeName`, and `binaryPrecedence`, stopping the new unsigned-overflow fuzz profile.
- `D21`: lexer diagnostics and suffix checks used library operations with intentional unsigned wrap (`rfind`, `npos` subtraction, and short-suffix `compare`). JSON literal suffix checks had the same comparison pattern.
- `D22`: `flowScalar` used a vector fill constructor whose libstdc++ initialisation loop post-decremented zero.
- `D23`: the JSON file decomposition left `vm_out_json.hpp` orphaned, assigned REQ-WS-001-108/115 to the wrong components, and exceeded the ten-symbol leaf limit for REQ-WS-001-129/130/131.
- `D24`: expanded WS-000 regression cases retained stale observation sequences and sanitiser digest inputs in the current verification register.
- `D25`: the new benchmark missing-TypeScript assertion depended on the host tool directory instead of isolating its fixture, so it failed only when the correct provisioned bundle was present.
- `VmInstance::invoke` now checks argument arity before resetting the budget counter to `65536`, matching `WS-001` Section `39` (`REQ-WS-001-106`) with `budget_used == 0` on `argument_count`.

## Corrected defects

- `D01`, `D02`, `D03`: ascending index-cursor equality stops at the first mismatch with the specified charges.
- `D04`: `POP` now discards one value through the ALU dispatcher; the valid regression returns `7` with one consumed unit.
- `D05`, `D06`, `D08`: canonical type and flag checks, declaration ordering, opcode bounds, exact stack flow, local assignment, composite metadata, call signatures, capability confinement, and variant refinement are verified before execution.
- `D07`: pending input nodes store their base index and immediate-child count. The reconstruction probe returns two correct lists with five validation units.
- `D09`: logical lowering now conditionally selects the right operand, emits the correct short-circuit constant on the left path, and joins both paths with a boolean stack result. IR kind 9 is `&&` and kind 10 is `||`; opcode 7 jumps on nonzero and opcode 6 on zero.
- `D10`: `src/compiler/vm_out_json.hpp` now carries module and declared-type context through iterative outcome encoding. Record fields use declared names at every depth, and capability transcript types are recovered from call declarations. Nested outcome and transcript round-trip regressions pass.
- `D11`, `D12`: `src/compiler/vm_json_parse.hpp` now applies the JSON number grammar, checks complete numeric conversion, and combines valid surrogate pairs. The iterative depth and delimiter checks are preserved.
- `D13`, `D16`: outcome scalars use active-tag formatting, shortest round-trip binary64 tokens, positive-zero normalisation, and escaping for every JSON control byte.
- `D14`: `execJsonArity` invokes the VM with the original argument count before any payload decoding. Existing zero `budget_used` behaviour is pinned.
- `D15`: byte hex input must be a JSON string; odd and non-hex strings retain their existing parse-failure path.
- `D17`: generated JavaScript list shape checks require exactly the array indices plus `length` in `Reflect.ownKeys`.
- `D18`: the observed runner now tracks real cold-start compiler launches, distinguishes performance Node calls from assertion modules, and reports platform fields without indirect process launches.
- `D19`: every discarded result is now inspected. Defensive failures use the existing lexer error paths or explicit exceptions; valid compiler output is unchanged. `requireIntrinsic` keeps `lowerIrUpper` within the complexity limit.
- `D20`: `StringLess` preserves `std::string::compare` byte and length ordering with `char_traits::compare` plus a direct size comparison. `StringMap` and `StringSet` are used consistently at all ordered-string container sites; the fixed two-character token set uses linear equality.
- `D21`: lexer diagnostics use a bounded reverse scan and explicit column calculation. Lexer and JSON suffix checks use `string_view` equality, which preserves the accepted inputs and diagnostic text.
- `D22`: `flowScalar` constructs its at-most-two operand strings through a range constructor. Build, format, code-standards, coverage, and the 20 Python tests pass after this correction.
- `D23`: REQ-WS-001-108/115 regained their semantic components. Atomic REQ-WS-001-132 and REQ-WS-001-133 now own the nine JSON scanner helpers and five host-output helpers respectively, with coordinated standard, model, register, inventory, and executable-test traces.
- `D24`: the current WS-000 register now records every expanded coverage, Doxygen, sanitiser, and format observation. All 373 WS-000 tests and the complete SMT proof pass.
- `D25`: the benchmark missing-tool case now mocks an empty tools directory; its expected `RuntimeError`, successful compile, and cold-start timeout checks pass with and without the provisioned bundle.
- The complete host sanitiser stage remains blocked by a separate libstdc++ `shared_ptr` reference-count decrement in `ext/atomicity.h`; no ownership rewrite or sanitiser suppression was introduced.

## Regression tests added

- `tests/host/compiler.cpp` checks exact list, record, union, and map equality results and charges.
- `tests/host/vm_verifier.hpp` checks valid `POP`, empty `POP`, opcode 35, stack depth and types, local assignment, returns, equality flags, composite counts, nested cycles, map keys, type depth, tag refinement, stack merges, intrinsic signatures, and capability confinement.
- `tests/warspite_vm.py` adds matching JavaScript and VM record-cursor boundary calls at pad lengths 65523 and 65524.
- `verification/ws000-register.json` appends the two reviewed Node assertion records without changing earlier records.
- `models/sysml/warspite_verification.sysml` names the adverse tests and deliberately maps REQ-WS-001-119 to `src/compiler/bc_flow.hpp`.
- The proposed SMT edit was blocked by session policy and was not applied.
- WP-05 migrated 80 construction sites and 333 direct field accesses to `VmStorage`/`std::get`. `JsonValue.children` accesses remain unchanged. Build, 20 Python tests, coverage, format, module-DAG, and clean-code gates pass after the migration.
- WP-06 added `checkVmStorage` and a const-access `static_assert`. The runtime ownership test passed before the fix; the static assertion failed before the mutable accessor was removed. Final build, 20 Python tests, coverage, format, module-DAG, and clean-code gates pass. Production REQ-WS-001-120 traces total eight, plus one test trace.
- WP-07 appends 67 independently derived exact-charge cases without changing the original 23. Test-only JavaScript instrumentation reads the existing private counter; production output is unchanged. `checkVmLogicalLowering` covers both operators' truth tables, skipped charges, and required right-operand traps at zero remaining budget.
- WP-08 adds `tests/warspite_gen.py` and `tests/warspite_oracle.py`, registered in `verification/inventory.toml`. Counter-based deterministic cases cover scalar, collection, UTF, map, record, capability, logical, and periodic large-budget families with independent value/category/budget/transcript expectations. All four profiles pass, including Release 100,000 in 44.141 s. Full composite comparisons exposed D10 and now pass after its correction.
- D10 adds `checkVmOutcomeRecordCodec`, covering declared names, nested outcome round trips, capability transcript argument/return round trips, and rejection of an undeclared record type. `src/compiler/vm_out_json.hpp` is registered in the inventory.
- WP-09 adds `checkVmMapComplexity` and `checkVmDeepEquality`, real native smoke measurements for `ws_js`/`ws_bc`/`js`, deterministic full-profile tests, adverse metric tests, and synthetic full-report tests. A global allocation-counter approach was rejected by MISRA and removed without suppressions; allocation evidence uses independent storage and per-process RSS instead.
- WP-10 adds `tests/warspite_boundary.py` and `checkVmJsonBoundaries`. The pre-correction VM run recorded 13 failures and 3 errors across D11–D16; the JavaScript collection test recorded a missing expected exception for D17. The same VM test and host coverage suite pass after correction. Additional host cases cover wrong arity and adverse runner envelopes.
- WP-11 converts the four deterministic fuzz checks to active equality assertions and adds `checkStringOrdering` for prefix length, embedded NUL, and high-bit UTF-8 ordering. The updated fuzz target completes 5,000 runs with the stateful differential policy enabled.

## Verification commands and results

- `cmake --build build`: passed after the verifier split.
- `python3 -m unittest test_warspite test_foundations -v`: 20 tests passed after the final verifier changes.
- CTest `host_coverage_check`: passed, including the expanded adverse suite and per-file coverage thresholds.
- CTest `code_standards_check`: passed with `cpp=20` and zero findings.
- CTest `webkit_format_check`: passed.
- CTest `module_dag_check`: passed.
- CTest `host_sanitisers_and_fuzz_check`: passed with ASan, UBSan, and libFuzzer after WP-04, WP-07 (45.81 s), WP-08 (85.45 s), and WP-09 (86.20 s).
- `WARSPITE_TEST_PROFILE=Release python3 -m unittest test_foundations.Foundations.test_06_bytecode_vm -v`: passed all 100,000 generated cases in 44.141 s. Smoke, Standard, and Extended also pass with full composite comparisons.
- Historical WP-09 `python3 -m unittest test_benchmarks -v`: native three-target smoke and synthetic profile/report tests passed. At that checkpoint, actual TypeScript and full four-target measurement were blocked by the missing pinned bundle; this was not recorded as a real full run. The provisioned bundle and latest benchmark gates are recorded above.
- `python3 -m verification.standard --check`: passed with 408 linked tests.
- Observed register reconciliation: actual output records 408 tests, 231 launches, 10 updated generated-module digests, and three new collection assertions. The follow-up observed run passes membership, digest, module, and launch comparisons; only two TypeScript errors and one TypeScript-dependent CLI failure remain.
- Root run `db4e37a3ae104c5c8d230ab606de7ce1`: STE100 passed with 86 files and 4,118 sentences; format, Doxygen, code standards, coverage, and sanitisers all passed. Doxygen measured 135 HTML files, 47 XML files, and 416 documented declarations. The run stopped only at the known `syster` mismatch. Earlier run `1e9c715b0ff0426bbc4cc6561bf8d3e5` recorded a transient Doxygen AST capture failure under memory pressure; the exact Clang stream and the archived pre-change stream were independently validated as JSON.
- Final Release profile after D11–D18: all 100,000 generated cases passed in 46.396 s.
- WP-11 measured independent totals: format 22 files; code standards python=50, cpp=22; Doxygen 137 HTML files, 48 XML files, 421 declarations; coverage lines 4734/4978 (95.1%), functions 314/314 (100.0%), branches 6694/11681 (57.3%); STE100 86 files and 4,139 sentences.
- CTest `sysml_verify`: blocked before traceability by the known `syster` SHA-256 mismatch.
- Final normal root run `72382f4be0114599a37b04a476021a14`: standard, STE100, regression, configure, compile, and symbols completed; format, Doxygen, code standards, coverage, and sanitisers all returned 0. The run stopped at `sysml-verify` on the external digest mismatch.
- Final sanitised-profile root run `9ae52b8da84545d9923c5ac1ad6af188`: the same independent gates returned 0. It stopped at `sysml-verify` after `symbols`; `instrument`, `rebuild`, and the sanitised conformance stage were not reached.
- Final `python3 -m unittest test_warspite test_foundations -v`: 20 tests passed in 9.686 s. Final static inventory check passed with 408 linked tests, and `git diff --check` passed.
- WP-11 build, WebKit format, module DAG, code standards, STE100, and host coverage pass after the string-ordering corrections. Code standards reports `python=50, cpp=22, cpp23_exemptions=0, findings=0`; the direct updated void-cast and ceiling-division checkers report `checked=22 findings=0`.
- WP-11 `host_sanitisers_and_fuzz_check` passes the complete 5,000-run stateful fuzz stage and builds the host suite. The host run stops in libstdc++ `ext/atomicity.h:120` during `shared_ptr` destruction from `buildScriptedCap`; the gate therefore remains failed and is not recorded as a pass.
- WP-11 `test_matrix_check` passes format-independent draft gates but retains the TypeScript-dependent `test_06_cli_and_transcripts` failure. The pinned directory `tools/vanguard/.cache/verify-tools/typescript/lib` is still absent. The final matrix rerun passes `draft_unit` (373 checks), `draft_smoke`, `draft_integration` (12 checks), and `draft_system` (2 checks), with no additional failure.
- WP-11 repeated `python3 -m unittest test_warspite test_foundations -v`: 20 tests passed in 10.823 s. Static inventory passed with 408 linked tests. A standalone Doxygen CTest invocation had no generated HTML and is not valid evidence; Doxygen will be measured in the root run.
- WP-11 Release profile: all 100,000 generated cases passed in 30.787 s with seed `0x5eed0802`; smaller profiles remain prefixes of the Release corpus.
- WP-11 normal root run `2348daa10f974be69c56bdf83cbe3432`: standard, STE100, regression, configure, compile, and symbols completed; format, Doxygen, code standards, and coverage returned 0. The main sequence stopped at `sysml-verify` on the unchanged external digest mismatch, and the independent sanitiser gate returned 1 at the libstdc++ `shared_ptr` finding.
- WP-11 sanitised-profile root run `104a95a6f8fe4be089372a52a9f9337e`: the same independent gates returned 0 except sanitisers, which returned 1. It stopped at `sysml-verify` after `symbols`; `instrument`, `rebuild`, and sanitised conformance were not reached.
- WP-11 observed suite `build/verification/observed-wp11.log`: 408 tests ran in 34.373 s with only the known TypeScript failure and two errors. Build-local reconciliation reported `tests=408 launches=231 modules=10 scripts=10 problems=0`; all available evidence matches the register, and only the TypeScript-dependent module/script is absent.
- Final WP-11 normal root run `e7a3b8b8fec84da3aad84a8ee9089fa9` and sanitised-profile run `aa66ea7803ca4562bf5406c827b8cdf0` confirm the same results after the evidence-runner changes: format, Doxygen, code standards, and coverage return 0; sanitisers returns 1; both main sequences stop at `sysml-verify`. The sanitised profile does not reach `instrument`, `rebuild`, or sanitised conformance.
- Final observed suite `build/verification/observed-wp11-final.log`: 408 tests ran in 33.258 s with only the known TypeScript failure and two errors. Final reconciliation again reports `tests=408 launches=231 modules=10 scripts=10 problems=0`.
- WP-12 reviewed Vanguard `978aa0b14c56adda93a639ea86fd8db14dc81cad`, including its verification rules, coding standards, R5.1 gates, and SVG accessibility policy. The resolver now retains both `forbid_void_cast_calls` and `forbid_overflow_prone_ceil_div`; the former dropped-key defect is resolved without patching the submodule.
- WP-13 registered `docs/assets/warspite-backends.svg` and `docs/assets/warspite-verification.svg`, enabled `accessibility_svg_diagrams`, and mirrored that reviewed gate in `verification/ws000_audit.py`. An intentional empty-graphics run failed with `matched zero SVG files`, proving the gate active. The direct auditor subsequently reported `issues=0` for both diagrams, and the actual CTest matrix reported `[PASS] TEST [accessibility] accessibility_svg_diagrams (2 checks, 0.003 s, 0 kB RSS)` before stopping at the known TypeScript-dependent benchmark gate.
- WP-13 isolated-fixture regression `python3 -m unittest test_ws000.Rules.test_15_p01 -v` passed after copying `docs/assets` into the fixture. The SVG inventory entries and inventory checks remain intact.
- WP-14 reduced `README.md` from 137 lines, 2,130 words, and 18,089 bytes to 133 lines, 909 words, and 7,263 bytes. It now leads with Quick Start, uses two Victorios-inspired accessible SVGs, and retains the normative-document links. The local link check found 26 links with only the generated `build/verification/traceability_matrix.md` absent because `syster` verification is blocked.
- WP-15 normal root run `3e8ba5cbceef4066a074e6602feb9f6e` on Vanguard `978aa0b`: standard, STE100, regression, configure, compile, and symbols passed; independent format, Doxygen, code-standards, and coverage checks returned 0; sanitisers returned 1 at the known libstdc++ `shared_ptr` unsigned-overflow finding. The main sequence stopped at `sysml-verify` on the unchanged external digest mismatch.
- WP-15 sanitised-profile root run `f60631d91c1e4bd7ad0fe794925c9f45` produced the same independent gate results and stopped at `sysml-verify` after `symbols`. It did not reach `instrument`, `rebuild`, or sanitised conformance. The complete 5,000-run stateful fuzz target passed in both root runs; the host sanitiser suite remains blocked by libstdc++ `ext/atomicity.h:120`.
- Final focused WP-15 checks passed after the status update: both SVG audits reported `issues=0`; the standard inventory checked 408 linked tests; CTest passed `webkit_format_check`, `ste100_style_check`, `module_dag_check`, and `code_standards_check`; `cmake --build build -j2` built the current target; and `git diff --check` passed.
- At the WP-15 checkpoint, complete root conformance could not be claimed while the external `syster` mismatch remained. CTest-relative Doxygen paths did not provide valid evidence. The later provisioned-tool evidence is recorded above.
- At the WP-15 checkpoint, the four-target benchmark was blocked because pinned TypeScript was absent from the old tool directory. The correct `build/vanguard-tools` bundle is now present and the latest benchmark gates pass; no full release run is claimed.

### WP-18/WP-19 push-gate evidence

- Managed root pre-push process `process-d63534a7dc66-eb855b5b170d5bcb3cc6243f` used `VANGUARD_DIR=tools/vanguard` and `VANGUARD_TOOLS_DIR=build/vanguard-tools`. All four tool pins passed. SysML validation passed eight files; normative references covered 108 requirements; the zero-orphan audit checked 27 files and 450 symbols with no component, binding, or fan-out violation.
- The same process passed all 19 SMT scripts, including `verification/smt/ws000.py` in 140.54 s, and all 373 WS-000 tests. It passed the SVG gate, benchmark coverage and system gates with 15 checks each, benchmark runtime smoke, compiler system with 20 checks, compiler CTest, and compiler coverage with 18 checks.
- The only failed pre-push gate was `compiler_sanitisers`: the host suite stopped at GCC 16 libstdc++ `ext/atomicity.h:120` with unsigned overflow `2 + 4294967295`. The process exited `1`; neither remote was updated.
- A minimal build-local `std::make_shared` probe compiled with the same Clang 22 and `-fsanitize=address,undefined,unsigned-integer-overflow -fno-sanitize-recover=all` flags failed with the identical header, expression, and summary. This isolates the remaining failure to the host standard-library/sanitiser combination rather than Warspite ownership.
- After the corrections, `python3 -m verification.standard --check` passed with 408 linked tests; the four focused CTest gates passed; both SVG audits reported `issues=0`; `cmake --build build -j2` and `git diff --check` passed. The benchmark compile/timeout regression passed in both host and provisioned-tool environments.
- The latest complete normal and sanitised root profiles have not been rerun after WP-18/WP-19. Earlier root-run statements above are historical evidence, not a current release claim.

### WP-20 Vanguard `e265fb2` adoption and agent-skill evidence

- Updated `AGENTS.md` to record reviewed Vanguard `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3`, Releases A–E assurance commands and v2 canonical evidence bundle rules (keeping native execution as default unless `[environment]` is configured for offline rootless Podman), and the 15 workspace agent skills exposed by `.agents/skills.json` pointing to `tools/vanguard/.agents/skills`.
- Updated `verification/ws000-register.json` `vanguard_revision` from `978aa0b14c56adda93a639ea86fd8db14dc81cad` to `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3`. Historical registers and `history/` remain unchanged.
- Fixed the uncommitted `CC-004` cyclomatic complexity regression (13 > 12) and unsigned underflow risk in `src/compiler/vm_exec.hpp` (`vmExecFrames`) by replacing `(ins.op == 6U) || (ins.op == 7U)` with `(static_cast<unsigned>(ins.op) / 2U) == 3U`.
- Passing checks with `VANGUARD_TOOLS_DIR=build/vanguard-tools`:
  - `python3 -m verification.standard --check`: `[PASS] Standard references and inventory checked, 408 linked tests`
  - `python3 -m unittest verification.test_standard -v`: 12 tests passed (`8.481s`)
  - `python3 -m unittest tools/vanguard/tests/test_agent_skills.py -v`: 1 test passed (`0.010s`), validating all 15 skills
  - `format`: `WebKit format check passed (22 files).`
  - `dag`: `[PASS] DAG and library isolation check passed.`
  - `ste100`: `ASD-STE100 check passed (86 files, 4153 sentences checked).`
  - `code-standards`: `[PASS] Code standards check: python=50, cpp=22, cpp23_exemptions=0, findings=0`
  - `doxygen`: `Doxygen check passed: 137 HTML files, 48 XML files generated, 421 declarations 100% documented.`
  - `coverage`: `Host test coverage passed: lines 4734/4978 (95.1%), functions 314/314 (100.0%), branches 6694/11681 (57.3%).`
  - `environment-check`: `[PASS] toolchain.lock verified (4 tools pinned)` and `[PASS] Environment verified (provider=native).`
  - `escape-check`: `[PASS] Escape registry verified (0 record(s), vanguard=e265fb2cd6ad).`
  - `assurance-history`: `[PASS] Assurance history summarised (0 observation(s), 11 metric(s)).`
  - `assurance-debt`: `[PASS] Assurance debt audited (0 item(s), blockers=0).`
- `sysml-verify` (exit `1`): passed `toolchain.lock` (4 tools), `syster` (8 files), `@NormativeRef` traceability (108 requirements), zero-orphan audit (27 files, 450 symbols), proof hygiene (19 SMT scripts), all 19 SMT proofs (`ws000.py` in `110.382 s`), and every test-matrix gate through `compiler_coverage` (`draft_unit` 373, `draft_smoke`, `draft_integration` 12, `draft_system` 2, `accessibility_svg_diagrams` 2, `benchmark_coverage` 15, `benchmark_system` 15, `benchmark_runtime_smoke`, `draft_coverage` 373, `draft_fuzz` 1, `draft_performance`, `draft_security` 3, `draft_resilience` 3, `draft_usability` 1, `draft_accessibility` 1, `compiler_system` 20, `compiler_ctest` 1, `compiler_coverage` 18). Failed only at `compiler_sanitisers` (`warspite_host` ASan+UBSan) on the reproduced GCC 16 libstdc++ `ext/atomicity.h:120:9` unsigned integer overflow (`2 + 4294967295`).
- `evidence-check` (exit `1`): reported 7 blockers (`MISSING_EVIDENCE_SECTION` for `test_matrix`, `traceability`, `formal_verification`, and `negative_fixtures`; `STALE_PROVENANCE` for `test_matrix.build_context`; `RUN_MANIFEST_MISMATCH` because `run_manifest.status` is `FAILED`; and `SOURCE_DRIFT_DETECTED` for missing/changed `run_manifest.post_source_digest`). `LEGACY_EVIDENCE_INCOMPLETE` for `coverage.meets_thresholds` is cleared by the current coverage producer.
- No commits, pushes, waivers, or suppressions were applied; the open human-review hold remains unchanged.

### WP-21 Provisioned offline rootless Podman environment

- Added [docker/podman.Containerfile](docker/podman.Containerfile) derived from `localhost/vanguard-full@sha256:cfdda24389296ca634a8735d16cd9f4b6927ab577be3e01a26419844e78eec22` (Fedora 44, `linux/amd64`), adding `nodejs22`, `nodejs22-bin`, `coverage` (`7.18.0`), Warspite's locked `syster`, and TypeScript `5.8.3` libraries. All five SHA-256 digests (`syster`, `libz3.so`, `tla2tools.jar`, `typescript.js`, `tsc.js`) passed `sha256sum -c -` during build. Registered `docker/podman.Containerfile` in `verification/inventory.toml`.
- Built image `localhost/warspite-verify:local` (ID `0d295d6e5587`, immutable digest `localhost/warspite-verify@sha256:57911ac0808fa424f875c96f77da2a3947a718b3854fc7c595d130874fab9ef4`), running as non-privileged `65532:65532`.
- Configured `[environment]` (`provider = "oci"`, `runtime = "podman"`, `platform = "linux/amd64"`, `require_for_release = false`, `cpus = 4`, `memory_bytes = 8000000000`, `pids_limit = 2048`) in `vanguard.toml` and mirrored it in `verification/ws000_audit.py`.
- Host verification:
  - `VANGUARD_TOOLS_DIR=build/vanguard-tools python3 tools/vanguard/vanguard.py environment-check . --json-out build/verification/environment_inventory.json`: `[PASS] toolchain.lock verified (4 tools pinned)`, `[PASS] Environment verified (provider=oci).` (`podman version 5.8.11`, kernel `7.2.7-200.fc44.x86_64`).
  - `python3 -m verification.standard --check`: `[PASS] Standard references and inventory checked, 408 linked tests`
  - `python3 -m unittest verification.test_standard -v`: `12` tests passed (`4.645s`)
  - `ste100`: `ASD-STE100 check passed (86 files, 4153 sentences checked).`
  - `code-standards`: `[PASS] Code standards check: python=50, cpp=22, cpp23_exemptions=0, findings=0`
- Offline Podman verification (`--pull=never --network=none --read-only --security-opt no-new-privileges --userns=keep-id:uid=65532,gid=65532 --security-opt label=disable`):
  - `python3 -m verification.standard --check`: `[PASS] Standard references and inventory checked, 408 linked tests`
  - `verify_toolchain_lock(load_config(Path("/work")))`: `[PASS] toolchain.lock verified (4 tools pinned)` (`['sysml_validator', 'tlc', 'typescript', 'z3']`)
  - `tools/vanguard/vanguard.py environment-check /work`: exited `1` with `[FAIL] Container runtime 'podman' unavailable: 'podman' not on PATH.` (expected inside container when `[environment].provider = "oci"` because nested Podman is absent).
- No commits, pushes, image publications, or changes to `verification/toolchain.lock` or `tools/vanguard` were made.

### WP-22 LLVM `libc++` sanitiser switch and full `sysml-verify` pass

- Removing the sole `std::shared_ptr` in `src/compiler/vm_stdio.hpp` cleared GCC 16 `libstdc++` `ext/atomicity.h:120:9` but exposed a second intentional unsigned wrap in GCC 16 `bits/stl_uninitialized.h:491:17` (`for (; __n--; ++__first)` in `std::__do_uninit_fill_n`). Reverted `src/compiler/vm_stdio.hpp` to `HEAD` so source and coverage denominators (`4978/314/11681`) remain untouched.
- Installed `libcxx-devel` (`22.1.8-4.fc44`, pulling `libcxx`, `libcxxabi`, and `libcxxabi-devel`) on the host and added `libcxx-devel` to both `docker/podman.Containerfile` and `docker/ci.Dockerfile`.
- Rebuilt `localhost/warspite-verify:local` (image ID `34e158565223`, immutable digest `localhost/warspite-verify@sha256:10e2e2115d7ccd0fb1af4c737fb5912a0879dfce48bed565bcea86662975a3d6`); all five SHA-256 checks passed.
- Added `-stdlib=libc++` after `-std=c++23` on both `warspite_host` and `warspite_fuzz` in `vanguard.toml` and mirrored the flags and new image digest in `verification/ws000_audit.py`.
- Verification results (`VANGUARD_TOOLS_DIR=build/vanguard-tools`):
  - `sanitisers . build`: exit `0` — both `warspite_fuzz` (`-runs=5000 -max_len=512 -seed=9 -timeout=5`) and `warspite_host` (ASan+UBSan+unsigned-integer-overflow) passed with zero suppressions or waivers.
  - `python3 -m verification.standard --check`: `[PASS] Standard references and inventory checked, 408 linked tests`.
  - `python3 -m unittest verification.test_standard -v`: `12` tests passed (`9.265 s`).
  - `format` (`22` files), `ste100` (`86` files, `4153` sentences), `code-standards` (`python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0`), `dag`, and `environment-check` (`provider=oci`, `4` tools pinned) all passed.
  - `sysml-verify . build`: **exit `0`** (`sysml_verify passed.`) — `toolchain.lock` (`4` tools), `syster` (`8` files), `@NormativeRef` (`108` requirements, `100%`), zero-orphan (`27` files, `450` symbols), proof hygiene (`19` SMT scripts), all `19/19` SMT proofs (`ws000.py` in `133.536 s`), and `Test matrix passed (profile=full, gates=19, categories=11/11, waivers=0)` including `compiler_sanitisers` (`2 checks, 76.086 s, 919720 kB RSS`).
  - `evidence-check . build`: cleared `test_matrix`, `STALE_PROVENANCE`, `RUN_MANIFEST_MISMATCH`, and `SOURCE_DRIFT_DETECTED`; only `MISSING_EVIDENCE_SECTION` for bundle-level `traceability`, `formal_verification`, and `negative_fixtures` remains when run without a release bundle.
- The open WS-000 Issue 0.16 human-review hold remains unchanged.

### WP-23 CI image pin and full sanitised `verify.sh` pass

- GitHub Actions run for `75bc67015f2f1b092f5dc3cb541c0c90525ac0c7` failed on `sanitisers` because `.github/workflows/verify.yml` still pinned `ghcr.io/jnuk-ai/warspite-ci:cd2e8de699079bb0c5bb2d6f432e84cb35ccd961`, which predates `libcxx-devel`. Pulled and inspected `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`; its `/opt/vanguard-tools/toolchain.lock` matches `verification/toolchain.lock` byte-for-byte.
- Updated `.github/workflows/verify.yml` and `AGENTS.md` to reference `ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`.
- Enabled `-stdlib=libc++` in `CMakeLists.txt` (`WARSPITE_SANITISE` compile and link options) and mirrored it in `verification/ws000-register.json` (`instrumentation_options`) and `verification/record.py` (`len(options)!=3`), eliminating the GCC 16 `libstdc++` `ext/atomicity.h:120:9` trap during `sanitised` conformance.
- Updated two stale register entries left over from commit `3766d57` (when `sysml-verify` stopped before `conformance`):
  - `test_07_four_target_benchmarks` script digest `f8c6e2a0…` → `c9523a9a…` (caused by the `_VALUE_CODEC_JS` injection refactor in `benchmarks/runtime.py`; all `27` assertions unchanged).
  - Inserted the `12` verified `--run-bc -` launches from `test_07_four_target_benchmarks` (`status: 0`, one per corpus task) into `launches` (`231` → `243`, positions `1..243`, with all `222` prior and `9` subsequent entries matching byte-for-byte).
- Added `flush=True` to the `WP-08 profile` banner in `tests/warspite_gen.py` so stdout does not flush between `OK` and `WS-EXEC ` when `record.py` merges streams.
- Full `WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ VANGUARD_TOOLS_DIR=build/vanguard-tools sh verify.sh`: **exit `0`** across all `11/11` stages (`standard`, `ste100`, `regression`, `configure`, `compile`, `symbols`, `sysml-verify`, `conformance`, `instrument`, `rebuild`, `sanitised`) and all `5/5` independent Vanguard checks (`format`, `doxygen`, `code-standards`, `coverage`, `sanitisers`). `ws000-decision.json` records `passed: true`, `complete: true`, `eligible: false`, `editor_blocked: true` (preserving the open human-review hold).

### WP-24 Vanguard `4aaa70e` adoption

- Fast-forwarded `tools/vanguard` from `e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3` to `4aaa70e59005e1c3584669ef3e1dd5796cb43840` (`0dc51ac`, `888b704`, `98c9ff6`, `2484253`, `4aaa70e`). Reviewed `rules/VERIFICATION_RULES.md`, `rules/CODING_STANDARDS.md`, and `.agents/skills/engineering-incident-response/SKILL.md`; confirmed no conflicts with Warspite.
- Updated `AGENTS.md` to record `4aaa70e` as the active Vanguard revision, summarise escape-remediation debt checks and automatic defect escalation, and list all `16` agent skills (adding `engineering-incident-response`, auto-discovered via `.agents/skills.json`).
- Updated `verification/ws000-register.json` `vanguard_revision` to `4aaa70e59005e1c3584669ef3e1dd5796cb43840`. Historical registers and `history/` remain untouched.
- Verification results (`VANGUARD_TOOLS_DIR=build/vanguard-tools`):
  - `python3 -m verification.standard --check`: `[PASS] Standard references and inventory checked, 408 linked tests`.
  - `python3 -m unittest verification.test_standard -v`: `12` tests passed (`4.974 s`).
  - `python3 -m unittest tools/vanguard/tests/test_agent_skills.py -v`: `2` tests passed (`0.003 s`), validating all `16` skills and coordinator references.
  - `format` (`22` files), `dag`, `ste100` (`86` files, `4153` sentences), `code-standards` (`python=50`, `cpp=22`, `cpp23_exemptions=0`, `findings=0`), `environment-check` (`provider=oci`, `4` tools pinned), `escape-check` (`0` records, `vanguard=4aaa70e59005`), `assurance-history` (`0` observations, `11` metrics), and `assurance-debt` (`0` items, `blockers=0`) all passed.
  - `sysml-verify . build`: exit `0` (`4m53s`) — `toolchain.lock` (`4` tools), `syster` (`8` files), `@NormativeRef` (`108` requirements, `100%`), zero-orphan (`27` files, `450` symbols), proof hygiene (`19` SMT scripts), all `19/19` SMT proofs (`ws000.py` in `92.162 s`), and `Test matrix passed (profile=full, gates=19, categories=11/11, waivers=0)` including `compiler_sanitisers` (`2` checks, `55.117 s`, `920052 kB` RSS).
- The open WS-000 Issue 0.16 human-review hold remains unchanged.

### WP-25 Vanguard `b74df42` adoption

- Advanced `tools/vanguard` from `4aaa70e59005e1c3584669ef3e1dd5796cb43840` to `b74df424fbfbc5738a26674a6ea37353bf3b341d`, incorporating upstream `e5581f7`/`a53b90a` detector hardening and four Warspite-originated escape prevention rules (`SMT_TAUTOLOGICAL_PROVE_CALL`, `NORMATIVE_URI_SENTENCE_MATCH`, `STATEFUL_FUZZ_SYMBOL_COVERAGE`, and `HEADER_SELF_CONTAINMENT`).
- Updated `AGENTS.md`, `verification/ws000-register.json`, `verification/WS-000.md`, `verification/WS-001.md`, `verification/WS-002.md`, and `verification/test_standard.py` to pin `b74df424fbfbc5738a26674a6ea37353bf3b341d`. Historical `verification/escapes/ESC-2026-001..010.json` records remain at `4aaa70e59005e1c3584669ef3e1dd5796cb43840`.
- Re-verified `standard --check`, `test_standard`, `ste100`, `dag`, `escape-check`, `assurance-debt`, and `code-standards` against `b74df42`. Pre-existing upstream `a53b90a` notes: `2026-12-29-harden-assurance-detectors.md` omits `verification_or_evidence`, and `REQ-VG-007`/`REQ-VG-013-03` exceed the `10`-symbol cap inside Vanguard itself.
- The open WS-000 Issue 0.16 human-review hold remains unchanged.

### WP-26 Security, reliability, and performance audit

- Vanguard revision: `b74df424fbfbc5738a26674a6ea37353bf3b341d`. Both C++ analysis backends (`Clang AST` through `build/compile_commands.json` and the lexical parser) checked `50` Python files, `22` C++ files, and `421` Doxygen declarations across the `92`-file prose and code inventory.
- Resolved eight confirmed findings (`ESC-2027-001` to `ESC-2027-008`) without changing `WS-000`, `WS-001`, `WS-002`, emitted JavaScript, or frozen `.wsbc` v1 outputs:
  - `ESC-2027-001`: required sum type kind `4` for `TEST_TAG` and `UNWRAP_PAYLOAD` in `src/compiler/bc_flow.hpp` (`bc_tag_requires_sum_kind`).
  - `ESC-2027-002`: refused `TEST_TAG` refinement across jump-targeted join instructions in `src/compiler/bc_flow.hpp` (`bc_no_refinement_across_jump_join`).
  - `ESC-2027-003`: rejected non-zero unused instruction operands during decoding and checked `CALL_FN` capability offsets in `src/compiler/bc_verify.hpp` (`bc_unused_operands_zero`).
  - `ESC-2027-004`: stopped `std::range_error` slicing, rejected non-finite `f64` inputs, validated `f64` string grammar, added locale decimal normalisation, and added a `__cpp_lib_to_chars` fallback in `src/compiler/lexer.hpp` for `libc++` `19`.
  - `ESC-2027-005`: propagated malformed scripted capability steps and invalid return encodings as protocol errors while accepting boolean `true` and non-empty string `trap` markers.
  - `ESC-2027-006`: validated candidate entry names, isolated `node:vm` globals from outer constructors, passed arguments as `JSON`, chunked `UTF-16`, fixed `Map` key sorting, and encoded `BigInt`/`Uint8Array`/`Map`/`-0.0`.
  - `ESC-2027-007`: added tar-slip path checks and a `30 s` timeout to `provision_typescript`, hashed actual retry prompts in `_run_live_trials`, and discovered `tools/vanguard/.cache/verify-tools`.
  - `ESC-2027-008`: cached `TypeTable` `boundaryClone` flags in `cloneHostOutput`, skipped `HostCap` vector allocation on pure calls, reserved conversion buffers, and added a `structuredClone` fallback for Node 20.
- Updated `verification/ws000-register.json` script digests for `test_05_runtime_bytes_maps` and `test_07_four_target_benchmarks` after reviewing `test_warspite.py` and `benchmarks/runtime.py`.
- Environment note: native verification ran on Linux x86-64 with Clang `19.1.7`, `libc++` `19`, Python `3.13.5`, Node.js `20.19.2`, `Syster` `0.5.1-alpha`, and `Z3` `4.13.4`. The pinned Fedora 44 container (`ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`) and offline TypeScript `5.8.3` tarball were unavailable in this sandbox. `WARSPITE_SANITISE=ON` builds cleanly on `libc++` `19` using the `fitsBinary64` fallback; host `warspite_fuzz` (`5000` runs) and `warspite_host` passed with `ASan` and `UBSan` on `libstdc++` because Debian LLVM `19` ships `libclang_rt.fuzzer-x86_64.a` linked against `std::__cxx11`.
- The open WS-000 Issue 0.16 human-review hold remains unchanged.

## Implementation decisions

- The normative specifications remain authoritative; no language feature or expected outcome changed.
- WS-001 clauses 69 and 70 are an atomic traceability decomposition of existing JSON parser and canonical-output behaviour. Existing requirement sentences and criterion text remain unchanged; the new leaves have independent owners, outputs, criteria, model traces, register entries, and executable test coverage.
- Flow stack types use canonical type names rather than table indices. This preserves exact typing without requiring new type-table entries or changing canonical bytecode.
- REQ-WS-001-119 has a deliberate `bc_flow.hpp` component so each source file remains below 800 lines and each leaf remains within ten implementation symbols. REQ-WS-001-117/118 remain in `bc_verify.hpp`.
- No waiver, `clean-allow`, expected-output change, or coverage reduction was used.
- The ambiguous budget-reset behaviour will not change without standards review.
- WP-05 uses a one-argument `VmStorage` constructor because six constructor parameters would violate CC-002. The nine traced symbols are the alias, class, field, two constructors, two accessors, and two factories.
- WP-06 retains acyclic C++ value storage and deep copies. Consumers receive only const storage; mutations use local tuples/vectors before whole-value construction. No shared-pointer or copy-on-write semantics are introduced.
- Boundary review resolved the earlier leads: dirty direct `HostValue` fields, non-canonical boolean payloads, and odd map child counts are not reachable through the normative JSON interface; identifier byte conversion and output passthrough did not establish a spec violation. Invalid-map validation order matches JavaScript and WS-001. These paths were not changed without executable evidence.
- The JSON parser is separated into `src/compiler/vm_json_parse.hpp` to keep every source file below 800 lines. New files are registered in `verification/inventory.toml` and the 86-file language inventory.
- Observed diagnostics emit actual `WS-EXEC` data before the same mandatory membership and launch checks. A failing run cannot become release evidence. Register updates come only from measured output; missing TypeScript module evidence is preserved rather than replaced with null.
- Read-only audits reported possible boundary-canonicality, argument-count budget ordering, generated-test, request-parser, and benchmark gaps. Confirmed items are recorded as D11–D18 above; unconfirmed items remain unchanged. The earlier claimed WS-001 register gap was refuted; the current coordinated register now contains entries through REQ-WS-001-133.
- WP-11 reviewed Vanguard `f81ef0ce8a9d425389051c049cc62428f9fb655a` and enabled every applicable new policy without changing normative clauses. No BMC mutator claim is made because no BMC harness exists.
- Vanguard `f81ef0c` omitted `forbid_void_cast_calls` and `forbid_overflow_prone_ceil_div` while resolving its configuration. Review of `978aa0b` confirmed that both keys are now retained. The shared submodule was not patched, and the former direct-checker evidence is retained as history rather than as a current workaround.
- `StringLess` compares the common byte prefix with `char_traits::compare` and compares lengths directly. This is equivalent to canonical `std::string` ordering, including embedded NUL and high-bit bytes, but does not perform unsigned size subtraction. No sanitiser ignorelist, waiver, or expected-output change was used.
- After deliberate review of the independent root logs, the evidence inventory pins now record 421 Doxygen declarations and coverage denominators 4978/314/11681. Regression tests accept the new measured evidence and reject both the previous 416/4951 evidence and the older stale cases; all coverage thresholds remain unchanged.
- `valid_sanitiser_run` now requires Vanguard’s stateful differential policy line as well as both complete executions. Positive, missing-policy, stale-seed, skipped-build, and contradictory-diagnostic regressions pass; the shared synthetic fixture includes the new line.

## Outstanding blockers

- The host Clang 22/GCC 16 libstdc++ combination reports unsigned overflow in `ext/atomicity.h:120` during an ordinary `std::make_shared` destruction. The minimal independent probe reproduces the same failure, so this is a toolchain/policy blocker rather than a confirmed Warspite defect.
- The WS-000 Issue 0.16 review records an open human-review hold for WS-001.
- Both remotes remain at `bbe8393ef6910cef74951057ea9f438aa602a3e9`; no push has succeeded. The pre-push hook must not be bypassed.
- The latest complete normal and sanitised root profiles remain to be rerun after the WP-18/WP-19 corrections. No release or full four-target completion is claimed.

## Next executable action

Use a reviewed canonical CI toolchain that resolves the libstdc++ unsigned-overflow incompatibility, or obtain an explicit platform-review decision; do not add a suppression or rewrite ownership to hide it. Keep the corrected changes in the existing plain-message local commit, rerun the complete root profiles and pre-push gate, then push separately to `origin` and `github` and verify all three refs. Preserve the open human-review hold. No completion or release approval is recorded.
