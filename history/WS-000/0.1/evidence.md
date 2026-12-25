# Verification record for `WS-000`

**Issue 0.1 · Draft**

The automatic checks apply to the [draft](../WS-000.md) in this workspace. The draft has no approval for release.

## Scope of the proofs

Vanguard runs the [solver checks](smt/ws000.py) on the [decision rules](ws000.py). The solver uses integers and true or false values. It compares each decision with a separate description of the conditions for rejection.

For each rule, the solver searches for a difference between the two decisions. The proof passes only when no difference exists. The solver also finds a valid case and an example that detects an intentional fault.

The table gives the scope of each proof. The last column gives the assumptions that need a separate check.

| Section | Property that the solver checks | Assumption or limit |
| --- | --- | --- |
| 1 | Each of four fields occurs once | The reader identifies the correct fields. |
| 2 | One occurrence, no other owner and no use after retirement | The first issue has no previous owners. A reviewer checks changes in meaning. |
| 3 | One sentence, one mandatory verb, no other modal verb and one obligation | A reviewer counts the obligations. |
| 4 | The sum of specified items and justified exclusions equals the total. No item remains open. | The reviewer supplies a complete list with no duplicates. |
| 5 | Word counts and paragraph length agree with the limits. | The text type and counts are inputs. The solver cannot check word meanings. |
| 6 | One source and one model entry match with no differences. | The reader extracts the correct identifiers, text and reference fields. |
| 7 | One trace includes a component and a test. | Vanguard checks the links. A reviewer checks the relevance of the test. |
| 8 | The solver gives all three necessary results. | The model uses −1 for no solution, 1 for a solution and 0 for an unknown result. |
| 9 | The record has the necessary fields and correct indication of a previous issue. | A reviewer checks the reason and effect of the change. |
| 10 | All three approvals refer to the same text. No defect remains open. | Each distinct text has a unique positive number. Zero indicates no approval. |

## Checks of the draft

Run `sh verify.sh` from the project directory. The command checks the text, models, symbol references, proofs and tests. The [matrix](../build/verification/traceability_matrix.md) connects each requirement to the evidence.

The draft check compares the ten requirement sentences with the model. It checks the version and the first change record. It rejects a release claim. The solver checks the release rule separately. The command cannot issue an approval.

## Human review

| Review | Status | Evidence necessary for approval |
| --- | --- | --- |
| Language | Open | Check the words, meanings, technical terms and instructions against Issue 9. |
| Technical | Open | Check the obligations, input conditions, proof assumptions and evidence. |

For each decision, record the reviewer, date, issue, exact text reference and result. List each open defect. After a change to the text, repeat both reviews.
