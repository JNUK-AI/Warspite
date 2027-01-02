# Warspite development rules

## Vanguard

Apply the shared [verification rules](https://github.com/JNUK-AI/Vanguard/blob/main/rules/VERIFICATION_RULES.md) and [coding standards](https://github.com/JNUK-AI/Vanguard/blob/main/rules/CODING_STANDARDS.md) to all work. Read both files from the selected Vanguard checkout before changes. Check its revision against the project baseline and record the revision used for each review. The original baseline for this instruction is [Vanguard 1.3.0+](https://github.com/JNUK-AI/Vanguard/tree/ef3c1d3cc999189cdcad0f1a97bc24f547ed169e). The reviewed updates are [Vanguard f81ef0c](https://github.com/JNUK-AI/Vanguard/tree/f81ef0ce8a9d425389051c049cc62428f9fb655a), [Vanguard 978aa0b](https://github.com/JNUK-AI/Vanguard/tree/978aa0b14c56adda93a639ea86fd8db14dc81cad), [Vanguard e265fb2](https://github.com/JNUK-AI/Vanguard/tree/e265fb2cd6ad5988b3ef773fd94f8b63da7c6dc3), [Vanguard 4aaa70e](https://github.com/JNUK-AI/Vanguard/tree/4aaa70e59005e1c3584669ef3e1dd5796cb43840), [Vanguard b74df42](https://github.com/JNUK-AI/Vanguard/tree/b74df424fbfbc5738a26674a6ea37353bf3b341d), [Vanguard 493b9cf](https://github.com/JNUK-AI/Vanguard/tree/493b9cf17eec3f3cbeb721a221b8b787992256d9), and [Vanguard cfc7e56](https://github.com/JNUK-AI/Vanguard/tree/cfc7e56b6f378ab51d4478bdc4996069cebc5b77). Select the original baseline or a reviewed update with `VANGUARD_DIR`, with `cfc7e56` used for current work, and record the revision used. Do not silently use an older or unreviewed checkout.

Set `VANGUARD_DIR` to the absolute path of `tools/vanguard` in this workspace (run `git submodule update --init tools/vanguard` after cloning). Check the revision before use. The runner checks this revision. Set `VANGUARD_TOOLS_DIR` to a provisioned tool directory if it differs from Vanguard's `.cache/verify-tools`. CMake registers the Vanguard CTest gates through `tools/vanguard/cmake/VanguardGates.cmake`. The lock file [verification/toolchain.lock](verification/toolchain.lock) pins the canonical Fedora 44 / Python 3.14 CI container (`ghcr.io/jnuk-ai/warspite-ci:75bc67015f2f1b092f5dc3cb541c0c90525ac0c7`) for `Syster`, `Z3` and `TLC`; review platform changes before updating those pins. Record the C++ analysis backend and source inventory. Investigate differences between backends before accepting a result. Vanguard Releases A–E add assurance commands (`environment-check`, `evidence-check`, `release-bundle`, `escape-check`, `assurance-history`, `assurance-debt`) and v2 canonical evidence bundle validation (`schema_version = 2`, `vanguard_revision`, `run_manifest.json`, and boolean `coverage.meets_thresholds`). Update `4aaa70e` adds escape-remediation debt checks (`0dc51ac`) and automatic defect escalation with harness-agnostic incident qualification (`888b704`..`4aaa70e`). Update `b74df42` integrates upstream `e5581f7`/`a53b90a` detector hardening and adds four Warspite-originated escape prevention rules (`SMT_TAUTOLOGICAL_PROVE_CALL`, `NORMATIVE_URI_SENTENCE_MATCH`, `STATEFUL_FUZZ_SYMBOL_COVERAGE`, and `HEADER_SELF_CONTAINMENT`). Update `493b9cf` adds four reusable rules from the `ESC-2027` adjudication (`CPP_THROW_OBJECT_SLICING`, `PY_ARCHIVE_PATH_TRAVERSAL`, `PY_UNBOUNDED_NETWORK_CALL`, and `ESCAPE_FILENAME_ID_MISMATCH`), hardens `SMT_TAUTOLOGICAL_PROVE_CALL`, fixes Vanguard's `eq_dumps` `Compare(` anchor and `traceability.py` `# sec-allow scheme-check`, adds a `30 s` download timeout in `provision_tools.py`, repairs the `a53b90a` commit report evidence section, and closes Vanguard's leaf fan-out (`REQ-VG-007`, `REQ-VG-013-03`). Merge `cfc7e56` integrates `493b9cf` with upstream `8f48bb2` (`302` requirements, `40` rules, `40` paired corpus fixtures, `coverage_python` watchdog `300.0 s`). Native execution remains the default unless `[environment]` is configured for offline rootless Podman.

Use the Warspite order of work. Specify the behaviour in the standard first. Update the `SysML` model and traces next. Define the proofs, adverse cases and tests before implementation. Write the implementation last. Repeat verification against the implementation and inspect the evidence.

Apply all other Vanguard rules. If a shared rule conflicts with the current standard, record the conflict and resolve it in the standard before implementation. Keep the wording and evidence of previous issues intact. Do not treat an automatic pass with an empty source list or missing test categories as conformance.

Check British English, metric units, formatting, documentation, coding standards, proof results and all eleven testing disciplines. Check executed targets against the model. Include coverage, fuzz tests and sanitiser checks for C++23. Follow the Vanguard reporting rules for substantive commits. Record each missing check as a gap. Do not add a waiver to obtain a pass.

Use the [Issue 0.16 results](docs/reviews/WS-000-0.16-verification.md) for current gaps. Keep the [Vanguard assessment](docs/reviews/WS-000-0.6-vanguard-1.1.0.md) for the earlier comparison. The existing runner alone cannot establish compliance.

## Order and authority

Apply [WS-000](WS-000.md) to the preparation and maintenance of standards. Keep the human review decisions separate from automatic proof results.

The Warspite standard in SPEC.md has priority over the compiler, generated code, tests, proofs, examples and historical behaviour. Keep the compiler in C++23. Use Vanguard to verify changes.

1. Read the relevant clauses before editing. If behaviour is absent, contradictory or ambiguous, resolve the standard first. Record a proposed change explicitly. Never infer a rule from an existing implementation or silently rewrite the standard to make a test pass.
2. Specify valid inputs, state changes, evaluation order, observable outputs, limits and failure paths. No undefined behaviour is acceptable in Warspite or its C++ implementation. Review lifetime, bounds, arithmetic, sequencing and host assumptions explicitly.
3. Add atomic SysML requirements with exact normative references and matching verification traces. Define a failing conformance case before implementation. Add proof obligations for safety invariants with a witness and a faulty variant.
4. Trace each implementation symbol using Doxygen `@par Satisfies` sections. Keep the same `SysML` requirements when adding a new backend so every implementation answers to the same contract. Trace generated helpers, verification tools, build scripts and examples as required by SPEC.md section 8. Do not use blanket IDs or exclusions to silence the gate.
5. Run `sh verify.sh` (it builds the compiler, generates Doxygen XML, runs Vanguard and executes tests with Python and Node) and the sanitised test suite (`WARSPITE_SANITISE=ON`, which builds separately with `AddressSanitizer` and `UndefinedBehaviorSanitizer` and checks instrumentation with `nm`). Only the complete run supports release review; require both stages to pass. The [matrix](build/verification/traceability_matrix.md) reports evidence links and does not record the subsequent test run. Review the generated matrix and the actual correspondence between clauses, implementation and evidence. Treat unverified behaviour, stale evidence, gaps and failed checks as release blockers. Report limitations honestly.

When a test or implementation contradicts an unambiguous clause, correct the test or implementation. Do not expand the language to resolve an implementation defect.

## Simplified Technical English

Follow ASD-STE100 Issue 9 for the standard and the SysML descriptions.
Use the writing rules in SPEC.md section 8.
Vanguard takes priority over the ASD-STE100 dictionary for the obligation verb only. Use `shall` once in each source requirement and corresponding model sentence. Use `shall not` for prohibitions and `shall` for `normType`. Compare the sentences exactly without verb conversion. Preserve earlier drafts as written.
Check each technical name and technical verb against the rules in section 1 of Issue 9.
Check each general word against the dictionary for the correct meaning and part of speech.
Keep a maximum of six sentences in each paragraph.
Run the Vanguard text check with `sh verify.sh`.
Record any remaining need for human review.

## Issue 0.2

Preserve the bytes of earlier drafts in history. Use the identifier register in the WS-000 change record. Give changed obligations new identifiers. Keep the tests of the nine review defects in the Vanguard proof run. Use `WARSPITE_SANITISE=ON sh verify.sh` for review evidence. Never enter a human approval on behalf of a reviewer. The proof status in the matrix only applies to the decision model.

## Issue 0.3

Review the acceptance paragraphs and tables together with the requirements. Keep the owner names independent of section numbers. Update the criterion digests and the reasons in verification/ws000-register.json only after a deliberate review of the changes. Preserve the previous issues and the regression tests for the first two reviews. Never shorten the proof domain or reduce an assertion count to make verification pass.

Use the single verification runner in verify.sh. Keep stage logs with their run identifier. Do not enter a decision or an appointment for a real person. Use synthetic review records only in isolated tests.

## Agent Skills

Workspace discovery exposes all `16` Vanguard agent skills via [.agents/skills.json](.agents/skills.json), which points to `tools/vanguard/.agents/skills/*/SKILL.md`:

- **Incident Response:** `engineering-incident-response`.
- **Requirements Capture:** `greenfield-requirements-capture`, `feature-requirements-capture`.
- **Environments and Reproducibility:** `verification-environment-provisioning`, `verification-environment-diagnosis`, `toolchain-upgrade-assessment`, `reproducibility-assessment`.
- **Escapes and Rule Governance:** `defect-escape-analysis`, `verification-rule-development`, `verification-integrity-review`.
- **Corpus and History:** `regression-corpus-maintenance`, `post-release-assessment`.
- **Portfolio, Impact, Debt, and Releases:** `cross-project-validation`, `change-impact-analysis`, `assurance-debt-review`, `release-assurance-review`.
