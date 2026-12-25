# Verification record for `WS-000`

**Issue 0.5 · Draft**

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

In the matrix, `verified` applies only to the model decision. It does not give approval for all criteria of a requirement.

## Changes from issue 0.4

The [last review](../docs/reviews/WS-000-0.4.md) gives the reasons for the changes. The archive contains the [original text](../history/WS-000/0.4/WS-000.md), [matrix](../history/WS-000/0.4/matrix.md) and [earlier evidence](../history/WS-000/0.4/sources.md).

The register uses permanent function names as owners. The previous issues supply the history for this transition. Each of the 20 earlier decisions has a change to its acceptance criteria. The register gives each replacement, reason and affected references. Section 21 has a new owner for comparison of compiler launches. The technical reviewer examines these decisions before approval.

A criterion reference consists of the requirement identifier, a slash and a position. The first paragraph or table after the requirement has position one. The reader compares each block with its digest in the register.

The digest covers all bytes of the block. Section 6 specifies the line endings. Informative examples have no criterion references. The file digest also covers the spaces between blocks.

The reader cannot determine the meaning of a deliberate change to the text and the register together. The reviewer compares the two versions before acceptance. The current reader supports the transition from issue 0.4 to issue 0.5.

The register specifies the commands in execution order. `{python}` is the interpreter of the runner. `{vanguard}` is the path to `vanguard.py` in `VANGUARD_DIR`. The runner saves the input files in the run directory. The current binaries and logs are necessary for a new evaluation.

The [observation checks](contracts.py) compare the test names with the register. The [test runner](standard.py) observes each compiler launch through the Python process audit interface. It records the path and digest at launch. It connects the exit status to the test and position in the plan. The checks assume a trusted host and stable files during each launch.

The register lists limits, boundary tests and exclusions under `limits`. A count of zero is outside the domain for a sentence or paragraph. The reference tests cover both limits and adjacent integers. The date checks reject a noncalendar date and other formats.

## Formal verification

The verifier reads three expressions per decision from the register before the search. They are the disagreement, example and fault queries in solver notation. The verifier compares each with the expression at the solver interface. It retains the expression from that interface. A different expression fails even when the two expressions have the same mathematical meaning.

The [solver script](smt/ws000.py) runs through Vanguard. Each decision has a separate rejection rule. The register gives the parameter names and types. A question mark after a name indicates a boolean input. All other inputs are integers without a size limit.

The solver uses a different variable for each parameter. It examines each value of each boolean parameter. Each query has a time limit of two seconds. A missing result, a time limit or an unknown result causes failure.

| Query | Expected result |
| --- | --- |
| Search for disagreement with the rejection rule | No solution |
| Search for an input that satisfies the rule | A solution |
| Remove a comparison from a copy of the function | An input that shows the fault |

The result vector is `[-1, 1, 1]`. The value `-1` indicates no solution. The value `1` indicates a solution.

The script saves the three expressions for each decision. It compares the final solver assertions with the requested expression before each search. It evaluates the saved counterexample with the original function, the changed function and the rejection rule. This assumes that the requested property correctly expresses the source rule.

**Release decision**

The model examines all eight combinations of three error conditions. The conditions are incorrect evidence, incorrect review and an open defect. The solver searches for a gap, an overlap or an incorrect result. The script compares all eight results with the actual priority function.

The release proof also examines each of the eight release conditions separately. It searches for a case where only that condition fails. It rejects a model that permits release in that case.

**Version decision**

The solver compares the executable selector with the rule for all 32 combinations of four statuses and three flags. It searches for a case overlap, a missing case or two different next numbers. The sixth case covers incorrect states and bases. The technical reviewer supplies the classification of each change. The transition from 0.4 to 0.5 requires state 2.

**Scope of each property**

| Section | Property | Additional review |
| --- | --- | --- |
| 1 | Equal positive references | The host supplies all bytes and the digest calculation. |
| 2 | One owner, no duplicate and no use after retirement | Examine the meaning of each retained obligation. |
| 3 | One sentence, one mandatory verb and one obligation | A reviewer counts the obligations and records an action and reason. |
| 4 | One value or one permitted exclusion per key | The reviewer examines the domain and the content of each item. |
| 5 | Correct sentence and paragraph limits | Examine uncertain word counts and technical uses. |
| 6 | One source, one model entry and no difference | Examine the register and external document issue. The reader makes no network request. |
| 7 | The same owner for the test and proof | Examine the intent of the assertion and the property. |
| 8 | Required solver results | One fault cannot demonstrate detection of every possible fault. |
| 9 | Correct previous reference and identifier set | Examine compatibility and the reason for the change. |
| 10 | Equal keys, all automatic checks and no open defect | The editor examines the human decisions. |
| 11 | Unique version for the selected state | The editor supplies the history and compatibility decision. |
| 12 | One case and one result | The analysis covers release priority and version selection. The host supplies file errors and state data. |
| 13 | Required execution count with zero failures | The observer compares each designated direct assertion with its declared input and expected value. |
| 14 | One distinct variable per parameter and no constants | The reader checks types, names and final constraints. |
| 15 | Distinct reviewers and acceptance of appointments | The editor authenticates the people outside the tool. |
| 16 | All required results with no stage error | The runner examines commands, files, launches and exit status. |
| 17 | Priority of the standard and stop on conflict | Examine conflicts for meaning. |
| 18 | Zero lost, open or incorrect defects | Retain all review directories. Examine the correction. |
| 19 | One duty with action, reason and results | The technical reviewer decides independence. |
| 20 | All required decisions without errors | The language reviewer identifies uncertain passages. |
| 21 | Positive plan size, equal counts and no difference | Examine the plan against each test and the executable identity at each launch. |

The proofs assume correct operation of the reader, solver, test observer, build tools and host. They do not establish the correctness of all these tools. The evidence assumes a trusted workspace. A digest alone cannot authenticate a reviewer or the person who produced the evidence.

## Regression tests

The [Issue 0.4 review](../docs/reviews/WS-000-0.4.md) gives the inputs for these tests. The observer compares the required assertion methods and error types with the returns from the test framework. It also compares the inputs and results of the primary assertions. The proof does not establish the intent of arbitrary test code.

| Case | Permanent test | Failure |
| --- | --- | --- |
| `F01` | `test_04_f01_contradictory_result` | Result differs from priority |
| `F02` | `test_04_f02_old_reference` | Unknown old criterion |
| `F03` | `test_04_f03_query_substitution` | Different saved queries |
| `F04` | `test_04_f04_caller_restriction` | Restriction before the solver call |
| `F05` | `test_04_f05_missing_tables` | Lost case results |
| `F06` | `test_04_f06_early_return` | Missing comparison |
| `F07` | `test_04_f07_short_launch_log` | Short launch sequence |
| `F08` | `test_04_f08_placeholder_versions` | Placeholder tool record |
| `F09` | `test_04_f09_wrong_branch` | Wrong state with the same number |
| `R01` | `test_04_r01_spaces` | Lost spaces or extra line |
| `R02` | `test_04_r02_duplicate_keys` | Repeated field in either order |
| `R03` | `test_04_r03_closed_revision` | Revision of a closed assignment |
| `R04` | `test_04_r04_date` | Incorrect date |
| `R05` | `test_04_r05_status` | Contradictory or lost event |
| `R06` | `test_04_r06_passage` | Unknown passage or rule |

The test `test_review_files` executes the file procedure for all eight combinations of errors. It examines the priority, permission and source bytes. It also tests repeated fields and an interruption before replacement of the decision file.

### Earlier cases

Vanguard runs the [tests](../test_ws000.py) during the proof stage. The suite retains the tests from the first two reviews. The [Issue 0.3 review](../docs/reviews/WS-000-0.3.md) gives the fault procedures. The tests below use temporary files or synthetic observations.

| Case | Test | Expected rejection |
| --- | --- | --- |
| `F01` | `test_f01_priority` | Reversal of authority |
| `F02` | `test_f02_only` | Command of 21 words |
| `F03` | `test_f03_dictionary` | Incorrect general verb |
| `F04` | `test_f04_indirect_link` | Indirect reference |
| `F05` | `test_f05_effect` | Placeholder effect |
| `F06` | `test_f06_duplicate_input` | Repeated input in place of an unequal pair |
| `F07` | `test_f07_lost_example` | Empty counterexample |
| `F08` | `test_f08_one_test` | Execution of one case alone |
| `F09` | `test_f09_wrong_binary` | Wrong compiler at launch |
| `F10` | `test_f10_restricted_domain` | Extra solver constraint |
| `F11` | `test_f11_missing_versions` | Empty tool record |
| `F12` | `test_f12_removed_test` | Loss of a regression test |
| `R1` | `test_r1_history` and `test_review_files` | Lost defect or incorrect closure |
| `R2` | `test_r2_pending_duty` | Placeholder duty |
| `R3` | `test_r3_pending_content` | Placeholder input |
| `R4` | `test_r4_criterion_bytes` | Changed line ending |

## Terminology record

| Technical term | Category | Meaning |
| --- | --- | --- |
| Major number | Version noun | First number in a version |
| Minor number | Version noun | Second number in a version |
| Eligibility | Control noun | Permission for the editor to issue the record |
| Byte order mark | Encoding noun | First bytes that identify a text encoding |
| Decision function | Logic noun | Rule that gives a result for each input |
| Query | Logic noun | Expression for a solver search |
| Launch | Software noun | Start of a compiler process |
| `JSON` | Format name | JavaScript Object Notation |
| `SysML` | Language name | Systems Modeling Language |
| `SHA-256` | Algorithm name | Function that gives a digest of 256 bits |
| `UTF-8` | Encoding name | Unicode representation with one to four bytes per code point |
| Boolean parameter | Logic noun | Input with the value true or false |
| Symbolic variable | Logic noun | Name for any value of a specified type |
| Owner | Control noun | Permanent name of a decision function |
| Stage | Verification noun | One command and its result |
| Instrumented build | Software noun | Build with address and undefined behavior checks |
| Register | Control noun | List of obligations and their evidence |
| Revision | Document control noun | One sequence of bytes for an issue |
| Acceptance criterion | Verification noun | A condition for a decision about a requirement |
| Input domain | Logic noun | Set of all inputs for an operation |
| Digest | Data noun | Value for all bytes of a file |
| Trace | Verification noun | Link between a requirement and its evidence |
| Counterexample | Logic noun | Input that shows a failure of a rule |
| Solver | Software noun | Program that searches a model for a solution |
| Assertion | Software noun | Comparison of an observed value with an expected value |
| Retire | Document control verb | Remove an identifier from active use and keep its history |

The language reviewer examines the technical terms and other words against Issue 9. The automatic word count is an approximation. The reviewer examines conditions, commands, parentheses, quoted examples, model comments and tables.

## Human decisions

Use the [review file](decisions.json) for genuine decisions only. The editor examines identities outside the tool. Keep all history in `build/verification/runs` with the review files. The reader compares the current defect identifiers with those in all saved decisions. Removal of the entire history outside the tool remains a host risk.

| Field | Required information |
| --- | --- |
| `editor` | Name of the editor |
| `appointments` | One record per role with `editor`, `name`, `role`, `date` and `accepted` |
| `reviews` | One record per role with `name`, `role`, `date`, `decision`, `text` and `evidence` |
| `duties` | One entry per identifier with `count` equal to one, the same sentence as `action`, a `reason` and `criteria` |
| `criteria` | Map each mandatory reference to `approve` for acceptance |
| `uncertain` | List of unique passage locations from the language reviewer |
| `language_decisions` | Map each location to `type`, `words`, `rule` and `decision` |
| `defects` | One object per defect with only `id` and `events` |

Use only synthetic records in isolated tests. Keep the review file empty of decisions until the appointed reviewers supply them. Reject a repeated field before conversion to a map.

**Technical review**

The technical review also has a `duties` field. Use the digest of the top level `duties` object. The function `duty_digest` in the [reader](ws000.py) specifies the encoding procedure from section 19. An edit to a reason requires a new decision.

Each defect has an ordered list of events. Each event has `status`, `date` and `reviewer`. Use `open`, `closed` and `reopened` as specified in section 18. Only a closure has the two extra fields `correction` and `evidence`. For the last closure, use the current evidence digest and the name of the technical reviewer.

**Language review**

For a criterion, use its reference as `source` and the source file digest as `digest`. For other passages, use the file path and its digest. The reader accepts the draft, its two model files and this record. Set `start` and `end` to byte positions in the block or file. The location key has the form `source@start-end`. Use the same key in both lists.

Give `quote`, `type`, `words`, `rule` and `decision` for the selected passage. Use `instruction` with rule `5.1` or `description` with rule `6.3` for the word limit. Give a `reason` for a difference from the automatic count. The language reviewer determines whether these classifications and counts are correct.

Use `language` and `technical` for the two roles. Use dates in the form `YYYY-MM-DD`. The appointment date cannot be later than the review date. Only `approve` gives approval. Use the same digests in the eligibility record.

Run `python3 -m verification.record review` after a decision. A new run has a new evidence digest. Keep the old evidence with its review. The editor issues the release record separately.

The earlier [language specification](../SPEC.md) still needs migration to individual requirement identifiers. This verification gives no approval for that document.
