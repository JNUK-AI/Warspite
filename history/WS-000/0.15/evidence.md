# Verification record for `WS-000`

**Issue 0.15 · Draft**

The [draft](../WS-000.md) has no approval for release. The automatic checks and the two human decisions each have a result.

## Procedure

Run `WARSPITE_SANITISE=ON sh verify.sh` from the project directory. Use a C++23 compiler with the address and undefined behaviour tools. The program `nm` examines the symbols in the second executable. A run without the second build gives partial evidence only.

The [runner](record.py) starts each stage and records its exit status. It keeps the output of each stage in a different file. The name of the directory in `build/verification/runs` is the run identifier. The runner stops the main sequence on an error. There is no other command to complete an earlier run.

| Record | Use |
| --- | --- |
| [Register](ws000-register.json) | Compare each owner, requirement, criterion, input type, test and assertion count. |
| [Trace matrix](../build/verification/traceability_matrix.md) | Find the source, component, proof and test for each identifier. |
| [Decision proofs](../build/verification/ws000-proofs.json) | Examine the examples, faults, release cases and assertion values. |
| [Evidence](../build/verification/ws000-evidence.json) | Examine the tools, input digests and results from each stage. |
| [Eligibility](../build/verification/ws000-decision.json) | Find the two digests, human decisions and first cause of rejection. |

In the matrix, `verified` applies only to the model decision. It does not give approval for all criteria of a requirement.

## Changes from issue 0.14

The project gives Vanguard priority for the obligation verb. Use `shall` for an obligation and `shall not` for a prohibition. Keep all other Issue 9 rules. Compare the [previous text](../history/WS-000/0.14/WS-000.md) with the [previous evidence](../history/WS-000/0.14/sources.md).

The change is incompatible. The [review](../docs/reviews/WS-000-0.14.md) gives the examples.

**Replacement comparisons**

| Issue 0.14 | Result | Issue 0.15 | Result | Input |
| --- | --- | --- | --- | --- |
| `REQ-WS-000-175/13` | unspecified | `REQ-WS-000-184/14` | reject | The reason contains only a blank filler. |
| `REQ-WS-000-176/13` | unspecified | `REQ-WS-000-185/14` | reject | The case omits its permanent name from the previous issue. |
| `REQ-WS-000-177/12` | unspecified | `REQ-WS-000-186/13` | reject | The reader gives a constant instead of the observed simplification. |
| `REQ-WS-000-149/17` | unspecified | `REQ-WS-000-187/18` | reject | A decision predates a previously accepted closure. |
| `REQ-WS-000-151/11` | unspecified | `REQ-WS-000-188/12` | reject | The repair omits the reason for an impossible date. |
| `REQ-WS-000-180/13` | unspecified | `REQ-WS-000-189/14` | reject | The log omits the suite total. |
| `REQ-WS-000-181/10` | unspecified | `REQ-WS-000-190/11` | reject | The supplementary conflict repeats a reference. |
| `REQ-WS-000-182/14` | unspecified | `REQ-WS-000-191/16` | reject | The technical decision repeats the decision before settlement. |
| `REQ-WS-000-183/9` | unspecified | `REQ-WS-000-192/10` | reject | The basis agrees with the priority but contradicts the submission. |

For 0.10, accept `must` and reject `shall`. For 0.11, reject `must` and accept `shall`. For 0.12, reject `must` and accept `shall`. Keep the Vanguard exception. Section 9 of 0.13 omitted the intermediate comparison from the instruction.

The earlier editor questions about the fuzz count and both essential operation fields remain in the archived record. The editor examines those questions with the change to the historical comparison. Use section 18 for the new proposal about dates and pending reports.

**Release example**

For an example only, use `WS-000`, version `0.15`, editor `Example` and date `2026-12-24`. Use the digest of the unchanged draft as `text` and the digest of its run evidence as `evidence`. The release record is a separate file. This example gives no decision.

**Decision on the obligation verb**

The [Vanguard rule](https://github.com/JNUK-AI/Vanguard/blob/f85ee0ee065c5932e1ee5df70c8a8de36150ff26/rules/VERIFICATION_RULES.md#L10) takes priority over the [dictionary entry](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=375) for this verb only. The source and model now use identical sentences. Keep `shall` in `normType`. The project decision gives no release permission.

For the correction in `draft_conflict`, use a separate file `verification/editor-resolution.json`. Copy `source`, `corrected`, `previous_criteria`, `criteria` and `correction` from the proposal. Add the name in `editor` and the decision `corrected` in `resolution` only after actual acceptance. The editor examines the changes against both texts. For a conflict between revisions of one issue, compare both files with `draft_resolution`.

**Execution checks**

The editor file is optional for verification. If present, include it before the run under section 17. Compare the correction with both revisions. Use the exact new text for the changed positions in `correction`. Put one empty line between blocks.

Examine the two reference lists and the two source digests. A missing or incorrect decision prevents permission.

For each release case, read evidence first. Use a complete run, two different reviewers and no open defect. Save the submission and valid events before publication after a successful evidence check. Keep the source unchanged. Keep the saved events after a publication error.

For each host fuzz check, repeat the bounded run with the built executable. Examine the completion count in its output. The second run gives separate evidence. Compare the exit status with the process result before review. Keep a failed main sequence separate from a completed sequence with a failed additional check.

Use exclusive access on the host for all audit operations. The runner uses a lock for cooperating writers. The editor controls access by other writers and keeps a separate recovery copy. Review the host controls before permission.

**Separate checks**

The full run records `format`, `doxygen`, `code-standards`, `coverage` and `sanitisers` independently of the model. Each has a command, exit status, run identifier, input digest and log digest. Each check has a limit of 180 seconds. A missing or failed check gives priority 1 before any review.

The field `passed` gives the result of the main run. The field `complete` includes the five separate checks. The full command gives an error for an incomplete automatic result. Only `eligible` gives permission.

A missing editor decision gives priority 2 after satisfactory evidence. Keep the submission for audit. Only priority 4 permits release by the editor. Compare each compilation entry with the source path, command and build directory for that run. The current compiler has one translation unit in each build.

Use the standard first. Prepare the model, proofs and tests before the implementation. Use Vanguard 1.1.0 at `f85ee0ee065c5932e1ee5df70c8a8de36150ff26`. The reader checks the revision.

Compare the 22 drafting traces with `draft_unit` and the 17 compiler traces with `compiler_system`. Examine the results of all 15 gates in the full test profile. The Python coverage limits are 70 percent for lines, 75 percent for functions and 55 percent for branches.

**Host evidence for sections 7 and 16**

Use `ctest` to compile the cart example with the normal executable. Expect exit status zero and the export of the shipping function. Use `cpp_coverage` for the compiler source. Use minimum coverage of 90 percent of lines and 95 percent of functions. Use a minimum of 30 percent of branches. Use the same line and branch limits for each source file.

Compile the host tests and the fuzz test with the same compiler source in separate test executables. Only the name of the command entry changes for the tests. Examine accepted and rejected input, repeatability, the nesting limit and the command exit status. Use `cpp_sanitisers` with address and undefined behaviour checks. Include all host suites and a bounded `libFuzzer` run of 5000 inputs with a maximum of 512 bytes per input.

Use the [register](ws000-register.json) for the old references in `previous_criteria`. Compare `changes.correspondence` with `reverse`. An empty list identifies an addition or removal.

Use `link_reasons` for each changed link that has a move, division or combination. Use the new criterion as the key. The reviewer examines the meaning of each link.

For each replacement, examine `input`, `criterion`, `old` and `new` in `difference`. A change from `accept` to `reject` is incompatible. Use `retention_basis` for an unchanged obligation. Keep the historical assignment of `033` to `053` in issue 0.5. Do not use `033` again.

The mapping `examples` gives the base and result for each version case. The keys are the state numbers. The reader compares the integer pairs with the formula and the verification field. For case 5, the request is a revision of a released issue.

A criterion reference consists of the requirement identifier, a slash and a position. The first paragraph or table after the requirement has position one. The reader compares each block with its digest in the register.

The digest covers all bytes of the block. Section 6 specifies the line endings. Informative examples have no criterion references. The file digest also covers the spaces between blocks.

The reader cannot determine the meaning of a deliberate change to the text and the register together. The reviewer compares the two versions before acceptance. The current reader supports the transition from issue 0.14 to issue 0.15.

The register specifies the commands in execution order. `{python}` is the interpreter of the runner. `{vanguard}` is the path to `vanguard.py` in `VANGUARD_DIR`. The runner saves the input files in the run directory. The current binaries and logs are necessary for a new evaluation.

The [observation checks](contracts.py) compare the test names with the register. The [test runner](standard.py) observes each compiler launch through the Python process audit interface. It records the path and digest at launch.

Use `kind` for the input. Give `file`, `absent` or `stream`. It connects the exit status to the test and position in the plan. The checks assume a trusted host and stable files during each launch.

Use `subprocess.run` for each direct compiler call. Use the path from `compiler_path`. The observer also permits the Python interpreter and `node` for the test helpers. Examine the helpers for indirect calls. The observer cannot see processes inside another interpreter.

Only `test_no_detached_finalisation` can use the Python helper. Use the arguments `-B -m verification.record` with `start` or `finish`. Both calls test a refusal. Use only `node --input-type=module` for the JavaScript helper. Its tests are `test_module`, `test_authority`, `test_budget`, `test_storage` and `test_repeatability`. Examine the helper inputs for indirect launches.

The Python helper has no standard input. Expect a nonzero exit, the word `prohibited` and no evidence file. The Node helper reads the generated module and assertions from the two compiler test files. Expect exit status zero after all assertions. Compare both test files with the archived inputs. Neither helper can start the compiler.

The register lists limits, boundary tests and exclusions under `limits`. A count of zero is outside the domain for a sentence or paragraph. The reference tests cover both limits and adjacent integers. The date checks reject a noncalendar date and other formats.

For each run, keep `inputs`, all stage logs, `assertions.jsonl`, `proofs.json`, `WS-000.md` and `evidence.json` together. Use the saved receipt and its digest for an archive check. The function `archive_valid` compares the stored outputs, inputs and logs without a live build. A new eligibility decision also requires the current executables and tools.

Keep the test matrix, trace matrix, coverage summary and model report in the run directory. Keep `observations.jsonl` for the test observations. Protect the file `<run>.receipt.json` in the parent directory. Compare each byte before a new decision. The receipt does not protect against replacement of both the archive and the receipt.

The prefix `lock:` identifies versions from the tool lock file. These versions are declarations. The runner reads other version strings from the tools and calculates a digest of Vanguard source files. The verification assumes that the host uses the configured tools.

For a new decision, compare all bytes of these live files with their archive copies. Use `ws000-evidence.json`, `ws000-proofs.json`, `test_matrix_report.json`, `traceability_matrix.md`, `python_coverage_summary.json` and `sysml_verify_report.json`. The archive names of the first two files omit `ws000-`. A missing file gives priority 1.

## Formal verification

The verifier reads three expressions per decision from the register before the search. They are the disagreement, example and fault queries in solver notation. The verifier compares each with the expression at the solver interface. It retains the expression from that interface. A different expression fails even when the two expressions have the same mathematical meaning.

The [solver script](smt/ws000.py) runs through Vanguard. Each decision has its own rejection rule. The register gives the parameter names and types. A question mark after a name indicates a boolean input. All other inputs are integers without a size limit.

The solver uses a different variable for each parameter. It examines each value of each boolean parameter. Each query has a time limit of two seconds. A missing result, a time limit or an unknown result causes failure.

| Query | Expected result |
| --- | --- |
| Search for disagreement with the rejection rule | No solution |
| Search for an input that satisfies the rule | A solution |
| Remove a comparison from a copy of the function | An input that shows the fault |

The result vector is `[-1, 1, 1]`. The value `-1` indicates no solution. The value `1` indicates a solution.

The script saves the three expressions for each decision. It compares the final solver assertions with the requested expression before each search. It evaluates the saved counterexample with the original function, the changed function and the rejection rule. This assumes that the requested property correctly expresses the source rule.

The register gives 235 other expressions and input types in `auxiliary`. These cover the boolean paths, selection of cases, unique results, priorities and single faults. The solver script reads the saved file again. It substitutes the saved values in each decision example, branch and fault query. The checks also compare each single fault with its label.

The 66 decision queries and 235 other queries give 301 searches. Examine the time limit at the solver call. Permit no extra assumption. Examine the section, input keys and types in the saved results. Compare each flag with a boolean value.

Allow 90 seconds for the complete proof process with the regression suite. Keep the limit of 2000 ms for each solver call.

The last 102 searches examine 34 evidence conditions. Each group has a disagreement search, a witness and a fault example. The script reads the 68 solutions again from `solutions`. It compares each solution with its own expression. The predicates assume correct observation of each input.

Six searches examine a refusal, a shorter history and a new decision. They also examine a contradictory process status and its effect on priority. These models assume correct observations at the process interface.

Three searches examine extension of a history. They examine agreement, a possible result and a fault in the rule. The model assumes correct information about the earlier events and the proposed extension. It cannot prove that the host preserves files.

Five more searches examine a prefix of one event, a proposed opening and a closure. They compare event identities and lengths. They include the two inventories, a pending report, a partial extension and publication. The checks cover one extension. They do not prove arbitrary file recovery or concurrent submissions. Use one writer at a time.

Keep `searches.jsonl` with the stage logs. The solver interface writes one numbered request and one result per search. An interruption leaves an incomplete pair or outcome zero. Compare all pairs with the plan. Compare `observations.jsonl` with the test order, assertion methods and decision comparisons in the proof report before the receipt.

Six more searches start with an empty history. They examine the opening, first closure, reopening and second closure. Each closure needs a different decision. The searches include a successful repair, a repeated decision fault and the loss of a reopening. They assume correct identity and date checks. They cannot prove recovery for arbitrary histories.

The solver observer counts entries to the Python method `Solver.check` below the request wrapper. It rejects an assumption or an incorrect call count. The script records the solver version in `solver_version`. The native solver, the Python interpreter and the observation interface remain trusted. The observer also compares each primary call with its assertion in the syntax tree.

**Release decision**

The model examines all eight combinations of three error conditions. The conditions are incorrect evidence, incorrect review and an open defect. The solver searches for a gap, an overlap or an incorrect result. The script compares all eight results with the actual priority function.

The release proof also examines each of the eight release conditions separately. It searches for a case where only that condition fails. It rejects a model that permits release in that case.

**Version decision**

Give `assignment` and `release` in `assignment_sources`. Use the digest of the last assigned file. Use a null release value before the first release. Compare the bytes with the independent assignment and release files before selection. For one revision, reject different release records before selection. The editor supplies the release files.

The comparison of `replacement_plan` with the records uses all nine examples. Review the sources independently of this list. The three historical verb profiles refer only to the obligation in the source.

**Version proof**

The solver compares the executable selector with the rule for all 32 combinations of four statuses and three flags. It searches for a case overlap, a missing case or two different next numbers. Case 5 covers incorrect states and bases. The technical reviewer supplies the classification of each change. The transition from 0.14 to 0.15 requires state 2.

**Scope of each property**

| Section | Property | Additional review |
| --- | --- | --- |
| 1 | Equal references from one to two to the power 256 | The host supplies all bytes and the digest calculation. |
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
| 15 | Three different people and acceptance of appointments | The editor authenticates the people outside the tool. |
| 16 | All required results with no stage error | The runner examines commands, files, launches and exit status. |
| 17 | Priority of the standard and stop on conflict | Examine conflicts for meaning. |
| 18 | Zero lost, open or incorrect defects | Retain all review directories. Examine the correction. |
| 19 | One duty with action, reason and results | The technical reviewer decides independence. |
| 20 | All required decisions without errors | The language reviewer identifies uncertain passages. |
| 21 | Positive plan size, equal counts and no difference | Examine the plan against each test and the executable identity at each launch. |
| 22 | Complete inventory with equal file counts and no difference | Protect the inventory and the audit copies on the host. |

The proofs assume correct operation of the reader, solver, test observer, build tools and host. They do not establish the correctness of all these tools. The evidence assumes a trusted workspace. A digest alone cannot authenticate a reviewer or the person who produced the evidence.

## Operation fields

Use the six fields in section 4. Give the input condition before the common base description. Use the history first and select the state before arithmetic. Reject incorrect syntax before the state check. Reject an incorrect state before arithmetic. Keep the history unchanged on error.

| State | Input condition | Result |
| --- | --- | --- |
| 0 | No assignment and base `0.0` | `0.1` |
| 1 | Revision of an open draft | Same version |
| 2 | New draft before release | Next minor version |
| 3 | Compatible draft after release | Next minor version |
| 4 | Incompatible draft after release | Next major version with minor number zero |
| 5 | Incorrect syntax, state or base | Error |

Use two nonnegative integers without a machine limit. Use a zero base only for state zero. Compare the result with the registered example. For release, the key gives the priority. The three error flags give the first applicable error. Only the last case gives permission.

## Regression tests

Use [Issue 0.14 findings](../docs/reviews/WS-000-0.14.md) with the matching suffix in `test_14_f01` to `test_14_f18` and `test_14_p01` to `test_14_p22`. Keep the earlier suites.

Use the archived plan for 0.14. Change both drafting minima from 292 to 332. Allow 90 seconds for the combined proof and regression process. Keep 2000 ms for each search. Compare types before values in every table.

Observe substitution and simplification at the solver interface. Save both results with each solution. Evaluate the expressions independently with the typed values. Use the previous register for case names and the original decision expressions for branch and fault inputs.

Use version 3 for a new audit copy. Keep earlier copies under their initial inventory digest. Include `prior`, `pending`, `discarded`, `basis` and `sources`. Preserve the initial input on a `number` or `surrogate` error. Use an empty object for that review. Keep the earlier error categories.

For conflicting reports, use a list in `verification/reconciliation.json` before a new run. Use one object per defect and position. Include `editor`, `id`, `position`, `copies`, `selected`, `reason` and `date`. Give the sorted distinct submission digests in `copies`. Use the exact opening event for `selected`. Include the decision in the run inputs.

Use the editor of the current appointments. The editor checks the initial copies independently. Use a new technical decision on or after the settlement date. A different decision digest identifies the new decision. Keep earlier settlements with the review history.

**Earlier regression plans**

For the [Issue 0.13 review](../docs/reviews/WS-000-0.13.md), run `test_13_f01` to `test_13_f16` and `test_13_p01` to `test_13_p20`. Each suffix identifies the original finding.

Issue 0.14 used the configuration from Issue 0.13 with both drafting minima at 292. Use the three Markdown files, model directory, source and test directories and Python paths of that configuration. Compare the language inventory with the 26 files before acceptance. The earlier process limit was 60 seconds.

For a later report, use the dates and identities of the accepted prefix. Keep a later reopening after an incorrect earlier opening. For a date before the accepted closure, refuse the row. Keep the audit copy for correction. Do not add that reopening to the pending reports.

Issue 0.14 used inventory version 2. Keep the original bytes in `submission_hex`. Use `input_error` for a read, encoding, syntax, duplicate field or object type error. Give a byte offset or a null value without a known position.

Use `basis` for the review and defect decisions before the editor check. Compare the stored priority with these decisions on retrieval. Keep earlier copies with their original inventory digests. Never give new authority to an earlier copy.


For the [Issue 0.12 review](../docs/reviews/WS-000-0.12.md), run `test_12_f01` to `test_12_f12` and `test_12_p01` to `test_12_p16`. Use each suffix for the same finding. Compare the execution records in both builds and the proof run.

For rule 8.6, count a measurement such as `5 kg/m²` as one item. Include each unit prefix and exponent in that item.

Keep all coverage limits, paths and security methods. Use 313 lines, 30 functions, 1004 branches and 56 declarations for the unchanged compiler inventory.

After abandonment with a release, give each comparison record only `type`, `document`, `version` and `date`. Use `assignment` and `release` as the types. Use `WS-000`, a positive version and a calendar date. Use the release summary from the full release record. The release version cannot exceed the assignment version.

For a changed closure, keep the first accepted pair and the report at position two. Keep both inventories complete. Publish refusal for the short submission. After acceptance of the reopening and its closure, examine all other conditions before permission.


For the [Issue 0.11 review](../docs/reviews/WS-000-0.11.md), run `test_11_f01` to `test_11_f10` and `test_11_p01` to `test_11_p16`. The suffix gives the finding. Use the same suite in the proof and both builds. Compare the observations with the register.

For the compiler, use the ordered argument list and the digests of the input, output and diagnostic bytes. Use the contents of the source file for a file argument. For the module, examine the script and the results of the assertion calls. The reviewer examines the expected values against the specification.


Use `test_10_obligation_verb` to reject the earlier source verb, a repeated obligation verb and a different model verb. The prohibition test checks the same negative form in both documents.


Use the [issue 0.9 review](../docs/reviews/WS-000-0.9.md) for these cases. Each test name starts with `test_09_`. The suffix identifies the review case.

| Suffix | Fault to reject or condition to check |
| --- | --- |
| `f01` | Release order |
| `f02` | Release limit |
| `f03` | Wrong comparison reference |
| `f04` | Solver version |
| `f05` | Live file sequence |
| `f06` | Constant word count |
| `f07` | Late assertion |
| `f08` | Late time setting |
| `f09` | Missing module results |
| `f10` | Insufficient fuzz runs |
| `f11` | Contradictory status |
| `f12` | Wrong correction |
| `p01` | Lost reopening |
| `p02` | Hard link |
| `p03` | Missing classification reason |
| `p04` | Integer reason |
| `p05` | Long quotation |
| `p06` | Seventh sentence |
| `p07` | Second action |
| `p08` | Wrong actor |
| `p09` | Tab separator |
| `p10` | Unrelated correction |
| `p11` | Fraction as name |
| `p12` | Boolean limit |
| `p13` | Editor file lifecycle |
| `p14` | Wrong compiler |
| `p15` | Earlier closure with a new reviewer |

Require 22 assertion results for the cart module. Require five assertion results for the budget test and five for storage. Require nine for repeatability and three for the authority test. Compare each sequence with the assertion names in the register. The module test process reports each result after the assertion succeeds.


Use the [issue 0.8 review](../docs/reviews/WS-000-0.8.md) for the following 28 cases. Keep `test_07_f07_discarded_result` as the control for `F09`. The earlier run already rejected this fault.

| Review | Permanent test | Section |
| --- | --- | --- |
| `F01` | `test_08_f01_base` | 4 |
| `F02` | `test_08_f02_effect` | 4 |
| `F03` | `test_08_f03_correction` | 17 |
| `F04` | `test_08_f04_owner` | 3 |
| `F05` | `test_08_f05_direct` | 13 |
| `F06` | `test_08_f06_live` | 13 |
| `F07` | `test_08_f07_duplicate` | 14 |
| `F08` | `test_08_f08_assumption` | 14 |
| `F10` | `test_08_f10_extra` | 4 |
| `F11` | `test_08_f11_order` | 4 |
| `F12` | `test_08_f12_copy` | 22 |
| `R01` | `test_08_r01_actions` | 3 |
| `R02` | `test_08_r02_description` | 5 |
| `R03` | `test_08_r03_inner` | 5 |
| `R04` | `test_08_r04_quotation` | 5 |
| `R05` | `test_08_r05_reference` | 6 |
| `R06` | `test_08_r06_heading` | 6 |
| `R07` | `test_08_r07_permission` | 10 |
| `R08` | `test_08_r08_root` | 19 |
| `R09` | `test_08_r09_language_appointment` | 15 |
| `R10` | `test_08_r10_invisible` | 15 |
| `R11` | `test_08_r11_two_closures` | 15 |
| `R12` | `test_08_r12_reconcile` | 18 |
| `R13` | `test_08_r13_compiler_key` | 16 |
| `R14` | `test_08_r14_source` | 16 |
| `R15` | `test_08_r15_conflict` | 17 |
| `R16` | `test_08_r16_count` | 20 |
| `R17` | `test_08_r17_tree` | 22 |

Six other tests cover boundary values, replacement references, moves, abandonment, solver controls and failure records.

**Earlier cases**


Use the [Issue 0.7 review](../docs/reviews/WS-000-0.7.md) for the original faults. The 21 cases below run with the earlier tests. The observer compares the results of eight range calls and six component calls with the register. It also compares the 117 direct cases.

| Case | Permanent test | Fault or control |
| --- | --- | --- |
| `F01` | `test_07_f01_output` | Empty first output or different duty example |
| `F02` | `test_07_f02_input` | Release input that contradicts the flags |
| `F03` | `test_07_f03_collision` | Case name in two decisions |
| `F04` | `test_07_f04_exclusion` | Missing reason for an exclusion |
| `F05` | `test_07_f05_result_type` | Boolean or real number as a result code |
| `F06` | `test_07_f06_duplicate_search` | Repeated or unplanned solver call |
| `F07` | `test_07_f07_discarded_result` | Discarded decision result |
| `F08` | `test_07_f08_absent_component_calls` | Missing component calls |
| `F09` | `test_07_f09_observation_file` | Empty observations in the archive |
| `R01` | `test_07_r01_live_bytes` | Difference of one byte in a live file |
| `R02` | `test_07_r02_reports` | Missing live report |
| `R03` | `test_07_r03_recovery_passage` | Lost location after recovery |
| `R04` | `test_07_r04_recovery_opening` | Lost opening after recovery |
| `R05` | `test_07_r05_digest_priority` | Missing event digest or different sequence |
| `R06` | `test_07_r06_fields` | Unknown decision field of either type |
| `R07` | `test_07_r07_identity` | Placeholder for a person |
| `R08` | `test_07_r08_both_dates` | Approval before closure in either role |
| `R09` | `test_07_r09_references` | Boolean reference or integer approval flag |
| `R10` | `test_07_r10_inner_sentence` | Long instruction in parentheses |
| `R11` | `test_07_r11_calculation` | Count without a calculation |
| `R12` | `test_07_r12_interruption` | Interrupted index write and repeated repair |

### Issue 0.6

The [Issue 0.6 review](../docs/reviews/WS-000-0.6.md) gives the inputs for these tests. Keep the tests in the Vanguard proof run. Use temporary copies for the nine full fault runs. Require failure at the specified check.

| Case | Permanent test | Fault |
| --- | --- | --- |
| `F01` | `test_06_f01_release_example` | Missing evidence with priority 4 |
| `F02` | `test_06_f02_boundary_target` | Boundary test that does not exist |
| `F03` | `test_06_f03_space_only` | Space as the only difference in results |
| `F04` | `test_06_f04_proof_location` | Incorrect proof section |
| `F05` | `test_06_f05_extra_input` | Extra fault parameter |
| `F06` | `test_06_f06_solver_limit` | Incorrect solver time limit |
| `F07` | `test_06_f07_call_result` | Comparison without the decision call |
| `F08` | `test_06_f08_flag_record` | Integer in place of a boolean flag |
| `F09` | `test_06_f09_final_call` | Extra assumption at the solver call |
| `R01` | `test_06_r01_unresolved` | Removal of an unresolved report |
| `R02` | `test_06_r02_unrelated` | Move to an unrelated file |
| `R03` | `test_06_r03_known_closure` | Decision before a known closure |
| `R04` | `test_06_r04_reused_approval` | Reuse of approval for a new closure |
| `R05` | `test_06_r05_byte_receipt` | Extra byte in an archive |
| `R06` | `test_06_r06_lost_file` | Loss of one submission |
| `R07` | `test_06_r07_priority` | Incorrect priority after two failures |
| `R08` | `test_06_r08_components` | Boolean version component |
| `R09` | `test_06_r09_heading` | Heading with extra text |
| `R10` | `test_06_r10_correspondence` | Incorrect link after a move, division or insertion |

The proof observer checks 117 direct comparisons. It also checks eight range comparisons against calls to the document and release functions. Keep the earlier cases. The record tests also include 400 repeatable inputs with duplicate fields.

### Issue 0.5

The [Issue 0.5 review](../docs/reviews/WS-000-0.5.md) gives the fault procedures. The register gives the ordered observations for each test. A rejection identifies the first verification function in the exception trace, the exception type and the diagnostic. The test name and position identify the case. Other observations identify assertion methods.

The direct comparisons give the decision inputs and the expected and actual values. A trace of an assertion method alone cannot show that its arguments are correct. The test `test_boundary_examples` also checks digest lengths, reviewer counts and version components. The test `test_encoding_examples` uses the byte sequences below.

| Case | Permanent test | Failure |
| --- | --- | --- |
| `F01` | `test_05_f01_version_sample` | Wrong version sample |
| `F02` | `test_05_f02_boundary` | Wrong instruction limit |
| `F03` | `test_05_f03_retirement` | Reason or example contradicts retirement |
| `F04` | `test_05_f04_saved_example` | Saved example fails the decision |
| `F05` | `test_05_f05_fault_labels` | Incorrect fault label |
| `F06` | `test_05_f06_branch_domain` | Extra condition on a branch |
| `F07` | `test_05_f07_wrong_target` | Exception outside the required call |
| `F08` | `test_05_f08_boolean_exit` | Boolean exit status or position |
| `F09` | `test_05_f09_sequence` | Reversal of the test list |
| `R01` | `test_05_r01_range` | Reference above the maximum |
| `R02` | `test_05_r02_flag_type` | Incorrect flag type |
| `R03` | `test_05_r03_closure_authority` | Earlier closure without authority |
| `R04` | `test_05_r04_chronology` | Closure outside the appointment dates |
| `R05` | `test_05_r05_restore` | Refusal prevents restoration |
| `R06` | `test_05_r06_language_history` | Loss of a language decision |
| `R07` | `test_05_r07_conflict` | Unknown conflict reference |
| `R08` | `test_05_r08_archive` | Loss of archived results |

### Issue 0.4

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
| `R02` | `test_04_r02_duplicate_keys` | Duplicate field in either order |
| `R03` | `test_04_r03_closed_revision` | Revision of a closed assignment |
| `R04` | `test_04_r04_date` | Incorrect date |
| `R05` | `test_04_r05_status` | Contradictory or lost event |
| `R06` | `test_04_r06_passage` | Unknown passage or rule |

The test `test_review_files` executes the file procedure for all eight combinations of errors. It examines the priority, permission and source bytes. It also tests duplicate fields and an interruption before replacement of the decision file.

### Earlier cases

Vanguard runs the [tests](../test_ws000.py) during the proof stage. The suite retains the tests from the first two reviews. The [Issue 0.3 review](../docs/reviews/WS-000-0.3.md) gives the fault procedures. The tests below use temporary files or synthetic observations.

| Case | Test | Expected rejection |
| --- | --- | --- |
| `F01` | `test_f01_priority` | Reversal of authority |
| `F02` | `test_f02_only` | Command of 21 words |
| `F03` | `test_f03_dictionary` | Incorrect general verb |
| `F04` | `test_f04_indirect_link` | Indirect reference |
| `F05` | `test_f05_effect` | Placeholder effect |
| `F06` | `test_f06_duplicate_input` | Duplicate input in place of an unequal pair |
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
| Scalar value | Encoding noun | Unicode code point outside the surrogate range |
| Surrogate | Encoding noun | Code point from `U+D800` to `U+DFFF` |
| Prefix | Data noun | First part of a sequence |
| Assertion log | Verification noun | File of comparisons in execution order |
| Evidence digest | Data noun | Digest of all bytes of the evidence file |
| Major number | Version noun | First number in a version |
| Minor number | Version noun | Second number in a version |
| Eligibility | Control noun | Permission for the editor to issue the record |
| Byte order mark | Encoding noun | First bytes that identify a text encoding |
| Decision function | Logic noun | Rule that gives a result for each input |
| Query | Logic noun | Expression for a solver search |
| Launch | Software noun | Start of a compiler process |
| `JSON` | Format name | JavaScript Object Notation |
| `SysML` | Language name | systems modelling language |
| `SHA-256` | Algorithm name | Function that gives a digest of 256 bits |
| `UTF-8` | Encoding name | Unicode representation with one to four bytes per code point |
| Boolean parameter | Logic noun | Input with the value true or false |
| Symbolic variable | Logic noun | Name for any value of a specified type |
| Owner | Control noun | Permanent name of a decision function |
| Stage | Verification noun | One command and its result |
| Instrumented build | Software noun | Build with address and undefined behaviour checks |
| Register | Control noun | List of obligations and their evidence |
| Revision | Document control noun | One sequence of bytes for an issue |
| Acceptance criterion | Verification noun | A condition for a decision about a requirement |
| Input domain | Logic noun | Set of all inputs for an operation |
| Digest | Data noun | Value for all bytes of a file |
| Trace | Verification noun | Link between a requirement and its evidence |
| Counterexample | Logic noun | Input that shows a failure of a rule |
| Solver | Software noun | Program that searches a model for a solution |
| Assertion | Software noun | Comparison of an observed value with an expected value |
| Assignment | Control noun | Allocation of a version number |
| Property | Logic noun | Condition for a proof |
| Branch | Logic noun | One path through a decision |
| Map | Data noun | Collection with one value for each key |
| Closure | Control noun | Acceptance of a defect correction |
| Retire | Document control verb | Remove an identifier from active use and keep its history |

The nouns above identify versions, data types, software components or verification records. Use the document control category for the identity and status of an issue. Use the data category for the representation of values. Use the logic category for mathematical expressions and decisions. Use the software category for the tools and their operations.

| Technical use | Issue 9 rule | Category and reason |
| --- | --- | --- |
| Issue comparison | 1.5 | Document control noun for differences from the previous issue |
| Release comparison | 1.5 | Document control noun for differences from the last release |
| Comparison | 1.5 | Logic noun for a test of two values in an expression |
| Accepted prefix | 1.5 | History noun for the initial events that passed the rules |
| Pending report | 1.5 | History noun for an opening that still needs a decision |
| Audit copy | 1.5 | Document control noun for the original submission and result |
| Escape | 1.12 | Encoding operation for a special character |
| Case | 1.5 | Logic noun for an input condition and its result |
| Reference | 1.5 | Document control noun for the identity of an item |
| Resolve | 1.12 | Document control operation that records the accepted correction to a conflict |
| Variation selector | 1.5 | Encoding noun for a character that selects a display form |
| Timeout | 1.5 | Software limit on the time for a process or one search |
| Format character | 1.5 | Encoding noun for a character in Unicode category `Cf` |
| Coverage path | 1.5 | Software noun for a file or directory in the coverage calculation |
| Carriage return | 1.5 | Encoding noun for the control character `U+000D` |
| Unit prefix | 1.5 | Measurement noun for a factor such as 1000 in `kPa` |
| Operand | 1.5 | Data item for one comparison |
| Seed | 1.5 | Initial value for a sequence of test inputs |
| Symbolic link | 1.5 | File system name that points to a path |
| Hard link | 1.5 | File system name for an existing file object |
| First output | 1.5 | Data noun for the first result that identifies an obligation |
| State | 1.5 | Software noun for the values at a specified time |
| Retire | 1.12 | Document control operation that prevents reuse of an identifier |
| Publish | 1.12 | File operation that replaces the eligibility file in one step |
| Reopen | 1.12 | Software operation that adds a new event after closure |
| Audit copy | 1.5 | Document control noun for the original submission and its result |
| Receipt | 1.5 | Data noun for the file digests outside a run |
| Solver assumption | 1.5 | Logic noun for a condition at the search interface |
| Recovery inventory | 1.5 | Data noun for the expected copies after a failure |
| Encode | 1.12 | Data operation that makes a specified sequence of bytes |
| Escape | 1.12 | Data operation that represents a special character in a string |
| Compile | 1.12 | Software operation that changes source text into executable code |

Apply [Issue 9 rules 1.5 and 1.12](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=45) to technical nouns and technical verbs respectively. The language reviewer examines the technical terms and other words against Issue 9. The automatic word count is an approximation. The reviewer examines conditions, commands, parentheses, quoted examples, model comments and tables.

## Human decisions

Use the [review file](decisions.json) for genuine decisions only. The editor examines identities outside the tool. Keep all history in `build/verification/runs` with the review files. The reader compares the current defect identifiers with those in all saved decisions. Removal of the entire history outside the tool remains a host risk.

| Field | Required information |
| --- | --- |
| `editor` | Name of the editor |
| `appointments` | One record per role with `editor`, `name`, `role`, `date` and `accepted` |
| `reviews` | One record per role with `name`, `role`, `date`, `decision`, `text` and `evidence` |
| `duties` | One entry per identifier with `count` equal to one, the same sentence as `action`, the first `output`, a `reason` and `criteria` |
| `criteria` | Map each mandatory reference to `approve` for acceptance |
| `uncertain` | List of unique passage locations from the language reviewer |
| `language_decisions` | Map each location to `type`, `words`, `rule` and `decision` |
| `defects` | One object per defect with only `id` and `events` |

The seven root fields exclude `criteria`, which belongs to a duty. The common review fields are in the table. Add only `passages` and `appointment` for the language decision. Add only `duties`, `events` and `appointment` for the technical decision. Give each digest as 64 lowercase hexadecimal digits. Give both approvals on or after the date of each closure.

Use only synthetic records in isolated tests. Keep the review file empty of decisions until the appointed reviewers supply them. Reject a field name that occurs twice before conversion to a map.

**Technical review**

The technical review also has a `duties` field. Use the digest of the top level `duties` object. Section 19 specifies the encoding procedure for `duty_digest`. An edit to a reason requires a new decision.

Give each role its own appointment digest. For `appointment`, use the section 19 digest for that role. Encode acceptance as the integer one for this calculation. For `events`, use the digest of the entire proposed `defects` list in its original order. The result gives `appointment_refs` and `decision_refs` by role for both approvals. Use the same encoding for each review object.

Keep the original appointment with each closure. A current decision cannot precede a known closure. Get a new approval for each new closure of the same defect.

Each defect has an ordered list of events. Each event has `status`, `date` and `reviewer`. Use `open`, `closed` and `reopened` as specified in section 18. Only a closure has the two extra fields `correction` and `evidence`. For each new closure, use the current evidence digest and the name of the technical reviewer.

Each review submission has a file in `reviews` under the run identifier. The field `submission_hex` preserves the input bytes. The field `accepted` contains the accepted event sequences. The appointment and technical decision in the submission apply only to new closures. A refused edit cannot replace an accepted event.

Protect `runs/review-index.json` separately. Examine the file names and digests before each submission. If the check fails, stop release. Keep the refused submission in `recovery`. Restore the inventory and original copies from an independent backup before another review. Do not construct an inventory from the remaining files.

Keep `runs/recovery-index.json` outside the recovery directories. Compare both inventories with the saved copies before each decision. Restore damaged inventory files from independent evidence. Keep each unresolved passage and each reported opening or reopening. Supply a new technical decision before acceptance of a closure. The recovery copy alone cannot close a defect.

If the inventory write stops after the copy, compare that copy with the independently saved outcome. Use `repair_copy` with the run directory and that outcome. The procedure rejects other missing or changed entries. A second repair of the same copy does not add an event. Submit the review again after repair.

A pending report can include an opening, a closure and a reopening. Keep the report during repair. A new technical decision can accept the first closure and keep the reopening. Get a second decision for the next closure. Compare all pending openings and reopenings by position and identity before permission.

**Encoding examples**

The fifth example in `encoding` in the register gives the complete duty for `048`, its bytes and its digest.

Each of the first four examples uses a criterion decision and a reason. The key `criteria` has the value `{"REQ-WS-000-048/1":"approve"}`. The key `reason` has the characters in the first column. These examples test the encoding only.

| Reason | Bytes in hexadecimal | Digest |
| --- | --- | --- |
| Control values 1, 8, 9, 10, 12 and 13 | `7b226372697465726961223a7b225245512d57532d3030302d3034382f31223a22617070726f7665227d2c22726561736f6e223a225c75303030315c625c745c6e5c665c72227d` | `f2487595187101d999a0ba4f95539cbcfdbbe1f8441c42b5686cabb828fea85d` |
| Quotation mark | `7b226372697465726961223a7b225245512d57532d3030302d3034382f31223a22617070726f7665227d2c22726561736f6e223a225c22227d` | `549c822ebd7b38fce3fc0377c06e6964f26179c5bfc5761cdff2a12aad7c248d` |
| Reverse solidus | `7b226372697465726961223a7b225245512d57532d3030302d3034382f31223a22617070726f7665227d2c22726561736f6e223a225c5c227d` | `77cc731af0e004a3b4d4a59a186f454306bd4c0ce1dbee9f1f000616a5e13c41` |
| Small e with acute accent | `7b226372697465726961223a7b225245512d57532d3030302d3034382f31223a22617070726f7665227d2c22726561736f6e223a22c3a9227d` | `23d1e3c6e766d64be6b25b4e0a617576f81cd2159b9d9b3ee77700debe572d03` |

**Language review**

For a criterion, use its reference as `source` and the source file digest as `digest`. For other passages, use the file path and its digest. The reader accepts the draft, its two model files and this record. Set `start` and `end` to byte positions in the block or file. The location key has the form `source@start-end`. Use the same key in both lists.

Give `reason`, `inner`, `quote`, `type`, `words`, `rule` and `decision` for the selected passage. Use `instruction` with rule `5.1` or `description` with rule `6.3` for the word limit.

For a different count, give `reason`, `count_rule` and `counted`. Use `8.5` for a full sentence inside parentheses. Give each inner word in order. Use `8.6` for a quotation or a number with its unit. Do not include `count_rule` and `counted` for an unchanged count. The language reviewer determines whether these classifications and counts are correct.

Use `language` and `technical` for the two roles. Use dates in the form `YYYY-MM-DD`. The appointment date cannot come after the review date. Only `approve` gives approval. Use the same digests in the eligibility record.

Put the digest of the object with keys `uncertain` and `language_decisions` in the field `passages` of the language review. Include both keys for empty records. Keep each report without a decision row. Keep a known location in the record for the same source.

Compare the old digest with the saved source. Require a different digest for the same file before a move. After a change, give the new location, a reason and the list `previous` in the new decision. Include each earlier digest, a colon and the earlier location as one string. Keep this correspondence in subsequent submissions.

Run `python3 -m verification.record review` after a decision. A new run has a new evidence digest. Keep the old evidence with its review. The editor issues the release record separately.

The earlier [language specification](../SPEC.md) still needs migration to individual requirement identifiers. This verification gives no approval for that document.
