# Review of `WS-000` · Issue 0.1

**Keep the draft open.** Correct the defects in this report before work starts on `WS-001`.

This is an automated and editorial assessment. The two human decisions in the [verification record](../history/WS-000/0.1/evidence.md) remain open. The assessment covers the [draft](../history/WS-000/0.1/WS-000.md), its [requirements](../models/sysml/drafting_requirements.sysml), [traces](../models/sysml/drafting_verification.sysml), [decision rules](ws000.py), [proofs](smt/ws000.py) and [tests](../test_ws000.py).

The `SHA-256` value of the draft is `8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd`.

## Decision

The solver results are valid for the decision rules that the solver received. They do not establish that each rule represents the correct clause. Two tests of the complete verification procedure demonstrate this problem.

1. A copy with seven defects passed all automatic checks. One defect changed the maximum length of an instruction to 200 words.
2. Another copy passed after the exchange of the proof identifiers for sections 4 and 10. This copy also contained a 21-word instruction.

The [test record](#test-record) gives the changes and results. The original draft and verification code did not change.

## Scope of the language review

The review uses Simplified Technical English (`ASD-STE100`), Issue 9. It includes a comparison of selected words with the dictionary. It does not establish dictionary approval for every word or every technical use.

The [rules for words](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=45) apply to meanings and parts of speech. A word can be correct as a noun and incorrect as a verb. The [list of frequent errors](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=145) gives examples.

The instructions have a useful order. The tables make the limits easy to find. The instructions in the draft generally put necessary conditions first. The language findings below distinguish dictionary errors from proposals for clarity.

## Findings by clause

### 1. Document control · `REQ-WS-000-001`

**Language.** The phrase “after this increase” uses *increase* as a noun. The [dictionary entry](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=282) gives the verb form. Use “For an incompatible change, set the second number to zero.”

**Technical content.** The document defines an issue as a version. The version number alone cannot distinguish two drafts of that issue. The change from `Draft` to `Released` also changes the text under review. Section 9 then requires another review.

**Proof gap.** The [document rule](ws000.py#L8) counts four fields. It does not compare two issues or detect a change in content. The reader accepts only issue 0.1.

**Acceptance test.** Define the exact content that the reviewers approve. Keep the release decision separate from that content. Change one word without a change to the version number. The old decisions must no longer apply. Test compatible and incompatible version changes separately.

### 2. Requirement identifiers · `REQ-WS-000-002`

**Language.** “Do not use the old identifier again” conflicts with the instruction to keep it in the change record. Use “Do not give the old identifier to another requirement.” This is a clarification of scope.

**Technical content.** Define the difference between a change to wording and a change to meaning. Assign responsibility for this decision. Specify the format for new identifiers and a permanent record of retired identifiers.

**Proof gap.** The [reader](ws000.py#L83) supplies zero for previous owners and retirement. This assumption applies only to the first issue. The [rule](ws000.py#L13) cannot distinguish one correct owner from one different owner. Its input gives only the count.

**Acceptance test.** Use two successive issues. Permit a reference to a retired identifier in the history. Reject a new obligation with that identifier. Reject a transfer of the identifier to a different owner.

### 3. One requirement per sentence · `REQ-WS-000-003`

**Language.** The example puts the condition first. Keep this example. Add an example of two actions that need separate requirements. Mark the examples as informative.

**Technical content.** Define one obligation by its acceptance decision. If two actions can pass or fail independently, give each action a separate identifier. State whether the instructions outside the bold sentences are mandatory. The present text gives no trace to those instructions.

**Proof gap.** The solver receives a count of obligations. The [reader](ws000.py#L87) counts punctuation and verbs. It does not obtain the obligation count from a review. One occurrence of `must` can introduce two independent actions.

**Acceptance test.** Submit a sentence that requires the author to write a sentence and delete a test. Require a recorded decision on the two actions. Reject an extra obligation outside the requirement format. Permit the informative example.

### 4. Technical content · `REQ-WS-000-004`

**Language.** The table is useful. Replace “applicable information” with “For each row, give the information or the reason that the row does not apply.”

Define the first error as the error that takes priority when several conditions fail.

**Technical content.** Define the input domain and the cases that cover it. For each case, specify the result and final state. For simultaneous errors, specify the order of priority. Distinguish a valid input to a proof from a valid input to the operation. A proof can require invalid program input.

**Proof gap.** The [completeness rule](ws000.py#L29) compares totals. A duplicate item can replace an omitted item without a change in the total. All items can have exclusions. The draft audit never calls this rule. Removal of the error row passed verification.

**Acceptance test.** Give each necessary item a unique key. Require exactly one result or a valid exclusion for each key. Reject duplicate keys, gaps and conflicting results. For a deterministic operation, prove that each input has exactly one outcome.

### 5. Simplified Technical English · `REQ-WS-000-005`

**Language.** The [dictionary guidance](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=145) gives *obey* for compliance with rules. Use “The author must obey the rules of Simplified Technical English, Issue 9.” Use *technical noun* consistently with [rule 1.11](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=57). Replace “Use the dictionary to check” with “Use the dictionary to find the correct meaning and part of speech.”

**Technical content.** Give the source and issue of the dictionary. Record the permitted technical nouns and verbs with their meanings. Identify local restrictions separately. For example, the project requires one instruction per sentence. [Rule 5.2](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=87) also permits simultaneous actions.

**Proof gap.** The [length rule](ws000.py#L35) assumes correct counts and a correct text type. The [reader](ws000.py#L90) supplies the descriptive type and a paragraph length of one for each bold requirement. Vanguard also scans the prose. It accepted an ordinary instruction of 21 words. The solver cannot detect incorrect word meanings.

**Acceptance test.** Test instructions of 20 and 21 words in paragraphs and lists. Test descriptions of 25 and 26 words and paragraphs of six and seven sentences. Apply the [word count rules](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=107) to parentheses, symbols and lists. Keep the human dictionary review.

### 6. References to the standard · `REQ-WS-000-006`

**Language.** “Matching requirement” does not tell the reader which fields must agree. Use “Use the same identifier and requirement text in the standard and the model.” Give the remaining fields in a table.

**Technical content.** Define the comparison rules for spaces, punctuation, links and markup. Identify which references determine the meaning of a rule. The current [language specification](../SPEC.md) has mandatory sentences without individual identifiers. Its [model](../models/sysml/warspite_requirements.sysml) summarizes selected clauses. Establish a migration rule before a claim of project-wide conformance.

**Proof gap.** The [reader](ws000.py#L84) removes link destinations before comparison. A missing reference to Issue 9 passed. The proof assumes that the input difference count is correct. The check recognizes ten sections in one specific file.

**Acceptance test.** Reject a change to the reference document or issue even when the link label stays the same. Detect a missing model entry and an extra model entry. Test a second document with a different number of requirements.

### 7. Verification evidence · `REQ-WS-000-007`

**Language.** In “Check all applicable boundaries,” use a noun for *check*. For example, “Do a test at each limit.” Give separate instructions for values immediately below and above the limit where these values exist.

**Technical content.** Define the evidence for a passing decision. Include the exact text, component revision, test identifier, expected result, actual result and tool versions. Distinguish the status of the model proof from the status of the requirement.

**Proof gap.** The [trace check](ws000.py#L117) compares file names. The [test runner](standard.py) also checks identifiers and runs tests. Neither check establishes that a test exercises its stated obligation. The matrix shows `verified` for all ten rules while the two reviews remain open.

**Acceptance test.** Exchange two proof identifiers without a change to the set of identifiers. Require a failure for each incorrect link. Link each identifier to its decision function, proof and test. Keep separate results for evidence links, model proofs, tests and review decisions.

### 8. Formal proofs · `REQ-WS-000-008`

**Language.** Define the fault that the author introduces. Replace “A solver checks the mathematical model” with “A solver searches the model for a case that breaks the rule.”

Define the result for a time limit or an incomplete search.

**Technical content.** State the property, input domain, assumptions and limits for each proof. For a bounded search, give the bound. Explain which part of the implementation the model represents. Require evidence that the model covers the actual decision.

**Proof gap.** The [solver script](smt/ws000.py#L13) correctly searches for disagreement between acceptance and the opposite of rejection. It also requires a valid example and a fault example. The third query uses a separate expression for the fault. It does not run a faulty copy of the reader. The final comparison uses a set of identifiers. The exchange of sections 4 and 10 passed.

**Acceptance test.** Tie the proof identifier to the actual function under test. Introduce a fault in that function. Run the original property against the changed function. Save the counterexample. Reject a time limit, an unknown result or a missing result. Keep each result with the applicable issue.

### 9. Changes · `REQ-WS-000-009`

**Language.** Replace *obtain* with *get* as specified in the [dictionary](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=319). Replace “repeat the applicable checks” with “Do the applicable checks again.” Use a [vertical list](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=80) for the required information.

**Technical content.** Identify the previous text and the affected requirement identifiers. Define compatibility from the point of view of an author or an implementation. The first change record gives a range of sections instead of the required list of identifiers.

**Proof gap.** The [reader](ws000.py#L108) assumes the first issue. It tests the presence of text in three fields. The value `None` passed as a reason. The model cannot determine the validity of the reason or the effect of a change on previous evidence.

**Acceptance test.** Reject an empty reason and a placeholder. For a later issue, require a reference to the actual previous issue. Compare the changed requirements with the list in the record. Invalidate evidence that depends on a changed rule.

### 10. Release · `REQ-WS-000-010`

**Language.** Replace “both human reviews” with “the two human reviews.”

Replace “A successful automatic check alone does not give approval” with “Automatic checks alone cannot give approval.”

Refer to the [dictionary entry for successful](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf#page=394). Use the noun *check* for the review actions.

**Technical content.** Identify who can make each decision. Define the evidence for an open defect and its closure. Define the complete set of automatic checks. Make a decision valid only for one exact text and evidence record. State the effect of a later change to the text or evidence.

**Proof gap.** The [release rule](ws000.py#L61) correctly rejects unequal keys, zero keys and open defects. It assumes that a positive key represents an authentic approval for one exact text. The [draft audit](ws000.py#L105) rejects every release claim. It does not read decisions or call the release rule. This prevents accidental release through the audit but cannot establish readiness.

**Acceptance test.** Use one complete record that permits release. Then remove each approval in turn. Change one word, change one proof result and open one defect in separate tests. Each test must prevent release. Keep the original draft status until the two human reviews are complete.

## Test record

The Vanguard revision was `53d3ae3381be42e8bcc2d80e281ceedf3301fef2`. The original project passed `sh verify.sh`. The seven tests of the verification system passed. All 20 linked tests passed on the normal build and the build with address and undefined behavior checks. Leak detection was off because of the restrictions of the host.

The tests below used temporary project copies. Each change in group A passed `audit_draft` separately. All seven changes together passed `sh verify.sh`. Each change in group B passed the same command separately. The two changes also passed together.

| Group | Change | Expected detection |
| --- | --- | --- |
| `A1` | Add a mandatory release instruction outside the numbered clauses. | Uncontrolled obligation |
| `A2` | Remove the error row from section 4. | Missing technical content |
| `A3` | Require the author to write a sentence and delete a test in one rule. Change the model to agree. | Two obligations |
| `A4` | Replace the destination of the Issue 9 link with `missing.pdf`. | Incorrect source reference |
| `A5` | Change the instruction limit from 20 to 200. | Incorrect limit |
| `A6` | Use `None` as the reason for the change. | Missing reason |
| `A7` | Change the rule to permit release with an open defect. | Conflict with the release model |
| `B1` | Exchange the numbers on the calls to `verify` for sections 4 and 10. | Incorrect proof links |
| `B2` | Use the 21-word instruction below in section 8. | Instruction too long |

The following quotation is faulty test input.

> Record the name of the author and the number of the applicable issue in the first column of the change record.

As a control, a change from `Draft` to `Released` failed the draft audit. No test authorized a release.

## Order of corrections

1. Define the mandatory text and the exact content that needs approval. Resolve sections 1, 3, 9 and 10 together.
2. Define the evidence for each requirement. Correct the model and proof links in sections 4, 6, 7 and 8.
3. Correct the language defects in the draft and the model. Apply the language review to the complete revision.
4. Run the two groups of tests again. Record which defects need a human decision.
5. Get the two human decisions for the same text before release.
