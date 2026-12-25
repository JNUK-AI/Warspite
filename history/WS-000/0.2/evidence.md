# Verification record for `WS-000`

**Issue 0.2 · Draft**

The [draft](../WS-000.md) has no approval for release. The editor has no human decisions. The release check must fail in this condition.

## Evidence

Run `WARSPITE_SANITISE=ON sh verify.sh` for the complete set of automatic checks. Use a C++23 compiler with the address and undefined behavior tools. A run without these tools gives partial evidence.

| Record | Contents |
| --- | --- |
| [Traces](../build/verification/traceability_matrix.md) | Links from the requirements to the implementation, tests and proofs |
| [Decision proofs](../build/verification/ws000-proofs.json) | Arguments, expected results, actual results, examples and faults |
| [Evidence](../build/verification/ws000-evidence.json) | Input digests, tools, checks and proof results |
| [Release decision](../build/verification/ws000-decision.json) | Text digest, evidence digest and review status |
| [Previous draft](../history/WS-000/0.1/WS-000.md) | Exact text of issue 0.1 |
| [Previous evidence](../history/WS-000/0.1/sources.md) | Earlier models, source code, tests and report |
| [Review](WS-000-review.md) | Defects in issue 0.1 |

In the matrix, `verified` refers to the mathematical decision only. It does not give approval for the complete requirement.

## Proof limits

The solver examines the [decision functions](ws000.py) with integer and boolean inputs. The search has no integer bound. Each query has a time limit of two seconds. A time limit or an unknown result causes failure.

The [proof script](smt/ws000.py) compares each function with a separate rule for rejection. It searches for a difference and for a valid example. It then removes one comparison from a copy of the function. The original rule must detect the fault in the copy.

The expected results are `[-1, 1, 1]`. The value `-1` indicates no solution. The value `1` indicates a solution. Each fault record gives the comparison and an input that shows the error.

| Section | Property of the decision function | Limit or assumption |
| --- | --- | --- |
| 1 | Correct change of version | The editor classifies compatibility. The draft reader supports the transition from 0.1 to 0.2. |
| 2 | Unique identifier with the same owner and no use after retirement | For this transition, the section number identifies the owner. A reviewer compares the meanings. |
| 3 | One obligation, one sentence and one mandatory verb | A reviewer counts the obligations. A word search detects only some compound actions. |
| 4 | One result or one valid exclusion for each key | The reader examines the table. The technical reviewer examines the input domain, cases and outcomes. |
| 5 | Sentence and paragraph limits | The text type and counts are inputs. The reviewer resolves word meanings, notation and text types. |
| 6 | One source and one model entry with no difference | The reader supports the current Markdown and model format. It compares the reference address without a network request. |
| 7 | Agreement of trace, proof and test owners | The reader examines the function names. A technical reviewer examines the property and test intent. |
| 8 | Exact solver results | One fault per function cannot demonstrate detection of all possible defects. |
| 9 | Same previous reference and no missing or extra identifiers | The reviewer examines the reason and compatibility. |
| 10 | Same positive text and evidence keys, all checks complete and no open defect | The editor confirms the identities, authority and accuracy of the review records. |

## Regression tests

Vanguard runs the [regression tests](../test_ws000.py) in the proof process. Each negative test changes a separate copy. The main files stay unchanged.

| Review case | Test | Cause of rejection |
| --- | --- | --- |
| `A1` | `test_document` | Extra obligation outside the required format |
| `A2` | `test_complete` | Missing error row |
| `A3` | `test_obligation` | Two independent actions in the document and model |
| `A4` | `test_matching` | Incorrect reference address |
| `A5` | `test_writing` | Incorrect limit for instructions |
| `A6` | `test_change` | Placeholder for the reason |
| `A7` | `test_release` | Permission for release with an open defect |
| `B1` | `test_evidence` | Exchange of proof identifiers |
| `B2` | `test_instruction` | Instruction of 21 words |

## Terminology record

| Technical term | Category | Meaning |
| --- | --- | --- |
| Issue | Document control noun | Version of a standard |
| Digest | Data noun | Value for the exact bytes of a file |
| Trace | Verification noun | Link between a requirement and its evidence |
| Counterexample | Logic noun | Input that shows a failure of a rule |
| Solver | Software noun | Program that searches a mathematical model for a solution |
| Retire | Document control verb | Remove an identifier from active use and keep its history |

The language reviewer examines the terms and the other words against Issue 9. This list is a proposal for review.

## Human decisions

Use the [review file](decisions.json) only for genuine decisions. The technical reviewer supplies one count per active identifier in `duties`. The field `defects` lists open defects. Keep evidence of closure with the technical review.

Give each entry in `reviews` a different reviewer name in `name`. Use `language` or `technical` for `role`. Give the review date in `date` in the form `YYYY-MM-DD`. Put the two digests in `text` and `evidence`. Only `approve` in `decision` gives approval.

Run `python3 -m verification.record review` after a decision. The command fails for stale evidence or missing approval. It cannot authenticate a reviewer or publish a release. The editor retains responsibility for these actions.

The earlier language draft in [SPEC.md](../SPEC.md) still needs migration to individual requirement identifiers. No claim of conformance applies to that draft.
