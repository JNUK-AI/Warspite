# Verification record for `WS-000`

**Issue 0.3 · Draft**

The [draft](../WS-000.md) has no approval for release. The automatic checks and the two human decisions have separate results.

## Procedure

Run `WARSPITE_SANITISE=ON sh verify.sh` from the project directory. Use a C++23 compiler with the address and undefined behavior tools. The program `nm` examines the symbols in the second executable. A run without the second build gives partial evidence only.

The [runner](record.py) starts each stage and records its exit status. It keeps the output of each stage in a separate file. The name of the directory in `build/verification/runs` is the run identifier. The runner stops on an error. There is no separate command to complete an earlier run.

| Record | Use |
| --- | --- |
| [Register](ws000-register.json) | Compare each owner, requirement, criterion, input type, test and assertion count. |
| [Trace matrix](../build/verification/traceability_matrix.md) | Find the source, component, proof and test for each identifier. |
| [Decision proofs](../build/verification/ws000-proofs.json) | Examine the examples, faults, release cases and assertion values. |
| [Evidence](../build/verification/ws000-evidence.json) | Examine the tools, input digests and results from each stage. |
| [Eligibility](../build/verification/ws000-decision.json) | Find the two digests, human decisions and first cause of rejection. |

In the matrix, `verified` applies only to the model decision. It does not give approval for a complete requirement.

## Changes from issue 0.2

The [previous review](../docs/reviews/WS-000-0.2.md) gives the reasons for the changes. The archive contains the [original text](../history/WS-000/0.2/WS-000.md), [matrix](../history/WS-000/0.2/matrix.md) and [earlier evidence](../history/WS-000/0.2/sources.md).

The register uses permanent function names as owners. The previous issues supply the history for this transition. For each retained identifier, the register gives the reason for retention. The technical reviewer confirms that the old and new obligations have the same meaning.

A criterion reference consists of the requirement identifier, a slash and a position. The first paragraph or table after the requirement has position one. The reader compares each block with its digest in the register. The digest covers the complete block, including its notation. The file digest also covers the spaces between blocks.

The reader cannot determine the meaning of a deliberate change to the text and the register together. The reviewer compares the two versions before acceptance. The current reader supports the transition from issue 0.2 to issue 0.3.

## Formal verification

The [solver script](smt/ws000.py) runs through Vanguard. Each decision has a separate rejection rule. The register gives the parameter names and types. A question mark after a name indicates a boolean input. All other inputs are integers without a size limit.

The solver uses a different variable for each parameter. It examines each value of each boolean parameter. Each query has a time limit of two seconds. A missing result, a time limit or an unknown result causes failure.

| Query | Expected result |
| --- | --- |
| Search for disagreement with the rejection rule | No solution |
| Search for a valid example | A solution |
| Remove a comparison from a copy of the function | An input that shows the fault |

The result vector is `[-1, 1, 1]`. The value `-1` indicates no solution. The value `1` indicates a solution. The counterexample gives the input for the actual change to the function.

**Release decision**

The model examines all eight combinations of three error conditions. The conditions are incorrect evidence, incorrect review and an open defect. The solver searches for a gap, an overlap or an incorrect result. The script compares all eight results with the actual priority function.

The release proof also examines each of the eight release conditions separately. It searches for a case where only that condition fails. It rejects a model that permits release in that case.

**Scope of each property**

| Section | Property | Additional review |
| --- | --- | --- |
| 1 | Equal positive references | The host supplies the complete bytes and the digest calculation. |
| 2 | One owner, no duplicate and no use after retirement | Examine the meaning of each retained obligation. |
| 3 | One sentence, one mandatory verb and one obligation | A reviewer counts the obligations and records an action and reason. |
| 4 | One value or one permitted exclusion per key | The reviewer confirms the domain and the content of each item. |
| 5 | Correct sentence and paragraph limits | Examine uncertain word counts and technical uses. |
| 6 | One source, one model entry and no difference | Confirm the register and external document issue. The reader makes no network request. |
| 7 | The same owner for the test and proof | Examine the intent of the assertion and the property. |
| 8 | Exact solver results | One fault cannot demonstrate detection of every possible fault. |
| 9 | Correct previous reference and identifier set | Examine compatibility and the reason for the change. |
| 10 | Equal keys, complete automatic checks and no open defect | The editor confirms the human decisions. |
| 11 | Version increment for a new issue | The editor classifies the change. The first issue and a revision of an open draft have separate rules. |
| 12 | One case and one result | The exhaustive case analysis applies to release priority. Other operations need their own domain analysis. |
| 13 | Complete execution count with zero failures | The observer records the designated direct assertions in the primary tests. |
| 14 | One distinct variable per parameter and no constants | The proof reader also compares variable types and names. |
| 15 | Valid identities and acceptance of appointments | The editor authenticates the people outside the tool. |
| 16 | Complete set of results with no stage error | The runner examines commands, files, binaries and exit status. |

The proofs assume correct operation of the reader, solver, test observer, build tools and host. They do not establish the correctness of all these tools. The evidence assumes a trusted workspace. A digest alone cannot authenticate a reviewer or the person who produced the evidence.

## Regression tests

Vanguard runs the [tests](../test_ws000.py) in its proof process. The tests use temporary copies and synthetic decisions. The table identifies the new cases from the review of issue 0.2.

| Section | Test | Defect |
| --- | --- | --- |
| 1 | `test_version` | Incorrect number increases |
| 2 | `test_owner_policy` | Permission to reuse an identifier |
| 3 | `test_sign` | An extra action in the standard and model |
| 4 | `test_partition` | Placeholder for a necessary input |
| 5 | `test_inspect` | Instruction of 21 words |
| 6 | `test_conflicting_link` | A second reference with an incorrect destination |
| 7 | `test_executed` | Assertions in branches that cannot run |
| 8 | `test_domain` | A constant replaces the variable for automatic success |
| 9 | `test_compatibility` | Unknown compatibility |
| 10 | `test_appointed` | Permission for release without a decision |
| 16 | `test_no_detached_finalisation` | Attempt to complete an earlier run |
| 16 | `test_review_files` | Absent stage, incorrect binary, old proof or result from a different run |

The nine earlier cases remain in the suite. The [previous record](../history/WS-000/0.2/evidence.md) gives their original names.

## Terminology record

| Technical term | Category | Meaning |
| --- | --- | --- |
| Revision | Document control noun | One exact sequence of bytes for an issue |
| Acceptance criterion | Verification noun | A condition for a decision about a requirement |
| Input domain | Logic noun | Set of all inputs for an operation |
| Digest | Data noun | Value for the exact bytes of a file |
| Trace | Verification noun | Link between a requirement and its evidence |
| Counterexample | Logic noun | Input that shows a failure of a rule |
| Solver | Software noun | Program that searches a model for a solution |
| Assertion | Software noun | Comparison of an observed value with an expected value |
| Retire | Document control verb | Remove an identifier from active use and keep its history |

The language reviewer confirms the technical terms and other words against Issue 9. The automatic word count is an approximation. The reviewer examines conditions, commands, parentheses, quoted examples, model comments and tables.

## Human decisions

Use the [review file](decisions.json) for genuine decisions only. The editor confirms the identities and retains the appointment and closure history. The tool cannot detect the removal of an earlier defect from an external record.

| Field | Required information |
| --- | --- |
| `editor` | Name of the editor |
| `appointments` | One record per role with `editor`, `name`, `role`, `date` and `accepted` |
| `reviews` | One record per role with `name`, `role`, `date`, `decision`, `text` and `evidence` |
| `duties` | One entry per identifier with `count`, `action`, `reason` and the list of `criteria` |
| `defects` | Each defect has an `id`. Closure needs `correction`, `evidence` and `closed_by`. |

Use `language` and `technical` for the two roles. Use dates in the form `YYYY-MM-DD`. The appointment date cannot be later than the review date. Only `approve` gives approval. Use the exact digests in the eligibility record.

Run `python3 -m verification.record review` after a decision. A new run has a new evidence digest. Keep the old evidence with its review. The editor issues the release record separately.

The earlier [language specification](../SPEC.md) still needs migration to individual requirement identifiers. This verification gives no approval for that document.
