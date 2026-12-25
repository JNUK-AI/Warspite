# Issue 0.3 · frozen inputs and evidence

## CMakeLists.txt

`4484b0a98f58521f97f4938bcd605d544830bf5a53f21900a1cda69a40ecc1c5`

~~~~~~~~
cmake_minimum_required(VERSION 3.20)
project(Warspite LANGUAGES CXX)
add_executable(warspite src/compiler/main.cpp)
target_compile_features(warspite PRIVATE cxx_std_23)
set_target_properties(warspite PROPERTIES CXX_EXTENSIONS OFF)
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
  target_compile_options(warspite PRIVATE -Wall -Wextra -Wpedantic)
endif()

option(WARSPITE_SANITISE "Enable address and undefined behaviour checks" OFF)
if(WARSPITE_SANITISE)
  target_compile_options(warspite PRIVATE -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer)
  target_link_options(warspite PRIVATE -fsanitize=address,undefined)
endif()
~~~~~~~~

## Doxyfile

`817e12f6f9ddb95c005877eb1bea03591fad67cfa3af94c7786c84a6f262aef8`

~~~~~~~~
INPUT = src
RECURSIVE = YES
OUTPUT_DIRECTORY = build/docs/doxygen
EXTRACT_ALL = YES
EXTRACT_PRIVATE = YES
EXTRACT_STATIC = YES
GENERATE_XML = YES
GENERATE_HTML = NO
GENERATE_LATEX = NO
QUIET = YES
~~~~~~~~

## SPEC.md

`7012d925ecd63efeccdae3e7d2ac32d3d9de45abf4a6b648218e7f0005835005`

~~~~~~~~
# Warspite 0.1 · draft specification

This standard gives the rules for Warspite and its JavaScript interface. The compiler automatically selects version 0.1. The word **must** identifies a requirement.

A static error is an error that the compiler finds before execution. If the compiler finds a static error, it must reject the complete module. This rule also applies to code that cannot run.

## 1. Source

The source must use the Unicode encoding `UTF-8`. Before the compiler reads tokens, it replaces each carriage return and line feed pair with one line feed. It also replaces each remaining carriage return with a line feed.

A token is a unit of source text. The compiler selects the longest valid token at each position. Outside text literals, the compiler ignores spaces, horizontal tabs, line feeds and comments. A comment starts with `//` and continues to the end of the line.

A name starts with a lowercase letter from `a` to `z`. The remaining characters can be letters in this range, digits from `0` to `9` or underscores. A keyword cannot be a name.

**Keywords**

`fn`, `let`, `var`, `if`, `else`, `for`, `in`, `return`, `true`, `false`, `int`, `bool`, `text`

**Integers**

An integer token includes all consecutive digits from `0` to `9`. Its decimal value must be between 0 and 2147483647 inclusive. Only the token `0` can start with zero. The minus sign is a separate operator. The expression `-2147483647 - 1` gives the minimum integer value.

**Text**

Double quotation marks enclose a text literal. The literal cannot contain unescaped quotation marks, backslashes or characters from `U+0000` to `U+001F`. The compiler accepts only the escape sequences in this table.

| Escape sequence | Character |
| --- | --- |
| `\"` | Double quotation mark |
| `\\` | Backslash |
| `\n` | Line feed |
| `\r` | Carriage return |
| `\t` | Horizontal tab |

The compiler does not evaluate expressions inside text literals. It does not apply Unicode normalization. Section 2 gives the remaining tokens. The compiler must reject all other input.

## 2. Grammar

The grammar uses Extended Backus–Naur Form. Quotation marks identify literal tokens. The terms `name`, `integer` and `string` refer to names, integer tokens and text literals in section 1.

| Symbol outside quotation marks | Meaning |
| --- | --- |
| `{ }` | Zero or more occurrences |
| `[ ]` | Zero or one occurrence |
| `( )` | Group |
| Vertical bar | Alternative |

```ebnf
module    = function { function } ;
function  = "fn" name "(" [ param { "," param } ] ")" "->" type block ;
param     = name ":" type ;
type      = scalar | "[" scalar "]" ;
scalar    = "int" | "bool" | "text" ;
block     = "{" { statement } "}" ;
statement = ("let" | "var") name "=" expr ";"
          | name "=" expr ";"
          | "return" expr ";"
          | "if" expr block [ "else" block ]
          | "for" name "in" expr block ;
expr      = prefix { binary prefix } ;
prefix    = ("!" | "-") prefix | atom ;
atom      = integer | string | "true" | "false" | name
          | name "(" [ expr { "," expr } ] ")" | "(" expr ")" ;
binary    = "*" | "+" | "-" | "<" | "<=" | ">" | ">="
          | "==" | "!=" | "&&" | "||" ;
```

## 3. Names and control flow

**Functions**

Each function name must be unique in its module. A function can call only a function that occurs earlier in the module. The number, order and types of arguments must agree with the parameters. Each call has separate local variables. Warspite has no global variables. A function cannot be a value.

**Variables**

A scope is the part of a program where a name is visible. Each block starts a new scope. A parameter, local variable or loop variable cannot have the same name as a visible name. This rule includes the current function and all earlier functions.

A local variable becomes visible after its initial expression. This expression gives the variable its type. Only a variable with `var` can change its value. The new value must have the same type. An assignment cannot change the contents of a list.

**Execution**

Statements run in source order. An `if` statement evaluates its boolean condition once. It runs only the block that agrees with the condition.

A `for` statement evaluates the list expression once. Each iteration uses a new loop variable for the next element in list order. The loop variable cannot change during the iteration. A new assignment to the source variable does not change the list for this loop. An empty list causes zero iterations.

**Return checks**

A `return` statement immediately ends the function call. The value must have the return type of the function.

The compiler must reject a function body that does not always return. The compiler ignores constant values in this check.

- A `return` statement always returns.
- If both branches of an `if` statement exist and always return, the statement always returns. In all other cases, the statement fails this check.
- No other statement always returns.
- If a statement always returns, it must be the last statement in its block. The block then always returns. All other blocks fail the check for an unconditional return.

## 4. Values and expressions

| Type | Values |
| --- | --- |
| `int` | Signed 32-bit integer from −2147483648 to 2147483647 inclusive |
| `bool` | `true` or `false` |
| `text` | Sequence of Unicode code units in `UTF-16` |
| List | Finite sequence of values of one scalar type |

The scalar types are `int`, `bool` and `text`. The compiler converts source characters to `UTF-16` for text values. Lists come from parameters. Their contents cannot change. Each variable must have a value. Warspite has no automatic type conversions.

**Operator precedence**

The first row has the highest precedence. Operators in the same row have equal precedence. Prefix operators group from right to left. Binary operators group from left to right. Parentheses have priority over these rules.

| Operator | Input | Result |
| --- | --- | --- |
| Prefix `!` or `-` | One boolean for `!` or one integer for `-` | Logical complement or arithmetic negative |
| `*` | Two integers | Integer product |
| `+`, `-` | Two integers | Integer sum or difference |
| `<`, `<=`, `>`, `>=` | Two integers | Boolean result of the comparison |
| `==`, `!=` | Two values of the same scalar type | Boolean result of equality or inequality |
| `&&` | Two booleans | True only when both operands are true |
| `\|\|` | Two booleans | True when one or both operands are true |

**Order of evaluation**

The compiler checks the types of both operands. Execution evaluates operands and arguments from left to right. If the left operand of `&&` is false, execution skips the right operand. If the left operand of `||` is true, execution skips the right operand.

Equality compares values. Two text values are equal only when they have the same sequence of code units. Each arithmetic operation must give a result in the range of `int`. A result outside this range causes an immediate overflow error. This rule also applies to intermediate results and function calls.

## 5. JavaScript interface

The compiler exports each function by name in an ECMAScript module. The compiler must reject the function name `then`. A dynamic import can interpret this name as a method of a promise.

The host must supply ordinary arrays and primitive values. The host must use the standard JavaScript functions without changes. Section 6.2 gives the checks for array elements. The rules do not cover JavaScript proxies.

The interface first checks the number of arguments. It then checks each argument from left to right before the function body starts.

| Warspite type | Required JavaScript input | Action |
| --- | --- | --- |
| `int` | A `Number` with an integer value in range | Change negative zero to zero |
| `bool` | A primitive boolean | Keep the value |
| `text` | A primitive string | Keep the value |
| List | An `Array` | Make a separate copy as specified in section 6.2 |

The interface returns scalar values in the same JavaScript representation. It returns lists as frozen arrays. Array identity is outside the Warspite value model. An invalid integer or arithmetic overflow causes a `RangeError`. Other incorrect arguments cause a `TypeError`.

## 6. Execution rules

These rules apply to one call from the host. They assume sufficient host resources. A trap is an error that stops execution. The first trap ends all active calls for this execution. Warspite code cannot catch a trap. A normal return from the exported function ends execution.

### 6.1 Resource limit · `REQ-WS-008`

After the argument count check, the interface sets a private counter to 65,536. All functions in this execution use the same counter. Each event in the table uses one unit.

| Event | When the counter decreases |
| --- | --- |
| Array element check | Before inspection of each element, including an invalid element |
| Function entry | Before each function body starts, including the first body |
| Loop iteration | Before each iteration starts, including an iteration with an empty body |

If the counter is zero, the event cannot start. The interface must raise a `RangeError` with the message `budget exhausted`. Otherwise, the counter decreases by one before the event. A return does not increase the counter. Execution can finish with zero units.

An empty list uses no units for elements or iterations. For example, a function copies one list of 65,535 valid elements and returns it directly. The element checks and the function entry use all 65,536 units. With 65,536 elements, the function body cannot start.

**Limits of the calculation**

The sum of the remaining units and the consumed units is always 65,536. Neither quantity can be negative. Each cycle includes a counter check. Thus, a fixed module has a maximum of 65,537 sections of work between checks, including the initial and final sections.

Let `S` be the maximum number of operations in one such section, including the longest branch. Count each primitive operation once. The limit is `65537 × S` operations plus the counter checks.

This calculation gives no limit for compilation, text comparison time, processor instructions, stack space, heap memory or elapsed time. For code from an untrusted source, the host must provide isolation and a means to stop execution.

### 6.2 Memory safety · `REQ-WS-009`

The interface makes a private copy of each input list. The input and the copy use separate storage. The interface never writes to the input.

The interface starts at position zero. At position `i`, the copy contains all valid elements before `i`. The interface inspects a position only when `0 ≤ i < length`. It checks the property descriptor on the array itself.

If an element is missing or has an accessor, the interface raises a `TypeError` without a call to a getter. Otherwise, the interface checks the scalar value before it adds the value to the copy. It continues in order of increasing position. On failure, it discards the incomplete copy. On success, it freezes the copy before the function body starts.

A loop reads this copy in order. It stops after the last element. Warspite has no raw pointers, direct indexing, writes to elements or explicit release of memory. The model assumes correct garbage collection and array iteration by the host.

### 6.3 Deterministic execution · `REQ-WS-010`

The same module and equal inputs must give the same value or the same first error category. The error categories are an empty counter, integer range error, incorrect argument count and invalid data. Object identity, stack traces and time do not affect this comparison.

Each execution starts with a new state. Sections 3 to 5 give the order of events. The control model uses only the state data necessary for the next event. These data include the counter, condition, element validity and exact arithmetic result.

| Event | Action |
| --- | --- |
| Function entry or loop iteration | Apply the counter check in section 6.1 before entry |
| Element copy | Apply section 6.1 before the checks in section 6.2 |
| Logical `&&` or `\|\|` | Use the left operand to select the next action in section 4 |
| Condition | Select the branch that agrees with the boolean value |
| Arithmetic | Return the result in range or stop with an overflow error |
| Function call | Give control to the function with the same counter |
| Return | Give the value to the caller or end execution |

The solver checks that each of the nine event types has exactly one action for each valid state. The model assumes correct event order, primitive results and operation of the event scheduler.

### 6.4 Explicit capabilities · `REQ-WS-011`

A capability gives permission for a host operation. Warspite 0.1 gives programs no capabilities. A program cannot create, import, receive or transfer a capability.

A function call must refer to an earlier function in the same module. If that function does not exist, the compiler must reject the call. It cannot select a host function with the same name.

Programs have no access to networks, files, clocks, random numbers, processes or the document object model. Programs cannot execute text as code.

**Proof model**

The model uses the declaration number to identify a function. A missing name has the value −1. Two 32-bit masks represent the request and the permissions. A request must contain at least one permission. The host must have given all permissions in the request.

The permission mask is zero. Thus, no request can pass this check. The masks occur only in the proof. Warspite has no syntax for calls to the host.

The model assumes correct scalar checks, list copies, iteration, array freezing and error creation. The host must meet the conditions in section 5. A proxy can run code during a property check.

## 7. Compiler conformance

### 7.1 Translation limits

The compiler counts block depth and expression depth separately. Each depth has a maximum of 128. If either depth exceeds 128, the compiler must report a static error.

The function body counts as one block. Each block inside another block increases the depth by one. At the end of the inner block, the depth decreases by one.

An expression in a statement starts at depth one. Each of these items adds one level while the compiler reads it.

- An expression in parentheses
- The operand of a prefix operator
- An argument of a function call
- The right operand of a binary operator

For a binary operator, the right operand includes only binary operators of higher precedence at the same parenthesis level. When the operand ends, the compiler continues at the previous depth.

### 7.2 Command line

The compiler accepts one argument. This argument is a file path or a single dash for standard input. The table assumes that the host streams operate correctly and the host has sufficient resources.

| Condition | Exit status | Standard output | Standard error |
| --- | --- | --- | --- |
| Success | 0 | One ECMAScript module | None |
| Invalid source or failure to open the input file | 1 | None | Error message |
| Incorrect number of arguments | 2 | None | Instructions for use |

The exact words of a diagnostic message are informative.

## 8. Authority and evidence of conformance

**Priority of the standard**

This standard has priority over requirements, programs, tools and tests. The implementation cannot introduce a language rule. If a rule is missing or two rules disagree, revise the standard before implementation. Keep the previous contract or identify the change as incompatible.

The standard must specify the inputs, results, effects, order of execution and errors for each operation. The compiler must reject unsupported forms. The C++ implementation must prevent undefined behavior for valid and invalid inputs. A condition on the host cannot excuse an unsafe implementation. A defect or missing evidence prevents a claim of conformance.

**Writing rules**

This standard uses the Systems Modeling Language (`SysML`). The prose in this standard and the model descriptions must follow [Simplified Technical English, Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) (`ASD-STE100`).

- Use one term for each technical concept.
- Use the dictionary to check the meaning and part of speech of each word.
- Use a maximum of 25 words in a descriptive sentence.
- Use a maximum of 20 words in an instruction.
- Give one instruction in each sentence.
- Put the condition before the instruction.
- Use `must` for a requirement.

Code, grammar symbols and mathematical expressions keep their exact notation. The reviewer must check technical terms, word meanings and instructions against the writing rules. An automatic check alone cannot establish conformance.

**Traceability**

Each numbered language or compiler clause must have a corresponding requirement in the model. Each requirement must identify this document, its version and the applicable clause. Each requirement must have a link to the implementation component and an executable test.

Each implementation symbol must identify its requirements. The requirements of a source template also apply to the functions that it generates.

**Verification**

The build process must compile the C++23 implementation. Doxygen must extract the symbol references for Vanguard. Verification must stop on an incorrect link, a failed proof or a failed test.

Test drivers must run the compiler from the build. Each test must identify the requirements that it checks. Each example must have an executable check of its results.

Each formal proof must identify the assumptions of the model. The solver must show that no counterexample exists. It must also find a valid example and detect a change that introduces a fault.

The [inventory](verification/inventory.toml) must link project support files to their clauses. The inventory excludes build output and external dependencies. Reviewers must check the assumptions for these items separately.

Reviewers must compare the requirements with the implementation and evidence. This check must include all error paths. Reviewers must reject claims that the evidence does not support.
~~~~~~~~

## WS-000.md

`b93e12b1815a9371d8d723c0f29afc73b183ac8af091a14b45f712251ebdf95f`

~~~~~~~~
# `WS-000` · How to write and maintain Warspite standards

**Issue 0.3 · Draft**

This standard applies to Warspite standards and their requirements in the Systems Modeling Language (`SysML`). It applies to this document. The standard has priority over the implementation, examples and tests.

**Terms**

| Term | Meaning |
| --- | --- |
| Issue | A version of a document |
| Revision | One exact sequence of bytes for an issue |
| Draft | A proposal without approval for release |
| Digest | A value that identifies the bytes of a file |
| Identifier | A permanent name |
| Model | A description of rules that a tool can examine |
| Trace | A connection between a requirement and its evidence |
| Acceptance criterion | A condition for a decision about one requirement |
| Input domain | The complete set of inputs for an operation |
| Result | The value or error, visible effects and final state |

**How to use this document**

Each numbered section has one requirement in bold type. The identifier belongs to that requirement. Each paragraph or table after the requirement gives acceptance criteria. A criterion reference uses the requirement identifier and the position of the paragraph or table in this revision.

The criteria have the same authority as the requirement. The register connects each criterion to a decision function and a test. Only the requirement sentence uses `must` for an obligation. Examples and the change record give information only.

If two rules disagree, stop work on the affected operation. Correct the standard first.

## 1. Document control

`REQ-WS-000-011`

**The editor must give each revision a reference to its exact text.**

Give each issue one document identifier, one title, one version number and one status. Keep the document identifier when the version changes.

Use the `SHA-256` digest of the complete source file. Include the title, draft label and change record. Do not change spaces or line endings before this calculation.

Keep the source file unchanged after approval. The status is `Draft` until a separate release record gives the status `Released`. A change to one byte makes the previous decisions invalid for the new text.

## 2. Requirement identifiers

`REQ-WS-000-002`

**Each requirement must have a permanent identifier that no other requirement uses.**

Use the prefix `REQ-`, the document identifier, a hyphen and a serial number of at least three digits. Use a number greater than all earlier serial numbers for this document. Include retired numbers in the calculation.

Use a permanent name for the decision that owns the identifier. A change of section number does not change the owner. Keep the register of active and retired identifiers for all issues.

The technical reviewer compares the old and new criteria. If the same inputs require the same decisions, keep the identifier. Give the reason in the register.

If a necessary decision changes, retire the old identifier. Give the new obligation a new identifier. Record the two identifiers together. Do not give a retired identifier to another requirement. Historical references remain valid.

## 3. One requirement per sentence

`REQ-WS-000-003`

**Each requirement must give one obligation in one sentence.**

Name the person or component with the obligation. Use the word `must` once. Use `must not` for a prohibition. Put a necessary condition before the action.

For each identifier, count the obligations that you can verify independently. Include the instructions and tables. Record the action and the reason for the decision. If two actions can pass or fail independently, give them separate identifiers.

**Informative examples**

- One obligation. “If the input is empty, the compiler must reject the module.”
- Two obligations. “The author must write a sentence and delete a test.”

## 4. Technical content

`REQ-WS-000-004`

**The author must specify the result of each operation for all input conditions.**

Define the input domain, including invalid input. Use the cases from section 12. For each operation and case, give each item in the table once. Use the operation, case and item as the key.

| Item | Information for the reader |
| --- | --- |
| Input | Type, unit, range and initial state |
| Execution | Order of actions and changes to the state |
| Result | Value, type and final state |
| Limit | Exact boundary and result at the boundary |
| Error | Causes, order of priority, visible effects and final state |
| Verification | Method, input data and expected result |

Do not exclude the input or result. A placeholder is not information. For each other item that does not apply, record the reason. The technical reviewer confirms the exclusion.

If several errors occur together, specify which error has priority. Do not let the implementation select an undefined result.

## 5. Simplified Technical English

`REQ-WS-000-005`

**The author must obey the rules of Simplified Technical English, Issue 9.**

Use the [writing rules and dictionary](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) of `ASD-STE100`, Issue 9. Apply the rules to all prose. Use the dictionary to find the correct meaning and part of speech.

| Text | Maximum |
| --- | --- |
| Descriptive sentence | 25 words |
| Instruction | 20 words |
| Paragraph | 6 sentences |

Use the command form for instructions. Give one instruction in each sentence. This local rule also applies to simultaneous actions. Use active verbs.

A command after a condition is an instruction. Include the condition in the word count. Use section 8 of Issue 9 for parentheses, lists, symbols and expressions. Keep the exact notation of code and grammar.

The language reviewer examines paragraphs, lists, tables, examples and model comments. Record a decision for each uncertain text type or count. Until that decision, use the shorter limit.

Define each technical term before use. Give each technical noun or verb, its category and its meaning in the terminology record. Use one term for one concept.

## 6. References to the standard

`REQ-WS-000-021`

**Each model entry must refer to exactly one source requirement and its acceptance criteria.**

Use one model entry for each requirement. Compare the entries with the source in the two directions. Include each criterion reference in the register.

| Field | Comparison |
| --- | --- |
| Document | Same identifier, version and file path |
| Location | Same section number and requirement identifier |
| Sentence | Same words, case, spaces and punctuation |
| Criterion | Same position and exact text for this revision |
| External reference | Same document, issue and destination as the register |

Remove only the outer bold markers and the outer spaces of the model comment. Keep links outside the requirement sentence. Compare each destination with the register regardless of the link label.

Only section 5 has a mandatory external reference in this issue. The links in the change record give information. Reject a different destination for the same reference.

For an earlier draft, list each obligation without an identifier before migration. Give each obligation a permanent identifier and a model entry. Keep the earlier draft outside the claim of conformance until the comparison passes.

## 7. Verification evidence

`REQ-WS-000-017`

**The verifier must connect each requirement to the evidence for its own acceptance decision.**

Give each requirement one trace. Record the component, decision function, proof identifier and executable test. Compare the actual function in each proof and test with the function in the register.

Record the text digest, component revision, tool versions, input, expected result and actual result. Include a case that fails the rule. Do a test at each limit. Where possible, test the nearest values below and above each limit.

Keep separate results for the links, model proof, tests and human decisions. A proof result applies only to the stated model. A trace alone cannot establish conformance.

## 8. Formal proofs

`REQ-WS-000-018`

**The verifier must demonstrate that each proof detects a fault in its decision function.**

A property is the condition that a solver examines. A solver searches a mathematical model for a solution. A counterexample is an input that breaks a rule.

Give the property, input domain, assumptions and search limits. Identify the actual decision function. Keep the domain from section 14 unchanged during the fault test.

| Search | Necessary result |
| --- | --- |
| Difference between the decision and the rule | No solution |
| Input that satisfies the rule and the decision | A solution |
| Difference after a fault in the function | A counterexample |

Change one comparison in a separate copy of the function. Use the original property with the changed function. Save the counterexample. If the solver stops without a definite result, reject the proof. This includes a time limit and a missing result.

## 9. Changes

`REQ-WS-000-019`

**The editor must connect each change record to the exact previous issue.**

For the first issue, enter `None` for the previous issue. For a later issue, give the previous version and digest. Keep the previous text and evidence available. Record the change, its reason and all affected identifiers.

Use `Compatible` only when every document that met the previous rules still meets the new rules. Otherwise, use `Incompatible`. Give the reason and the affected criteria. Do not accept an empty field or a placeholder.

After a change to the text or evidence, do the applicable checks again. Get new decisions for the new text and evidence.

## 10. Release

`REQ-WS-000-020`

**The editor must prevent release without approval of the exact text and evidence.**

First, examine the evidence from section 16. Then examine the decisions from section 15. Finally, examine the defect record. A missing decision prevents release. An open defect prevents release. Automatic checks alone cannot give approval.

For a single diagnostic, use the first applicable error in this order.

| Priority | Condition | Result |
| --- | --- | --- |
| 1 | Evidence absent, stale, incomplete or incorrect | Stop before review |
| 2 | Appointment or decision absent, incorrect or for different content | Stop before approval |
| 3 | Defect open or closure incomplete | Stop before release |
| 4 | All conditions satisfactory | Permit the editor to issue the record |

The editor issues a separate release record. Include the editor, date, document identifier, version and the two digests. Keep the original text, evidence and decisions with that record.

## 11. Version numbers

`REQ-WS-000-022`

**The editor must select the next version from the state of the previous issue.**

Use two nonnegative integers with a point between them. Start at `0.1`. A revision of an open draft can keep the same number. A new draft after a release cannot keep the number of the release.

For a new issue before the first release, increase only the second number. After the first release, use the last release as the base. For a compatible change, increase only the second number. For an incompatible change, increase the first number. Set the second number to zero for that change.

## 12. Input cases

`REQ-WS-000-023`

**The verifier must show that each input selects exactly one case with one result.**

Give the conditions for each case. Search for an input that selects no case. Then search for an input that selects two cases. Reject the model for either result.

For each case, specify the result, including the final state. Search for a second result for the same input. Reject a second result. Include simultaneous errors in the search.

## 13. Execution of tests

`REQ-WS-000-024`

**The verifier must record the execution of each required test assertion.**

An assertion compares an observed value with an expected value. Give the test identifier, run identifier, function, inputs and the two values. Record the result of the comparison.

Reject an absent, skipped or unsuccessful assertion. A function name in the source alone gives no evidence of execution.

## 14. Proof inputs

`REQ-WS-000-025`

**The verifier must use the complete declared input domain for each proof.**

Declare each parameter name and type in the register before the solver call. Give each parameter a different symbolic variable. Reject a constant, a repeated variable or an additional restriction.

For each boolean parameter, demonstrate a case for each value. For each release condition, show that its failure alone prevents release. Keep a valid example with all conditions satisfactory.

## 15. Review authority

`REQ-WS-000-026`

**The editor must confirm the authority of each reviewer.**

Appoint a language reviewer and a different technical reviewer. Record the editor, reviewer identity, role, date and acceptance of each appointment. Confirm identity outside the automatic tool.

The language reviewer examines section 5. The technical reviewer examines all obligations, cases, references and proof limits. Each reviewer records a name, role, date, decision, text digest and evidence digest.

Keep the history of each defect. For closure, record the identifier, correction, evidence and confirmation by the technical reviewer. An empty list alone cannot establish the closure of a previous defect.

## 16. Verification run

`REQ-WS-000-027`

**The verifier must reject evidence that does not contain a result from each required stage of one run.**

Assign a new identifier before the first stage. Record the input digest, command, exit status and output digest for each stage. Stop on the first failure. Reject a missing, repeated or incorrect stage.

Run the text, trace, model, proof, regression and conformance checks. Run the conformance tests on the normal build and the build with address and undefined behavior checks. Confirm the compiler options for the second build.

Use only proof results from the current run. Compare the input digests before and after execution. Keep the outputs with the evidence. A run without the second build gives partial evidence only.

**Change record**

| Item | Value |
| --- | --- |
| Issue | 0.3 |
| Previous issue | [0.2](history/WS-000/0.2/WS-000.md) |
| Previous digest | `531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a` |
| Change | Separate version, case, test, domain, appointment and run decisions. |
| Reason | The review found incorrect drafts that passed verification. |
| Compatibility | Incompatible |
| Effect | Earlier documents can omit the criterion references and stage records in sections 6 and 16. |
| Retained | `002`, `003`, `004`, `005`, `011`, `017`, `018`, `019`, `020` |
| Retired | `006` |
| Replacement | `021` |
| Additional | `022`, `023`, `024`, `025`, `026`, `027` |

The register uses the prefix `REQ-WS-000-` for the serial numbers in this table. The [verification record](verification/WS-000.md) gives the proof limits. The [review](docs/reviews/WS-000-0.2.md) describes the earlier defects.
~~~~~~~~

## examples/cart.wsp

`ca7e7e2c807909b19cb6a57e026cd60fb24151a9a6a278c89dbdcd4243f93e1c`

~~~~~~~~
// All amounts are cents. A negative item is a refund.
fn subtotal(items: [int]) -> int {
  var sum = 0;
  for item in items {
    sum = sum + item;
  }
  return sum;
}

fn shipping(items: [int], member: bool) -> int {
  let total = subtotal(items);
  if total <= 0 || member || total >= 5000 {
    return 0;
  }
  return 495;
}
~~~~~~~~

## models/sysml/drafting_requirements.sysml

`f8b4f5fbaba083a7251e91a4c1d83d77889475db8b2f6ef88ae519ac0b00bcb9`

~~~~~~~~
package DraftingRequirements {
    doc /* Requirements for the preparation of Warspite standards. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-000-011'> DocumentRule {
        doc /* The editor must give each revision a reference to its exact text. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "1";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-002'> IdentifierRule {
        doc /* Each requirement must have a permanent identifier that no other requirement uses. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "2";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-003'> ObligationRule {
        doc /* Each requirement must give one obligation in one sentence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "3";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-004'> CompleteRule {
        doc /* The author must specify the result of each operation for all input conditions. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "4";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-005'> WritingRule {
        doc /* The author must obey the rules of Simplified Technical English, Issue 9. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "5";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-021'> MatchingRule {
        doc /* Each model entry must refer to exactly one source requirement and its acceptance criteria. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "6";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-017'> EvidenceRule {
        doc /* The verifier must connect each requirement to the evidence for its own acceptance decision. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "7";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-018'> ProofRule {
        doc /* The verifier must demonstrate that each proof detects a fault in its decision function. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "8";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-019'> ChangeRule {
        doc /* The editor must connect each change record to the exact previous issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "9";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-020'> ReleaseRule {
        doc /* The editor must prevent release without approval of the exact text and evidence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "10";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-022'> VersionRule {
        doc /* The editor must select the next version from the state of the previous issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "11";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-023'> PartitionRule {
        doc /* The verifier must show that each input selects exactly one case with one result. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "12";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-024'> ExecutedRule {
        doc /* The verifier must record the execution of each required test assertion. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "13";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-025'> DomainRule {
        doc /* The verifier must use the complete declared input domain for each proof. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "14";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-026'> AppointedRule {
        doc /* The editor must confirm the authority of each reviewer. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "15";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-027'> StagesRule {
        doc /* The verifier must reject evidence that does not contain a result from each required stage of one run. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.3";
            clause = "16";
            normType = "must";
            uri = "WS-000.md";
        }
    }
}
~~~~~~~~

## models/sysml/drafting_verification.sysml

`75d50f9a950803c008d1f97c28b9037bb88113fe3be1a4bcaaec25720984f19e`

~~~~~~~~
package DraftingVerification {
    doc /* Verification of the rules for Warspite standards. */
    private import VanguardNormative::*;

    verification def VerifyDocumentRule {
        doc /* This trace identifies the check, proof and test for section 1. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-011";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyIdentifierRule {
        doc /* This trace identifies the check, proof and test for section 2. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-002";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyObligationRule {
        doc /* This trace identifies the check, proof and test for section 3. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-003";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyCompleteRule {
        doc /* This trace identifies the check, proof and test for section 4. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-004";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyWritingRule {
        doc /* This trace identifies the check, proof and test for section 5. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-005";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyMatchingRule {
        doc /* This trace identifies the check, proof and test for section 6. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-021";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyEvidenceRule {
        doc /* This trace identifies the check, proof and test for section 7. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-017";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyProofRule {
        doc /* This trace identifies the check, proof and test for section 8. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-018";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyChangeRule {
        doc /* This trace identifies the check, proof and test for section 9. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-019";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyReleaseRule {
        doc /* This trace identifies the check, proof and test for section 10. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-020";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyVersionRule {
        doc /* This trace identifies the check, proof and test for section 11. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-022";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyPartitionRule {
        doc /* This trace identifies the check, proof and test for section 12. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-023";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyExecutedRule {
        doc /* This trace identifies the check, proof and test for section 13. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-024";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyDomainRule {
        doc /* This trace identifies the check, proof and test for section 14. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-025";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyAppointedRule {
        doc /* This trace identifies the check, proof and test for section 15. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-026";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }

    verification def VerifyStagesRule {
        doc /* This trace identifies the check, proof and test for section 16. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-027";
            subsystem = "Drafting decision model";
            status = "verified";
            targetPhase = "Phase 1";
            component = "verification/ws000.py";
            smtProof = "verification/smt/ws000.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_ws000.py";
        }
    }
}
~~~~~~~~

## models/sysml/warspite_requirements.sysml

`13c45a1ba2ab704edb931e0102aa5b5d2e39eb55239a366f5ac542a123d46921`

~~~~~~~~
package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001'> SourceSyntax {
        doc /* The compiler must reject invalid tokens in source expressions. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "1";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-002'> BindingScope {
        doc /* The compiler must reject duplicate names in visible scopes. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "3";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-003'> TypeSafety {
        doc /* The compiler must reject operands with incompatible types. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-004'> ControlFlow {
        doc /* The compiler must reject functions with a path to the end without a return statement. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "3";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-005'> CheckedArithmetic {
        doc /* The compiler must emit a range check for each integer arithmetic operation. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-006'> ModuleBoundary {
        doc /* The compiler must emit argument checks for each exported function. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "5";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-007'> IntegerRange {
        doc /* The integer guard must accept exactly the signed 32-bit values among signed 64-bit integers. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-008'> ResourceBound {
        doc /* An invocation must consume at most 65536 charged events across validation, function entries and loop iterations. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.1";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-009'> MemorySafety {
        doc /* The list model must preserve input storage and access only initialized elements within bounds. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.2";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-010'> DeterministicExecution {
        doc /* The execution model must give each state and scheduled event exactly one successor or terminal outcome. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.3";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-011'> ExplicitCapabilities {
        doc /* The dispatch model must permit host effects only with an explicit grant. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.4";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-012'> Grammar {
        doc /* The compiler must reject modules that violate the grammar. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "2";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-013'> TranslationLimits {
        doc /* The compiler must reject block or expression nesting above 128 levels. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "7.1";
            normType = "must";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-014'> CompilerInterface {
        doc /* The compiler must report the specified exit status and output for each command line outcome. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "7.2";
            normType = "must";
            uri = "SPEC.md";
        }
    }
}
~~~~~~~~

## models/sysml/warspite_verification.sysml

`d7e0a46a8b79871568412bfd520ae834be820a32ce3603fbfa584b4f0b9698a8`

~~~~~~~~
package WarspiteVerification {
    doc /* Verification traces for Warspite. */
    private import VanguardNormative::*;

    verification def VerifySourceSyntax {
        doc /* This trace links the requirement for invalid tokens to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyBindingScope {
        doc /* This trace links the requirement for duplicate names to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-002";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyTypeSafety {
        doc /* This trace links the requirement for operand types to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-003";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyControlFlow {
        doc /* This trace links the requirement for return paths to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-004";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyCheckedArithmetic {
        doc /* This trace links the requirement for arithmetic results to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-005";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyModuleBoundary {
        doc /* This trace links the requirement for function arguments to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-006";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyIntegerRange {
        doc /* This trace links the requirement for the integer range to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-007";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/integer_range.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyResourceBound {
        doc /* This trace links the requirement for the limit on events to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-008";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/budget.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
        }
    }

    verification def VerifyMemorySafety {
        doc /* This trace links the requirement for list storage to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-009";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/memory.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
        }
    }

    verification def VerifyDeterministicExecution {
        doc /* This trace links the requirement for the next action for each event to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-010";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/determinism.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
        }
    }

    verification def VerifyExplicitCapabilities {
        doc /* This trace links the requirement for permission for host operations to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-011";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/authority.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
        }
    }

    verification def VerifyGrammar {
        doc /* This trace links the requirement for module syntax to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-012";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyTranslationLimits {
        doc /* This trace links the requirement for the limits on nesting to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-013";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }

    verification def VerifyCompilerInterface {
        doc /* This trace links the requirement for the command line interface to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-014";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
        }
    }
}
~~~~~~~~

## src/compiler/main.cpp

`38a94495a3170d797cab728d10eb8cff0739832b5efa2ee2459df0f2b56449d3`

~~~~~~~~
#include <algorithm>
#include <charconv>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <map>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

using std::string;

/// @par Satisfies
/// REQ-WS-007 REQ-WS-008 REQ-WS-009 REQ-WS-011
constexpr auto runtime = R"JS(
// Warspite 0.1
function $int(x) {
  if (!Number.isInteger(x) || x < -2147483648 || x > 2147483647)
    throw new RangeError("int out of range");
  return x === 0 ? 0 : x;
}
function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}
function $Check(b, x, type) {
  if (type[0] === "[") {
    if (!Array.isArray(x)) throw new TypeError("expected " + type);
    const copy = [], n = x.length;
    for (let i = 0; i < n; i++) {
      $Charge(b);
      const d = Object.getOwnPropertyDescriptor(x, i);
      if (!d || !Object.hasOwn(d, "value")) throw new TypeError("expected data element");
      copy.push($Check(b, d.value, type.slice(1,-1)));
    }
    return Object.freeze(copy);
  }
  if (type === "int") return $int(x);
  if (typeof x !== (type === "text" ? "string" : "boolean"))
    throw new TypeError("expected " + type);
  return x;
}
)JS";

/// @par Satisfies
/// REQ-WS-001
void validateUtf8(const string& s)
{
    for (size_t i = 0; i < s.size();) {
        unsigned char c = s[i++];
        if (c < 128)
            continue;
        if (c < 194 || c > 244)
            throw std::runtime_error("invalid UTF-8");
        int n = c < 224 ? 1 : c < 240 ? 2
                                      : 3;
        for (int j = 0; j < n; ++j) {
            if (i == s.size())
                throw std::runtime_error("truncated UTF-8");
            unsigned char b = s[i++];
            if (b < 128 || b > 191 || (j == 0 && ((c == 224 && b < 160) || (c == 237 && b >= 160) || (c == 240 && b < 144) || (c == 244 && b >= 144))))
                throw std::runtime_error("invalid UTF-8");
        }
    }
}

/// @par Satisfies
/// REQ-WS-003
struct Expression {
    string type, js;
};
/// @par Satisfies
/// REQ-WS-002
struct Local {
    string type;
    bool writable;
};
/// @par Satisfies
/// REQ-WS-006
struct Signature {
    std::vector<string> params;
    string result;
};

/// @par Satisfies
/// REQ-WS-001 REQ-WS-006
class Compiler {
    string source, token, current, result, output = runtime;
    size_t offset = 0, start = 0, indent = 0;
    unsigned nesting = 0;
    std::map<string, Local> locals;
    std::map<string, Signature> functions;
    const std::map<string, int> precedence = { { "||", 1 }, { "&&", 2 }, { "==", 3 }, { "!=", 3 }, { "<", 4 }, { ">", 4 }, { "<=", 4 }, { ">=", 4 }, { "+", 5 }, { "-", 5 }, { "*", 6 } };

    /// @par Satisfies
    /// REQ-WS-001
    [[noreturn]] void fail(const string& why) const
    {
        auto line = 1 + std::count(source.begin(), source.begin() + start, '\n');
        auto col = start - (start ? source.rfind('\n', start - 1) : string::npos);
        throw std::runtime_error(std::to_string(line) + ":" + std::to_string(col) + ": " + why);
    }

    /// @par Satisfies
    /// REQ-WS-001
    void advance()
    {
        while (true) {
            offset = source.find_first_not_of(" \t\n", offset);
            if (offset == string::npos) {
                start = source.size();
                token.clear();
                return;
            }
            if (source.compare(offset, 2, "//") != 0)
                break;
            offset = source.find('\n', offset);
        }
        start = offset;
        char c = source[offset++];
        if (c == '"') {
            for (;;) {
                if (offset == source.size() || static_cast<unsigned char>(source[offset]) < 32)
                    fail("invalid text literal");
                char next = source[offset++];
                if (next == '"')
                    break;
                if (next == '\\' && (offset == source.size() || string("\"\\nrt").find(source[offset++]) == string::npos))
                    fail("invalid escape");
            }
        } else if (c >= '0' && c <= '9') {
            while (offset < source.size() && source[offset] >= '0' && source[offset] <= '9')
                ++offset;
        } else if (c >= 'a' && c <= 'z') {
            while (offset < source.size()) {
                char b = source[offset];
                if (!(b == '_' || (b >= 'a' && b <= 'z') || (b >= '0' && b <= '9')))
                    break;
                ++offset;
            }
        } else if (offset < source.size()) {
            auto pair = source.substr(start, 2);
            if (pair == "->" || precedence.contains(pair))
                ++offset;
        }
        token = source.substr(start, offset - start);
    }

    /// @par Satisfies
    /// REQ-WS-001 REQ-WS-012
    bool take(const string& text)
    {
        if (token != text)
            return false;
        advance();
        return true;
    }
    /// @par Satisfies
    /// REQ-WS-001 REQ-WS-012
    void need(const string& text)
    {
        if (!take(text))
            fail("expected " + text);
    }
    /// @par Satisfies
    /// REQ-WS-002
    string name(bool fresh = false)
    {
        static const std::set<string> reserved = { "fn", "let", "var", "if", "else", "for", "in", "return", "true", "false", "int", "bool", "text" };
        auto id = token;
        if (id.empty() || id.front() < 'a' || id.front() > 'z' || reserved.contains(id))
            fail("expected a lowercase name");
        if (fresh && (locals.contains(id) || functions.contains(id) || id == current))
            fail("duplicate name " + id);
        advance();
        return id;
    }
    /// @par Satisfies
    /// REQ-WS-003
    string type()
    {
        bool list = take("[");
        string t = token;
        if (!take("int") && !take("bool") && !take("text"))
            fail("expected int, bool or text");
        if (list) {
            need("]");
            return "[" + t + "]";
        }
        return t;
    }
    /// @par Satisfies
    /// REQ-WS-003
    void check(const string& actual, const string& wanted)
    {
        if (actual != wanted)
            fail("expected " + wanted + ", got " + actual);
    }
    /// @par Satisfies
    /// REQ-WS-003
    string value(const string& wanted, int minimum = 1)
    {
        auto e = expression(minimum);
        check(e.type, wanted);
        return e.js;
    }
    /// @par Satisfies
    /// REQ-WS-011 REQ-WS-008
    Expression call(const string& id)
    {
        if (!functions.contains(id))
            fail("unknown or forward call " + id);
        const auto& sig = functions.at(id);
        string args = "b";
        for (const auto& t : sig.params) {
            if (args != "b")
                need(",");
            args += ", " + value(t);
        }
        need(")");
        return { sig.result, "$" + id + "(" + args + ")" };
    }
    /// @par Satisfies
    /// REQ-WS-001 REQ-WS-005 REQ-WS-002
    Expression atom()
    {
        auto s = token;
        if (take("(")) {
            auto e = expression();
            need(")");
            return e;
        }
        if (take("!"))
            return { "bool", "(!" + value("bool", 7) + ")" };
        if (take("-"))
            return { "int", "$int(-" + value("int", 7) + ")" };
        if (!s.empty() && s[0] >= '0' && s[0] <= '9') {
            std::int32_t v;
            if ((s.size() > 1 && s[0] == '0') || std::from_chars(s.data(), s.data() + s.size(), v).ec != std::errc { })
                fail("invalid int literal");
            advance();
            return { "int", s };
        }
        if (s.starts_with('"')) {
            advance();
            return { "text", s };
        }
        if (take("true") || take("false"))
            return { "bool", s };
        auto id = name();
        if (take("("))
            return call(id);
        if (!locals.contains(id))
            fail("unknown variable " + id);
        return { locals.at(id).type, "_" + id };
    }
    /// @par Satisfies
    /// REQ-WS-003 REQ-WS-005 REQ-WS-010 REQ-WS-013
    Expression expression(int minimum = 1)
    {
        if (++nesting > 128)
            fail("compiler nesting limit");
        auto left = atom();
        while (precedence.contains(token) && precedence.at(token) >= minimum) {
            auto op = token;
            advance();
            auto right = value(left.type, precedence.at(op) + 1);
            if (op == "==" || op == "!=") {
                if (left.type.starts_with('['))
                    fail("cannot compare lists");
                op += '=';
            } else
                check(left.type, (op == "&&" || op == "||") ? "bool" : "int");
            bool arithmetic = op == "+" || op == "-" || op == "*";
            left.js = string(arithmetic ? "$int(" : "(") + left.js + " " + op + " " + right + ")";
            if (!arithmetic)
                left.type = "bool";
        }
        --nesting;
        return left;
    }
    /// @par Satisfies
    /// REQ-WS-006
    void emit(const string& line) { output += string(indent * 2, ' ') + line + "\n"; }
    /// @par Satisfies
    /// REQ-WS-002 REQ-WS-004 REQ-WS-008 REQ-WS-012 REQ-WS-013
    bool block(bool charge = false, const string& id = "", const string& t = "")
    {
        need("{");
        if (++indent > 128)
            fail("compiler nesting limit");
        auto saved = locals;
        if (!id.empty())
            locals.emplace(id, Local { t, false });
        if (charge)
            emit("$Charge(b);");
        bool done = false;
        while (!take("}")) {
            if (done)
                fail("unreachable statement");
            done = statement();
        }
        --indent;
        locals = std::move(saved);
        emit("}");
        return done;
    }
    /// @par Satisfies
    /// REQ-WS-009 REQ-WS-008
    void loop()
    {
        auto id = name(true);
        need("in");
        auto e = expression();
        if (!e.type.starts_with('['))
            fail("expected list");
        emit("for (const _" + id + " of " + e.js + ") {");
        block(true, id, e.type.substr(1, e.type.size() - 2));
    }
    /// @par Satisfies
    /// REQ-WS-004 REQ-WS-002 REQ-WS-010 REQ-WS-012
    bool statement()
    {
        if (take("if")) {
            emit("if (" + value("bool") + ") {");
            bool yes = block();
            if (!take("else"))
                return false;
            emit("else {");
            bool no = block();
            return yes && no;
        }
        if (take("for")) {
            loop();
            return false;
        }
        auto head = token;
        if (take("return"))
            emit("return " + value(result) + ";");
        else if (take("let") || take("var")) {
            auto id = name(true);
            need("=");
            auto e = expression();
            locals.emplace(id, Local { e.type, head == "var" });
            emit(string(head == "var" ? "let _" : "const _") + id + " = " + e.js + ";");
        } else {
            auto id = name();
            if (!locals.contains(id) || !locals.at(id).writable)
                fail(id + " is not a var");
            need("=");
            emit("_" + id + " = " + value(locals.at(id).type) + ";");
        }
        need(";");
        return head == "return";
    }
    /// @par Satisfies
    /// REQ-WS-006 REQ-WS-008 REQ-WS-011 REQ-WS-004 REQ-WS-012
    void function()
    {
        need("fn");
        locals.clear();
        current.clear();
        current = name(true);
        if (current == "then")
            fail("then is reserved for module loading");
        need("(");
        Signature sig;
        string args, checks = "b", params = "b";
        if (token != ")") {
            do {
                auto id = name(true);
                need(":");
                auto t = type();
                locals.emplace(id, Local { t, false });
                sig.params.push_back(t);
                if (!args.empty())
                    args += ", ";
                args += "_" + id;
                params += ", _" + id;
                checks += ", $Check(b, _" + id + ", \"" + t + "\")";
            } while (take(","));
        }
        need(")");
        need("->");
        result = type();
        sig.result = result;
        emit("export { $$" + current + " as " + current + " };");
        emit("function $$" + current + "(" + args + ") {");
        emit("  if (arguments.length !== " + std::to_string(locals.size()) + ") throw new TypeError(\"arity\");");
        emit("  const b = {left: 65536};");
        emit("  return $" + current + "(" + checks + ");");
        emit("}");
        emit("function $" + current + "(" + params + ") {");
        if (!block(true))
            fail(current + " may finish without returning");
        functions.emplace(current, std::move(sig));
    }

public:
    /// @par Satisfies
    /// REQ-WS-001 REQ-WS-006 REQ-WS-012 REQ-WS-014
    string compile(const string& input)
    {
        validateUtf8(input);
        for (size_t i = 0; i < input.size(); ++i) {
            if (input[i] != '\r')
                source += input[i];
            else {
                source += '\n';
                if (i + 1 < input.size() && input[i + 1] == '\n')
                    ++i;
            }
        }
        advance();
        if (token.empty())
            fail("empty module");
        while (!token.empty())
            function();
        return output;
    }
};

/// @par Satisfies
/// REQ-WS-014
int main(int argc, char** argv)
{
    if (argc != 2) {
        std::cerr << "usage: warspite file.wsp | -\n";
        return 2;
    }
    try {
        std::ifstream file;
        if (string(argv[1]) != "-") {
            file.open(argv[1], std::ios::binary);
            if (!file)
                throw std::runtime_error("cannot open input");
        }
        std::istream& in = file.is_open() ? file : std::cin;
        string source(std::istreambuf_iterator<char>(in), { });
        std::cout << Compiler { }.compile(source);
        return std::cout ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << argv[1] << ":" << e.what() << "\n";
        return 1;
    }
}
~~~~~~~~

## test_foundations.py

`bcb0bdbc74ff3e56107475e9eb6ea7ed70ddd98c4f097440f77c70346b3735e0`

~~~~~~~~
"""Exercise the foundation contracts through compiled public exports."""
import json
import subprocess
import unittest

from verification.driver import compile_source, Invalid


SOURCE = """
fn check(x: int) -> int { return x; }
fn tick() -> int { return check(1); }
fn copy(xs: [int]) -> [int] { return xs; }
fn visit(xs: [int]) -> int {
  var n = 0;
  for x in xs {
    for y in xs { n = n + tick(); }
  }
  return n;
}
fn decide(x: int, skip: bool) -> bool { return skip || x + 1 > 0; }
"""


class Foundations(unittest.TestCase):
    def run_js(self, body):
        module = compile_source(SOURCE)
        script = """
import assert from 'node:assert/strict';
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
""" % json.dumps(module)
        subprocess.run(['node', '--input-type=module'], input=script + body,
                       text=True, check=True, timeout=10)

    def test_budget(self):
        """REQ-WS-008"""
        self.run_js("""
assert.equal(m.copy(Array(65535).fill(1)).length, 65535);
assert.throws(() => m.copy(Array(65536).fill(1)), /budget exhausted/);
assert.equal(m.visit(Array(147).fill(0)), 147**2);
assert.throws(() => m.visit(Array(148).fill(0)), /budget exhausted/);
assert.equal(m.visit([]), 0);
""")

    def test_storage(self):
        """REQ-WS-009"""
        self.run_js("""
const input = [1, 2], snapshot = m.copy(input);
assert.notEqual(snapshot, input);
assert.deepEqual(input, [1, 2]);
input[0] = 3;
assert.deepEqual(snapshot, [1, 2]);
assert.throws(() => { snapshot[0] = 0; }, TypeError);
assert.throws(() => m.copy(Array(1)), TypeError);
""")

    def test_repeatability(self):
        """REQ-WS-010"""
        self.assertEqual(compile_source(SOURCE), compile_source(SOURCE))
        self.run_js("""
for (let i = 0; i < 3; i++) {
  assert.equal(m.decide(2147483647, true), true);
  assert.throws(() => m.decide(2147483647, false), /int out of range/);
  assert.equal(m.visit([1, 2]), 4);
}
""")

    def test_authority(self):
        """REQ-WS-011"""
        for expr in ['fetch()', 'eval("1")', 'globalThis', 'process.exit()', 'import("fs")']:
            with self.subTest(expr=expr), self.assertRaises(Invalid):
                compile_source('fn f() -> int { return ' + expr + '; }')
        self.run_js("""
let reads = 0;
const xs = Object.defineProperty([], '0', {get() { reads++; return 1; }});
assert.throws(() => m.copy(xs), TypeError);
assert.equal(reads, 0);
assert.equal(m.tick(), 1);
""")
~~~~~~~~

## test_warspite.py

`3c0d631e454d12445f74d3acdf4037cfdf0ca0393306a411b1be882fbf3f6623`

~~~~~~~~
import json
import subprocess
import unittest
from pathlib import Path
from verification.driver import compile_source, compiler_path, Invalid


class Tests(unittest.TestCase):
    def test_interface(self):
        """REQ-WS-014"""
        def invoke(*args, data=b''):
            return subprocess.run([compiler_path(), *args], input=data, capture_output=True, timeout=10)

        for result, status in [(invoke(), 2), (invoke('a', 'b'), 2),
                               (invoke('examples/cart.wsp/missing'), 1),
                               (invoke('-', data=b'fn'), 1)]:
            self.assertEqual(result.returncode, status)
            self.assertTrue(result.stderr)
            self.assertFalse(result.stdout)
        path = Path('examples/cart.wsp')
        result = invoke(path)
        self.assertEqual(result.returncode, 0)
        self.assertIn(b'export { $$shipping as shipping };', result.stdout)
        self.assertEqual(result.stdout, invoke('-', data=path.read_bytes()).stdout)

    def test_grammar(self):
        """REQ-WS-012"""
        for source in ['', 'fn a() -> int { return 1 }', 'fn a(,) -> int { return 1; }']:
            with self.assertRaises(Invalid):
                compile_source(source)

    def test_depth_boundary(self):
        """REQ-WS-013"""
        for n in (127, 128):
            for body in ['(' * n + '1' + ')' * n, '-' * n + '1']:
                source = 'fn f() -> int { return ' + body + '; }'
                if n == 127:
                    compile_source(source)
                else:
                    with self.assertRaisesRegex(Invalid, 'nesting limit'):
                        compile_source(source)
            source = 'fn f() -> int {' + 'if true {' * n + '}' * n + 'return 0; }'
            if n == 127:
                compile_source(source)
            else:
                with self.assertRaisesRegex(Invalid, 'nesting limit'):
                    compile_source(source)

    def test_source_limits(self):
        """REQ-WS-001 REQ-WS-013"""
        for expr in ["("*130+"1"+")"*130, "2147483648", "1 +", "1\""]:
            with self.assertRaises(Invalid):
                compile_source("fn f() -> int { return " + expr + "; }")
        compile_source("// comment\rfn f() -> int { return 0; }")

    def test_rejections(self):
        """REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004"""
        for body, error in [
            ('return true;', 'expected int'),
            ('return f();', 'forward call'),
            ('if true { return 0; }', 'without returning'),
            ('let x = 1; x = 2; return x;', 'not a var'),
            ('return 0; return 1;', 'unreachable'),
            ('if 1 { return 1; } return 0;', 'expected bool'),
            ('return 01;', 'literal'),
            ('return unknown;', 'unknown variable'),
            ('let x = 1; let x = 2; return x;', 'duplicate'),
            ('if true { let x = 2; } return x;', 'unknown variable'),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(Invalid, error):
                compile_source('fn f() -> int {' + body + '}')

    def test_module(self):
        """REQ-WS-005 REQ-WS-006 REQ-WS-007"""
        source = Path(__file__).with_name('examples').joinpath('cart.wsp').read_text()
        source += r"""
fn class(x: int) -> int { return 10 - 2 - 3 * x; }
fn square(x: int) -> int { return x * x; }
fn safe(x: int) -> bool { return x == 0 || x > 0 && square(x) > 0; }
fn label(x: text) -> text {
  if x != "hi" { return "😀"; } else { return "hi\n"; }
}
fn copy(xs: [text]) -> [text] { return xs; }
"""
        js = compile_source(source)
        subprocess.run(['node', '--input-type=module'], input="""
import assert from 'node:assert/strict';
const m = await import('data:text/javascript,' + encodeURIComponent(%s));
assert.equal(m.shipping([4999], false), 495);
assert.equal(m.shipping([5001,-1], false), 0);
assert.equal(m.shipping([1], true), 0);
assert.equal(m.shipping([], false), 0);
assert.equal(m.class(2), 2);
assert.equal(m.safe(-50000), false);
assert.throws(() => m.safe(50000), RangeError);
assert.throws(() => m.subtotal([2147483647,1,-1]), RangeError);
assert.throws(() => m.subtotal([-2147483648,-1]), RangeError);
assert.throws(() => m.shipping([], 0), TypeError);
assert.throws(() => m.shipping([]), TypeError);
for (const bad of [null, '1', NaN, Infinity, 0.5, 2147483648, undefined])
  assert.throws(() => m.subtotal([bad]), RangeError);
assert.equal(m.label('hi'), 'hi\\n');
assert.equal(m.label('bye'), '😀');
const xs = ['a'], ys = m.copy(xs);
xs[0] = 'b';
assert.deepEqual(ys, ['a']);
assert(Object.isFrozen(ys));
""" % json.dumps(js), text=True, check=True)
~~~~~~~~

## test_ws000.py

`521f2eed747a446fbc760d599427ca76c313855643e94afbee5c39d785f0e58c`

~~~~~~~~
"""Executable decisions and negative examples from the first two reviews."""
import json
import shutil
from unittest import mock
import tempfile
import unittest
from pathlib import Path

from verification import ws000 as w

ROOT = Path(__file__).resolve().parent


class Rules(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in w.INPUTS:
            dst = self.root / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, dst)

    def edit(self, old, new, path='WS-000.md'):
        file = self.root / path
        text = file.read_text()
        self.assertIn(old, text)
        file.write_text(text.replace(old, new, 1))

    def reject(self, message):
        with self.assertRaisesRegex(ValueError, message):
            w.audit_draft(self.root)

    def review_fixture(self, reviews):
        entries = json.loads((self.root / w.REGISTER).read_text())['entries']
        duties = {key: dict(count=1, action=row['owner'], reason='test only',
                            criteria=list(row['criterion_digests'])) for key, row in entries.items()}
        appointments = [dict(editor='fixture', role=r['role'], accepted=True,
                             name=r['name'], date=r['date']) for r in reviews]
        return dict(editor='fixture', appointments=appointments, reviews=reviews, duties=duties, defects=[])

    def test_document(self):
        """REQ-WS-000-011"""
        self.assertTrue(w.document(1, 1))
        self.assertFalse(w.document(1, 2))
        self.assertFalse(w.document(0, 0))
        self.edit('**How to use this document**', 'The editor must release every draft.')
        self.reject('uncontrolled obligation')

    def test_identifier(self):
        """REQ-WS-000-002"""
        self.assertTrue(w.identifier(1, 3, 3, False))
        self.assertFalse(w.identifier(2, 3, 3, False))
        self.assertFalse(w.identifier(1, 3, 4, False))
        self.assertFalse(w.identifier(1, 3, 3, True))
        self.edit('REQ-WS-000-003', 'REQ-WS-000-001')
        self.reject('retired')

    def test_obligation(self):
        """REQ-WS-000-003"""
        self.assertTrue(w.obligation(1, 1, 0, 1))
        self.assertFalse(w.obligation(1, 1, 0, 2))
        for path in ['WS-000.md', 'models/sysml/drafting_requirements.sysml']:
            self.edit('give one obligation in one sentence', 'write a sentence and delete a test', path)
        self.reject('independent actions')

    def test_complete(self):
        """REQ-WS-000-004"""
        self.assertTrue(w.complete(1, 0, 0, False))
        self.assertFalse(w.complete(0, 0, 0, False))
        self.assertFalse(w.complete(1, 1, 1, False))
        self.assertFalse(w.complete(0, 1, 1, True))
        self.assertTrue(w.complete(0, 1, 1, False))
        self.edit('| Error | Causes, order of priority, visible effects and final state |', '')
        self.reject('coverage')
        self.edit('| Limit |', '| Input |')
        self.reject('coverage')

    def test_writing(self):
        """REQ-WS-000-005"""
        self.assertTrue(w.writing(True, 1, 1))
        for instruction, limit in [(True, 20), (False, 25)]:
            self.assertTrue(w.writing(instruction, limit, 6))
            self.assertFalse(w.writing(instruction, limit+1, 6))
            self.assertFalse(w.writing(instruction, limit, 7))
        for prefix in ['', '- ', '1. ']:
            w.prose(prefix + 'Record ' + 'one '*19 + '.')
            with self.assertRaisesRegex(ValueError, 'length'):
                w.prose(prefix + 'Record ' + 'one '*20 + '.')
        w.prose('This ' + 'word '*24 + '.')
        with self.assertRaisesRegex(ValueError, 'length'):
            w.prose('This ' + 'word '*25 + '.')
        w.prose('This is text. '*6)
        with self.assertRaisesRegex(ValueError, 'length'):
            w.prose('This is text. '*7)
        self.assertEqual(w.words('Use (one or two) input-files.'), 3)
        self.edit('| Instruction | 20 words |', '| Instruction | 200 words |')
        self.reject('instruction limit')

    def test_matching(self):
        """REQ-WS-000-021"""
        self.assertTrue(w.matching(1, 1, 0))
        for args in [(0, 1, 0), (1, 2, 0), (1, 1, 1)]:
            self.assertFalse(w.matching(*args))
        self.edit(w.STE, 'missing.pdf')
        self.reject('external reference')

    def test_evidence(self):
        """REQ-WS-000-017"""
        self.assertTrue(w.evidence(1, 4, 4, 4))
        self.assertFalse(w.evidence(1, 4, 10, 4))
        self.assertFalse(w.evidence(1, 4, 4, 10))
        path = 'verification/smt/ws000.py'
        self.edit('verify(4, rules.complete', 'verify(10, rules.complete', path)
        self.edit('verify(10, rules.release', 'verify(4, rules.release', path)
        self.reject('proof binding')

    def test_proof(self):
        """REQ-WS-000-018"""
        self.assertTrue(w.proof(-1, 1, 1))
        for i in range(3):
            for bad in (None, 0, 1 if i == 0 else -1):
                outcomes = [-1, 1, 1]
                outcomes[i] = bad
                self.assertFalse(w.proof(*outcomes))
        path = 'test_ws000.py'
        self.edit('def test_complete(self)', 'def test_wrong(self)', path)
        self.reject('test binding')

    def test_change(self):
        """REQ-WS-000-019"""
        self.assertTrue(w.change(1, 1, 0, 0))
        self.assertFalse(w.change(1, 2, 0, 0))
        self.assertFalse(w.change(1, 1, 1, 0))
        self.edit('The review found incorrect drafts that passed verification.', 'None')
        self.reject('reason')

    def test_release(self):
        """REQ-WS-000-020"""
        self.assertTrue(w.release(1, 2, 1, 2, 1, 2, 0, True))
        for index in range(8):
            values = [1, 2, 1, 2, 1, 2, 0, True]
            values[index] = 3 if index != 7 else False
            self.assertFalse(w.release(*values))
        self.edit('An open defect prevents release.', 'An open defect permits release.')
        self.reject('defect rule')

    def test_permission(self):
        """REQ-WS-000-020"""
        baseline = {'text':'a'*64,'evidence':'b'*64,'passed':True}
        reviews = [dict(baseline, role=role, name=role, date='2026-01-01', decision='approve')
                   for role in ['language', 'technical']]
        self.assertTrue(w.eligible(baseline, reviews, []))
        for i in range(2):
            self.assertFalse(w.eligible(baseline, [reviews[i]], []))
        for field in ('text','evidence'):
            self.assertFalse(w.eligible(dict(baseline, **{field:'c'*64}), reviews, []))
        self.assertFalse(w.eligible(baseline, reviews, ['defect']))
        self.assertFalse(w.eligible(dict(baseline, passed=False), reviews, []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],name='language')], []))

    def test_instruction(self):
        """REQ-WS-000-005"""
        self.edit('Save the counterexample.',
                  'Record the name of the author and the number of the applicable issue in the first column of the change record.')
        self.reject('length')

    def test_history(self):
        """REQ-WS-000-019"""
        self.edit('Keep the document identifier', 'Remove the document identifier', w.PREVIOUS)
        self.reject('previous digest')

    def test_coverage_keys(self):
        """REQ-WS-000-004"""
        keys = [('read', 'empty', item) for item in ('Input', 'Error', 'Result')]
        rows = [(key, 'specified', '') for key in keys]
        w.coverage(keys, rows)
        for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                    rows[:-1] + [(keys[-1], '', 'exclusion')]):
            with self.assertRaises(ValueError):
                w.coverage(keys, bad)

    def test_reference_pair(self):
        """REQ-WS-000-021"""
        text = '## 1. Title\n\n`REQ-EX-999-001`\n\n**The editor must sign.**\n'
        model = """requirement def <'REQ-EX-999-001'> Sign {
            doc /* The editor must sign. */
            @NormativeRef {
              standard = "EX-999"; clause = "1"; volume = "1.2";
              normType = "must"; uri = "example.md";
            }
        }"""
        w.references(text, model, 'EX-999', '1.2', 'example.md')
        for bad in ['', model + model, model.replace('sign.', 'sign!'), model.replace('1.2', '1.3')]:
            with self.assertRaises(ValueError):
                w.references(text, bad, 'EX-999', '1.2', 'example.md')

    def test_stale_decision(self):
        """REQ-WS-000-020"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        record = self.review_fixture(reviews)
        self.assertTrue(w.reviewed(baseline, record))
        key = next(iter(record['duties']))
        record['duties'][key]['count'] = 2
        self.assertFalse(w.reviewed(baseline, record))
        record['duties'][key]['count'] = 1
        for bad in [dict(record, reviews=[]), dict(record, defects=['open']),
                    dict(record, duties={}), dict(record, reviews=[reviews[0], dict(reviews[1], date='')])]:
            self.assertFalse(w.reviewed(baseline, bad))

    def test_uncontrolled_bold(self):
        """REQ-WS-000-003"""
        self.edit('**How to use this document**', '**The editor must release every draft.**')
        self.reject('uncontrolled obligation')

    def test_wrong_test_owner(self):
        """REQ-WS-000-017"""
        self.edit('"""REQ-WS-000-004"""', '"""REQ-WS-000-020"""', 'test_ws000.py')
        self.reject('test binding')

    def test_review_inputs(self):
        """REQ-WS-000-020"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        for field in ('date','role','name','decision','text','evidence'):
            bad = reviews[1].copy()
            del bad[field]
            self.assertFalse(w.eligible(baseline, [reviews[0],bad], []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],decision='reject')], []))

    def test_review_files(self):
        """REQ-WS-000-020"""
        import contextlib
        import io
        import json
        from verification import record
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(
                record, 'instrumentation', return_value='instrumented'):
            record.directory.mkdir(parents=True)
            for filename in ('SPEC.md', 'CMakeLists.txt', 'Doxyfile', 'vanguard.toml',
                             'verify.sh', 'test_foundations.py', 'test_warspite.py'):
                shutil.copyfile(ROOT / filename, filename)
            run = '1'*32
            results = {'proofs': {key: {'actual': [-1, 1, 1]} for key in w.audit_draft(self.root)},
                       'regressions': 20, 'run':run}
            record.proofs.write_text(json.dumps(results))
            data = {'issue':'0.3', 'inputs':record.snapshot(), 'results':results, 'run':run, 'stages':[]}
            logdir = record.logs/run
            logdir.mkdir(parents=True)
            Path('build/warspite').write_bytes(b'normal')
            for name in record.CHECKS + record.EXTRA:
                (logdir/(name+'.log')).write_text(name)
                data['stages'].append(dict(stage=name, run=run, status=0, command=record.commands()[name],
                    input=record.signature(data['inputs']), output=record.digest(name.encode()),
                    proofs=record.signature(results),
                    binary='instrumented' if name in record.EXTRA else record.digest(b'normal')))
            self.assertTrue(record.valid_run(data))
            with mock.patch.object(record, 'instrumentation', return_value=record.digest(b'normal')):
                self.assertFalse(record.valid_run(data))
            bad_order = list(reversed(data['stages']))
            self.assertFalse(record.valid_run(dict(data, stages=bad_order)))
            for i in range(len(data['stages'])):
                missing = data['stages'][:i]+data['stages'][i+1:]
                self.assertFalse(record.valid_run(dict(data, stages=missing)))
                wrong = list(data['stages'])
                wrong[i] = dict(wrong[i], run='2'*32)
                self.assertFalse(record.valid_run(dict(data, stages=wrong)))
            for index, field, value in [(-1,'binary','regular'), (0,'status',1),
                                        (2,'output','old'), (6,'proofs','previous proof')]:
                bad = list(data['stages'])
                bad[index] = dict(bad[index], **{field:value})
                self.assertFalse(record.valid_run(dict(data, stages=bad)))
            self.assertFalse(record.valid_run(dict(data, results=dict(results, run='old'))))
            record.report.write_text(json.dumps(data))
            decisions = Path('verification/decisions.json')
            decisions.write_text('{}')
            self.assertFalse(record.evaluate())
            keys = json.loads(record.decision.read_text())
            reviews = [dict(text=keys['text'], evidence=keys['evidence'], name='fixture-'+role,
                            date='2026-01-01', role=role, decision='approve')
                       for role in ('language','technical')]
            decisions.write_text(json.dumps(self.review_fixture(reviews)))
            self.assertTrue(record.evaluate())
            self.edit('priority', 'precedence')
            with self.assertRaisesRegex(SystemExit, 'Stale evidence'):
                record.evaluate()
            self.assertFalse(record.decision.exists())
            self.edit('precedence', 'priority')
            self.assertTrue(record.evaluate())
            record.report.write_text(record.report.read_text() + ' ')
            self.assertFalse(record.evaluate())

    def test_version(self):
        """REQ-WS-000-022"""
        self.assertTrue(w.version(0, 2, 0, 3, False))
        self.assertTrue(w.version(1, 1, 2, 0, True))
        self.assertFalse(w.version(1, 2, 1, 3, True))
        self.assertFalse(w.version(1, 2, 2, 1, True))
        self.assertFalse(w.version(1, 2, 1, 2, False))
        self.edit('increase only the second number', 'increase only the first number')
        self.reject('criterion')

    def test_partition(self):
        """REQ-WS-000-023"""
        self.assertTrue(w.partition(1, 1))
        self.assertFalse(w.partition(0, 1))
        self.assertFalse(w.partition(2, 1))
        self.assertFalse(w.partition(1, 2))
        self.edit('| Input | Type, unit, range and initial state |','| Input | None |')
        self.reject('placeholder')

    def test_executed(self):
        """REQ-WS-000-024"""
        self.assertTrue(w.executed(2, 2, 0))
        self.assertFalse(w.executed(2, 0, 0))
        self.assertFalse(w.executed(2, 2, 1))
        for call in ('self.assertTrue(w.obligation(1, 1, 0, 1))',
                     'self.assertFalse(w.obligation(1, 1, 0, 2))'):
            self.edit(call, 'if False: '+call, w.TESTS)
        self.reject('direct assertion')

    def test_domain(self):
        """REQ-WS-000-025"""
        self.assertTrue(w.domain(8, 8, 0))
        self.assertFalse(w.domain(8, 7, 0))
        self.assertFalse(w.domain(8, 8, 1))
        self.edit('verify(10, rules.release, (a, b, c, d, e, f, g, p),',
                  'verify(10, rules.release, (a, b, c, d, e, f, g, z.BoolVal(True)),', w.PROOFS)
        self.edit('g != 0, z.Not(p)))', 'g != 0))', w.PROOFS)
        self.reject('domain')

    def test_appointed(self):
        """REQ-WS-000-026"""
        self.assertTrue(w.appointed(1, 2, 3, True))
        self.assertFalse(w.appointed(1, 2, 2, True))
        self.assertFalse(w.appointed(1, 2, 3, False))
        self.edit('A missing decision prevents release.', 'A missing decision permits release.')
        self.reject('decision rule')

    def test_stages(self):
        """REQ-WS-000-027"""
        self.assertTrue(w.stages(9, 9, 0))
        self.assertFalse(w.stages(9, 8, 0))
        self.assertFalse(w.stages(9, 9, 1))
        from verification import record
        self.assertFalse(hasattr(record, 'finish'))
        self.assertFalse(record.valid_run({'sanitised':True,'checks':['sanitised']}))

    def test_owner_policy(self):
        """REQ-WS-000-002"""
        self.edit('Do not give a retired identifier', 'Give a retired identifier')
        self.reject('criterion')

    def test_sign(self):
        """REQ-WS-000-003"""
        for path in ('WS-000.md', w.MODEL):
            self.edit('give one obligation in one sentence.', 'give one obligation in one sentence and sign the record.',path)
        self.reject('independent actions')

    def test_inspect(self):
        """REQ-WS-000-005"""
        sentence = 'Inspect the complete list of technical terms in the record for the first issue of the standard before the next review.'
        for prefix in ('','- ','| Text | ', 'If necessary, '):
            with self.assertRaisesRegex(ValueError, 'length'):
                w.prose(prefix+sentence)
        self.edit('Use active verbs.', sentence)
        self.reject('length')

    def test_conflicting_link(self):
        """REQ-WS-000-021"""
        self.edit('Keep links outside the requirement sentence.', 'Use [Issue 9](missing.pdf) for the language review.')
        self.reject('reference')

    def test_compatibility(self):
        """REQ-WS-000-019"""
        self.edit('| Compatibility | Incompatible |', '| Compatibility | Unknown |')
        self.reject('compatibility')

    def test_no_detached_finalisation(self):
        """REQ-WS-000-027"""
        import subprocess
        import sys
        shutil.copytree(ROOT/'verification', self.root/'verification', dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('__pycache__'))
        out = self.root/'build/verification'
        out.mkdir(parents=True)
        (out/'ws000-proofs.json').write_text('{"run":"old"}')
        for mode in ('start', 'finish'):
            proc = subprocess.run([sys.executable, '-B', '-m', 'verification.record', mode],
                                  cwd=self.root, text=True, capture_output=True, timeout=10)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn('prohibited', proc.stderr)
            self.assertFalse((out/'ws000-evidence.json').exists())

    def test_appointments_and_closure(self):
        """REQ-WS-000-026"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        reviews = [dict(baseline, role=r, name='fixture-'+r, date='2026-01-02', decision='approve')
                   for r in ('language','technical')]
        record = self.review_fixture(reviews)
        self.assertTrue(w.reviewed(baseline, record))
        for bad in [dict(accepted=False),dict(editor='unknown'), dict(name='other'),dict(date='2026-01-03')]:
            changed = [dict(record['appointments'][0], **bad), record['appointments'][1]]
            self.assertFalse(w.reviewed(baseline, dict(record, appointments=changed)))
        defect = dict(id='example', correction='fix', evidence='test', closed_by='fixture-technical')
        self.assertTrue(w.reviewed(baseline, dict(record, defects=[defect])))
        for field in defect:
            self.assertFalse(w.reviewed(baseline, dict(record, defects=[dict(defect, **{field:''})])))

    def test_release_priority(self):
        """REQ-WS-000-023"""
        for bitmask in range(8):
            bad = [bool(bitmask & n) for n in (4,2,1)]
            expected = (4,3,2,2,1,1,1,1)[bitmask]
            self.assertEqual(w.priority(*bad), expected)
~~~~~~~~

## vanguard.toml

`85f417a6e672397c07ecf637602ceedb313e3cd169385573c6ba365b6c8d66e1`

~~~~~~~~
[project]
name = "warspite"

[toolchain]
lock_file = "verification/toolchain.lock"

[sysml]
roots = ["models/sysml"]
include_vanguard_normative = true
stdlib_mode = "none"
require_direct_doc = true
require_wired_defs = true
strict_hygiene = true

[traceability]
impl_roots = ["src", "verification/ws000.py"]
python_symbol_roots = ["verification/ws000.py"]
ratcheted_modules = ["compiler"]
module_path_regex = "src/([a-z]+)/"
inline_req_roots = ["src"]
inline_req_regex = "\\bREQ-WS-\\d+(?:-\\d+)?\\b"
satisfies_id_regex = "\\bREQ-WS-\\d+(?:-\\d+)?\\b"
strict_symbol_component_match = true
strict_tcb_paths = true
extensions = [".py", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".hh", ".hxx", ".ipp", ".inl", ".inc", ".cppm"]
tcb_files = []
tcb_path_regex = "TCB_FILE:\\s*`([^`]+)`"
normative_ref_fields = ["standard", "volume", "clause", "normType", "uri"]

[granularity]
enabled = true
max_sentences = 1
max_words = 25
# The local standard check counts one mandatory verb per requirement (ASD-STE100 Issue 9).
max_conjunctions = 2
forbid_and_or = true
enforce_ste100_on_requirements = true
min_children_per_parent = 2
require_leaf_symbol_binding = true
forbid_directory_components = true
max_components_per_leaf = 1
max_symbols_per_leaf = 10

[proofs]
smt_dirs = ["verification/smt"]
timeout_s = 30

[ste100]
markdown_files = ["SPEC.md", "WS-000.md", "verification/WS-000.md"]
sysml_doc_roots = ["models/sysml"]
project_identifiers = ["Warspite", "Vanguard", "SysML", "JavaScript", "Doxygen"]
enforce_british_english = false
enforce_metric_si_units = true
~~~~~~~~

## verification/WS-000-review.md

`75c6f98afbf327804c616addb70ff49eb39222db0415aa46e0ef9f14e9b1da73`

~~~~~~~~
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
~~~~~~~~

## verification/WS-000.md

`ade8849e2bffbf369616d9250b7fa26def744b23ad60931910f7bce53a930e43`

~~~~~~~~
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
~~~~~~~~

## verification/driver.py

`cc980eb531e6d1457f88e6cbe8a13d44ac0f26fe9ed6806598fa605226ffa90e`

~~~~~~~~
"""Run the C++ compiler for tests and Vanguard proof probes."""
import os
import subprocess
from pathlib import Path


class Invalid(Exception):
    """The compiler rejected a module."""


def compiler_path():
    executable = Path(__file__).resolve().parents[1] / 'build' / 'warspite'
    return Path(os.environ.get('WARSPITE_TEST_BINARY', executable))


def compile_source(source):
    executable = compiler_path()
    run = subprocess.run([executable, '-'], input=source, encoding='utf-8',
                         capture_output=True, timeout=10)
    if run.returncode == 1 and run.stderr.startswith('-:') and not run.stdout:
        raise Invalid(run.stderr)
    if run.returncode:
        raise RuntimeError(f'compiler exited {run.returncode} {run.stderr}')
    return run.stdout
~~~~~~~~

## verification/inventory.toml

`e0be279739344a26baf2e87c6792d45c3d6ed0613eb213891cd7959673d85eef`

~~~~~~~~
# Normative clause numbers for support code and configuration.
[files]
"CMakeLists.txt" = ["7.2", "8"]
"Doxyfile" = ["8"]
"vanguard.toml" = ["8"]
"verify.sh" = ["8"]
"verification/toolchain.lock" = ["8"]
"verification/driver.py" = ["7.2", "8"]
"verification/obligation.py" = ["6.1", "6.2", "6.3", "6.4", "8"]
"verification/standard.py" = ["8"]
"verification/inventory.toml" = ["8"]
"examples/cart.wsp" = ["2", "3", "4", "5"]
"verification/test_standard.py" = ["8"]
"verification/decisions.json" = ["8"]
"verification/record.py" = ["8"]
"verification/ws000-register.json" = ["8"]
~~~~~~~~

## verification/obligation.py

`078e1cd243bbcccc9a826a5784f6992462a62ac12980296ac2e6799a2755f478`

~~~~~~~~
"""Require a sound invariant, a reachable example and a detectable fault."""
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verification.driver import compile_source

# Fail closed on changes to the representative lowering used by these models.
sample = compile_source("""
fn helper(x: int) -> int { return x; }
fn visit(xs: [int]) -> int {
  for x in xs { return helper(x); }
  return 0;
}
""")


def require(fragment):
    if fragment not in sample:
        raise ValueError('Revisit lowering assumption: ' + fragment)


def prove(label, counterexample, witness, mutant):
    for kind, query, expected in [('counterexample', counterexample, z3.unsat),
                                  ('witness', witness, z3.sat),
                                  ('mutant', mutant, z3.sat)]:
        solver = z3.Solver()
        solver.set(timeout=5000)
        solver.add(query)
        result = solver.check()
        if result != expected:
            raise ValueError(f'{label} {kind}: {result}, expected {expected}')
        print(label, kind, result)
~~~~~~~~

## verification/record.py

`96bd40a80d561f6278725c579e5950bb93f64d5b427f299956f03e840bd3096e`

~~~~~~~~
"""WS-000 sections 1, 7, 9 and 10. Bind a completed run to its inputs."""
import hashlib
import json
import os
import platform
import subprocess
import sys
import uuid
import re
from pathlib import Path

from verification.ws000 import audit_draft, reviewed, priority, stages

CHECKS = ['standard', 'ste100', 'regression', 'configure', 'compile', 'symbols',
          'sysml-verify', 'conformance']
EXTRA = ['instrument', 'rebuild', 'sanitised']
directory = Path('build/verification')
report = directory / 'ws000-evidence.json'
logs = directory / 'runs'
proofs = directory / 'ws000-proofs.json'
decision = directory / 'ws000-decision.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    files = [Path(name) for name in ('WS-000.md', 'SPEC.md', 'CMakeLists.txt', 'Doxyfile',
                                      'vanguard.toml', 'verify.sh', 'test_ws000.py',
                                      'test_foundations.py', 'test_warspite.py')]
    for folder in ('models', 'src', 'verification', 'examples', 'history'):
        files.extend(path for path in Path(folder).rglob('*') if path.is_file()
                     and '__pycache__' not in path.parts and path.name != 'decisions.json')
    return {str(path): digest(path.read_bytes()) for path in sorted(files)}


def versions():
    tools = json.loads(Path('verification/toolchain.lock').read_text())['tools']
    result = {key: data['version'] for key, data in tools.items()}
    result['python'] = platform.python_version()
    for name in ('node', 'doxygen', 'cmake'):
        result[name] = subprocess.check_output([name, '--version'], text=True).splitlines()[0]
    vg = Path(os.environ.get('VANGUARD_DIR', '../Vanguard'))
    result['vanguard'] = digest(b''.join(f.read_bytes() for f in [vg/'vanguard.py', *sorted((vg/'vanguard').glob('*.py'))]))
    for folder in ['build', 'build/sanitised'] if os.getenv('WARSPITE_SANITISE') == 'ON' else ['build']:
        cache = Path(folder, 'CMakeCache.txt').read_text().splitlines()
        compiler = next(line.split('=', 1)[1] for line in cache if line.startswith('CMAKE_CXX_COMPILER:'))
        result[folder] = subprocess.check_output([compiler, '--version'], text=True).splitlines()[0]
    return result


def signature(value):
    return digest(json.dumps(value, sort_keys=True).encode())


def commands():
    py = sys.executable
    vg = str(Path(os.environ.get('VANGUARD_DIR', '../Vanguard')) / 'vanguard.py')
    return {
        'standard': [py, '-m', 'verification.standard', '--check'],
        'ste100': [py, vg, 'ste100', '.'],
        'regression': [py, '-m', 'unittest', '-v', 'verification.test_standard'],
        'configure': ['cmake', '-S', '.', '-B', 'build', '-DWARSPITE_SANITISE=OFF'],
        'compile': ['cmake', '--build', 'build'],
        'symbols': ['doxygen', 'Doxyfile'],
        'sysml-verify': [py, vg, 'sysml-verify', '.', 'build'],
        'conformance': [py, '-m', 'verification.standard'],
        'instrument': ['cmake', '-S', '.', '-B', 'build/sanitised',
                       '-DWARSPITE_SANITISE=ON', '-DCMAKE_EXPORT_COMPILE_COMMANDS=ON'],
        'rebuild': ['cmake', '--build', 'build/sanitised', '--clean-first'],
        'sanitised': [py, '-m', 'verification.standard'],
    }


def instrumentation():
    folder = Path('build/sanitised')
    entries = json.loads((folder / 'compile_commands.json').read_text())
    if not entries or not all('-fsanitize=address,undefined' in item['command']
                              and '-fno-sanitize-recover=all' in item['command'] for item in entries):
        raise ValueError('missing sanitizer compiler options')
    binary = folder / 'warspite'
    symbols = subprocess.check_output(['nm', str(binary)], text=True)
    if '__asan_init' not in symbols or '__ubsan_handle_' not in symbols:
        raise ValueError('missing sanitizer instrumentation')
    return digest(binary.read_bytes())


def valid_run(data):
    """Reject partial, stale, out-of-order and cross-run stage records."""
    try:
        run = data['run']
        if not re.fullmatch('[a-f0-9]{32}', run) or data['issue'] != '0.3':
            return False
        plan = CHECKS + EXTRA
        rows = data['stages']
        if data['results']['run'] != run or not stages(len(plan), len(rows), 0):
            return False
        for name, stage in zip(plan, rows, strict=True):
            if (stage['stage'] != name or stage['run'] != run or stage['status'] != 0
                    or stage['input'] != signature(data['inputs']) or stage["command"] != commands()[name]
                    or stage['output'] != digest((logs/run/(name+'.log')).read_bytes())):
                return False
        return (rows[CHECKS.index('compile')]['binary'] == rows[CHECKS.index('conformance')]['binary']
                == digest(Path('build/warspite').read_bytes())
                and rows[-1]['binary'] == rows[-2]['binary'] == instrumentation()
                and rows[-1]['binary'] != rows[CHECKS.index('conformance')]['binary']
                and rows[CHECKS.index('sysml-verify')]['proofs'] == signature(data['results']))
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError):
        return False


def run_checks():
    """Only the process that executes the commands can assemble the report."""
    for path in (report, decision, proofs):
        path.unlink(missing_ok=True)
    run = uuid.uuid4().hex
    folder = logs / run
    folder.mkdir(parents=True)
    Path('build/docs').mkdir(parents=True, exist_ok=True)
    inputs = snapshot()
    rows = []
    env = dict(os.environ, WS_RUN=run)
    env.pop('WARSPITE_TEST_BINARY', None)
    plan = CHECKS + (EXTRA if env.get('WARSPITE_SANITISE') == 'ON' else [])
    for name in plan:
        command = commands()[name]
        if name == 'sanitised':
            env['WARSPITE_TEST_BINARY'] = str(Path('build/sanitised/warspite').resolve())
        proc = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (folder/(name+'.log')).write_bytes(proc.stdout)
        sys.stdout.buffer.write(proc.stdout)
        sys.stdout.buffer.flush()
        if proc.returncode:
            raise SystemExit(f'{name} failed with status {proc.returncode}')
        row = dict(stage=name, run=run, input=signature(inputs), command=command,
                   output=digest(proc.stdout), status=proc.returncode)
        if name in ('conformance', 'sanitised', 'regression'):
            if not re.search(rb'Ran [1-9]\d* tests? in .+?\s+OK\s*$', proc.stdout):
                raise SystemExit('missing test results')
        if name in ('rebuild', 'sanitised'):
            row['binary'] = instrumentation()
        if name in ('compile', 'conformance'):
            row['binary'] = digest(Path('build/warspite').read_bytes())
        if name == 'sysml-verify':
            results = json.loads(proofs.read_text())
            if results['run'] != run:
                raise SystemExit('wrong proof run')
            row['proofs'] = signature(results)
        rows.append(row)
        if snapshot() != inputs:
            raise SystemExit(f'Inputs changed during {name}')
    data = dict(issue='0.3', run=run, inputs=inputs, stages=rows, versions=versions(),
                asan_options=env.get('ASAN_OPTIONS', ''), results=results)
    if 'sanitised' in plan and not valid_run(data):
        raise SystemExit('incomplete run evidence')
    (folder / 'proofs.json').write_bytes(proofs.read_bytes())
    (folder / 'WS-000.md').write_bytes(Path('WS-000.md').read_bytes())
    (folder / 'evidence.json').write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    report.write_bytes((folder / 'evidence.json').read_bytes())
    evaluate()


def evaluate():
    decision.unlink(missing_ok=True)
    current = snapshot()
    raw = report.read_bytes()
    data = json.loads(raw)
    if current != data['inputs'] or data['results'] != json.loads(proofs.read_text()):
        raise SystemExit('Stale evidence. Run sh verify.sh again.')
    rows = data['results']['proofs']
    passed = (valid_run(data) and rows.keys() == audit_draft(Path('.'))
              and data['results']['regressions'] > 0
              and all(row.get('actual') == [-1, 1, 1] for row in rows.values()))
    baseline = dict(text=current['WS-000.md'], evidence=digest(raw), passed=passed)
    records = json.loads(Path('verification/decisions.json').read_text())
    valid = reviewed(baseline, dict(records, defects=[]))
    result = priority(not passed, not valid, not reviewed(baseline, records))
    outcome = dict(**baseline, eligible=result == 4, priority=result, review_record=records)
    decision.write_text(json.dumps(outcome, indent=2) + '\n')
    if passed:
        history = logs/data['run']/'reviews'
        history.mkdir(exist_ok=True)
        (history/(signature(outcome)+'.json')).write_bytes(decision.read_bytes())
    print('WS-000 release eligibility:', 'eligible for editor review' if result == 4 else 'blocked')
    return result == 4


if __name__ == '__main__':
    mode, = sys.argv[1:]
    directory.mkdir(parents=True, exist_ok=True)
    if mode == 'run':
        run_checks()
    elif mode == 'review':
        if not evaluate():
            sys.exit(1)
    else:
        sys.exit('Expected run or review. Separate start and finish operations are prohibited.')
~~~~~~~~

## verification/smt/authority.py

`5e1f6f7959c4fbabb1b4042f4b7e79642ca8f4de1c6c0fec9649ac9d9650c0b2`

~~~~~~~~
"""Call resolution with an empty host authority set."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source, Invalid
from z3 import And, BitVec, BitVecVal, Ints, Not, Or

require('function $helper(b, _x)')
require('return $helper(b, _x);')
require('if (!d || !Object.hasOwn(d, "value")) throw new TypeError')
try:
    compile_source('fn visit() -> int { return host(); }')
except Invalid as error:
    if 'unknown or forward call' not in str(error):
        raise
else:
    raise ValueError('Unresolved call reached the backend')

# -1 denotes a missing entry. Non-negative indices name module functions.
target, caller = Ints('target caller')
request = BitVec('request', 32)
grants = BitVecVal(0, 32)
local = And(target >= 0, target < caller)
permitted = And(request != 0, request & ~grants == 0)
host = And(target == -1, permitted)
domain = And(caller >= 0, target >= -1)
unsafe = Or(host, And(local, Or(target < 0, target >= caller)))
prove('closed dispatch', And(domain, unsafe),
      And(domain, local, request != 0, Not(host)),
      And(domain, target == -1, request != 0, request & ~grants != 0))
~~~~~~~~

## verification/smt/budget.py

`68d0d4ed771798e9bc090b580642076850f7454650b13ecab4f5fb8344393b92`

~~~~~~~~
"""Inductive conservation of a shared invocation budget."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from z3 import And, If, Ints, Not, Or

require('''function $Charge(b) {
  if (b.left === 0) throw new RangeError("budget exhausted");
  b.left -= 1;
}''')
require('const b = {left: 65536};')
require('for (let i = 0; i < n; i++) {\n      $Charge(b);')
require('function $visit(b, _xs) {\n  $Charge(b);')
require('for (const _x of _xs) {\n    $Charge(b);')
require('return $helper(b, _x);')
require('return $visit(b, $Check(b, _xs, "[int]"));')

B = 65536
left, used = Ints('left used')


def invariant(free, spent):
    return And(free >= 0, spent >= 0, free + spent == B, spent <= B)


def violation(allow):
    debit = If(allow, 1, 0)
    return And(invariant(left, used), Not(invariant(left - debit, used + debit)))


prove('charge', Or(Not(invariant(65536, 0)), violation(left != 0)),
      And(invariant(left, used), left == 1, used + 1 == B),
      violation(left >= 0))
~~~~~~~~

## verification/smt/determinism.py

`726a2c90b317d52e05480a1c9c93d31139791bae51ae0a63be10e1ae7f4b986d`

~~~~~~~~
"""Prove total, single-valued control decisions for a scheduled event."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from verification.driver import compile_source
from z3 import And, Bools, If, Ints, Not, Or, Sum

require('if (b.left === 0) throw new RangeError("budget exhausted");')
logic = compile_source('fn choose(a: bool, b: bool) -> bool { return a || a && b; }')
if 'return (_a || (_a && _b));' not in logic:
    raise ValueError('Review short-circuit lowering')

event, left, value = Ints('event left value')
truth, data = Bools('truth data')
ENTRY, ITER, COPY, AND, OR, IF, ARITH, CALL, RETURN = range(9)
domain = And(event >= ENTRY, event <= RETURN, left >= 0, left <= 65536)
charged = Or(event == ENTRY, event == ITER, event == COPY)
overflow = Or(value < -2147483648, value > 2147483647)


def alternatives(mutant=False):
    # Each guard denotes a distinct control action with fixed state updates.
    return [
        And(charged, left == 0),                         # budget trap
        And(Or(event == ENTRY, event == ITER), left > 0),
        And(event == COPY, left > 0, data),              # append
        And(event == COPY, left > 0, Not(data)),         # input error
        And(event == AND, Not(truth)),                   # skip right
        And(event == AND, truth),
        And(event == OR, truth),
        And(event == OR, True if mutant else Not(truth)),
        And(event == IF, truth),
        And(event == IF, Not(truth)),
        And(event == ARITH, overflow),
        And(event == ARITH, Not(overflow)),
        event == CALL,                                   # enter resolved callee
        event == RETURN,
    ]


def ambiguous(mutant=False):
    count = Sum([If(g, 1, 0) for g in alternatives(mutant)])
    return And(domain, count != 1)


prove('dispatch partition', ambiguous(),
      And(domain, event == COPY, data, left == 1, alternatives()[2]),
      ambiguous(mutant=True))
~~~~~~~~

## verification/smt/integer_range.py

`af5cc1131979598f324653402415c902f0cc30d70f635207584a38e23097c9c1`

~~~~~~~~
"""Check the emitted interval against signed narrowing and extension."""
import re
import sys
from pathlib import Path

import z3

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from verification.driver import compile_source

module = compile_source('fn identity(x: int) -> int { return x; }')
guard = re.search(
    r'function \$int\(x\) \{\s*if \(!Number\.isInteger\(x\) \|\| x < (-?\d+) \|\| x > (-?\d+)\)'
    r'\s*throw new RangeError\("int out of range"\);\s*return x === 0 \? 0 : x;\s*\}',
    module,
)
if not guard:
    raise ValueError('Review the proof after changing the emitted integer guard')
lo, hi = map(int, guard.groups())
if max(abs(lo), abs(hi)) >= 2**53:
    raise ValueError('Guard constants must be exact JavaScript integers')

x = z3.BitVec('x', 64)
fits = z3.SignExt(32, z3.Extract(31, 0, x)) == x
accepted = z3.And(x >= lo, x <= hi)
relaxed = z3.And(x >= lo, x <= hi + 1)
for name, condition, expected in [
    ('counterexample', accepted != fits, z3.unsat),
    ('witness', z3.And(accepted, fits), z3.sat),
    ('mutant', z3.And(relaxed, z3.Not(fits)), z3.sat),
]:
    solver = z3.Solver()
    solver.add(condition)
    result = solver.check()
    if result != expected:
        raise ValueError(f'{name} returned {result}, expected {expected}')
    print(name, result)
~~~~~~~~

## verification/smt/memory.py

`93b28cde7ea0fad986206cb247ce95694befcc16cac812761df16812d31541e0`

~~~~~~~~
"""Induction over a fresh snapshot with an arbitrary observed element."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from obligation import prove, require
from z3 import And, Array, Implies, IntSort, Ints, Not, Or, Store

require('''const copy = [], n = x.length;
    for (let i = 0; i < n; i++) {
      $Charge(b);
      const d = Object.getOwnPropertyDescriptor(x, i);
      if (!d || !Object.hasOwn(d, "value")) throw new TypeError("expected data element");
      copy.push($Check(b, d.value, type.slice(1,-1)));
    }
    return Object.freeze(copy);''')

# Integers stand for validated scalar values, including canonical zero.
src, dst = [Array(name, IntSort(), IntSort()) for name in ('src', 'dst')]
i, n, k = Ints('i n k')


def valid(cursor, data):
    return And(0 <= cursor, cursor <= n,
               Implies(And(0 <= k, k < cursor), data[k] == src[k]))


def bad_step(guard, corrupt=False):
    updated = Store(dst, i, src[i])
    source_after = Store(src, i, dst[i]) if corrupt else src
    return And(valid(i, dst), guard,
               Or(i < 0, i >= n, source_after != src, Not(valid(i + 1, updated))))


prove('snapshot', Or(And(n >= 0, Not(valid(0, dst))), bad_step(i < n),
                     And(valid(i, dst), i >= n, k >= 0, k < n, dst[k] != src[k])),
      And(valid(i, dst), n == 2, i == 1, k == 0, src[i] != dst[i]),
      bad_step(i <= n))
prove('ownership', bad_step(i < n), And(valid(i, dst), i < n, src != dst),
      bad_step(i < n, corrupt=True))
~~~~~~~~

## verification/smt/ws000.py

`58fbd8fdb84e59586fd2b89275745d470a4102d63a112f2f65b91253e6207cb0`

~~~~~~~~
"""Vanguard entry point for WS-000 decision proofs and regression checks."""
import ast
import inspect
import json
import os
import sys
import unittest
from pathlib import Path

import z3 as z

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from verification import ws000 as rules
import test_ws000

records = {}


def faulty_copy(function):
    """Remove the first comparison from a copy of a local predicate's return expression."""
    tree = ast.parse(inspect.getsource(function))
    body = tree.body[0].body[-1]
    if not isinstance(body, ast.Return):
        raise ValueError('Expected a decision expression')
    for node in ast.walk(body):
        for field, child in ast.iter_fields(node):
            if isinstance(child, ast.Compare):
                fault = ast.unparse(child)
                setattr(node, field, ast.copy_location(ast.Name(id='always', ctx=ast.Load()), child))
                scope = {'__builtins__': {}, 'always': z.BoolVal(True), 'wording': rules.wording}
                exec(compile(tree, '<WS-000 fault>', 'exec'), scope)
                return scope[function.__name__], fault
    raise ValueError('No comparison to remove')


def query(expr):
    solver = z.Solver()
    solver.set(timeout=2000)
    solver.add(expr)
    result = solver.check()
    if result == z.unsat:
        return -1, {}
    if result != z.sat:
        raise ValueError(solver.reason_unknown())
    model = solver.model()
    return 1, {str(x): str(model[x]) for x in model}


def verify(section, function, inputs, reject):
    name = rules.NAMES[section-1]
    key = f'REQ-WS-000-{rules.SERIALS[section-1]:03}'
    if function is not getattr(rules, name) or key in records:
        raise ValueError(f'wrong function or repeated proof {key}')
    declared = register[key]['parameters']
    parameters = list(inspect.signature(function).parameters)
    names = [param.rstrip('?') for param in declared]
    types = [z.BoolSort() if param.endswith('?') else z.IntSort() for param in declared]
    symbols = [v for v in inputs if z.is_const(v) and v.decl().kind() == z.Z3_OP_UNINTERPRETED]
    if (parameters != names or [v.sort() for v in inputs] != types or
            not rules.domain(len(types), len({v.get_id() for v in symbols}), len(inputs)-len(symbols))):
        raise ValueError(f'proof domain mismatch {key}')
    if not set(z.z3util.get_vars(reject)) == set(inputs):
        raise ValueError(f'incomplete rejection domain {key}')
    accept = function(*inputs)
    if set(z.z3util.get_vars(accept)) != set(inputs):
        raise ValueError(f'incomplete decision domain {key}')
    examples = {}
    for variable, param in zip(inputs, parameters):
        if z.is_bool(variable):
            for value in (False, True):
                # Require both branches to have a definite decision.
                outcome, model = query(z.And(variable == value, accept != reject))
                if outcome != 1:
                    raise ValueError(f'unreachable branch {param}')
                examples[f'{param}={value}'] = model
    mutant, removed = faulty_copy(function)
    disagreement, example = query(accept == reject)
    witness, valid = query(z.And(accept, z.Not(reject)))
    # Keep the domain and original property fixed. Only the implementation changes.
    fault, counterexample = query(z.And(mutant(*inputs), reject, z.Not(accept)))
    results = [disagreement, witness, fault]
    if results != [-1, 1, 1] or not rules.proof(*results):
        raise ValueError(f'{key} failed {results} {example}')
    records[key] = dict(section=section, function=name, test='test_'+name,
                        expected=[-1, 1, 1], actual=results, valid=valid, branches=examples,
                        arguments=dict(zip(inspect.signature(function).parameters, map(str, inputs))),
                        removed=removed, counterexample=counterexample)


ids = rules.audit_draft(ROOT)
register = json.loads((ROOT/rules.REGISTER).read_text())['entries']
a, b, c, d, e, f, g = z.Ints('a b c d e f g')
p = z.Bool('p')
verify(1, rules.document, (a, b), z.Or(a <= 0, b != a))
verify(2, rules.identifier, (a, b, c, p),
       z.Or(a != 1, c <= 0, z.And(b != 0, b != c), p))
verify(3, rules.obligation, (a, b, c, d),
       z.Or(a != 1, b != 1, c != 0, d != 1))
verify(4, rules.complete, (a, b, c, p),
       z.Not(z.Or(z.And(a == 1, b == 0, c == 0),
                  z.And(z.Not(p), a == 0, b == 1, c == 1))))
verify(5, rules.writing, (p, a, b),
       z.Or(a < 1, b < 1, b > 6, a > z.If(p, 20, 25)))
verify(6, rules.matching, (a, b, c),
       z.Or(a != b, a != 1, c != 0))
verify(7, rules.evidence, (a, b, c, d),
       z.Or(a != 1, b <= 0, c != d, d != b))
verify(8, rules.proof, (a, b, c),
       z.Or(a != -1, b != 1, c != 1))
verify(9, rules.change, (a, b, c, d),
       z.Or(a != b, c != 0, d != 0))
verify(10, rules.release, (a, b, c, d, e, f, g, p),
       z.Or(a <= 0, b <= 0, a != c, c != e, b != d, d != f, g != 0, z.Not(p)))

verify(11, rules.version, (a, b, c, d, p),
       z.Or(a < 0, b < 0, z.If(p, z.Or(c <= a, d != 0), z.Or(c != a, d <= b))))
verify(12, rules.partition, (a, b), z.Or(a != 1, b != 1))
verify(13, rules.executed, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(14, rules.domain, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(15, rules.appointed, (a, b, c, p), z.Or(a <= 0, b <= 0, c <= 0, b == c, z.Not(p)))
verify(16, rules.stages, (a, b, c), z.Or(a < 1, a != b, c != 0))

if records.keys() != ids:
    raise ValueError('Incomplete decision proofs')

# Each failure in the release table must be sufficient on its own.
checks = (a > 0, b > 0, c == a, d == b, e == a, f == b, g == 0, p)
accept = rules.release(a, b, c, d, e, f, g, p)
release_faults = []
for index, condition in enumerate(checks):
    single = z.And([z.Not(v) if i == index else v for i, v in enumerate(checks)])
    status, case = query(z.And(single, z.Not(accept)))
    if status != 1 or query(z.And(single, accept))[0] != -1:
        raise ValueError(f'release condition {condition} is ineffective')
    release_faults.append({'failed':str(condition), 'input':case})

# Priority is evidence, review, defect, permission. Cover all eight combinations.
bad_evidence, bad_review, defect = z.Bools('bad_evidence bad_review defect')
guards = [bad_evidence, z.And(z.Not(bad_evidence), bad_review),
          z.And(z.Not(bad_evidence), z.Not(bad_review), defect),
          z.Not(z.Or(bad_evidence, bad_review, defect))]
count = z.Sum([z.If(x, 1, 0) for x in guards])
outcome = z.Sum([z.If(x, i, 0) for i, x in enumerate(guards, 1)])
expected = z.If(bad_evidence, 1, z.If(bad_review, 2, z.If(defect, 3, 4)))
if query(z.Or(count != 1, outcome != expected))[0] != -1:
    raise ValueError('release cases overlap, omit an input or give a conflicting result')
cases = []
for bits in range(8):
    flags = [bool(bits & mask) for mask in (4, 2, 1)]
    selected = rules.priority(*flags)
    assignment = [v == value for v, value in zip((bad_evidence, bad_review, defect), flags)]
    if query(z.And(*assignment, expected != selected))[0] != -1:
        raise ValueError('executable priority differs from model')
    cases.append(dict(flags=flags, result=selected))

class Observed(unittest.TextTestResult):
    """Capture returns and assertion outcomes from the named test itself."""
    def startTest(self, case):
        super().startTest(case)
        self.pending = None
        self.events = []
        self.method = getattr(case, case._testMethodName).__code__
        self.key = case.shortDescription()
        name = records[self.key]['function']
        self.target = getattr(rules, name)
        self.primary = case._testMethodName == 'test_'+name
        if self.primary:
            self.original = sys.getprofile()
            sys.setprofile(self.observe)

    def observe(self, frame, event, value):
        if frame.f_back is None or frame.f_back.f_code is not self.method:
            return
        if event == 'return' and frame.f_code is self.target.__code__:
            self.pending = {'input':{k: frame.f_locals[k] for k in inspect.signature(self.target).parameters},
                            'actual':value}
        if event == 'call' and self.pending and frame.f_code in (
                unittest.TestCase.assertTrue.__code__, unittest.TestCase.assertFalse.__code__):
            expected = frame.f_code is unittest.TestCase.assertTrue.__code__
            if self.pending['actual'] is not frame.f_locals['expr']:
                raise ValueError('assertion did not compare the direct result')
            self.events.append(dict(self.pending, expected=expected))
            self.pending = None

    def stopTest(self, case):
        if self.primary:
            sys.setprofile(self.original)
            records[self.key]['assertions'] = self.events
        super().stopTest(case)


suite = unittest.defaultTestLoader.loadTestsFromModule(test_ws000)
result = unittest.TextTestRunner(resultclass=Observed).run(suite)
if not result.wasSuccessful() or result.skipped or result.expectedFailures:
    raise ValueError('WS-000 regression failed')
for key, row in records.items():
    events = row.get('assertions', [])
    failures = sum(x['actual'] != x['expected'] for x in events)
    if not rules.executed(register[key]['assertions'], len(events), failures):
        raise ValueError(f'{key} expected {register[key]["assertions"]} assertions, observed {len(events)}')
target = ROOT / 'build/verification/ws000-proofs.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(dict(proofs=records, regressions=result.testsRun,
    run=os.getenv('WS_RUN'), release_faults=release_faults, cases=cases), indent=2) + '\n')
~~~~~~~~

## verification/standard.py

`b369eec764c8d0f288b32af910fa8de1c54947f3806fc41943190797d31ea5e8`

~~~~~~~~
"""Check the Warspite-specific standard links before Vanguard validates SysML."""
import re
import sys
import tomllib
import unittest
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(block):
    return dict(re.findall(r"'?(\w+)'?\s*=\s*\"([^\"]*)\"\s*;", block))


def read_contract(spec, model):
    version = re.search(r'^# Warspite ([0-9.]+) ', spec)
    require(version, 'missing standard version')
    headings = re.findall(r'^#{2,3} (\d+(?:\.\d+)*)\.? ', spec, re.M)
    clauses = set(headings)
    require(len(clauses) == len(headings), 'duplicate standard clause')
    references = {}
    # Only the local, flat requirement profile is accepted. Vanguard checks syntax.

    blocks = re.findall(r"requirement def <'(REQ-WS-\d+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                        r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(blocks) == model.count('requirement def'), 'unsupported requirement format')
    for key, description, block in blocks:
        verbs = re.findall(r'\b(?:must|shall|should|may|might)\b', description.lower())
        require(verbs == ['must'], f'{key} must contain exactly one mandatory verb (must)')
        ref = fields(block)
        require(key not in references, f'duplicate {key}')
        require(ref.get('uri') == 'SPEC.md' and ref.get('standard') == 'Warspite'
                and ref.get('volume') == version[1] and ref.get('normType') == 'must',
                f'{key} references the wrong standard, version or modality')
        require(ref.get('clause') in clauses, f'{key} missing standard clause')
        references[key] = ref['clause']
    leaves = {c for c in clauses if not any(h.startswith(c + '.') for h in clauses)}
    missing = leaves - set(references.values()) - {'8'}
    require(not missing, f'clauses without requirements {sorted(missing)}')
    return clauses, references


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def audit(root):
    models = root / 'models/sysml'
    clauses, refs = read_contract((root / 'SPEC.md').read_text(),
                                 (models / 'warspite_requirements.sysml').read_text())
    inventory = tomllib.loads((root / 'verification/inventory.toml').read_text())['files']
    for path, links in inventory.items():
        require(links and set(links) <= clauses, f'invalid support references for {path}')
    from verification.ws000 import audit_draft
    drafting = audit_draft(root)
    known = set(inventory) | {"models/sysml/drafting_requirements.sysml",
                              "models/sysml/drafting_verification.sysml", "verification/ws000.py",
                              "verification/smt/ws000.py", "test_ws000.py"}
    tests = {"test_ws000.py": drafting}
    seen = set()
    traces = (models / 'warspite_verification.sysml').read_text()
    for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces):
        trace = fields(block)
        key = trace['requirementId']
        require(key in refs and key not in seen, f'unexpected trace {key}')
        seen.add(key)
        require(trace['status'] in ('runtime', 'verified'), f'incomplete evidence {key}')
        source = trace['component']
        require(source.startswith('src/compiler/') and source.endswith(('.cpp', '.hpp', '.h')),
                f'add a Vanguard symbol audit for {source}')
        known.add(source)
        test = trace['runtimeTest']
        tests.setdefault(test, set()).add(key)
        known.add(test)
        if trace['status'] == 'verified':
            proof = trace['smtProof']
            require(re.fullmatch(r'verification/smt/\w+\.py', proof), f'missing SMT proof {key}')
            known.add(proof)
    require(seen == refs.keys(), f'missing traces {refs.keys() - seen}')
    require(known == {p for p in known if (root / p).is_file()}, 'missing inventory or evidence file')
    for folder in root.iterdir():
        if folder.name in {'.git', '.agents', '.aws', '.codex', 'build', '__pycache__'}:
            continue
        for path in folder.rglob('*') if folder.is_dir() else [folder]:
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            if rel in known or rel in {'.gitignore', 'models/sysml/warspite_requirements.sysml',
                                      'models/sysml/warspite_verification.sysml'}:
                continue
            require(path.suffix == '.md' and not rel.startswith('src/'), f'untraced file {rel}')
    return tests


def run():
    root = Path(__file__).resolve().parents[1]
    tests = audit(root)
    suite = unittest.TestSuite()
    for path, required in tests.items():
        entries = unittest.defaultTestLoader.loadTestsFromName(Path(path).stem)
        covered = set()
        for case in cases(entries):
            tags = set(re.findall(r'REQ-WS-\d+(?:-\d+)?', case.shortDescription() or ''))
            require(tags and tags <= required, f'invalid test trace {case.id()}')
            covered.update(tags)
            suite.addTest(case)
        require(covered == required, f'missing executable tests {required - covered}')
    if '--check' in sys.argv:
        print(f'[PASS] Standard references and inventory checked, {suite.countTestCases()} linked tests')
        return
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()
~~~~~~~~

## verification/test_standard.py

`92bd0d7197ba50cf2e69946c1334fa18908d0cf93208f4983773a3e3b97ecb35`

~~~~~~~~
"""Negative checks for SPEC.md section 8, using isolated project copies."""
import shutil
import tempfile
import unittest
from pathlib import Path

from verification.standard import audit


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'project'
        shutil.copytree(Path(__file__).resolve().parents[1], self.root,
                        ignore=shutil.ignore_patterns('build', '.git', '.codex', '.agents',
                                                     '.aws', '__pycache__'))
        audit(self.root)

    def test_untraced_header(self):
        (self.root / 'src/compiler/orphan.hpp').write_text('void orphan();')
        with self.assertRaisesRegex(ValueError, 'untraced file'):
            audit(self.root)

    def test_invalid_reference(self):
        model = self.root / 'models/sysml/warspite_requirements.sysml'
        original = model.read_text()
        for field in ['volume', 'clause', 'uri']:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'standard'):
                model.write_text(original.replace(field + ' = "', field + ' = "broken', 1))
                audit(self.root)

    def test_requirement_wording(self):
        model = self.root / 'models/sysml/warspite_requirements.sysml'
        original = model.read_text()
        for verb in ['shall', 'should', 'can', 'must also must']:
            with self.subTest(verb=verb), self.assertRaisesRegex(ValueError, 'mandatory verb'):
                model.write_text(original.replace('compiler must', 'compiler ' + verb, 1))
                audit(self.root)

    def test_uncovered_clause(self):
        with (self.root / 'SPEC.md').open('a') as spec:
            spec.write('\n## 99. Uncovered rule\n')
        with self.assertRaisesRegex(ValueError, 'without requirements'):
            audit(self.root)

    def test_draft_cannot_claim_release(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('0.3 · Draft', '0.3 · Released'))
        with self.assertRaisesRegex(ValueError, 'release requires'):
            audit(self.root)

    def test_missing_decision_proof(self):
        traces = self.root / 'models/sysml/drafting_verification.sysml'
        traces.write_text(traces.read_text().replace('verification/smt/ws000.py', '', 1))
        with self.assertRaisesRegex(ValueError, 'missing decision proof'):
            audit(self.root)

    def test_duplicate_drafting_id(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('REQ-WS-000-003', 'REQ-WS-000-002'))
        with self.assertRaisesRegex(ValueError, 'duplicate identifier'):
            audit(self.root)
~~~~~~~~

## verification/toolchain.lock

`2478377a2e54ebedd47a6c139b1d9c247e95cfb0729eecac946086a988774e74`

~~~~~~~~
{
  "schema_version": 1,
  "tools_dir_env": "VANGUARD_TOOLS_DIR",
  "tools": {
    "sysml_validator": {
      "executable": "${VANGUARD_TOOLS_DIR}/bin/syster",
      "version": "syster 0.5.1-alpha",
      "sha256": "73f5125181fbfd92a3ec5fa3182bf12d068548b92e8043ae2b89833ce755a5d8"
    },
    "z3": {
      "python": "${VANGUARD_TOOLS_DIR}/z3-venv/bin/python",
      "lib_path": "${VANGUARD_TOOLS_DIR}/z3-venv/lib/python3.14/site-packages/z3/lib/libz3.so",
      "version": "4.13.4",
      "sha256": "89456c35d2deb579a6a73f012d366148baa54d750f547069b89d86ee616d89cb"
    },
    "tlc": {
      "java": "${VANGUARD_TOOLS_DIR}/bin/java",
      "jar": "${VANGUARD_TOOLS_DIR}/tlc/tla2tools.jar",
      "version": "2026.12.16.022133",
      "sha256": "b6cd3c359d6b9f5ee8af6699fb8e0e87606cbbff644954fbe79fd8f4b68da6f7"
    }
  }
}
~~~~~~~~

## verification/ws000-register.json

`b4aafd8cc204ed4c07890c64b3d50ae523e7464be21168b2b0993bd80e78f519`

~~~~~~~~
{
  "issue": "0.3",
  "previous": "0.2",
  "references": [
    [
      "writing rules and dictionary",
      "https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf"
    ],
    [
      "0.2",
      "history/WS-000/0.2/WS-000.md"
    ],
    [
      "verification record",
      "verification/WS-000.md"
    ],
    [
      "review",
      "docs/reviews/WS-000-0.2.md"
    ]
  ],
  "entries": {
    "REQ-WS-000-011": {
      "owner": "document",
      "criterion_digests": {
        "REQ-WS-000-011/1": "bf3c780fd69b8ceb931ae05ecb1a0e46c5832512de8b30a58cdeef16a672a49b",
        "REQ-WS-000-011/2": "02f393760c0de290b179ff02da5dde33112598089d08aee37c9418b43e94ea48",
        "REQ-WS-000-011/3": "9a4a12ea58d026e0e5bae2668f920cd5bc4f7e32e1af26b773adf541f4d2bba2"
      },
      "reason": "The same exact text reference remains necessary. Version arithmetic now has its own decision.",
      "parameters": [
        "recorded",
        "current"
      ],
      "test": "test_document",
      "sentence": "The editor must give each revision a reference to its exact text.",
      "assertions": 3
    },
    "REQ-WS-000-002": {
      "owner": "identifier",
      "criterion_digests": {
        "REQ-WS-000-002/1": "6e314b985369a5d157162e08c0a344bc36fd0e840ffd74b27c84001ba5d92935",
        "REQ-WS-000-002/2": "963722cd2dc9b6144d920c8bd5a4717e7ce9e6d60f51d9f250ccef323a45cad3",
        "REQ-WS-000-002/3": "d0c1a456ba86e6a7c3a4e4a77d31a18b9c1a7a5b1750661171cd9d1b7ef54e0c",
        "REQ-WS-000-002/4": "b745625db6139f088e62f5519985e94c9048fe119e93df3d67b1327643fb5a2a"
      },
      "reason": "The same owner retains its identifier. Section position is no evidence of ownership.",
      "parameters": [
        "count",
        "previous_owner",
        "owner",
        "retired?"
      ],
      "test": "test_identifier",
      "sentence": "Each requirement must have a permanent identifier that no other requirement uses.",
      "assertions": 4
    },
    "REQ-WS-000-003": {
      "owner": "obligation",
      "criterion_digests": {
        "REQ-WS-000-003/1": "3c71a32db740e440419469235ab06545f6fe0cb944ab38c763a70eecdfbf545f",
        "REQ-WS-000-003/2": "4127c6f3411608367d49bfc5de2e410f36f8f9e2e08bdf492662650c66331860",
        "REQ-WS-000-003/3": "adb0e3f3bea8103252d0bce7e957b5d9d4233e0ffed97b38c574bcb13c567789",
        "REQ-WS-000-003/4": "dacebd23dec59291f3dd3b40e8fa580ee399b6d43e47ef825082426afd1d0f75"
      },
      "reason": "The test still requires one obligation. Reviewers now explain their count.",
      "parameters": [
        "sentences",
        "mandatory",
        "other",
        "duties"
      ],
      "test": "test_obligation",
      "sentence": "Each requirement must give one obligation in one sentence.",
      "assertions": 2
    },
    "REQ-WS-000-004": {
      "owner": "complete",
      "criterion_digests": {
        "REQ-WS-000-004/1": "03ba4b93dca0b050a4135557c839fff40c55e3c8bf4992a367a2a83bb7a19125",
        "REQ-WS-000-004/2": "84fe2bb7e79cee762d77aa46899e21e4e2c64481907c03f7d5cba503617de27c",
        "REQ-WS-000-004/3": "59981a43944b7379855f29560a3f0cbf05a612d688353a50490bd629abec60f5",
        "REQ-WS-000-004/4": "1fb8df2c777389d93348863a322d7b5275696c73ebeeeae3517242a52f385b63"
      },
      "reason": "Input and result remain necessary. The new partition rule tests the boundaries between cases.",
      "parameters": [
        "specified",
        "excluded",
        "reasons",
        "essential?"
      ],
      "test": "test_complete",
      "sentence": "The author must specify the result of each operation for all input conditions.",
      "assertions": 5
    },
    "REQ-WS-000-005": {
      "owner": "writing",
      "criterion_digests": {
        "REQ-WS-000-005/1": "cafa36fcc1ed3cf14e285b3914b401a0ad39b70478fdd85245b2fb4afd306267",
        "REQ-WS-000-005/2": "1ec97f37d179d310ed573f69390516efd460f66996d81b15c4e2f17108e00709",
        "REQ-WS-000-005/3": "9f2667d54b0f8d7047a653f4d602ae383a15dd31cb7938c84f68e196c152f586",
        "REQ-WS-000-005/4": "7c072ec18b2c3acb5e4563013f542a3de8ad1a2195babd3cfacd3a792b019ef1",
        "REQ-WS-000-005/5": "9753f07246e5225b01b0052d24ccd203dbbcd3a669912f2768e3dabebfd2daa5",
        "REQ-WS-000-005/6": "89a2616a4d2c4ed710f251752721e2bcb617ee9dbdac50e41631427725ee36b6"
      },
      "reason": "The same Issue 9 rules apply. The shorter limit applies until a reviewer resolves uncertainty.",
      "parameters": [
        "instruction?",
        "words",
        "sentences"
      ],
      "test": "test_writing",
      "sentence": "The author must obey the rules of Simplified Technical English, Issue 9.",
      "assertions": 7
    },
    "REQ-WS-000-021": {
      "owner": "matching",
      "criterion_digests": {
        "REQ-WS-000-021/1": "97632d172b0efb65d0d8877d7a7a3c7d5642aec1d8624ca72f076dfb0c7b24ec",
        "REQ-WS-000-021/2": "509b7fd1c3c88b98a6e81ae331a7761e7a3861b2c3f53914da786293b749e0b4",
        "REQ-WS-000-021/3": "7a1fa4869eee1be4607d521e2cef06dacc066b352b23c71ed2f331d4e86272d0",
        "REQ-WS-000-021/4": "97b677d9ed8021550bd3dd41616393b1368254555880413b581fa9c52ecb39c1",
        "REQ-WS-000-021/5": "76f09720feac2e25663561788282f4420e8cecf99035512c129ee75ad24dfe57"
      },
      "reason": "The comparison now includes all criteria and references. This replaces 006.",
      "parameters": [
        "source_count",
        "model_count",
        "differences"
      ],
      "test": "test_matching",
      "sentence": "Each model entry must refer to exactly one source requirement and its acceptance criteria.",
      "assertions": 4
    },
    "REQ-WS-000-017": {
      "owner": "evidence",
      "criterion_digests": {
        "REQ-WS-000-017/1": "a594387c623ff6989172bb73f7227b6149494f7049024741eba3441cb44a753e",
        "REQ-WS-000-017/2": "68ab0a47c2fd14044a170d2ef453ab9148887dc26eea301c925799b3107221c1",
        "REQ-WS-000-017/3": "ada4f39a5b68068c89b53279783596f747d846c49306d3cd1887f7111bfe5d56"
      },
      "reason": "Each requirement still needs its own evidence. Section 13 adds a separate decision about execution.",
      "parameters": [
        "traces",
        "owner",
        "proof_owner",
        "test_owner"
      ],
      "test": "test_evidence",
      "sentence": "The verifier must connect each requirement to the evidence for its own acceptance decision.",
      "assertions": 3
    },
    "REQ-WS-000-018": {
      "owner": "proof",
      "criterion_digests": {
        "REQ-WS-000-018/1": "b9afd2717768f9468de8540cc56ce39417e7f196f286c8b30a962b3a8bda5ac3",
        "REQ-WS-000-018/2": "63ae27bd31cdb65c71736fd3c78e864ef241494e5ea5a3ca5770c479670686ba",
        "REQ-WS-000-018/3": "4129df2e06e53a55dfb59f6d27d16ba9c35cfa15f08911dca03098301c0917aa",
        "REQ-WS-000-018/4": "9c58eaca7b35064f9747a026c6084ea55dee318bf109fb1673c61fe9b43f03c3"
      },
      "reason": "The same fault test applies. Section 14 adds a separate decision about proof inputs.",
      "parameters": [
        "counterexample",
        "witness",
        "fault"
      ],
      "test": "test_proof",
      "sentence": "The verifier must demonstrate that each proof detects a fault in its decision function.",
      "assertions": 10
    },
    "REQ-WS-000-019": {
      "owner": "change",
      "criterion_digests": {
        "REQ-WS-000-019/1": "7a7b6b639c397a64764823956d6b268727d5053447b77024bec75ebb2ea41d1e",
        "REQ-WS-000-019/2": "81311b00437789eb25833d6eb9621abc67aa715a38707c46a472562812e9fdb0",
        "REQ-WS-000-019/3": "69b32e344e213a0223029e4b165180aa064904b883ebd749c14dd2ca196756e7"
      },
      "reason": "The previous text still needs an exact reference. The record now gives the compatibility decision separately.",
      "parameters": [
        "previous",
        "expected",
        "missing",
        "extra"
      ],
      "test": "test_change",
      "sentence": "The editor must connect each change record to the exact previous issue.",
      "assertions": 3
    },
    "REQ-WS-000-020": {
      "owner": "release",
      "criterion_digests": {
        "REQ-WS-000-020/1": "7b3eb9e12e583b84fcb31f41bc0f480d208dbde9439f7440f4a547c2c8a27bc1",
        "REQ-WS-000-020/2": "25b8edcf3ee7bc5e1f50fa2fb954eacb0163f63fdbb8b3a18485ab065ac1e57d",
        "REQ-WS-000-020/3": "c314d14a8c34797385df473a42af8f9ff1c4ddb0d5a23d7c0e14b1d6a6f7390a",
        "REQ-WS-000-020/4": "05b722e8be2eeed27268f996ff658ac6fac1f137db17f48424f5fc629dac2975"
      },
      "reason": "Release still needs approval of the same text and evidence. Sections 15 and 16 determine the validity of those inputs.",
      "parameters": [
        "text",
        "report",
        "language_text",
        "language_report",
        "tech_text",
        "tech_report",
        "defects",
        "passed?"
      ],
      "test": "test_release",
      "sentence": "The editor must prevent release without approval of the exact text and evidence.",
      "assertions": 9
    },
    "REQ-WS-000-022": {
      "owner": "version",
      "criterion_digests": {
        "REQ-WS-000-022/1": "923403346e9661791830e58906550742c9806c4bcff3947d27e7217c5d0a15c8",
        "REQ-WS-000-022/2": "d168fd9df491461813632a58047becf10f5182fb05e53f700b9abfffcdc1769b"
      },
      "reason": "New decision about the next issue number.",
      "parameters": [
        "major",
        "minor",
        "next_major",
        "next_minor",
        "breaking?"
      ],
      "test": "test_version",
      "sentence": "The editor must select the next version from the state of the previous issue.",
      "assertions": 5
    },
    "REQ-WS-000-023": {
      "owner": "partition",
      "criterion_digests": {
        "REQ-WS-000-023/1": "62818b7edf4df6c7bc4110e31fc1e484963d4432dc2dc02154c013f6aa38716c",
        "REQ-WS-000-023/2": "eaf15a369dae7ecba8e7ad85171ca15e126c35dd6d0682caa7f3ff4f78290f00"
      },
      "reason": "New decision about coverage of the input domain.",
      "parameters": [
        "cases",
        "results"
      ],
      "test": "test_partition",
      "sentence": "The verifier must show that each input selects exactly one case with one result.",
      "assertions": 4
    },
    "REQ-WS-000-024": {
      "owner": "executed",
      "criterion_digests": {
        "REQ-WS-000-024/1": "858f2be6933a5e43fc170f1d0f08aeefe6c774bf37eb05053ca558cea2d2716f",
        "REQ-WS-000-024/2": "d732bcd5b138d1f42198c851275501c4739c74ebefad7449da7a7c98d6f5f740"
      },
      "reason": "New decision about actual assertion results.",
      "parameters": [
        "expected",
        "observed",
        "failures"
      ],
      "test": "test_executed",
      "sentence": "The verifier must record the execution of each required test assertion.",
      "assertions": 3
    },
    "REQ-WS-000-025": {
      "owner": "domain",
      "criterion_digests": {
        "REQ-WS-000-025/1": "cd630e7e1b2bbcb4533450f739a1f1428b71bf8787f3c7fa53a46eadcfb9c9cb",
        "REQ-WS-000-025/2": "b6dda36a2300c55e3766c606033d0b18c8f769d66f8918b3f367c61d77a7481c"
      },
      "reason": "New decision about the types and independence of proof inputs.",
      "parameters": [
        "parameters",
        "distinct",
        "constants"
      ],
      "test": "test_domain",
      "sentence": "The verifier must use the complete declared input domain for each proof.",
      "assertions": 3
    },
    "REQ-WS-000-026": {
      "owner": "appointed",
      "criterion_digests": {
        "REQ-WS-000-026/1": "29985b6d469078d0ed1c1f36e8d464bf17ad539fa3b7603c6385987166b97ef3",
        "REQ-WS-000-026/2": "b7da3601a385264ca3bcee22c022edea6510834e6f8e97b5b4776dbd081bdd5a",
        "REQ-WS-000-026/3": "6f462e02f909f7eae86e7840316aae7ad0307628df63b00aa0e288cfa891cd30"
      },
      "reason": "New decision about appointment records.",
      "parameters": [
        "editor",
        "language",
        "technical",
        "accepted?"
      ],
      "test": "test_appointed",
      "sentence": "The editor must confirm the authority of each reviewer.",
      "assertions": 3
    },
    "REQ-WS-000-027": {
      "owner": "stages",
      "criterion_digests": {
        "REQ-WS-000-027/1": "051bbca7e64016d229c6dfd85710309b0d06d594f09b0a236f4f35f99d3767dd",
        "REQ-WS-000-027/2": "4f35d3e6b907aa62c05821b4876efb23872523cbb02f46d1b7cf8ab78bddb7e4",
        "REQ-WS-000-027/3": "d9d6e4778275d2f7bb79cc53382ec6258496c0d6b84d7cb0a871fa11e0ba8d79"
      },
      "reason": "New decision about evidence from a single run.",
      "parameters": [
        "expected",
        "observed",
        "wrong"
      ],
      "test": "test_stages",
      "sentence": "The verifier must reject evidence that does not contain a result from each required stage of one run.",
      "assertions": 3
    }
  },
  "history": {
    "0.1": {
      "digest": "8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd",
      "active": {
        "REQ-WS-000-001": "document",
        "REQ-WS-000-002": "identifier",
        "REQ-WS-000-003": "obligation",
        "REQ-WS-000-004": "complete",
        "REQ-WS-000-005": "writing",
        "REQ-WS-000-006": "matching",
        "REQ-WS-000-007": "evidence",
        "REQ-WS-000-008": "proof",
        "REQ-WS-000-009": "change",
        "REQ-WS-000-010": "release"
      }
    },
    "0.2": {
      "digest": "531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a",
      "active": {
        "REQ-WS-000-011": "document",
        "REQ-WS-000-002": "identifier",
        "REQ-WS-000-003": "obligation",
        "REQ-WS-000-004": "complete",
        "REQ-WS-000-005": "writing",
        "REQ-WS-000-006": "matching",
        "REQ-WS-000-017": "evidence",
        "REQ-WS-000-018": "proof",
        "REQ-WS-000-019": "change",
        "REQ-WS-000-020": "release"
      }
    }
  },
  "retired": [
    "REQ-WS-000-001",
    "REQ-WS-000-006",
    "REQ-WS-000-007",
    "REQ-WS-000-008",
    "REQ-WS-000-009",
    "REQ-WS-000-010"
  ]
}
~~~~~~~~

## verification/ws000.py

`b5338b371e2a6d5134f6201fcac835bcae9a9a0aa0c8823bdddfa0e06771a178`

~~~~~~~~
"""WS-000 draft checks and decision predicates used directly by the solver."""
import ast
import hashlib
import json
import re
from datetime import date
from pathlib import Path

from verification.standard import fields, require

FIRST = 'history/WS-000/0.1/WS-000.md'
PREVIOUS = 'history/WS-000/0.2/WS-000.md'
REGISTER = 'verification/ws000-register.json'
PRIOR_DIGEST = '8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd'
STE = 'https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf'
MODEL = 'models/sysml/drafting_requirements.sysml'
TRACES = 'models/sysml/drafting_verification.sysml'
PROOFS = 'verification/smt/ws000.py'
TESTS = 'test_ws000.py'
COMPONENT = 'verification/ws000.py'
INPUTS = ('WS-000.md', FIRST, PREVIOUS, REGISTER, MODEL, TRACES, PROOFS, TESTS, COMPONENT)
# Position is the clause, not the permanent serial number.
SERIALS = (11, 2, 3, 4, 5, 21, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27)
NAMES = ('document', 'identifier', 'obligation', 'complete', 'writing',
         'matching', 'evidence', 'proof', 'change', 'release', 'version', 'partition',
         'executed', 'domain', 'appointed', 'stages')


def document(recorded, current):
    """@satisfies REQ-WS-000-011"""
    return (recorded > 0) & (recorded == current)


def partition(cases, results):
    """@satisfies REQ-WS-000-023"""
    return (cases == 1) & (results == 1)


def executed(expected, observed, failures):
    """@satisfies REQ-WS-000-024"""
    return (expected > 0) & (expected == observed) & (failures == 0)


def domain(parameters, distinct, constants):
    """@satisfies REQ-WS-000-025"""
    return (parameters > 0) & (parameters == distinct) & (constants == 0)


def appointed(editor, language, technical, accepted):
    """@satisfies REQ-WS-000-026"""
    return (editor > 0) & (language > 0) & (technical > 0) & (language != technical) & accepted


def stages(expected, observed, wrong):
    """@satisfies REQ-WS-000-027"""
    return (expected > 0) & (expected == observed) & (wrong == 0)


def version(major, minor, next_major, next_minor, breaking):
    """@satisfies REQ-WS-000-022"""
    return ((major >= 0) & (minor >= 0) &
            ((breaking & (next_major > major) & (next_minor == 0)) |
             ((breaking == False) & (next_major == major) & (next_minor > minor))))


def identifier(count, previous_owner, owner, retired):
    """@satisfies REQ-WS-000-002"""
    return ((count == 1) & (owner > 0) & (retired == False)
            & ((previous_owner == 0) | (previous_owner == owner)))


def wording(sentences, mandatory, other):
    """@satisfies REQ-WS-000-003"""
    return (sentences == 1) & (mandatory == 1) & (other == 0)


def obligation(sentences, mandatory, other, duties):
    """@satisfies REQ-WS-000-003"""
    return (duties == 1) & wording(sentences, mandatory, other)


def complete(specified, excluded, reasons, essential):
    """Per key, with exclusions subject to technical review.
    @satisfies REQ-WS-000-004
    """
    return ((specified >= 0) & (excluded >= 0) & (specified + excluded == 1)
            & (reasons == excluded) & ((essential == False) | (excluded == 0)))


def writing(instruction, words, sentences):
    """@satisfies REQ-WS-000-005"""
    return ((words > 0) & (words <= 25) & ((instruction == False) | (words <= 20))
            & (sentences > 0) & (sentences <= 6))


def matching(source_count, model_count, differences):
    """@satisfies REQ-WS-000-021"""
    return (source_count == 1) & (model_count == 1) & (differences == 0)


def evidence(traces, owner, proof_owner, test_owner):
    """@satisfies REQ-WS-000-017"""
    return (traces == 1) & (owner > 0) & (proof_owner == owner) & (test_owner == owner)


def proof(counterexample, witness, fault):
    """@satisfies REQ-WS-000-018"""
    return (counterexample == -1) & (witness == 1) & (fault == 1)


def change(previous, expected, missing, extra):
    """@satisfies REQ-WS-000-019"""
    return (previous == expected) & (missing == 0) & (extra == 0)


def release(text, report, language_text, language_report, tech_text, tech_report, defects, passed):
    """@satisfies REQ-WS-000-020"""
    return ((text > 0) & (report > 0) & (text == language_text) & (text == tech_text)
            & (report == language_report) & (report == tech_report) & (defects == 0) & passed)


def eligible(baseline, reviews, defects):
    """Evaluate records supplied by the editor. This does not authenticate reviewers.
    @satisfies REQ-WS-000-020
    """
    if len(reviews) != 2 or not isinstance(defects, list):
        return False
    try:
        roles = {row['role']: row for row in reviews}
        if set(roles) != {'language', 'technical'} or baseline['passed'] is not True:
            return False
        if len({row['name'].strip().casefold() for row in reviews}) != 2:
            return False
        for row in reviews:
            if not row['name'].strip() or row['decision'] != 'approve':
                return False
            date.fromisoformat(row['date'])
        keys = []
        for row in (baseline, roles['language'], roles['technical']):
            for field in ('text', 'evidence'):
                if not re.fullmatch('[0-9a-f]{64}', row[field]):
                    return False
                keys.append(int(row[field], 16))
        return (document(keys[0], keys[2]) and document(keys[0], keys[4])
                and release(*keys, len(defects), baseline['passed']))
    except (KeyError, AttributeError, TypeError, ValueError):
        return False


def words(sentence):
    """Count the notation used in this draft. Reviewers resolve other forms.
    @satisfies REQ-WS-000-005
    """
    sentence = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', sentence)
    sentence = re.sub(r'`[^`]+`|\([^()]*\)', 'token', sentence)
    return len(re.findall(r"\w+(?:[-.'’]\w+)*|[+×=<>≤≥]", sentence))


def prose(text):
    """Apply limits to paragraphs and list items, including unnumbered commands.
    @satisfies REQ-WS-000-005
    """
    commands = ('add apply compare correct count define divide do enter examine find get give '
                'identify include inspect increase issue keep list name obtain put record reject remove '
                'run save separate set show state stop test use write').split()
    for paragraph in re.split(r'\n\s*\n|\n(?=(?:- |\d+\. ))', text.strip()):
        if paragraph.startswith(('#', '`REQ-')):
            continue
        if paragraph.startswith('|'):
            for row in paragraph.splitlines():
                for cell in row.strip('| ').split('|'):
                    if cell.strip() and cell.strip() != '---':
                        prose(cell.strip())
            continue
        plain = re.sub(r'^(?:- |\d+\. )', '', paragraph).strip('* ')
        sentences = re.split(r'(?<=[.!?])\s+', plain)
        for sentence in sentences:
            first = sentence.split(', ', 1)[-1] if sentence.startswith(('If ', 'For ', 'After ', 'When ')) else sentence
            verb = first.split()[0].strip('“').lower() if first.split() else ''
            # A sentence above the command limit needs a recognised descriptive subject.
            subject = verb in {'a','an','the','this','these','it','each','only','its','no','one','all','they'}
            require(writing(verb in commands or not subject, words(sentence), len(sentences)),
                    f'text length outside limits: {sentence}')


def extract(text, document_id):
    """Read numbered clauses independently of the number of requirements.
    @satisfies REQ-WS-000-021 REQ-WS-000-003
    """
    sections = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    rules = {}
    for clause, body in zip(sections[1::2], sections[2::2]):
        found = re.match(r'\n`(REQ-' + re.escape(document_id) + r'-\d{3,})`\n\n\*\*(.+)\*\*\n', body)
        require(found and clause not in rules, f'bad section {clause}')
        rules[clause] = found.groups()
    require(rules and len(rules) == len(re.findall('^## ', text, re.M)), 'missing section')
    return rules


def references(text, model, document_id, version, filename):
    """Compare the complete model with the requirement sentences in the source.
    @satisfies REQ-WS-000-021 REQ-WS-000-003
    """
    rules = extract(text, document_id)
    entries = re.findall(r"requirement def <'([^']+)'>\s+\w+\s*\{\s*doc\s*/\*(.*?)\*/\s*"
                         r"@NormativeRef\s*\{([^{}]*)\}\s*\}", model, re.S)
    require(len(rules) == len(entries) == model.count('requirement def'), 'model count')
    ids = [key for key, _ in rules.values()]
    require(len(set(ids)) == len(ids), 'duplicate identifier')
    for section, (key, sentence) in rules.items():
        tokens = re.findall(r'\b[\w-]+\b', sentence.lower())
        require(wording(len(re.findall(r'[.!?]', sentence)), tokens.count('must'),
                        sum(tokens.count(v) for v in ('shall', 'should', 'might', 'may')))
                and sentence.endswith('.'), f'invalid wording {key}')
        require(not re.search(r'\b(?:and|or) (?:delete|write|create|send|release|reject|approve|sign)\b',
                              sentence.lower()), f'independent actions in {key}')
        expected = {'standard': document_id, 'clause': section, 'volume': version,
                    'normType': 'must', 'uri': filename}
        rows = [(doc.strip(), fields(block)) for rid, doc, block in entries if rid == key]
        require(matching(ids.count(key), len(rows), sum(row != (sentence, expected) for row in rows)),
                f'wrong reference or text for {key}')
    return rules


def coverage(expected, rows):
    """Each row supplies a key, value and exclusion reason.
    @satisfies REQ-WS-000-004
    """
    require(expected and {key for key, _, _ in rows} == set(expected), 'coverage mismatch')
    for key in expected:
        group = [(value, reason) for k, value, reason in rows if k == key]
        require(len(group) == 1, 'duplicate coverage')
        value, reason = group[0]
        require(value.strip().casefold() not in {'none', 'unknown', 'n/a', 'tbd', '-'}, 'placeholder item')
        require(complete(int(bool(value.strip())), int(not value.strip()), int(bool(reason.strip())),
                         key[-1] in ('Input', 'Result')), f'invalid coverage {key}')


def content(text):
    """Check the normative tables and the release prohibition.
    @satisfies REQ-WS-000-004 REQ-WS-000-005 REQ-WS-000-020
    """
    table = text.partition('| Item | Information for the reader |')[2].split('\n\n')[0]
    rows = re.findall(r'^\| (\w+) \| ([^|]+) \|$', table, re.M)
    keys = [('standard', 'template', item) for item in 'Input Execution Result Limit Error Verification'.split()]
    coverage(keys, [(('standard', 'template', item), value, '') for item, value in rows])
    require('| Instruction | 20 words |' in text and '| Descriptive sentence | 25 words |' in text
            and '| Paragraph | 6 sentences |' in text, 'incorrect instruction limit')
    require('A missing decision prevents release.' in text, 'incorrect decision rule')
    require('An open defect prevents release.' in text, 'incorrect defect rule')
    require(re.findall(r'\[writing rules and dictionary\]\(([^)]+)\)', text) == [STE],
            'incorrect external reference')
    require(re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text) == [
        ('writing rules and dictionary', STE), ('0.2', PREVIOUS),
        ('verification record', 'verification/WS-000.md'), ('review', 'docs/reviews/WS-000-0.2.md')],
        'external reference register mismatch')
    prose_only = re.sub(r'^`REQ-WS-000-\d+`\n\n\*\*[^\n]+\*\*$', '', text, flags=re.M)
    for line in prose_only.splitlines():
        if re.fullmatch(r'- (One obligation|Two obligations)\. “[^”]+”', line):
            continue
        require(not re.search(r'\bmust\b', line.replace('`must`', '').replace('`must not`', ''), re.I),
                'uncontrolled obligation')
    prose(text)


def register_history(root, entries):
    """Rebuild permanent ownership from all earlier issues.
    @satisfies REQ-WS-000-002 REQ-WS-000-019
    """
    owners, active, retired = {}, set(), set()
    for issue, path in [('0.1', FIRST), ('0.2', PREVIOUS)]:
        raw = (root / path).read_bytes()
        row = entries[issue]
        digest = hashlib.sha256(raw).hexdigest()
        require(digest == row['digest'], 'wrong previous digest')
        require(issue != '0.1' or digest == PRIOR_DIGEST, 'invalid initial digest')
        keys = {k for k, _ in extract(raw.decode(), 'WS-000').values()}
        require(keys == row['active'].keys(), 'invalid historical register')
        retired.update(active - keys)
        require(not keys & retired, 'retired identifier')
        for key, name in row['active'].items():
            require(owners.setdefault(key, name) == name, 'historical owner changed')
        active = keys
    return owners, active, retired


def history(root, text, rules, register):
    """@satisfies REQ-WS-000-019 REQ-WS-000-002 REQ-WS-000-022"""
    owners, previous, retired = register_history(root, register['history'])
    record = text.split('**Change record**')[-1].split('| --- | --- |')[-1]
    rows = re.findall(r'^\| ([^|\n]+) \| ([^|\n]+) \|$', record, re.M)
    data = dict(rows)
    require(len(rows) == len(data) == 11 and data.get('Issue') == register['issue'] == '0.3'
            and data.get('Previous issue') == f'[0.2]({PREVIOUS})', 'incorrect revision')
    require(data['Compatibility'] in ('Compatible', 'Incompatible'), 'invalid compatibility')
    before = tuple(map(int, register['previous'].split('.')))
    after = tuple(map(int, data['Issue'].split('.')))
    require(before == (0, 2) and version(*before, *after, False), 'invalid pre-release sequence')
    for field in ('Reason', 'Change', 'Effect'):
        require(data.get(field, '').strip(' .').lower() not in ('', 'none', 'unknown', 'tbd', 'n/a', 'todo', '-'),
                f'invalid {field.lower()}')
    groups = []
    for field in ('Retained', 'Retired', 'Replacement', 'Additional'):
        keys = ['REQ-WS-000-'+n for n in re.findall(r'`(\d{3,})`', data.get(field, ''))]
        require(len(keys) == len(set(keys)), 'duplicate identifier in record')
        groups.append(set(keys))
    kept, removed, replacements, added = groups
    active = {key for key, _ in rules.values()}
    require(len(active) == len(rules), 'duplicate identifier')
    require(not active.intersection(retired | removed), 'retired identifier')
    expected = register['entries'].keys()
    prior = register['history']['0.2']['digest']
    require(change(data.get('Previous digest'), f'`{prior}`', len(expected-active), len(active-expected)),
            'incorrect identifiers or previous digest')
    require(kept == active & previous and removed == previous-active and not replacements & added
            and replacements | added == active-previous
            and set(register['retired']) == retired | removed, 'incorrect change list')
    maximum = max(int(k.split('-')[-1]) for k in owners)
    require(all(int(k.split('-')[-1]) > maximum for k in active-previous), 'serial number reused')
    for key in active:
        entry = register['entries'][key]
        name = entry['owner']
        require(entry['reason'].strip() and name in NAMES, 'missing owner or reason')
        old = owners.get(key)
        require(identifier(1, 0 if old is None else NAMES.index(old)+1,
                           NAMES.index(name)+1, key in retired), 'wrong owner')
    require({owners[k] for k in removed} == {register['entries'][k]['owner'] for k in replacements},
            'incorrect replacement')


def criteria(text, register, rules):
    """Check the actual table and paragraph text against the independent register.
    @satisfies REQ-WS-000-021 REQ-WS-000-003"""
    require([list(pair) for pair in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text)]
            == register['references'], 'incorrect reference')
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, block in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = register['entries'][key]
        paragraphs = block.split('**Change record**')[0].strip().split('\n\n')[2:]
        actual = {f'{key}/{i}':hashlib.sha256(part.encode()).hexdigest()
                  for i, part in enumerate(paragraphs, 1)}
        require(actual == entry['criterion_digests'] and sentence == entry['sentence'],
                f'criterion changed without register update {key}')


def bindings(root, rules, register):
    """Bind each trace to a specific function call, proof and executable test.
    @satisfies REQ-WS-000-017 REQ-WS-000-018
    """
    traces = (root / TRACES).read_text()
    rows = [fields(block) for block in re.findall(r'@VerificationTrace\s*\{([^{}]*)\}', traces)]
    require(len(rows) == len(rules), 'incorrect trace count')
    tree = ast.parse((root / PROOFS).read_text())
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Name) and node.func.id == 'verify']
    tests = {node.name: node for node in ast.walk(ast.parse((root / TESTS).read_text()))
             if isinstance(node, ast.FunctionDef)}
    require(len(calls) == len(rules), 'proof binding count')
    for section, (key, _) in rules.items():
        number = int(section)
        entry = register['entries'][key]
        name = entry['owner']
        require(NAMES[number-1] == name and entry['test'] == 'test_'+name, 'incorrect binding')
        links = [row for row in rows if row.get('requirementId') == key]
        require(len(links) == 1 and links[0].get('component') == COMPONENT
                and links[0].get('runtimeTest') == TESTS, f'invalid trace {key}')
        require(links[0].get('smtProof') == PROOFS and links[0].get('status') == 'verified',
                f'missing decision proof {key}')
        matching_calls = [node for node in calls if ast.literal_eval(node.args[0]) == number]
        require(len(matching_calls) == 1 and ast.unparse(matching_calls[0].args[1]) == 'rules.'+name
                and '@satisfies '+key in globals()[name].__doc__, f'proof binding {key}')
        args = matching_calls[0].args[2].elts
        require(len(args) == len(entry['parameters']) and all(isinstance(a, ast.Name) for a in args)
                and len(set(a.id for a in args)) == len(args), f'proof domain {key}')
        test = tests.get('test_'+name)
        require(test and ast.get_docstring(test) == key and any(
            isinstance(call, ast.Call) and ast.unparse(call.func) == 'w.'+name
            for call in ast.walk(test)), f'test binding {key}')
        direct = [stmt for stmt in test.body if isinstance(stmt, ast.Expr)
                  and isinstance(stmt.value, ast.Call) and stmt.value.args
                  and ast.unparse(stmt.value.func) in ('self.assertTrue', 'self.assertFalse')
                  and isinstance(stmt.value.args[0], ast.Call)
                  and ast.unparse(stmt.value.args[0].func) == 'w.'+name]
        require(direct, f'missing direct assertion for {key}')
        proof_name = matching_calls[0].args[1].attr
        test_serial = int(ast.get_docstring(test).split('-')[-1])
        require(evidence(len(links), number, NAMES.index(proof_name)+1,
                         SERIALS.index(test_serial)+1), 'wrong link')


def audit_draft(root: Path):
    """Check the exact issue before the proof run. No release authority.
    @satisfies REQ-WS-000-011 REQ-WS-000-021 REQ-WS-000-020
    """
    text = (root / 'WS-000.md').read_text()
    require(text.startswith('# `WS-000` · How to write and maintain Warspite standards\n\n'
                            '**Issue 0.3 · Draft**\n') and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    raw = extract(text, 'WS-000')
    require(set(raw) == {str(i) for i in range(1, len(SERIALS)+1)}, 'wrong clause set')
    register = json.loads((root / REGISTER).read_text())
    history(root, text, raw, register)
    content(text)
    rules = references(text, (root / MODEL).read_text(), 'WS-000', '0.3', 'WS-000.md')
    criteria(text, register, rules)
    bindings(root, rules, register)
    return {key for key, _ in rules.values()}


def authorised(records):
    """Check appointment records. The editor authenticates the people.
    @satisfies REQ-WS-000-026"""
    try:
        editor = records['editor'].strip()
        appointments = records['appointments']
        reviews = records['reviews']
        if not editor or len(appointments) != 2 or len(reviews) != 2:
            return False
        names = {}
        for role in ('language', 'technical'):
            entry, = [a for a in appointments if a['role'] == role]
            review, = [r for r in reviews if r['role'] == role]
            if (entry['accepted'] is not True or entry['editor'] != editor
                    or entry['name'] != review['name'] or not entry['name'].strip()
                    or date.fromisoformat(entry['date']) > date.fromisoformat(review['date'])):
                return False
            names[role] = entry['name'].strip().casefold()
        return appointed(1, 2, 3 if names['language'] != names['technical'] else 2, True)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def reviewed(baseline, record):
    """Require reasons for every obligation and evidence for closed defects.
    @satisfies REQ-WS-000-003 REQ-WS-000-020 REQ-WS-000-026"""
    if not authorised(record):
        return False
    try:
        entries = json.loads(Path(REGISTER).read_text())['entries']
        duties = record['duties']
        if duties.keys() != entries.keys():
            return False
        for key, row in duties.items():
            if (type(row['count']) is not int or not obligation(1, 1, 0, row['count'])
                    or not row['action'].strip() or not row['reason'].strip()
                    or set(row['criteria']) != set(entries[key]['criterion_digests'])):
                return False
        reviewer, = [r['name'] for r in record['reviews'] if r['role'] == 'technical']
        defects = record['defects']
        if not isinstance(defects, list) or len({d['id'] for d in defects}) != len(defects):
            return False
        for defect in defects:
            if (not defect['id'].strip() or defect['closed_by'] != reviewer
                    or not defect['correction'].strip() or not defect['evidence'].strip()):
                return False
        return eligible(baseline, record['reviews'], [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def priority(bad_evidence, bad_review, defect):
    """@satisfies REQ-WS-000-023 REQ-WS-000-020"""
    return next(i for i, flag in enumerate((bad_evidence, bad_review, defect, True), 1) if flag)
~~~~~~~~

## verify.sh

`e5168e4fe31be81e43c095cc1602de7267b0909bbf057f28475e3933c90676ae`

~~~~~~~~
#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset WARSPITE_TEST_BINARY
export VANGUARD_DIR="${VANGUARD_DIR:-../Vanguard}"
export VANGUARD_TOOLS_DIR="${VANGUARD_TOOLS_DIR:-$VANGUARD_DIR/.cache/verify-tools}"
export CCACHE_DIR="${CCACHE_DIR:-$PWD/build/ccache}"
exec python3 -m verification.record run
~~~~~~~~

## verification/decisions.json

`a1f0558d08278217bc24f9b9cd163b752168ab1cee5280ac7fd59cf138cd4ac9`

~~~~~~~~
{
  "editor": null,
  "appointments": [],
  "reviews": [],
  "duties": {},
  "defects": []
}
~~~~~~~~

## build/verification/ws000-decision.json

`844e3e32acc920c757e60ee7e96df2c13519f2e94b0589016836d6a18edc4102`

~~~~~~~~
{
  "text": "b93e12b1815a9371d8d723c0f29afc73b183ac8af091a14b45f712251ebdf95f",
  "evidence": "951d643c0dc3f108944f339ccbd3d3f58fe51e7d3887593d8316b320c53cc8d8",
  "passed": true,
  "eligible": false,
  "priority": 2,
  "review_record": {
    "editor": null,
    "appointments": [],
    "reviews": [],
    "duties": {},
    "defects": []
  }
}
~~~~~~~~

## build/verification/ws000-evidence.json

`951d643c0dc3f108944f339ccbd3d3f58fe51e7d3887593d8316b320c53cc8d8`

~~~~~~~~
{
  "asan_options": "detect_leaks=0",
  "inputs": {
    "CMakeLists.txt": "4484b0a98f58521f97f4938bcd605d544830bf5a53f21900a1cda69a40ecc1c5",
    "Doxyfile": "817e12f6f9ddb95c005877eb1bea03591fad67cfa3af94c7786c84a6f262aef8",
    "SPEC.md": "7012d925ecd63efeccdae3e7d2ac32d3d9de45abf4a6b648218e7f0005835005",
    "WS-000.md": "b93e12b1815a9371d8d723c0f29afc73b183ac8af091a14b45f712251ebdf95f",
    "examples/cart.wsp": "ca7e7e2c807909b19cb6a57e026cd60fb24151a9a6a278c89dbdcd4243f93e1c",
    "history/WS-000/0.1/WS-000.md": "8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd",
    "history/WS-000/0.1/evidence.md": "ff47ffc7313fee0b1d62277d4f8562ce79080f49280c1cbf7ca3564a56159f28",
    "history/WS-000/0.1/matrix.md": "7ae87f9012bace5996ad99a1617a69f8fdf69ce22a503b51f48fcc53c33d4d1b",
    "history/WS-000/0.1/sources.md": "da9a6a7fe07964c92cfda0beed9f118e8d891e80c72f9d78b9ebb3af02996e4f",
    "history/WS-000/0.2/WS-000.md": "531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a",
    "history/WS-000/0.2/evidence.md": "a26836f6d2daad44f8c87e0ce2d23d91e95b7ba5b343f0f6c57c82ebef28223c",
    "history/WS-000/0.2/matrix.md": "1e202d78fb4de0568881408738656cfc59e140e0c1dd1eedf8c734568e365d05",
    "history/WS-000/0.2/sources.md": "89e1b951c331725cc70cc3fbd0d07577ac51f9832cfb2f8b2230fd24de5c0e30",
    "models/sysml/drafting_requirements.sysml": "f8b4f5fbaba083a7251e91a4c1d83d77889475db8b2f6ef88ae519ac0b00bcb9",
    "models/sysml/drafting_verification.sysml": "75d50f9a950803c008d1f97c28b9037bb88113fe3be1a4bcaaec25720984f19e",
    "models/sysml/warspite_requirements.sysml": "13c45a1ba2ab704edb931e0102aa5b5d2e39eb55239a366f5ac542a123d46921",
    "models/sysml/warspite_verification.sysml": "d7e0a46a8b79871568412bfd520ae834be820a32ce3603fbfa584b4f0b9698a8",
    "src/compiler/main.cpp": "38a94495a3170d797cab728d10eb8cff0739832b5efa2ee2459df0f2b56449d3",
    "test_foundations.py": "bcb0bdbc74ff3e56107475e9eb6ea7ed70ddd98c4f097440f77c70346b3735e0",
    "test_warspite.py": "3c0d631e454d12445f74d3acdf4037cfdf0ca0393306a411b1be882fbf3f6623",
    "test_ws000.py": "521f2eed747a446fbc760d599427ca76c313855643e94afbee5c39d785f0e58c",
    "vanguard.toml": "85f417a6e672397c07ecf637602ceedb313e3cd169385573c6ba365b6c8d66e1",
    "verification/WS-000-review.md": "75c6f98afbf327804c616addb70ff49eb39222db0415aa46e0ef9f14e9b1da73",
    "verification/WS-000.md": "ade8849e2bffbf369616d9250b7fa26def744b23ad60931910f7bce53a930e43",
    "verification/driver.py": "cc980eb531e6d1457f88e6cbe8a13d44ac0f26fe9ed6806598fa605226ffa90e",
    "verification/inventory.toml": "e0be279739344a26baf2e87c6792d45c3d6ed0613eb213891cd7959673d85eef",
    "verification/obligation.py": "078e1cd243bbcccc9a826a5784f6992462a62ac12980296ac2e6799a2755f478",
    "verification/record.py": "96bd40a80d561f6278725c579e5950bb93f64d5b427f299956f03e840bd3096e",
    "verification/smt/authority.py": "5e1f6f7959c4fbabb1b4042f4b7e79642ca8f4de1c6c0fec9649ac9d9650c0b2",
    "verification/smt/budget.py": "68d0d4ed771798e9bc090b580642076850f7454650b13ecab4f5fb8344393b92",
    "verification/smt/determinism.py": "726a2c90b317d52e05480a1c9c93d31139791bae51ae0a63be10e1ae7f4b986d",
    "verification/smt/integer_range.py": "af5cc1131979598f324653402415c902f0cc30d70f635207584a38e23097c9c1",
    "verification/smt/memory.py": "93b28cde7ea0fad986206cb247ce95694befcc16cac812761df16812d31541e0",
    "verification/smt/ws000.py": "58fbd8fdb84e59586fd2b89275745d470a4102d63a112f2f65b91253e6207cb0",
    "verification/standard.py": "b369eec764c8d0f288b32af910fa8de1c54947f3806fc41943190797d31ea5e8",
    "verification/test_standard.py": "92bd0d7197ba50cf2e69946c1334fa18908d0cf93208f4983773a3e3b97ecb35",
    "verification/toolchain.lock": "2478377a2e54ebedd47a6c139b1d9c247e95cfb0729eecac946086a988774e74",
    "verification/ws000-register.json": "b4aafd8cc204ed4c07890c64b3d50ae523e7464be21168b2b0993bd80e78f519",
    "verification/ws000.py": "b5338b371e2a6d5134f6201fcac835bcae9a9a0aa0c8823bdddfa0e06771a178",
    "verify.sh": "e5168e4fe31be81e43c095cc1602de7267b0909bbf057f28475e3933c90676ae"
  },
  "issue": "0.3",
  "results": {
    "cases": [
      {
        "flags": [
          false,
          false,
          false
        ],
        "result": 4
      },
      {
        "flags": [
          false,
          false,
          true
        ],
        "result": 3
      },
      {
        "flags": [
          false,
          true,
          false
        ],
        "result": 2
      },
      {
        "flags": [
          false,
          true,
          true
        ],
        "result": 2
      },
      {
        "flags": [
          true,
          false,
          false
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          false,
          true
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          true,
          false
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          true,
          true
        ],
        "result": 1
      }
    ],
    "proofs": {
      "REQ-WS-000-002": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "count": "a",
          "owner": "c",
          "previous_owner": "b",
          "retired": "p"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "count": 1,
              "owner": 3,
              "previous_owner": 3,
              "retired": false
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "count": 2,
              "owner": 3,
              "previous_owner": 3,
              "retired": false
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "count": 1,
              "owner": 4,
              "previous_owner": 3,
              "retired": false
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "count": 1,
              "owner": 3,
              "previous_owner": 3,
              "retired": true
            }
          }
        ],
        "branches": {
          "retired=False": {
            "p": "False"
          },
          "retired=True": {
            "p": "True"
          }
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "p": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "identifier",
        "removed": "retired == False",
        "section": 2,
        "test": "test_identifier",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "p": "False"
        }
      },
      "REQ-WS-000-003": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "duties": "d",
          "mandatory": "b",
          "other": "c",
          "sentences": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "duties": 1,
              "mandatory": 1,
              "other": 0,
              "sentences": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "duties": 2,
              "mandatory": 1,
              "other": 0,
              "sentences": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "0",
          "d": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "obligation",
        "removed": "duties == 1",
        "section": 3,
        "test": "test_obligation",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0",
          "d": "1"
        }
      },
      "REQ-WS-000-004": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "essential": "p",
          "excluded": "b",
          "reasons": "c",
          "specified": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "essential": false,
              "excluded": 0,
              "reasons": 0,
              "specified": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "essential": false,
              "excluded": 0,
              "reasons": 0,
              "specified": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "essential": false,
              "excluded": 1,
              "reasons": 1,
              "specified": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "essential": true,
              "excluded": 1,
              "reasons": 1,
              "specified": 0
            }
          },
          {
            "actual": true,
            "expected": true,
            "input": {
              "essential": false,
              "excluded": 1,
              "reasons": 1,
              "specified": 0
            }
          }
        ],
        "branches": {
          "essential=False": {
            "a": "0",
            "b": "1",
            "c": "1",
            "p": "False"
          },
          "essential=True": {
            "a": "1",
            "b": "0",
            "c": "0",
            "p": "True"
          }
        },
        "counterexample": {
          "a": "1",
          "b": "0",
          "c": "2",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "complete",
        "removed": "reasons == excluded",
        "section": 4,
        "test": "test_complete",
        "valid": {
          "a": "1",
          "b": "0",
          "c": "0",
          "p": "False"
        }
      },
      "REQ-WS-000-005": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "instruction": "p",
          "sentences": "b",
          "words": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "instruction": true,
              "sentences": 1,
              "words": 1
            }
          },
          {
            "actual": true,
            "expected": true,
            "input": {
              "instruction": true,
              "sentences": 6,
              "words": 20
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "instruction": true,
              "sentences": 6,
              "words": 21
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "instruction": true,
              "sentences": 7,
              "words": 20
            }
          },
          {
            "actual": true,
            "expected": true,
            "input": {
              "instruction": false,
              "sentences": 6,
              "words": 25
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "instruction": false,
              "sentences": 6,
              "words": 26
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "instruction": false,
              "sentences": 7,
              "words": 25
            }
          }
        ],
        "branches": {
          "instruction=False": {
            "a": "0",
            "b": "0",
            "p": "False"
          },
          "instruction=True": {
            "a": "1",
            "b": "1",
            "p": "True"
          }
        },
        "counterexample": {
          "a": "21",
          "b": "7",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "writing",
        "removed": "sentences <= 6",
        "section": 5,
        "test": "test_writing",
        "valid": {
          "a": "20",
          "b": "1",
          "p": "True"
        }
      },
      "REQ-WS-000-011": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "current": "b",
          "recorded": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "current": 1,
              "recorded": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "current": 2,
              "recorded": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "current": 0,
              "recorded": 0
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "0",
          "b": "0"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "document",
        "removed": "recorded > 0",
        "section": 1,
        "test": "test_document",
        "valid": {
          "a": "1",
          "b": "1"
        }
      },
      "REQ-WS-000-017": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "owner": "b",
          "proof_owner": "c",
          "test_owner": "d",
          "traces": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "owner": 4,
              "proof_owner": 4,
              "test_owner": 4,
              "traces": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "owner": 4,
              "proof_owner": 10,
              "test_owner": 4,
              "traces": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "owner": 4,
              "proof_owner": 4,
              "test_owner": 10,
              "traces": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "evidence",
        "removed": "test_owner == owner",
        "section": 7,
        "test": "test_evidence",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1"
        }
      },
      "REQ-WS-000-018": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "counterexample": "a",
          "fault": "c",
          "witness": "b"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": null,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": 0,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": 1,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": null
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": -1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": null,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": 0,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "counterexample": -1,
              "fault": -1,
              "witness": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "-1",
          "b": "1",
          "c": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "proof",
        "removed": "fault == 1",
        "section": 8,
        "test": "test_proof",
        "valid": {
          "a": "-1",
          "b": "1",
          "c": "1"
        }
      },
      "REQ-WS-000-019": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "expected": "b",
          "extra": "d",
          "missing": "c",
          "previous": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "expected": 1,
              "extra": 0,
              "missing": 0,
              "previous": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 2,
              "extra": 0,
              "missing": 0,
              "previous": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 1,
              "extra": 0,
              "missing": 1,
              "previous": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "change",
        "removed": "extra == 0",
        "section": 9,
        "test": "test_change",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "0"
        }
      },
      "REQ-WS-000-020": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "defects": "g",
          "language_report": "d",
          "language_text": "c",
          "passed": "p",
          "report": "b",
          "tech_report": "f",
          "tech_text": "e",
          "text": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 3
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 3,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 3,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 3,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 3,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 3,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 3,
              "language_report": 2,
              "language_text": 1,
              "passed": true,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "defects": 0,
              "language_report": 2,
              "language_text": 1,
              "passed": false,
              "report": 2,
              "tech_report": 2,
              "tech_text": 1,
              "text": 1
            }
          }
        ],
        "branches": {
          "passed=False": {
            "p": "False"
          },
          "passed=True": {
            "a": "1",
            "b": "1",
            "c": "2",
            "d": "2",
            "e": "0",
            "f": "0",
            "g": "0",
            "p": "True"
          }
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "1",
          "p": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "release",
        "removed": "defects == 0",
        "section": 10,
        "test": "test_release",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      },
      "REQ-WS-000-021": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "differences": "c",
          "model_count": "b",
          "source_count": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "differences": 0,
              "model_count": 1,
              "source_count": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "differences": 0,
              "model_count": 1,
              "source_count": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "differences": 0,
              "model_count": 2,
              "source_count": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "differences": 1,
              "model_count": 1,
              "source_count": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "matching",
        "removed": "differences == 0",
        "section": 6,
        "test": "test_matching",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-022": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "breaking": "p",
          "major": "a",
          "minor": "b",
          "next_major": "c",
          "next_minor": "d"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "breaking": false,
              "major": 0,
              "minor": 2,
              "next_major": 0,
              "next_minor": 3
            }
          },
          {
            "actual": true,
            "expected": true,
            "input": {
              "breaking": true,
              "major": 1,
              "minor": 1,
              "next_major": 2,
              "next_minor": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "breaking": true,
              "major": 1,
              "minor": 2,
              "next_major": 1,
              "next_minor": 3
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "breaking": true,
              "major": 1,
              "minor": 2,
              "next_major": 2,
              "next_minor": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "breaking": false,
              "major": 1,
              "minor": 2,
              "next_major": 1,
              "next_minor": 2
            }
          }
        ],
        "branches": {
          "breaking=False": {
            "a": "0",
            "b": "0",
            "c": "0",
            "d": "1",
            "p": "False"
          },
          "breaking=True": {
            "a": "0",
            "c": "1",
            "d": "0",
            "p": "True"
          }
        },
        "counterexample": {
          "a": "-1",
          "b": "0",
          "c": "-1",
          "d": "1",
          "p": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "version",
        "removed": "major >= 0",
        "section": 11,
        "test": "test_version",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0",
          "d": "1",
          "p": "False"
        }
      },
      "REQ-WS-000-023": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "cases": "a",
          "results": "b"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "cases": 1,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "cases": 0,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "cases": 2,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "cases": 1,
              "results": 2
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "2",
          "b": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "partition",
        "removed": "cases == 1",
        "section": 12,
        "test": "test_partition",
        "valid": {
          "a": "1",
          "b": "1"
        }
      },
      "REQ-WS-000-024": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "expected": "a",
          "failures": "c",
          "observed": "b"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "expected": 2,
              "failures": 0,
              "observed": 2
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 2,
              "failures": 0,
              "observed": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 2,
              "failures": 1,
              "observed": 2
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "executed",
        "removed": "failures == 0",
        "section": 13,
        "test": "test_executed",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-025": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "constants": "c",
          "distinct": "b",
          "parameters": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "constants": 0,
              "distinct": 8,
              "parameters": 8
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "constants": 0,
              "distinct": 7,
              "parameters": 8
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "constants": 1,
              "distinct": 8,
              "parameters": 8
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "domain",
        "removed": "constants == 0",
        "section": 14,
        "test": "test_domain",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-026": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "accepted": "p",
          "editor": "a",
          "language": "b",
          "technical": "c"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "accepted": true,
              "editor": 1,
              "language": 2,
              "technical": 3
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "accepted": true,
              "editor": 1,
              "language": 2,
              "technical": 2
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "accepted": false,
              "editor": 1,
              "language": 2,
              "technical": 3
            }
          }
        ],
        "branches": {
          "accepted=False": {
            "p": "False"
          },
          "accepted=True": {
            "p": "True"
          }
        },
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1",
          "p": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "appointed",
        "removed": "language != technical",
        "section": 15,
        "test": "test_appointed",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "2",
          "p": "True"
        }
      },
      "REQ-WS-000-027": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "expected": "a",
          "observed": "b",
          "wrong": "c"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "input": {
              "expected": 9,
              "observed": 9,
              "wrong": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 9,
              "observed": 8,
              "wrong": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "input": {
              "expected": 9,
              "observed": 9,
              "wrong": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "1",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "stages",
        "removed": "wrong == 0",
        "section": 16,
        "test": "test_stages",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      }
    },
    "regressions": 34,
    "release_faults": [
      {
        "failed": "a > 0",
        "input": {
          "a": "0",
          "b": "1",
          "c": "0",
          "d": "1",
          "e": "0",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "b > 0",
        "input": {
          "a": "1",
          "b": "0",
          "c": "1",
          "d": "0",
          "e": "1",
          "f": "0",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "c == a",
        "input": {
          "a": "1",
          "b": "1",
          "c": "2",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "d == b",
        "input": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "2",
          "e": "1",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "e == a",
        "input": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "2",
          "f": "1",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "f == b",
        "input": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "2",
          "g": "0",
          "p": "True"
        }
      },
      {
        "failed": "g == 0",
        "input": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "1",
          "p": "True"
        }
      },
      {
        "failed": "p",
        "input": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "1",
          "e": "1",
          "f": "1",
          "g": "0",
          "p": "False"
        }
      }
    ],
    "run": "bc8aac7533c24c11bb686907594a58b5"
  },
  "run": "bc8aac7533c24c11bb686907594a58b5",
  "stages": [
    {
      "command": [
        "/home/jon/.venv/bin/python3",
        "-m",
        "verification.standard",
        "--check"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "86ab1473c398c2bf0f727c9e809694f2bbe8c7b0d724fb479a311b91c3b86fad",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "standard",
      "status": 0
    },
    {
      "command": [
        "/home/jon/.venv/bin/python3",
        "../Vanguard/vanguard.py",
        "ste100",
        "."
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "a6c7c1bd97bf76596f493df33f6e6ae40836c62b780834c67b19af0b5e80cb8c",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "ste100",
      "status": 0
    },
    {
      "command": [
        "/home/jon/.venv/bin/python3",
        "-m",
        "unittest",
        "-v",
        "verification.test_standard"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "b0a301fdf34cf6e62d1268504bd74081f8f5a26d986fcb47bae804fa6c381ead",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "regression",
      "status": 0
    },
    {
      "command": [
        "cmake",
        "-S",
        ".",
        "-B",
        "build",
        "-DWARSPITE_SANITISE=OFF"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "bc08a56f38f154e72b164c61631ac6b25c3158bd8f2f5ebb8e31da07c8bbbc71",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "configure",
      "status": 0
    },
    {
      "binary": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4",
      "command": [
        "cmake",
        "--build",
        "build"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "a877d11ea6fbbef1163704d19a1853002550d90ffded63b5d49c756fffc8f3ea",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "compile",
      "status": 0
    },
    {
      "command": [
        "doxygen",
        "Doxyfile"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "symbols",
      "status": 0
    },
    {
      "command": [
        "/home/jon/.venv/bin/python3",
        "../Vanguard/vanguard.py",
        "sysml-verify",
        ".",
        "build"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "e5fd07a6f756ae22b248b5f46fd86e94067caa4e29820eeeacc7e43c0f9a9b29",
      "proofs": "77f4e53d51fb22c80c6fb8574c28b393bc4786ad136821b1cc7663d956c19e3d",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "sysml-verify",
      "status": 0
    },
    {
      "binary": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4",
      "command": [
        "/home/jon/.venv/bin/python3",
        "-m",
        "verification.standard"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "c0643e2a4b6bd9ed506c524607b614420b39c8b4f77dcd7b9529fcf1fbec94dc",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "conformance",
      "status": 0
    },
    {
      "command": [
        "cmake",
        "-S",
        ".",
        "-B",
        "build/sanitised",
        "-DWARSPITE_SANITISE=ON",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "0eb02f42e2130c162551d71e3b010636948b20e5aeedf26462ccb922005c3593",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "instrument",
      "status": 0
    },
    {
      "binary": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6",
      "command": [
        "cmake",
        "--build",
        "build/sanitised",
        "--clean-first"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "c9f9b2d452f8c5257efeae26a4b92a7516423b061096d8fc34d728befc13cd37",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "rebuild",
      "status": 0
    },
    {
      "binary": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6",
      "command": [
        "/home/jon/.venv/bin/python3",
        "-m",
        "verification.standard"
      ],
      "input": "96adaf776c7c9d476204fde65e0493bbbfa03e1ccb4473d5226b66de007debb8",
      "output": "2049b25d3c315fded78a5f6dbdd209016c9868f6fc34991441528426f3327c6e",
      "run": "bc8aac7533c24c11bb686907594a58b5",
      "stage": "sanitised",
      "status": 0
    }
  ],
  "versions": {
    "build": "clang version 22.1.8 (Fedora 22.1.8-4.fc44)",
    "build/sanitised": "clang version 22.1.8 (Fedora 22.1.8-4.fc44)",
    "cmake": "cmake version 4.3.0",
    "doxygen": "1.16.1",
    "node": "v22.23.4",
    "python": "3.14.11",
    "sysml_validator": "syster 0.5.1-alpha",
    "tlc": "2026.12.16.022133",
    "vanguard": "6e840f32b94616c6c344ba48cb434c0f3f8222c8377d24ad50bb9954a7d1b301",
    "z3": "4.13.4"
  }
}
~~~~~~~~

## build/verification/ws000-proofs.json

`4ffc506bf5c6c4092c9f1e10747800b83851c5bf10a2ad2791cea26fb1758129`

~~~~~~~~
{
  "proofs": {
    "REQ-WS-000-011": {
      "section": 1,
      "function": "document",
      "test": "test_document",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "1",
        "a": "1"
      },
      "branches": {},
      "arguments": {
        "recorded": "a",
        "current": "b"
      },
      "removed": "recorded > 0",
      "counterexample": {
        "b": "0",
        "a": "0"
      },
      "assertions": [
        {
          "input": {
            "recorded": 1,
            "current": 1
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "recorded": 1,
            "current": 2
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "recorded": 0,
            "current": 0
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-002": {
      "section": 2,
      "function": "identifier",
      "test": "test_identifier",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "c": "1",
        "b": "1",
        "a": "1",
        "p": "False"
      },
      "branches": {
        "retired=False": {
          "p": "False"
        },
        "retired=True": {
          "p": "True"
        }
      },
      "arguments": {
        "count": "a",
        "previous_owner": "b",
        "owner": "c",
        "retired": "p"
      },
      "removed": "retired == False",
      "counterexample": {
        "c": "1",
        "b": "1",
        "a": "1",
        "p": "True"
      },
      "assertions": [
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "count": 2,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 4,
            "retired": false
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": true
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-003": {
      "section": 3,
      "function": "obligation",
      "test": "test_obligation",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1",
        "c": "0",
        "d": "1"
      },
      "branches": {},
      "arguments": {
        "sentences": "a",
        "mandatory": "b",
        "other": "c",
        "duties": "d"
      },
      "removed": "duties == 1",
      "counterexample": {
        "d": "2",
        "a": "1",
        "b": "1",
        "c": "0"
      },
      "assertions": [
        {
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 1
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 2
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-004": {
      "section": 4,
      "function": "complete",
      "test": "test_complete",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "p": "False",
        "c": "0",
        "a": "1",
        "b": "0"
      },
      "branches": {
        "essential=False": {
          "a": "0",
          "c": "1",
          "b": "1",
          "p": "False"
        },
        "essential=True": {
          "c": "0",
          "b": "0",
          "a": "1",
          "p": "True"
        }
      },
      "arguments": {
        "specified": "a",
        "excluded": "b",
        "reasons": "c",
        "essential": "p"
      },
      "removed": "reasons == excluded",
      "counterexample": {
        "p": "False",
        "b": "0",
        "c": "2",
        "a": "1"
      },
      "assertions": [
        {
          "input": {
            "specified": 1,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "specified": 0,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "specified": 1,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "actual": true,
          "expected": true
        }
      ]
    },
    "REQ-WS-000-005": {
      "section": 5,
      "function": "writing",
      "test": "test_writing",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "p": "True",
        "b": "1",
        "a": "20"
      },
      "branches": {
        "instruction=False": {
          "b": "0",
          "a": "0",
          "p": "False"
        },
        "instruction=True": {
          "b": "1",
          "a": "1",
          "p": "True"
        }
      },
      "arguments": {
        "instruction": "p",
        "words": "a",
        "sentences": "b"
      },
      "removed": "sentences <= 6",
      "counterexample": {
        "p": "False",
        "b": "7",
        "a": "21"
      },
      "assertions": [
        {
          "input": {
            "instruction": true,
            "words": 1,
            "sentences": 1
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 6
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "instruction": true,
            "words": 21,
            "sentences": 6
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 7
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 6
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "instruction": false,
            "words": 26,
            "sentences": 6
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 7
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-021": {
      "section": 6,
      "function": "matching",
      "test": "test_matching",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "source_count": "a",
        "model_count": "b",
        "differences": "c"
      },
      "removed": "differences == 0",
      "counterexample": {
        "c": "1",
        "a": "1",
        "b": "1"
      },
      "assertions": [
        {
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 0
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "source_count": 0,
            "model_count": 1,
            "differences": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "source_count": 1,
            "model_count": 2,
            "differences": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 1
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-017": {
      "section": 7,
      "function": "evidence",
      "test": "test_evidence",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "d": "1",
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "branches": {},
      "arguments": {
        "traces": "a",
        "owner": "b",
        "proof_owner": "c",
        "test_owner": "d"
      },
      "removed": "test_owner == owner",
      "counterexample": {
        "b": "1",
        "d": "2",
        "a": "1",
        "c": "1"
      },
      "assertions": [
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 4
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 10,
            "test_owner": 4
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 10
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-018": {
      "section": 8,
      "function": "proof",
      "test": "test_proof",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "-1",
        "b": "1",
        "c": "1"
      },
      "branches": {},
      "arguments": {
        "counterexample": "a",
        "witness": "b",
        "fault": "c"
      },
      "removed": "fault == 1",
      "counterexample": {
        "c": "2",
        "a": "-1",
        "b": "1"
      },
      "assertions": [
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 1
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "counterexample": null,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": 0,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": 1,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": null,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 0,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": -1,
            "fault": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": null
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": -1
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-019": {
      "section": 9,
      "function": "change",
      "test": "test_change",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "0",
        "a": "0",
        "c": "0",
        "d": "0"
      },
      "branches": {},
      "arguments": {
        "previous": "a",
        "expected": "b",
        "missing": "c",
        "extra": "d"
      },
      "removed": "extra == 0",
      "counterexample": {
        "d": "1",
        "b": "0",
        "a": "0",
        "c": "0"
      },
      "assertions": [
        {
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 0,
            "extra": 0
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "previous": 1,
            "expected": 2,
            "missing": 0,
            "extra": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 1,
            "extra": 0
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-020": {
      "section": 10,
      "function": "release",
      "test": "test_release",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "e": "1",
        "f": "1",
        "a": "1",
        "c": "1",
        "p": "True",
        "g": "0",
        "b": "1",
        "d": "1"
      },
      "branches": {
        "passed=False": {
          "p": "False"
        },
        "passed=True": {
          "d": "2",
          "g": "0",
          "e": "0",
          "c": "2",
          "f": "0",
          "b": "1",
          "a": "1",
          "p": "True"
        }
      },
      "arguments": {
        "text": "a",
        "report": "b",
        "language_text": "c",
        "language_report": "d",
        "tech_text": "e",
        "tech_report": "f",
        "defects": "g",
        "passed": "p"
      },
      "removed": "defects == 0",
      "counterexample": {
        "g": "1",
        "d": "1",
        "c": "1",
        "a": "1",
        "e": "1",
        "f": "1",
        "p": "True",
        "b": "1"
      },
      "assertions": [
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "text": 3,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 3,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 3,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 3,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 3,
            "tech_report": 2,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 3,
            "defects": 0,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 3,
            "passed": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "text": 1,
            "report": 2,
            "language_text": 1,
            "language_report": 2,
            "tech_text": 1,
            "tech_report": 2,
            "defects": 0,
            "passed": false
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-022": {
      "section": 11,
      "function": "version",
      "test": "test_version",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "d": "1",
        "p": "False",
        "a": "0",
        "c": "0",
        "b": "0"
      },
      "branches": {
        "breaking=False": {
          "c": "0",
          "d": "1",
          "b": "0",
          "a": "0",
          "p": "False"
        },
        "breaking=True": {
          "d": "0",
          "c": "1",
          "a": "0",
          "p": "True"
        }
      },
      "arguments": {
        "major": "a",
        "minor": "b",
        "next_major": "c",
        "next_minor": "d",
        "breaking": "p"
      },
      "removed": "major >= 0",
      "counterexample": {
        "d": "1",
        "p": "False",
        "a": "-1",
        "c": "-1",
        "b": "0"
      },
      "assertions": [
        {
          "input": {
            "major": 0,
            "minor": 2,
            "next_major": 0,
            "next_minor": 3,
            "breaking": false
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "major": 1,
            "minor": 1,
            "next_major": 2,
            "next_minor": 0,
            "breaking": true
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 3,
            "breaking": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 2,
            "next_minor": 1,
            "breaking": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 2,
            "breaking": false
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-023": {
      "section": 12,
      "function": "partition",
      "test": "test_partition",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1"
      },
      "branches": {},
      "arguments": {
        "cases": "a",
        "results": "b"
      },
      "removed": "cases == 1",
      "counterexample": {
        "a": "2",
        "b": "1"
      },
      "assertions": [
        {
          "input": {
            "cases": 1,
            "results": 1
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "cases": 0,
            "results": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "cases": 2,
            "results": 1
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "cases": 1,
            "results": 2
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-024": {
      "section": 13,
      "function": "executed",
      "test": "test_executed",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "1",
        "a": "1",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "expected": "a",
        "observed": "b",
        "failures": "c"
      },
      "removed": "failures == 0",
      "counterexample": {
        "c": "1",
        "b": "1",
        "a": "1"
      },
      "assertions": [
        {
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 0
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "expected": 2,
            "observed": 0,
            "failures": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 1
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-025": {
      "section": 14,
      "function": "domain",
      "test": "test_domain",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "1",
        "a": "1",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "parameters": "a",
        "distinct": "b",
        "constants": "c"
      },
      "removed": "constants == 0",
      "counterexample": {
        "c": "1",
        "b": "1",
        "a": "1"
      },
      "assertions": [
        {
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 0
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "parameters": 8,
            "distinct": 7,
            "constants": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 1
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-026": {
      "section": 15,
      "function": "appointed",
      "test": "test_appointed",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "a": "1",
        "b": "1",
        "c": "2",
        "p": "True"
      },
      "branches": {
        "accepted=False": {
          "p": "False"
        },
        "accepted=True": {
          "p": "True"
        }
      },
      "arguments": {
        "editor": "a",
        "language": "b",
        "technical": "c",
        "accepted": "p"
      },
      "removed": "language != technical",
      "counterexample": {
        "c": "1",
        "a": "1",
        "b": "1",
        "p": "True"
      },
      "assertions": [
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": true
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 2,
            "accepted": true
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": false
          },
          "actual": false,
          "expected": false
        }
      ]
    },
    "REQ-WS-000-027": {
      "section": 16,
      "function": "stages",
      "test": "test_stages",
      "expected": [
        -1,
        1,
        1
      ],
      "actual": [
        -1,
        1,
        1
      ],
      "valid": {
        "b": "1",
        "a": "1",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "expected": "a",
        "observed": "b",
        "wrong": "c"
      },
      "removed": "wrong == 0",
      "counterexample": {
        "c": "1",
        "b": "1",
        "a": "1"
      },
      "assertions": [
        {
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 0
          },
          "actual": true,
          "expected": true
        },
        {
          "input": {
            "expected": 9,
            "observed": 8,
            "wrong": 0
          },
          "actual": false,
          "expected": false
        },
        {
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 1
          },
          "actual": false,
          "expected": false
        }
      ]
    }
  },
  "regressions": 34,
  "run": "bc8aac7533c24c11bb686907594a58b5",
  "release_faults": [
    {
      "failed": "a > 0",
      "input": {
        "f": "1",
        "e": "0",
        "a": "0",
        "c": "0",
        "p": "True",
        "g": "0",
        "d": "1",
        "b": "1"
      }
    },
    {
      "failed": "b > 0",
      "input": {
        "e": "1",
        "f": "0",
        "a": "1",
        "c": "1",
        "p": "True",
        "g": "0",
        "d": "0",
        "b": "0"
      }
    },
    {
      "failed": "c == a",
      "input": {
        "f": "1",
        "c": "2",
        "a": "1",
        "e": "1",
        "b": "1",
        "p": "True",
        "g": "0",
        "d": "1"
      }
    },
    {
      "failed": "d == b",
      "input": {
        "d": "2",
        "e": "1",
        "b": "1",
        "a": "1",
        "c": "1",
        "f": "1",
        "p": "True",
        "g": "0"
      }
    },
    {
      "failed": "e == a",
      "input": {
        "f": "1",
        "e": "2",
        "a": "1",
        "b": "1",
        "c": "1",
        "p": "True",
        "g": "0",
        "d": "1"
      }
    },
    {
      "failed": "f == b",
      "input": {
        "e": "1",
        "f": "2",
        "b": "1",
        "a": "1",
        "c": "1",
        "p": "True",
        "g": "0",
        "d": "1"
      }
    },
    {
      "failed": "g == 0",
      "input": {
        "f": "1",
        "e": "1",
        "g": "1",
        "a": "1",
        "c": "1",
        "p": "True",
        "d": "1",
        "b": "1"
      }
    },
    {
      "failed": "p",
      "input": {
        "f": "1",
        "e": "1",
        "a": "1",
        "c": "1",
        "p": "False",
        "g": "0",
        "d": "1",
        "b": "1"
      }
    }
  ],
  "cases": [
    {
      "flags": [
        false,
        false,
        false
      ],
      "result": 4
    },
    {
      "flags": [
        false,
        false,
        true
      ],
      "result": 3
    },
    {
      "flags": [
        false,
        true,
        false
      ],
      "result": 2
    },
    {
      "flags": [
        false,
        true,
        true
      ],
      "result": 2
    },
    {
      "flags": [
        true,
        false,
        false
      ],
      "result": 1
    },
    {
      "flags": [
        true,
        false,
        true
      ],
      "result": 1
    },
    {
      "flags": [
        true,
        true,
        false
      ],
      "result": 1
    },
    {
      "flags": [
        true,
        true,
        true
      ],
      "result": 1
    }
  ]
}
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/compile.log

`a877d11ea6fbbef1163704d19a1853002550d90ffded63b5d49c756fffc8f3ea`

~~~~~~~~
[100%] Built target warspite
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/configure.log

`bc08a56f38f154e72b164c61631ac6b25c3158bd8f2f5ebb8e31da07c8bbbc71`

~~~~~~~~
-- Configuring done (0.0s)
-- Generating done (0.0s)
-- Build files have been written to: /home/jon/Documents/Code/JNUKAi/Warspite/build
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/conformance.log

`c0643e2a4b6bd9ed506c524607b614420b39c8b4f77dcd7b9529fcf1fbec94dc`

~~~~~~~~
test_appointed (test_ws000.Rules.test_appointed)
REQ-WS-000-026 ... ok
test_appointments_and_closure (test_ws000.Rules.test_appointments_and_closure)
REQ-WS-000-026 ... ok
test_change (test_ws000.Rules.test_change)
REQ-WS-000-019 ... ok
test_compatibility (test_ws000.Rules.test_compatibility)
REQ-WS-000-019 ... ok
test_complete (test_ws000.Rules.test_complete)
REQ-WS-000-004 ... ok
test_conflicting_link (test_ws000.Rules.test_conflicting_link)
REQ-WS-000-021 ... ok
test_coverage_keys (test_ws000.Rules.test_coverage_keys)
REQ-WS-000-004 ... ok
test_document (test_ws000.Rules.test_document)
REQ-WS-000-011 ... ok
test_domain (test_ws000.Rules.test_domain)
REQ-WS-000-025 ... ok
test_evidence (test_ws000.Rules.test_evidence)
REQ-WS-000-017 ... ok
test_executed (test_ws000.Rules.test_executed)
REQ-WS-000-024 ... ok
test_history (test_ws000.Rules.test_history)
REQ-WS-000-019 ... ok
test_identifier (test_ws000.Rules.test_identifier)
REQ-WS-000-002 ... ok
test_inspect (test_ws000.Rules.test_inspect)
REQ-WS-000-005 ... ok
test_instruction (test_ws000.Rules.test_instruction)
REQ-WS-000-005 ... ok
test_matching (test_ws000.Rules.test_matching)
REQ-WS-000-021 ... ok
test_no_detached_finalisation (test_ws000.Rules.test_no_detached_finalisation)
REQ-WS-000-027 ... ok
test_obligation (test_ws000.Rules.test_obligation)
REQ-WS-000-003 ... ok
test_owner_policy (test_ws000.Rules.test_owner_policy)
REQ-WS-000-002 ... ok
test_partition (test_ws000.Rules.test_partition)
REQ-WS-000-023 ... ok
test_permission (test_ws000.Rules.test_permission)
REQ-WS-000-020 ... ok
test_proof (test_ws000.Rules.test_proof)
REQ-WS-000-018 ... ok
test_reference_pair (test_ws000.Rules.test_reference_pair)
REQ-WS-000-021 ... ok
test_release (test_ws000.Rules.test_release)
REQ-WS-000-020 ... ok
test_release_priority (test_ws000.Rules.test_release_priority)
REQ-WS-000-023 ... ok
test_review_files (test_ws000.Rules.test_review_files)
REQ-WS-000-020 ... ok
test_review_inputs (test_ws000.Rules.test_review_inputs)
REQ-WS-000-020 ... ok
test_sign (test_ws000.Rules.test_sign)
REQ-WS-000-003 ... ok
test_stages (test_ws000.Rules.test_stages)
REQ-WS-000-027 ... ok
test_stale_decision (test_ws000.Rules.test_stale_decision)
REQ-WS-000-020 ... ok
test_uncontrolled_bold (test_ws000.Rules.test_uncontrolled_bold)
REQ-WS-000-003 ... ok
test_version (test_ws000.Rules.test_version)
REQ-WS-000-022 ... ok
test_writing (test_ws000.Rules.test_writing)
REQ-WS-000-005 ... ok
test_wrong_test_owner (test_ws000.Rules.test_wrong_test_owner)
REQ-WS-000-017 ... ok
test_depth_boundary (test_warspite.Tests.test_depth_boundary)
REQ-WS-013 ... ok
test_grammar (test_warspite.Tests.test_grammar)
REQ-WS-012 ... ok
test_interface (test_warspite.Tests.test_interface)
REQ-WS-014 ... ok
test_module (test_warspite.Tests.test_module)
REQ-WS-005 REQ-WS-006 REQ-WS-007 ... ok
test_rejections (test_warspite.Tests.test_rejections)
REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004 ... ok
test_source_limits (test_warspite.Tests.test_source_limits)
REQ-WS-001 REQ-WS-013 ... ok
test_authority (test_foundations.Foundations.test_authority)
REQ-WS-011 ... ok
test_budget (test_foundations.Foundations.test_budget)
REQ-WS-008 ... ok
test_repeatability (test_foundations.Foundations.test_repeatability)
REQ-WS-010 ... ok
test_storage (test_foundations.Foundations.test_storage)
REQ-WS-009 ... ok

----------------------------------------------------------------------
Ran 44 tests in 1.114s

OK
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/instrument.log

`0eb02f42e2130c162551d71e3b010636948b20e5aeedf26462ccb922005c3593`

~~~~~~~~
-- Configuring done (0.0s)
-- Generating done (0.0s)
-- Build files have been written to: /home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/rebuild.log

`c9f9b2d452f8c5257efeae26a4b92a7516423b061096d8fc34d728befc13cd37`

~~~~~~~~
[ 50%] Building CXX object CMakeFiles/warspite.dir/src/compiler/main.cpp.o
[100%] Linking CXX executable warspite
[100%] Built target warspite
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/regression.log

`b0a301fdf34cf6e62d1268504bd74081f8f5a26d986fcb47bae804fa6c381ead`

~~~~~~~~
test_draft_cannot_claim_release (verification.test_standard.EvidenceTests.test_draft_cannot_claim_release) ... ok
test_duplicate_drafting_id (verification.test_standard.EvidenceTests.test_duplicate_drafting_id) ... ok
test_invalid_reference (verification.test_standard.EvidenceTests.test_invalid_reference) ... ok
test_missing_decision_proof (verification.test_standard.EvidenceTests.test_missing_decision_proof) ... ok
test_requirement_wording (verification.test_standard.EvidenceTests.test_requirement_wording) ... ok
test_uncovered_clause (verification.test_standard.EvidenceTests.test_uncovered_clause) ... ok
test_untraced_header (verification.test_standard.EvidenceTests.test_untraced_header) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.253s

OK
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/sanitised.log

`2049b25d3c315fded78a5f6dbdd209016c9868f6fc34991441528426f3327c6e`

~~~~~~~~
test_appointed (test_ws000.Rules.test_appointed)
REQ-WS-000-026 ... ok
test_appointments_and_closure (test_ws000.Rules.test_appointments_and_closure)
REQ-WS-000-026 ... ok
test_change (test_ws000.Rules.test_change)
REQ-WS-000-019 ... ok
test_compatibility (test_ws000.Rules.test_compatibility)
REQ-WS-000-019 ... ok
test_complete (test_ws000.Rules.test_complete)
REQ-WS-000-004 ... ok
test_conflicting_link (test_ws000.Rules.test_conflicting_link)
REQ-WS-000-021 ... ok
test_coverage_keys (test_ws000.Rules.test_coverage_keys)
REQ-WS-000-004 ... ok
test_document (test_ws000.Rules.test_document)
REQ-WS-000-011 ... ok
test_domain (test_ws000.Rules.test_domain)
REQ-WS-000-025 ... ok
test_evidence (test_ws000.Rules.test_evidence)
REQ-WS-000-017 ... ok
test_executed (test_ws000.Rules.test_executed)
REQ-WS-000-024 ... ok
test_history (test_ws000.Rules.test_history)
REQ-WS-000-019 ... ok
test_identifier (test_ws000.Rules.test_identifier)
REQ-WS-000-002 ... ok
test_inspect (test_ws000.Rules.test_inspect)
REQ-WS-000-005 ... ok
test_instruction (test_ws000.Rules.test_instruction)
REQ-WS-000-005 ... ok
test_matching (test_ws000.Rules.test_matching)
REQ-WS-000-021 ... ok
test_no_detached_finalisation (test_ws000.Rules.test_no_detached_finalisation)
REQ-WS-000-027 ... ok
test_obligation (test_ws000.Rules.test_obligation)
REQ-WS-000-003 ... ok
test_owner_policy (test_ws000.Rules.test_owner_policy)
REQ-WS-000-002 ... ok
test_partition (test_ws000.Rules.test_partition)
REQ-WS-000-023 ... ok
test_permission (test_ws000.Rules.test_permission)
REQ-WS-000-020 ... ok
test_proof (test_ws000.Rules.test_proof)
REQ-WS-000-018 ... ok
test_reference_pair (test_ws000.Rules.test_reference_pair)
REQ-WS-000-021 ... ok
test_release (test_ws000.Rules.test_release)
REQ-WS-000-020 ... ok
test_release_priority (test_ws000.Rules.test_release_priority)
REQ-WS-000-023 ... ok
test_review_files (test_ws000.Rules.test_review_files)
REQ-WS-000-020 ... ok
test_review_inputs (test_ws000.Rules.test_review_inputs)
REQ-WS-000-020 ... ok
test_sign (test_ws000.Rules.test_sign)
REQ-WS-000-003 ... ok
test_stages (test_ws000.Rules.test_stages)
REQ-WS-000-027 ... ok
test_stale_decision (test_ws000.Rules.test_stale_decision)
REQ-WS-000-020 ... ok
test_uncontrolled_bold (test_ws000.Rules.test_uncontrolled_bold)
REQ-WS-000-003 ... ok
test_version (test_ws000.Rules.test_version)
REQ-WS-000-022 ... ok
test_writing (test_ws000.Rules.test_writing)
REQ-WS-000-005 ... ok
test_wrong_test_owner (test_ws000.Rules.test_wrong_test_owner)
REQ-WS-000-017 ... ok
test_depth_boundary (test_warspite.Tests.test_depth_boundary)
REQ-WS-013 ... ok
test_grammar (test_warspite.Tests.test_grammar)
REQ-WS-012 ... ok
test_interface (test_warspite.Tests.test_interface)
REQ-WS-014 ... ok
test_module (test_warspite.Tests.test_module)
REQ-WS-005 REQ-WS-006 REQ-WS-007 ... ok
test_rejections (test_warspite.Tests.test_rejections)
REQ-WS-001 REQ-WS-002 REQ-WS-003 REQ-WS-004 ... ok
test_source_limits (test_warspite.Tests.test_source_limits)
REQ-WS-001 REQ-WS-013 ... ok
test_authority (test_foundations.Foundations.test_authority)
REQ-WS-011 ... ok
test_budget (test_foundations.Foundations.test_budget)
REQ-WS-008 ... ok
test_repeatability (test_foundations.Foundations.test_repeatability)
REQ-WS-010 ... ok
test_storage (test_foundations.Foundations.test_storage)
REQ-WS-009 ... ok

----------------------------------------------------------------------
Ran 44 tests in 1.208s

OK
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/standard.log

`86ab1473c398c2bf0f727c9e809694f2bbe8c7b0d724fb479a311b91c3b86fad`

~~~~~~~~
[PASS] Standard references and inventory checked, 44 linked tests
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/ste100.log

`a6c7c1bd97bf76596f493df33f6e6ae40836c62b780834c67b19af0b5e80cb8c`

~~~~~~~~
ASD-STE100 check passed (7 files, 537 sentences checked).
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/symbols.log

`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

~~~~~~~~
~~~~~~~~

## build/verification/runs/bc8aac7533c24c11bb686907594a58b5/sysml-verify.log

`e5fd07a6f756ae22b248b5f46fd86e94067caa4e29820eeeacc7e43c0f9a9b29`

~~~~~~~~
[PASS] toolchain.lock verified (3 tools pinned)
[PASS] SysML v2 validation passed via syster (5 files, 0 component model dir(s))
[PASS] @NormativeRef and traceability verified (30 requirements, 100% cited)
[PASS] Zero orphan implementation code verified (2 files checked, 55 symbols traced)
[PASS] SMT verification/smt/authority.py (0.116 s)
[PASS] SMT verification/smt/budget.py (0.114 s)
[PASS] SMT verification/smt/determinism.py (0.091 s)
[PASS] SMT verification/smt/integer_range.py (0.104 s)
[PASS] SMT verification/smt/memory.py (0.098 s)
[PASS] SMT verification/smt/ws000.py (1.243 s)

Traceability Summary: 30 total | verified: 21 | audited_tcb: 0 | runtime: 9 | planned: 0 ()
Traceability Matrix (Requirement -> Standard & Clause -> Component -> Formal Proof -> Runtime Test):
  [verified:Phase 1] REQ-WS-000-011 -> WS-000 (1) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-002 -> WS-000 (2) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-003 -> WS-000 (3) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-004 -> WS-000 (4) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-005 -> WS-000 (5) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-021 -> WS-000 (6) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-017 -> WS-000 (7) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-018 -> WS-000 (8) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-019 -> WS-000 (9) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-020 -> WS-000 (10) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-022 -> WS-000 (11) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-023 -> WS-000 (12) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-024 -> WS-000 (13) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-025 -> WS-000 (14) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-026 -> WS-000 (15) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-027 -> WS-000 (16) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [runtime:Phase 1] REQ-WS-001 -> Warspite (1) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-002 -> Warspite (3) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-003 -> Warspite (4) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-004 -> Warspite (3) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-005 -> Warspite (4) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-006 -> Warspite (5) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [verified:Phase 1] REQ-WS-007 -> Warspite (4) -> src/compiler/main.cpp -> [verification/smt/integer_range.py] -> test_warspite.py
  [verified:Phase 1] REQ-WS-008 -> Warspite (6.1) -> src/compiler/main.cpp -> [verification/smt/budget.py] -> test_foundations.py
  [verified:Phase 1] REQ-WS-009 -> Warspite (6.2) -> src/compiler/main.cpp -> [verification/smt/memory.py] -> test_foundations.py
  [verified:Phase 1] REQ-WS-010 -> Warspite (6.3) -> src/compiler/main.cpp -> [verification/smt/determinism.py] -> test_foundations.py
  [verified:Phase 1] REQ-WS-011 -> Warspite (6.4) -> src/compiler/main.cpp -> [verification/smt/authority.py] -> test_foundations.py
  [runtime:Phase 1] REQ-WS-012 -> Warspite (2) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-013 -> Warspite (7.1) -> src/compiler/main.cpp -> [none] -> test_warspite.py
  [runtime:Phase 1] REQ-WS-014 -> Warspite (7.2) -> src/compiler/main.cpp -> [none] -> test_warspite.py

Wrote verification report to /home/jon/Documents/Code/JNUKAi/Warspite/build/verification/sysml_verify_report.json
Wrote traceability matrix to /home/jon/Documents/Code/JNUKAi/Warspite/build/verification/traceability_matrix.md

sysml_verify passed.
~~~~~~~~
