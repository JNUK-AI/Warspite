# Issue 0.5 · frozen inputs and evidence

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

`65b382e107e005529c30277fc0bb4b9a74f7936af2d08cb213e75ec83e716368`

~~~~~~~~
# `WS-000` · How to write and maintain Warspite standards

**Issue 0.5 · Draft**

This standard applies to Warspite standards and their requirements in the Systems Modeling Language (`SysML`). It applies to this document.

**Terms**

| Term | Meaning |
| --- | --- |
| Issue | A version of a document |
| Revision | One sequence of bytes for an issue |
| Draft | Source label that stays on the file after approval |
| Released | Effective status from a separate release record |
| Major number | First integer in a version |
| Minor number | Second integer in a version |
| Instrumented build | Executable with address and undefined behavior checks |
| Decision function | Rule that gives a result for each input |
| Eligibility | Permission for the editor to issue a release record |
| Byte order mark | Initial bytes that identify a text encoding |
| Query | Expression that the solver examines |
| Launch | Start of one compiler process |
| Owner | Permanent name of a decision function |
| Operation | A decision or action with inputs and an observable result |
| Solver | Program that searches a mathematical model for a solution |
| Assertion | Comparison of an observed value with an expected value |
| Boolean | Type with the values true and false |
| Symbolic variable | Name for any one value of a specified type |
| `SHA-256` | Algorithm for a digest of 256 bits |
| Case | Condition and result for part of an input domain |
| Register | Controlled list of obligations and their evidence |
| Stage | One command and its result in a verification run |
| Digest | A value that identifies the bytes of a file |
| Identifier | A permanent name |
| Model | A description of rules that a tool can examine |
| Trace | A connection between a requirement and its evidence |
| Acceptance criterion | A condition for a decision about one requirement |
| Input domain | All inputs for an operation |
| Result | The value or error, visible effects and final state |

**How to use this document**

Each numbered section has one requirement in bold type. The identifier belongs to that requirement. Each paragraph or table after the requirement gives acceptance criteria until an informative heading or the next section. A criterion reference uses the requirement identifier and the position of the paragraph or table in this revision.

The criteria have the same authority as the requirement. The register connects each criterion to a decision function and a test. Only the requirement sentence uses `must` for an obligation. Examples give information only. Section 9 specifies the required fields of the change record.

## 1. Document control

`REQ-WS-000-048`

**The editor must give each revision a reference to all its source bytes.**

Give each issue one document identifier, one title, one version number and one status. Keep the document identifier when the version changes.

Use the `SHA-256` digest of all bytes of the source file. Include the title, draft label and change record. Do not change spaces or line endings before this calculation.

Use 64 lowercase hexadecimal digits for the digest. Convert the digits to an unsigned integer. Add one for the model reference. Use zero for absence. The full range of digests includes the value zero.

Keep the source file unchanged after approval. The status is `Draft` until a separate release record gives the status `Released`. A change to one byte makes the previous decisions invalid for the new text.

The smallest reference is one. The largest is two to the power 256. Reject other values. Reject a wrong length or a character outside `0` to `9` and `a` to `f` before conversion.

## 2. Requirement identifiers

`REQ-WS-000-049`

**Each requirement must have a permanent identifier that no other requirement uses.**

Use the prefix `REQ-`, the document identifier, a hyphen and a serial number of at least three digits. Use a number greater than all earlier serial numbers for this document. Include retired numbers in the calculation.

Use a permanent name for the decision that owns the identifier. A change of section number does not change the owner. Keep the register of active and retired identifiers for all issues.

The technical reviewer compares the old and new criteria. If the same inputs require the same decisions, keep the identifier. Give the reason in the register. For each replacement, give an example that distinguishes the decisions. Compare owners by name after a section move.

If a necessary decision changes, retire the old identifier. Give the new obligation a new identifier. Record the two identifiers together. Do not give a retired identifier to another requirement. Keep historical references to the old decision.

Record a difference between the old and new rules for each replacement. A repair to the reader alone does not change the identifier. Keep the comparison with the last register.

## 3. One requirement per sentence

`REQ-WS-000-050`

**Each requirement must give one obligation in one sentence.**

Name the person or component with the obligation. Use the word `must` once. Use `must not` for a prohibition. Put a necessary condition before the action.

For each identifier, count the obligations that you can verify independently. Include the mandatory instructions and tables. Exclude informative examples. Section 19 specifies the record of this decision. Give independent duties separate identifiers. If any failed condition rejects the same output, the conditions form one decision.

**Informative examples**

- One obligation. “If the input is empty, the compiler must reject the module.”
- Two obligations. “The author must write a sentence and delete a test.”

For example, section 16 requires a run record. The command and exit status are fields of that record. Section 21 requires a separate comparison of compiler launches. The verifier can keep the run record but omit the comparison.

## 4. Technical content

`REQ-WS-000-051`

**The author must specify the result of each operation for all input conditions.**

Define the input domain. Include invalid input. Use the cases from section 12. For each operation and case, give each item in the table once. Use the operation, case and item as the key.

| Item | Information for the reader |
| --- | --- |
| Input | Type, unit, range and initial state |
| Execution | Order of actions and changes to the state |
| Result | Value, type and final state |
| Limit | Exact boundary and result at the boundary |
| Error | Causes, order of priority, visible effects and final state |
| Verification | Method, input data and expected result |

Do not exclude the input or result. A placeholder is not information. For each other item that does not apply, record the reason. The technical reviewer makes sure that the reason applies.

If several errors occur together, specify which error has priority. Do not let the implementation select an undefined result.

For this issue, the operations are version selection and evaluation of release eligibility. Sections 10 and 11 give the cases. The register gives the six items for each case. The other sections specify conditions for the inputs, procedures and evidence of these operations.

Give the general result as a rule for each case. Put sample values only in the verification field. Compare the registered result with the decision for that case. Reject a difference between the result and the test expectation.

## 5. Simplified Technical English

`REQ-WS-000-052`

**The author must obey the rules of Simplified Technical English, Issue 9.**

Use the [writing rules and dictionary](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) of `ASD-STE100`, Issue 9. Apply the rules to all prose. Use the dictionary to find the correct meaning and part of speech.

| Text | Maximum |
| --- | --- |
| Descriptive sentence | 25 words |
| Instruction | 20 words |
| Paragraph | 6 sentences |

Use the command form for instructions. Give one instruction in each sentence. This local rule also applies to simultaneous actions. Use active verbs.

A command after a condition is an instruction. Include the condition in the word count. Use section 8 of Issue 9 for parentheses, lists, symbols and expressions. Keep the notation of code and grammar unchanged.

The language reviewer examines paragraphs, lists, tables, examples and model comments. Use section 20 for uncertain text types and counts. Until that decision, use the shorter limit.

Define each technical term before use. Give each technical noun or verb, its category and its meaning in the terminology record. Identify words that need a technical classification. Use one term for one concept.

## 6. References to the standard

`REQ-WS-000-053`

**Each model entry must refer to one source requirement with its acceptance criteria.**

Use one model entry for each requirement. Compare the entries with the source in the two directions. Include each criterion reference in the register.

| Field | Comparison |
| --- | --- |
| Document | Same identifier, version and file path |
| Location | Same section number and requirement identifier |
| Sentence | Same words, case, spaces and punctuation |
| Criterion | Same position and same bytes for this revision |
| External reference | Same document, issue and destination as the register |

Remove only the outer bold markers and the outer spaces of the model comment. Keep links outside the requirement sentence. Compare each destination with the register regardless of the link label. Use only inline Markdown links with one explicit destination.

Use all source bytes for each block. Use the Unicode encoding `UTF-8` without a byte order mark. Use one line feed at each line end. Exclude the last line feed of a block from its digest. Separate blocks with one empty line.

Keep spaces at the end of a block in the comparison. Reject extra empty lines between blocks. Reject a second source for one entry.

Only section 5 has a mandatory external reference in this issue. The links in the change record give information. Reject a different destination for the same reference.

For an earlier draft, list each obligation without an identifier before migration. Give each obligation a permanent identifier and a model entry. Keep the earlier draft outside the claim of conformance until the comparison passes.

## 7. Verification evidence

`REQ-WS-000-054`

**The verifier must connect each requirement to the evidence for its own acceptance decision.**

Give each requirement one trace. Record the component, decision function, proof identifier and executable test. Compare the actual function in each proof and test with the function in the register.

Record the text digest, component revision, tool versions, input, expected result and actual result. Include a case that fails the rule. Do a test at each limit. Where possible, test the nearest values below and above each limit.

Keep separate results for the links, model proof, tests and human decisions. A proof result applies only to the stated model. A trace alone cannot establish conformance.

For integers, the nearest values differ by one. Give a reason for each missing neighbour. Give each test case a permanent name. List the required cases and tools in the register before execution. Reject a missing case or tool version.

Record each limit and its adjacent tests or the reason for an exclusion. Compare each tool version with the tool that ran. Reject a placeholder or a different tool identity.

## 8. Formal proofs

`REQ-WS-000-055`

**The verifier must demonstrate that each proof detects a fault in its decision function.**

A property is the condition that a solver examines. A counterexample is an input that breaks a rule.

Give the property, input domain, assumptions and search limits. Identify the actual decision function. Keep the domain from section 14 unchanged during the fault test.

| Search | Necessary result |
| --- | --- |
| Difference between the decision and the rule | No solution |
| Input that satisfies the rule and the decision | A solution |
| Difference after a fault in the function | A counterexample |

Change one comparison in a separate copy of the function. Use the original property with the changed function. Save the counterexample. Keep the query from the solver, input types, values and changed comparison. Evaluate the saved input again.

For that input, the original decision agrees with the rule. The changed decision disagrees with the rule. If the solver stops without a definite result, reject the proof. This includes a time limit and a missing result.

Compare each stored query with the expression at the solver interface. Check the result and example for that expression. Keep the branch examples, version states, single release faults and priority cases. Reject a missing or different result.

## 9. Changes

`REQ-WS-000-056`

**The editor must connect each change record to the last issue by digest.**

For the first issue, enter `None` for the last issue. For a later issue, give the last version and digest. Keep the text and evidence of the last issue available. Record the change, its reason and all affected identifiers.

Use `Compatible` only when every document that met the last rules still meets the new rules. Otherwise, use `Incompatible`. Give the reason and the affected criterion references in the register. Use the change record to identify the register. Do not accept an empty field or a placeholder.

After a change to the text or evidence, do the applicable checks again. Get new decisions for the new text and evidence.

Read the criterion references from the archived register. Compare them with the old references in the change record data. List new, changed and removed blocks separately. Use the owner and position for this comparison.

## 10. Release

`REQ-WS-000-057`

**The editor must prevent release without approval of the same text and evidence.**

First, examine the evidence from section 16. Then examine the decisions from section 15. Finally, examine the defect record. A missing decision prevents release. An open defect prevents release. Automatic checks alone cannot give approval.

For a single diagnostic, use the first applicable error in this order.

| Priority | Condition | Result |
| --- | --- | --- |
| 1 | Evidence missing, stale, incomplete or incorrect | Stop before review |
| 2 | Appointment or decision missing, incorrect or for different content | Stop before approval |
| 3 | Defect open or closure incomplete | Stop before release |
| 4 | All conditions satisfactory | Permit the editor to issue the record |

The input consists of the current files and the last defect history. Read the evidence first. Treat missing, unreadable, malformed or stale evidence as error 1. Stop before any read of review data for that error. For error 2, include unreadable or malformed review records. For error 3, include missing defect history after a known defect.

Replace the eligibility file with the priority and the decision. Only priority 4 gives eligibility. If the tool cannot write the file, stop without permission. Keep the source unchanged. A later defect or a change to evidence suspends permission until a new decision.

The editor issues a separate release record. Include the editor, date, document identifier, version and the two digests. Keep the original text, evidence and decisions with that record.

Use JavaScript Object Notation (`JSON`) for the register, evidence and review records. Use `UTF-8`. Reject a repeated field at any depth before conversion to a map. Apply priority 1 to a register or evidence error. Apply priority 2 to a review format error.

Withdraw the old eligibility file before evaluation. Write a new file in the same directory. Replace the eligibility file in one file system operation. If a write fails, the editor has no permission. Never use an older decision after an error.

## 11. Version numbers

`REQ-WS-000-058`

**The editor must select the next version from the state of the last issue.**

Use two nonnegative decimal integers with a point between them. Use no leading zeros. Start at `0.1`. Keep the number for another revision of the same open draft. A new draft after a release cannot keep the number of the release.

For a new issue before the first release, increase only the second number by one. After the first release, use the last release as the base for the first new draft. For a compatible change, increase only the second number by one. For an incompatible change, increase the first number by one. Set the second number to zero for that change.

For each subsequent new draft, use the last assigned number as the base. Include abandoned drafts. Compare compatibility with the last release. Do not skip or reuse numbers. Reject an incorrect state or number without a change to the history.

| State | Condition | Result |
| --- | --- | --- |
| 0 | No issue yet | `0.1` from base `0.0` |
| 1 | Revision of an open draft | Same number |
| 2 | New issue before any release | Next minor number |
| 3 | New issue after a release with a compatible change | Next minor number |
| 4 | New issue after a release with an incompatible change | Next major number with minor number zero |

Use the first applicable condition. Use state zero only for the initial base. Use a positive version for states 1 to 4. Use case 5 for incorrect syntax, state or base. Give an error for case 5.

Use the last assignment status, revision request, release history and compatibility decision as inputs. The statuses are `none`, `open`, `released` and `abandoned`. The technical reviewer supplies the compatibility decision. A revision request requires status `open`. A release history requires an assignment. Status `released` requires a release history.

Reject an incorrect combination as case 5 before use of the table. Compare the selected state with the registered state before arithmetic. For this issue, the last assignment is an open draft without a release. This new issue requires state 2.

## 12. Input cases

`REQ-WS-000-059`

**The verifier must show that each input selects only one case with one result.**

Give the conditions for each case. Search for an input that selects no case. Then search for an input that selects two cases. Reject the model for either result.

For each case, specify the result. Include the final state. Search for a second result for the same input. Reject a second result. Include simultaneous errors in the search. Compare the error, value, visible effects and final state separately.

For release, execute all eight combinations of evidence, review and defect errors. Compare the priority, permission, output file and source bytes with the model. Test a write failure separately.

## 13. Execution of tests

`REQ-WS-000-060`

**The verifier must record the execution of each required test assertion.**

Before execution, give each required assertion a permanent name, input and expected value. Give the test identifier, run identifier, function, inputs and the two values. Record the result of the comparison.

Reject a missing, duplicate, unexpected or skipped assertion. Reject a difference between the expected and observed values. Keep partial observations after a failure. A function name in the source alone gives no evidence of execution.

For each regression test, declare the necessary comparisons or expected errors. Observe their execution in the test. Reject an early return that omits an observation. A test name alone gives no result.

## 14. Proof inputs

`REQ-WS-000-061`

**The verifier must use all declared inputs for each proof.**

Use integers without a size limit for the decision models. A question mark after a parameter name specifies a boolean instead.

Declare each parameter name and type in the register before the solver call. Give each parameter a different symbolic variable. Reject a constant, a repeated variable or a restriction outside the declared rules.

For each boolean parameter, demonstrate a case for each value. For each release condition, show that its failure alone prevents release. Keep an example that satisfies all conditions. Compare each final solver query with the original property and domain before the search. Include the fault query.

Register the three decision queries before execution. Use the independent register to compare the expression from the caller with the permitted property. Reject a difference before the solver search. Retain each boolean branch result.

## 15. Review authority

`REQ-WS-000-062`

**The editor must make sure that each reviewer has authority.**

Appoint a language reviewer and a different technical reviewer. Record the editor, reviewer identity, role, date and acceptance of each appointment. Make sure of each identity outside the automatic tool.

The language reviewer applies section 5 to all prose. The technical reviewer examines all obligations, cases, references and proof limits. Each reviewer records a name, role, date, decision, text digest and evidence digest.

Use a calendar date of the form `YYYY-MM-DD` with decimal digits and both hyphens. Reject an appointment after the decision or a date in another form. An incorrect appointment gives priority 2.

## 16. Verification run

`REQ-WS-000-063`

**The verifier must reject evidence that does not contain a result from each required stage of one run.**

Assign a new identifier before the first stage. Record the input digest, command, exit status and output digest for each stage. Stop on the first failure. Reject a missing, repeated or incorrect stage.

Run the text, trace, model, proof, regression and conformance checks. Run the conformance tests on the normal build and the instrumented build. Use address and undefined behavior checks for the instrumented build. Make sure that the compiler options enable both checks.

Use the ordered commands in the register. Require exit status zero and all specified outputs. Compare the observed tests with the required set for each build. Keep the input files and tool versions.

Use only proof results from the current run. Compare the input digests before and after execution. Keep the outputs with the evidence. A run without the second build gives partial evidence only.

Keep the command output for every stage that starts. For a failed command, keep the failure record and all earlier stage results. For a successful run, keep the results from sections 8, 13 and 21.

## 17. Authority

`REQ-WS-000-064`

**The editor must resolve a conflict in favour of the standard.**

The standard has priority over the implementation, examples and tests. If two rules disagree, stop work on the affected operation. Correct the standard first. Reject a change to these instructions without a new comparison with the register.

If an implementation disagrees with a clear rule, correct the implementation. For a conflict within the standard, record the affected rules and the resolution in the register. Keep work stopped until the editor records the resolution.

## 18. Defect history

`REQ-WS-000-065`

**The editor must preserve the history of each defect.**

Record each defect with a permanent identifier. Keep all known identifiers in each subsequent decision. Include records from earlier runs. Only the technical reviewer can close a defect.

For closure, give the correction and the digest of the evidence for that correction. Use the current evidence digest. Record the name of the technical reviewer who accepts the correction. Reject a missing identifier or incomplete closure. Keep the history outside the current review file.

Use only the fields in the verification record. Keep the events for each identifier in date order. Start with `open`. Only `closed` can follow `open` or `reopened`. Only `reopened` can follow `closed`.

Record the date and reviewer for each event. Give each closure its correction and evidence digest. Preserve the earlier events without a change. A missing event, an unknown field or a final state other than `closed` gives priority 3.

## 19. Obligation record

`REQ-WS-000-066`

**The technical reviewer must record one decision about the duty for each identifier.**

Give the action from the requirement and the reason for the decision. Include each mandatory criterion reference once. Record the result for each reference. Reject a placeholder, a different action or a count other than one. A separate duty needs a separate identifier.

Include the digest of the duty record in the technical decision. Calculate the digest from `UTF-8` bytes of the `JSON` object. Sort the keys by Unicode code point. Use no optional spaces or escapes. Get a new decision after a change to any reason.

## 20. Language decisions

`REQ-WS-000-067`

**The language reviewer must resolve each uncertainty about the text.**

List each uncertain passage by location. Give its type, word count, applicable rule and decision. Record all uncertain passages. If there are none, give an empty list. Reject a missing decision or a count above the applicable limit.

Use the text digest and a criterion reference for the location. For other text, use the file digest and the file name. Count bytes from zero. Include the start position. Exclude the end position.

Compare the selected bytes with the quoted passage. Give the applicable Issue 9 rule for the decision. For a difference from the automatic count, give the reason. Reject a location or rule that does not exist.

## 21. Compiler launches

`REQ-WS-000-068`

**The verifier must compare all compiler launches with the test plan.**

List the required sequence of tests and compiler calls before the run. For each call, record the test name, position, path, executable digest and exit status. Compare each build with the plan. Reject a missing, repeated or incorrect call.

**Change record**

| Item | Value |
| --- | --- |
| Issue | 0.5 |
| Previous issue | [0.4](history/WS-000/0.4/WS-000.md) |
| Previous digest | `9be1634460f38a789ee8390fa9334fbd07c7282685894a4acc8657b9a1e342c5` |
| Change | Require evidence for the executed decisions and separate compiler launch comparison. |
| Reason | The review found incorrect drafts that passed verification. |
| Compatibility | Incompatible |
| Effect | Earlier records can omit review event dates and the order of compiler launches. |
| Retained | None |
| Retired | `028`, `029`, `030`, `031`, `032`, `033`, `034`, `035`, `036`, `037`, `038`, `039`, `040`, `041`, `042`, `043`, `044`, `045`, `046`, `047` |
| Replacement | `048`, `049`, `050`, `051`, `052`, `053`, `054`, `055`, `056`, `057`, `058`, `059`, `060`, `061`, `062`, `063`, `064`, `065`, `066`, `067` |
| Additional | `068` |

The [register](verification/ws000-register.json) pairs the old and new identifiers in table order. Each number has the prefix `REQ-WS-000-`. The [verification record](verification/WS-000.md) gives the proof limits. The [review](docs/reviews/WS-000-0.4.md) describes the earlier defects.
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

`03155a8439fec276da0d4824ee3a5a8dcb5ad2d5b4f291e2b95a1ef88b0967d0`

~~~~~~~~
package DraftingRequirements {
    doc /* Requirements for the preparation of Warspite standards. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-000-048'> DocumentRule {
        doc /* The editor must give each revision a reference to all its source bytes. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "1";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-049'> IdentifierRule {
        doc /* Each requirement must have a permanent identifier that no other requirement uses. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "2";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-050'> ObligationRule {
        doc /* Each requirement must give one obligation in one sentence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "3";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-051'> CompleteRule {
        doc /* The author must specify the result of each operation for all input conditions. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "4";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-052'> WritingRule {
        doc /* The author must obey the rules of Simplified Technical English, Issue 9. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "5";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-053'> MatchingRule {
        doc /* Each model entry must refer to one source requirement with its acceptance criteria. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "6";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-054'> EvidenceRule {
        doc /* The verifier must connect each requirement to the evidence for its own acceptance decision. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "7";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-055'> ProofRule {
        doc /* The verifier must demonstrate that each proof detects a fault in its decision function. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "8";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-056'> ChangeRule {
        doc /* The editor must connect each change record to the last issue by digest. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "9";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-057'> ReleaseRule {
        doc /* The editor must prevent release without approval of the same text and evidence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "10";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-058'> VersionRule {
        doc /* The editor must select the next version from the state of the last issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "11";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-059'> PartitionRule {
        doc /* The verifier must show that each input selects only one case with one result. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "12";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-060'> ExecutedRule {
        doc /* The verifier must record the execution of each required test assertion. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "13";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-061'> DomainRule {
        doc /* The verifier must use all declared inputs for each proof. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "14";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-062'> AppointedRule {
        doc /* The editor must make sure that each reviewer has authority. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "15";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-063'> StagesRule {
        doc /* The verifier must reject evidence that does not contain a result from each required stage of one run. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "16";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-064'> AuthorityRule {
        doc /* The editor must resolve a conflict in favour of the standard. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "17";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-065'> ClosureRule {
        doc /* The editor must preserve the history of each defect. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "18";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-066'> DutyRule {
        doc /* The technical reviewer must record one decision about the duty for each identifier. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "19";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-067'> LanguageRule {
        doc /* The language reviewer must resolve each uncertainty about the text. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "20";
            normType = "must";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-068'> Launch_PlanRule {
        doc /* The verifier must compare all compiler launches with the test plan. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.5";
            clause = "21";
            normType = "must";
            uri = "WS-000.md";
        }
    }
}
~~~~~~~~

## models/sysml/drafting_verification.sysml

`d62e8517933281aaf338ce1541b05f6cdf8f89b04df76bc969ce64c77ebd5704`

~~~~~~~~
package DraftingVerification {
    doc /* Verification of the rules for Warspite standards. */
    private import VanguardNormative::*;

    verification def VerifyDocumentRule {
        doc /* This trace identifies the check, proof and test for section 1. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-048";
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
            requirementId = "REQ-WS-000-049";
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
            requirementId = "REQ-WS-000-050";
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
            requirementId = "REQ-WS-000-051";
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
            requirementId = "REQ-WS-000-052";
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
            requirementId = "REQ-WS-000-053";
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
            requirementId = "REQ-WS-000-054";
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
            requirementId = "REQ-WS-000-055";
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
            requirementId = "REQ-WS-000-056";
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
            requirementId = "REQ-WS-000-057";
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
            requirementId = "REQ-WS-000-058";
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
            requirementId = "REQ-WS-000-059";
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
            requirementId = "REQ-WS-000-060";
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
            requirementId = "REQ-WS-000-061";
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
            requirementId = "REQ-WS-000-062";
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
            requirementId = "REQ-WS-000-063";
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

    verification def VerifyAuthorityRule {
        doc /* This trace identifies the check, proof and test for section 17. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-064";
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

    verification def VerifyClosureRule {
        doc /* This trace identifies the check, proof and test for section 18. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-065";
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

    verification def VerifyDutyRule {
        doc /* This trace identifies the check, proof and test for section 19. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-066";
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

    verification def VerifyLanguageRule {
        doc /* This trace identifies the check, proof and test for section 20. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-067";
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

    verification def VerifyLaunch_PlanRule {
        doc /* This trace identifies the check, proof and test for section 21. */
        @VerificationTrace {
            requirementId = "REQ-WS-000-068";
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

`d761b84a41b160a13549edf4ca1701920571b587771ffa006d9197abe29926bf`

~~~~~~~~
"""Executable decisions and negative examples from the first four reviews."""
import json
import shutil
from unittest import mock
import tempfile
import unittest
from pathlib import Path

from verification import ws000 as w, contracts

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
        duties = {key: dict(count=1, action=row['sentence'], reason='test only',
                            criteria=dict.fromkeys(row['criterion_digests'], 'approve')) for key, row in entries.items()}
        appointments = [dict(editor='fixture', role=r['role'], accepted=True,
                             name=r['name'], date=r['date']) for r in reviews]
        reviews = [dict(r,duties=w.duty_digest(duties)) if r['role']=='technical' else r for r in reviews]
        return dict(editor='fixture', appointments=appointments, reviews=reviews, duties=duties, defects=[], uncertain=[], language_decisions={})

    def closed(self, name, evidence):
        return dict(id=name, events=[dict(status='open', date='2026-01-01', reviewer='fixture-technical'),
            dict(status='closed', date='2026-01-02', reviewer='fixture-technical',
                 evidence=evidence, correction='restore checks')])

    def passage(self):
        quote = 'Give each issue one document identifier, one title, one version number and one status.'
        key = 'REQ-WS-000-048/1'
        return key+'@0-'+str(len(quote)),dict(source=key,start=0,end=len(quote),quote=quote,
            digest=contracts.contract()['text'],type='instruction',words=w.words(quote),rule='5.1',decision='approve')

    def test_document(self):
        """REQ-WS-000-048"""
        self.assertTrue(w.document(1, 1))
        self.assertFalse(w.document(1, 2))
        self.assertFalse(w.document(0, 0))
        self.assertTrue(w.document(2,2))
        self.assertTrue(w.document(2**256-1,2**256-1))
        self.assertTrue(w.document(2**256,2**256))
        self.assertFalse(w.document(2**256+1,2**256+1))
        self.assertEqual(w.digest_number('0'*64),1)
        self.assertEqual(w.digest_number('f'*64),2**256)
        for bad in ('','a'*63,'a'*65,'g'*64):
            with self.assertRaisesRegex(ValueError,'digest'):
                w.digest_number(bad)
        self.edit('**How to use this document**', 'The editor must release every draft.')
        self.reject('uncontrolled obligation')

    def test_identifier(self):
        """REQ-WS-000-049"""
        self.assertTrue(w.identifier(1, 3, 3, False))
        self.assertFalse(w.identifier(2, 3, 3, False))
        self.assertFalse(w.identifier(1, 3, 4, False))
        self.assertFalse(w.identifier(1, 3, 3, True))
        self.edit('REQ-WS-000-050', 'REQ-WS-000-001')
        self.reject('retired')

    def test_obligation(self):
        """REQ-WS-000-050"""
        self.assertTrue(w.obligation(1, 1, 0, 1))
        self.assertFalse(w.obligation(1, 1, 0, 2))
        for path in ['WS-000.md', 'models/sysml/drafting_requirements.sysml']:
            self.edit('give one obligation in one sentence', 'write a sentence and delete a test', path)
        self.reject('independent actions')

    def test_complete(self):
        """REQ-WS-000-051"""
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
        """REQ-WS-000-052"""
        self.assertTrue(w.writing(True, 1, 1))
        self.assertFalse(w.writing(True, 0, 1))
        self.assertFalse(w.writing(False, 0, 1))
        self.assertFalse(w.writing(True, 1, 0))
        self.assertTrue(w.writing(False, 2, 2))
        for instruction, limit in [(True, 20), (False, 25)]:
            self.assertTrue(w.writing(instruction, limit-1, 5))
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
        """REQ-WS-000-053"""
        self.assertTrue(w.matching(1, 1, 0))
        for args in [(0, 1, 0), (1, 2, 0), (1, 1, 1)]:
            self.assertFalse(w.matching(*args))
        self.edit(w.STE, 'missing.pdf')
        self.reject('external reference')

    def test_evidence(self):
        """REQ-WS-000-054"""
        self.assertTrue(w.evidence(1, 4, 4, 4))
        self.assertFalse(w.evidence(1, 4, 10, 4))
        self.assertFalse(w.evidence(1, 4, 4, 10))
        path = 'verification/smt/ws000.py'
        self.edit('verify(4, rules.complete', 'verify(10, rules.complete', path)
        self.edit('verify(10, rules.release', 'verify(4, rules.release', path)
        self.reject('proof binding')

    def test_proof(self):
        """REQ-WS-000-055"""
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
        """REQ-WS-000-056"""
        self.assertTrue(w.change(1, 1, 0, 0))
        self.assertFalse(w.change(1, 2, 0, 0))
        self.assertFalse(w.change(1, 1, 1, 0))
        self.edit('The review found incorrect drafts that passed verification.', 'None')
        self.reject('reason')

    def test_release(self):
        """REQ-WS-000-057"""
        self.assertTrue(w.release(1, 2, 1, 2, 1, 2, 0, True))
        for index in range(8):
            values = [1, 2, 1, 2, 1, 2, 0, True]
            values[index] = 3 if index != 7 else False
            self.assertFalse(w.release(*values))
        self.edit('An open defect prevents release.', 'An open defect permits release.')
        self.reject('defect rule')

    def test_permission(self):
        """REQ-WS-000-057"""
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
        """REQ-WS-000-052"""
        self.edit('Save the counterexample.',
                  'Record the name of the author and the number of the applicable issue in the first column of the change record.')
        self.reject('length')

    def test_history(self):
        """REQ-WS-000-056"""
        self.edit('Keep the document identifier', 'Remove the document identifier', w.PREVIOUS)
        self.reject('previous digest')

    def test_coverage_keys(self):
        """REQ-WS-000-051"""
        keys = [('read', 'empty', item) for item in ('Input', 'Error', 'Result')]
        rows = [(key, 'specified', '') for key in keys]
        w.coverage(keys, rows)
        for bad in (rows[:-1], rows + rows[:1], rows[:-1] + rows[:1],
                    rows[:-1] + [(keys[-1], '', 'exclusion')]):
            with self.assertRaises(ValueError):
                w.coverage(keys, bad)

    def test_reference_pair(self):
        """REQ-WS-000-053"""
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
        """REQ-WS-000-057"""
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
        """REQ-WS-000-050"""
        self.edit('**How to use this document**', '**The editor must release every draft.**')
        self.reject('uncontrolled obligation')

    def test_wrong_test_owner(self):
        """REQ-WS-000-054"""
        self.edit('"""REQ-WS-000-051"""', '"""REQ-WS-000-057"""', 'test_ws000.py')
        self.reject('test binding')

    def test_review_inputs(self):
        """REQ-WS-000-057"""
        baseline = {'text':'a'*64, 'evidence':'b'*64, 'passed':True}
        reviews = [dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                   for r in ('language', 'technical')]
        for field in ('date','role','name','decision','text','evidence'):
            bad = reviews[1].copy()
            del bad[field]
            self.assertFalse(w.eligible(baseline, [reviews[0],bad], []))
        self.assertFalse(w.eligible(baseline, [reviews[0],dict(reviews[1],decision='reject')], []))

    def test_review_files(self):
        """REQ-WS-000-057"""
        import contextlib
        import io
        import json
        from verification import record
        with contextlib.chdir(self.root), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(
                record, 'instrumentation', return_value='instrumented'), mock.patch.object(
                record, 'versions', return_value=dict.fromkeys(contracts.contract()['tools'],'fixture')):
            record.directory.mkdir(parents=True)
            for filename in ('SPEC.md', 'CMakeLists.txt', 'Doxyfile', 'vanguard.toml',
                             'verify.sh', 'test_foundations.py', 'test_warspite.py'):
                shutil.copyfile(ROOT / filename, filename)
            run = '1'*32
            register = contracts.contract()
            tests = register['tests']
            results = dict(proofs={}, regressions=len(tests['draft']), tests=tests['draft'], run=run)
            results['observations'] = register['observations']
            results['transitions'] = []
            for i in range(32):
                flags = [('none','open','released','abandoned')[i//8],*[bool(i&n) for n in (4,2,1)]]
                results['transitions'].append(dict(flags=flags,state=w.version_state(*flags)))
            results['cases'],results['release_faults'] = [],[]
            for i in range(8):
                flags = [bool(i&bit) for bit in (4,2,1)]
                choice = w.priority(*flags)
                results['cases'].append(dict(flags=flags,result=choice,
                    outcome=[choice if choice<4 else None,choice==4,['eligibility',choice],'source unchanged']))
                values = dict.fromkeys('abcdef','1')
                values.update(g='0',p='True')
                values['abcdefgp'[i]] = 'False' if i==7 else ('1' if i==6 else '0')
                if i==0: values.update(c='0',e='0')
                if i==1: values.update(d='0',f='0')
                results['release_faults'].append(dict(input=values))
            for key, entry in register['entries'].items():
                names = [param.rstrip('?') for param in entry['parameters']]
                examples = {name:'0' for name in names}
                branches = {param[:-1]+'='+str(v):{param[:-1]:str(v)}
                            for param in entry['parameters'] if param.endswith('?') for v in (True,False)}
                results['proofs'][key] = dict(actual=[-1,1,1], expected=[-1,1,1], function=entry['owner'],
                    test=entry['test'], removed='fixture', queries=entry['queries'],branches=branches,valid=examples,
                    arguments={name:name for name in names}, counterexample=examples,
                    assertions=[dict(item, actual=item['expected']) for item in entry['cases']])
            record.proofs.write_text(json.dumps(results))
            data = {'issue':'0.5', 'versions':dict.fromkeys(register['tools'],'fixture'), 'inputs':record.snapshot(), 'results':results, 'run':run, 'stages':[]}
            logdir = record.logs/run
            logdir.mkdir(parents=True)
            for source in data['inputs']:
                dest = logdir/'inputs'/source
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
            Path('build/warspite').write_bytes(b'normal')
            for name in record.CHECKS + record.EXTRA:
                output = name
                if name == 'regression':
                    output = '\n'.join('test_fixture ('+case+')' for case in tests['support'])
                if name in ('conformance','sanitised'):
                    binary = 'build/warspite' if name == 'conformance' else 'build/sanitised/warspite'
                    launch = dict(path=str(Path(binary).resolve()),
                                  digest=record.digest(b'normal') if name == 'conformance' else 'instrumented')
                    output = 'WS-EXEC ' + json.dumps(dict(tests=tests['all'], launches=[dict(launch,**call) for call in register['launches']]))
                (logdir/(name+'.log')).write_text(output)
                data['stages'].append(dict(stage=name, run=run, status=0, command=record.commands()[name],
                    input=record.signature(data['inputs']), output=record.digest(output.encode()),
                    proofs=record.signature(results),
                    binary='instrumented' if name in record.EXTRA else record.digest(b'normal')))
            self.assertTrue(record.valid_run(data))
            self.assertFalse(record.valid_run(dict(data, versions={})))
            for stage, change in [('sanitised', dict(launches=[dict(path='normal', digest='normal')])),
                                  ('conformance', dict(tests=tests['all'][:1]))]:
                file = logdir/(stage+'.log')
                original = file.read_text()
                new = 'WS-EXEC ' + json.dumps(dict(json.loads(original[8:]), **change))
                file.write_text(new)
                rows = [dict(row, output=record.digest(new.encode())) if row['stage']==stage else row
                        for row in data['stages']]
                self.assertFalse(record.valid_run(dict(data, stages=rows)))
                file.write_text(original)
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
            original = Path('WS-000.md').read_bytes()
            payload = decisions.read_text()
            field = '"REQ-WS-000-048/1": "approve"'
            for pair in [('reject','approve'),('approve','reject')]:
                decisions.write_text(payload.replace(field, ','.join(field.replace('approve',v) for v in pair)))
                self.assertFalse(record.evaluate())
                self.assertEqual(json.loads(record.decision.read_bytes())['priority'], 2)
            decisions.write_text(payload)
            with mock.patch.object(Path, 'replace', side_effect=OSError('interrupted')):
                with self.assertRaises(OSError):
                    record.evaluate()
            self.assertFalse(record.decision.exists())
            self.assertEqual(Path('WS-000.md').read_bytes(), original)
            decisions.write_text('{')
            record.report.write_text('{}')
            self.assertFalse(record.evaluate())
            self.assertEqual(json.loads(record.decision.read_text())['priority'], 1)
            record.report.write_text(json.dumps(data))
            self.assertFalse(record.evaluate())
            self.assertEqual(json.loads(record.decision.read_text())['priority'], 2)
            decisions.write_text(json.dumps(self.review_fixture(reviews)))
            self.edit('priority', 'precedence')
            with mock.patch.object(record, 'read_object', side_effect=AssertionError('read after stale input')):
                self.assertFalse(record.evaluate())
            self.assertEqual(json.loads(record.decision.read_text())['priority'], 1)
            self.edit('precedence', 'priority')
            self.assertTrue(record.evaluate())
            fixture = self.review_fixture(reviews)
            for mask in range(8):
                bad_evidence,bad_review,defect = [bool(mask & bit) for bit in (4,2,1)]
                record.report.write_text('{}' if bad_evidence else json.dumps(data))
                current = dict(fixture, reviews=[] if bad_review else fixture['reviews'],
                               defects=[dict(id='D')] if defect else [self.closed('D',keys['evidence'])])
                decisions.write_text(json.dumps(current))
                expected = (4,3,2,2,1,1,1,1)[mask]
                self.assertEqual(record.evaluate(),expected == 4)
                actual = json.loads(record.decision.read_bytes())
                self.assertEqual((actual['priority'],actual['eligible']),(expected,expected == 4))
                self.assertEqual(Path('WS-000.md').read_bytes(), original)
            record.report.write_text(json.dumps(data))
            for rows, expected in [([dict(id='D')],3), ([],3),
                                   ([dict(id='D', correction='None', evidence='None', closed_by='fixture-technical')],3),
                                   ([self.closed('D',keys['evidence'])],4)]:
                decisions.write_text(json.dumps(dict(fixture, defects=rows)))
                self.assertEqual(record.evaluate(), expected == 4)
                self.assertEqual(json.loads(record.decision.read_text())['priority'], expected)
            closed = self.closed('D',keys['evidence'])
            reopened = dict(status='reopened',date='2026-01-03',reviewer='fixture-technical')
            final = dict(closed['events'][-1],date='2026-01-04',correction='second correction')
            for event_list, expected in [(closed['events']+[reopened],3), (closed['events'],3),
                                         (closed['events']+[reopened,final],4)]:
                decisions.write_text(json.dumps(dict(fixture,defects=[dict(id='D',events=event_list)])))
                self.assertEqual(record.evaluate(), expected == 4)
                self.assertEqual(json.loads(record.decision.read_bytes())['priority'], expected)
            record.report.write_text(record.report.read_text() + ' ')
            self.assertFalse(record.evaluate())

    def test_version(self):
        """REQ-WS-000-058"""
        self.assertTrue(w.version(0, 0, 0, 1, 0))
        self.assertTrue(w.version(0, 3, 0, 3, 1))
        self.assertTrue(w.version(0, 2, 0, 3, 2))
        self.assertTrue(w.version(0, 4, 0, 5, 2))
        self.assertTrue(w.version(1, 2, 1, 3, 3))
        self.assertFalse(w.version(0, 3, 1, 0, 2))
        self.assertFalse(w.version(0, 3, 0, 5, 2))
        self.assertFalse(w.version(0, 3, 0, 4, 5))
        self.assertTrue(w.version(1, 1, 2, 0, 4))
        self.assertFalse(w.version(1, 2, 1, 3, 4))
        self.assertFalse(w.version(1, 2, 2, 1, 4))
        self.assertFalse(w.version(1, 2, 1, 2, 3))
        self.edit('increase only the second number', 'increase only the first number')
        self.reject('criterion')

    def test_partition(self):
        """REQ-WS-000-059"""
        self.assertTrue(w.partition(1, 1))
        self.assertFalse(w.partition(0, 1))
        self.assertFalse(w.partition(2, 1))
        self.assertFalse(w.partition(1, 2))
        result = (None, True, 'write', 'original')
        self.assertTrue(w.unique_outcome([[result]]))
        for bad in ([], [[]], [[result], [result]], [[result, (*result[:3], 'changed')]],
                    [[result, (None, True, 'delete', 'original')]]):
            self.assertFalse(w.unique_outcome(bad))
        self.edit('| Input | Type, unit, range and initial state |','| Input | None |')
        self.reject('placeholder')

    def test_executed(self):
        """REQ-WS-000-060"""
        self.assertTrue(w.executed(2, 2, 0))
        self.assertFalse(w.executed(2, 0, 0))
        self.assertFalse(w.executed(2, 2, 1))
        for call in ('self.assertTrue(w.obligation(1, 1, 0, 1))',
                     'self.assertFalse(w.obligation(1, 1, 0, 2))'):
            self.edit(call, 'if False: '+call, w.TESTS)
        self.reject('direct assertion')

    def test_domain(self):
        """REQ-WS-000-061"""
        self.assertTrue(w.domain(8, 8, 0))
        self.assertFalse(w.domain(8, 7, 0))
        self.assertFalse(w.domain(8, 8, 1))
        self.edit('verify(10, rules.release, (a, b, c, d, e, f, g, p),',
                  'verify(10, rules.release, (a, b, c, d, e, f, g, z.BoolVal(True)),', w.PROOFS)
        self.edit('g != 0, z.Not(p)))', 'g != 0))', w.PROOFS)
        self.reject('domain')

    def test_appointed(self):
        """REQ-WS-000-062"""
        self.assertTrue(w.appointed(1, 2, 3, True))
        self.assertFalse(w.appointed(1, 2, 2, True))
        self.assertFalse(w.appointed(1, 2, 3, False))
        self.edit('A missing decision prevents release.', 'A missing decision permits release.')
        self.reject('decision rule')

    def test_stages(self):
        """REQ-WS-000-063"""
        self.assertTrue(w.stages(9, 9, 0))
        self.assertFalse(w.stages(9, 8, 0))
        self.assertFalse(w.stages(9, 9, 1))
        from verification import record
        self.assertFalse(hasattr(record, 'finish'))
        self.assertFalse(record.valid_run({'sanitised':True,'checks':['sanitised']}))

    def test_owner_policy(self):
        """REQ-WS-000-049"""
        self.edit('Do not give a retired identifier', 'Give a retired identifier')
        self.reject('criterion')

    def test_sign(self):
        """REQ-WS-000-050"""
        for path in ('WS-000.md', w.MODEL):
            self.edit('give one obligation in one sentence.', 'give one obligation in one sentence and sign the record.',path)
        self.reject('independent actions')

    def test_inspect(self):
        """REQ-WS-000-052"""
        sentence = 'Inspect the complete list of technical terms in the record for the first issue of the standard before the next review.'
        for prefix in ('','- ','| Text | ', 'If necessary, '):
            with self.assertRaisesRegex(ValueError, 'length'):
                w.prose(prefix+sentence)
        self.edit('Use active verbs.', sentence)
        self.reject('length')

    def test_conflicting_link(self):
        """REQ-WS-000-053"""
        self.edit('Keep links outside the requirement sentence.', 'Use [Issue 9](missing.pdf) for the language review.')
        self.reject('reference')

    def test_compatibility(self):
        """REQ-WS-000-056"""
        self.edit('| Compatibility | Incompatible |', '| Compatibility | Unknown |')
        self.reject('compatibility')

    def test_no_detached_finalisation(self):
        """REQ-WS-000-063"""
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
        """REQ-WS-000-062"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        reviews = [dict(baseline, role=r, name='fixture-'+r, date='2026-01-02', decision='approve')
                   for r in ('language','technical')]
        record = self.review_fixture(reviews)
        self.assertTrue(w.reviewed(baseline, record))
        for bad in [dict(accepted=False),dict(editor='unknown'), dict(name='other'),dict(date='2026-01-03')]:
            changed = [dict(record['appointments'][0], **bad), record['appointments'][1]]
            self.assertFalse(w.reviewed(baseline, dict(record, appointments=changed)))
        defect = self.closed('example',baseline['evidence'])
        self.assertTrue(w.reviewed(baseline, dict(record, defects=[defect])))
        for field in defect:
            self.assertFalse(w.reviewed(baseline, dict(record, defects=[dict(defect, **{field:''})])))

    def test_release_priority(self):
        """REQ-WS-000-059"""
        for bitmask in range(8):
            bad = [bool(bitmask & n) for n in (4,2,1)]
            expected = (4,3,2,2,1,1,1,1)[bitmask]
            self.assertEqual(w.priority(*bad), expected)

    def test_authority(self):
        """REQ-WS-000-064"""
        self.assertTrue(w.authority(True, True, True))
        self.assertFalse(w.authority(False, False, False))
        self.assertFalse(w.authority(True, True, False))

    def test_closure(self):
        """REQ-WS-000-065"""
        self.assertTrue(w.closure(0, 0, 0))
        self.assertFalse(w.closure(1, 0, 0))
        self.assertFalse(w.closure(0, 1, 0))
        self.assertFalse(w.closure(0, 0, 1))

    def test_duty(self):
        """REQ-WS-000-066"""
        self.assertTrue(w.duty(1, True, True, True))
        self.assertFalse(w.duty(2, True, True, True))
        self.assertFalse(w.duty(1, False, True, True))
        self.assertFalse(w.duty(1, True, False, True))
        self.assertFalse(w.duty(1, True, True, False))

    def test_language(self):
        """REQ-WS-000-067"""
        self.assertTrue(w.language(0, 0, 0))
        self.assertFalse(w.language(1, 0, 0))
        self.assertFalse(w.language(1, 1, 1))
        loc,row = self.passage()
        row.update(words=20,reason='manual fixture count')
        record = dict(uncertain=[loc], language_decisions={loc:row})
        self.assertTrue(w.language_record(record))
        row['words'] = 21
        self.assertFalse(w.language_record(record))

    def test_f01_priority(self):
        """REQ-WS-000-064"""
        self.edit('The standard has priority over the implementation',
                  'The implementation has priority over the standard')
        self.reject('authority conflict')

    def test_f02_only(self):
        """REQ-WS-000-052"""
        command = 'Only use the complete list of technical terms in the record for the first issue of the standard before the review.'
        self.assertEqual(w.words(command), 21)
        self.edit('Correct the standard first.', 'Correct the standard first. '+command)
        self.reject('length')

    def test_f03_dictionary(self):
        """REQ-WS-000-052"""
        self.edit('Correct the standard first.', 'Correct the standard first. Obtain the record.')
        self.reject('dictionary')

    def test_f04_indirect_link(self):
        """REQ-WS-000-053"""
        self.edit('Correct the standard first.', 'Correct the standard first. Use [Issue 9][other].\n\n[other]: missing.pdf')
        self.reject('unsupported reference')

    def test_f05_effect(self):
        """REQ-WS-000-056"""
        self.edit('Earlier records can omit review event dates and the order of compiler launches.', 'Pending.')
        self.reject('invalid effect')

    def test_f06_duplicate_input(self):
        """REQ-WS-000-060"""
        entry = contracts.contract()['entries']['REQ-WS-000-048']
        events = [dict(case, actual=case['expected']) for case in entry['cases']]
        contracts.check_assertions(entry, events)
        events[1] = dict(events[0], id=events[1]['id'])
        with self.assertRaisesRegex(ValueError, 'wrong assertion case'):
            contracts.check_assertions(entry, events)

    def test_f07_lost_example(self):
        """REQ-WS-000-055"""
        with self.assertRaisesRegex(ValueError, 'incomplete counterexample'):
            contracts.check_example({'current':'a'}, {})

    def test_f08_one_test(self):
        """REQ-WS-000-063"""
        required = contracts.contract()['tests']['all']
        with self.assertRaisesRegex(ValueError, 'membership'):
            contracts.membership(required, required[:1])

    def test_f09_wrong_binary(self):
        """REQ-WS-000-063"""
        with self.assertRaisesRegex(ValueError, 'compiler launch'):
            contracts.launches([dict(path='normal', digest='a')], dict(path='instrumented', digest='b'))

    def test_f10_restricted_domain(self):
        """REQ-WS-000-061"""
        with self.assertRaisesRegex(ValueError, 'additional solver restriction'):
            contracts.check_query('(= a b)', ['(= a b)', '(distinct a 2147483647)'])

    def test_f11_missing_versions(self):
        """REQ-WS-000-054"""
        with self.assertRaisesRegex(ValueError, 'missing tool version'):
            contracts.check_tools(contracts.contract()['tools'], {})

    def test_f12_removed_test(self):
        """REQ-WS-000-060"""
        names = contracts.contract()['tests']['draft']
        reduced = [name for name in names if not name.endswith('.test_appointments_and_closure')]
        with self.assertRaisesRegex(ValueError, 'membership'):
            contracts.membership(names, reduced)

    def test_r1_history(self):
        """REQ-WS-000-065"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        record = self.review_fixture([dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                                      for r in ('language','technical')])
        self.assertFalse(w.reviewed(baseline, record, {'D'}))
        record['defects'] = [dict(id='D', correction='None', evidence='None', closed_by='technical')]
        self.assertFalse(w.reviewed(baseline, record, {'D'}))

    def test_r2_pending_duty(self):
        """REQ-WS-000-066"""
        baseline = dict(text='a'*64, evidence='b'*64, passed=True)
        record = self.review_fixture([dict(baseline, role=r, name=r, date='2026-01-01', decision='approve')
                                      for r in ('language','technical')])
        for field in ('action', 'reason'):
            row = next(iter(record['duties'].values()))
            original = row[field]
            row[field] = 'Pending'
            self.assertFalse(w.reviewed(baseline, record))
            row[field] = original
        row['reason'] = 'new reason after approval'
        self.assertFalse(w.reviewed(baseline,record))

    def test_r3_pending_content(self):
        """REQ-WS-000-051"""
        key = ('release','1','Input')
        with self.assertRaisesRegex(ValueError, 'placeholder'):
            w.coverage([key], [(key,'Pending','')])

    def test_r4_criterion_bytes(self):
        """REQ-WS-000-053"""
        self.edit('| Text | Maximum |\n', '| Text | Maximum |\r\n')
        self.reject('criterion line ending')

    def test_version_state(self):
        """REQ-WS-000-058"""
        for value in ('0.01', '00.1', '-1.0', '1', '1.2.3', '1.٢'):
            with self.assertRaisesRegex(ValueError, 'syntax'):
                w.version_number(value)
        self.assertEqual(w.version_number('10.0'), (10, 0))
        self.assertEqual(w.version_state('open', False, False, True), 2)
        self.assertEqual(w.version_state('open', False, True, True), 4)
        self.assertEqual(w.version_state('none', True, False, False), 5)

    def test_section_move(self):
        """REQ-WS-000-049"""
        original = (self.root/'WS-000.md').read_text()
        register = json.loads((self.root/w.REGISTER).read_text())
        for filename, first, last in [('WS-000.md','## 17.', '## 18.'),
                                      (w.MODEL,'clause = "17";','clause = "18";'),
                                      (w.PROOFS,'verify(17,','verify(18,')]:
            path = self.root/filename
            text = path.read_text()
            path.write_text(text.replace(first, 'TEMP_MOVE').replace(last, first).replace('TEMP_MOVE',last))
        moved = (self.root/'WS-000.md').read_text()
        self.assertNotEqual(original, moved)
        register['text'] = w.hashlib.sha256(moved.encode()).hexdigest()
        (self.root/w.REGISTER).write_text(json.dumps(register))
        self.assertEqual(w.audit_draft(self.root), register['entries'].keys())

    def test_launch_plan(self):
        """REQ-WS-000-068"""
        self.assertTrue(w.launch_plan(1, 1, 0))
        self.assertFalse(w.launch_plan(0, 0, 0))
        self.assertFalse(w.launch_plan(2, 1, 0))
        self.assertFalse(w.launch_plan(1, 1, 1))

    def test_04_f01_contradictory_result(self):
        """REQ-WS-000-051"""
        self.edit('Write priority 4. Permit the editor to issue the record.',
                  'Write priority 1. Stop before review.', w.REGISTER)
        self.reject('operation result')

    def test_04_f02_old_reference(self):
        """REQ-WS-000-056"""
        self.edit('REQ-WS-000-028/1', 'REQ-WS-000-999/1', w.REGISTER)
        self.reject('historical criteria')

    def test_04_f03_query_substitution(self):
        """REQ-WS-000-055"""
        expected = next(iter(contracts.contract()['entries'].values()))['queries']
        with self.assertRaisesRegex(ValueError, 'retained queries'):
            contracts.query_record(expected, ['false']*3)

    def test_04_f04_caller_restriction(self):
        """REQ-WS-000-061"""
        expression = next(iter(contracts.contract()['entries'].values()))['queries'][0]
        with self.assertRaisesRegex(ValueError, 'restriction'):
            contracts.check_query(expression, [f'(and {expression} (distinct a 2147483647))'])

    def test_04_f05_missing_tables(self):
        """REQ-WS-000-055"""
        for table in ('cases','release_faults','transitions'):
            with self.assertRaisesRegex(ValueError, 'case table'):
                contracts.case_table(table, [])

    def test_04_f06_early_return(self):
        """REQ-WS-000-060"""
        with self.assertRaisesRegex(ValueError, 'missing regression observation'):
            contracts.observation(['ValueError'], [])

    def test_04_f07_short_launch_log(self):
        """REQ-WS-000-068"""
        binary = dict(path='normal', digest='a')
        plan = contracts.contract()['launches']
        with self.assertRaisesRegex(ValueError, 'compiler launch'):
            contracts.launches([dict(binary, **plan[0])], binary, plan)

    def test_04_f08_placeholder_versions(self):
        """REQ-WS-000-054"""
        required = contracts.contract()['tools']
        with self.assertRaisesRegex(ValueError, 'tool version'):
            contracts.check_tools(required, dict.fromkeys(required, 'Pending'))

    def test_04_f09_wrong_branch(self):
        """REQ-WS-000-058"""
        with mock.patch.object(w, 'version_state', return_value=3):
            self.reject('transition state')

    def test_04_r01_spaces(self):
        """REQ-WS-000-053"""
        path = self.root/'WS-000.md'
        original = path.read_text()
        for suffix in (' ', '  ', '\n'):
            path.write_text(original.replace('Use one term for one concept.', 'Use one term for one concept.'+suffix))
            register = contracts.contract()
            register['text'] = w.hashlib.sha256(path.read_bytes()).hexdigest()
            (self.root/w.REGISTER).write_text(json.dumps(register))
            self.reject('criterion')

    def test_04_r02_duplicate_keys(self):
        """REQ-WS-000-057"""
        for first, second in [('approve','reject'), ('reject','approve')]:
            value = '{"criteria":{"x":"%s","x":"%s"}}' % (first, second)
            with self.assertRaisesRegex(ValueError, 'duplicate field'):
                w.decode_record(value)

    def test_04_r03_closed_revision(self):
        """REQ-WS-000-058"""
        for status in ('released','abandoned'):
            self.assertEqual(w.version_state(status, True, True, False), 5)
        self.assertEqual(w.version_state('open', True, True, False), 1)

    def test_04_r04_date(self):
        """REQ-WS-000-062"""
        reviews = [dict(role=role, name=role, date='2026-01-02') for role in ('language','technical')]
        fixture = self.review_fixture(reviews)
        self.assertTrue(w.authorised(fixture))
        for date in ('20260101','2026-W01-4','2026-02-29'):
            fixture['appointments'][0]['date'] = date
            self.assertFalse(w.authorised(fixture))

    def test_04_r05_status(self):
        """REQ-WS-000-065"""
        event = self.closed('D','a'*64)
        self.assertTrue(w.closed_defect(event, 'fixture-technical','a'*64, []))
        self.assertFalse(w.closed_defect(dict(event,status='open'), 'fixture-technical','a'*64, []))
        old = list(event['events'])
        event['events'].append(dict(status='reopened',date='2026-01-03',reviewer='fixture-technical'))
        self.assertFalse(w.closed_defect(event,'fixture-technical','a'*64,old))
        self.assertFalse(w.closed_defect(dict(id='D',events=old),'fixture-technical','a'*64,event['events']))

    def test_04_r06_passage(self):
        """REQ-WS-000-067"""
        bad = dict(type='description', words=1, rule='999', decision='approve')
        self.assertFalse(w.language_record(dict(uncertain=['section 999'],language_decisions={'section 999':bad})))
        location, row = self.passage()
        for change in (dict(rule='999'),dict(quote='unrelated'),dict(end=9999999),dict(digest='a'*64)):
            self.assertFalse(w.language_record(dict(uncertain=[location],
                language_decisions={location:dict(row, **change)})))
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

`850d156c38adf4d2228e2c30effcb7c170803b4983e6292f34f082e405863057`

~~~~~~~~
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
~~~~~~~~

## verification/contracts.py

`bc9fbeeed485fd53be6da3da4b97b80a5bdd88cd7a916d1561187bff24083bd0`

~~~~~~~~
"""WS-000 sections 7, 8, 13, 14 and 16. Check observations against prior declarations."""
import hashlib
import json
from pathlib import Path

from verification.standard import require
from verification.ws000 import REGISTER, decode_record, meaningful, launch_plan, version_state, priority


def contract():
    return decode_record(Path(REGISTER).read_bytes())


def membership(expected, observed):
    require(sorted(expected) == sorted(observed) and len(set(expected)) == len(expected) > 0,
            'incorrect test membership')


def check_assertions(entry, events):
    expected = entry['cases']
    require(len(expected) == entry['assertions'] == len(events), 'missing assertion')
    for case, event in zip(expected, events, strict=True):
        require(json.dumps(case['input'], sort_keys=True) == json.dumps(event['input'], sort_keys=True)
                and case['expected'] is event['expected'] is event['actual'], 'wrong assertion case')
        require(event.get('id') == case['id'], 'wrong assertion id')


def check_query(expected, assertions):
    require(list(assertions) == [expected], 'additional solver restriction')


def check_example(arguments, example):
    require(bool(arguments) and set(arguments.values()) == set(example), 'incomplete counterexample')


def check_tools(required, versions):
    require(set(versions) == set(required) and all(meaningful(v)
                                                 for v in versions.values()), 'missing tool version')


def launches(events, binary, plan=None):
    if plan is None:
        plan = contract()['launches']
    differences = sum(item != dict(call, **binary) for item, call in zip(events, plan))
    require(launch_plan(len(plan), len(events), differences), 'wrong compiler launch')


def observation(required, events):
    require(required and all(events.count(name) >= required.count(name) for name in set(required)),
            'missing regression observation')


def query_record(declared, saved):
    require(len(declared) == 3 and saved == declared, 'wrong retained queries')


def case_table(name, rows):
    size = 32 if name == 'transitions' else 8
    require(len(rows) == size, 'missing case table')
    for index,row in enumerate(rows):
        if name == 'transitions':
            flags = [('none','open','released','abandoned')[index // 8],
                     *[bool(index & bit) for bit in (4,2,1)]]
            require(row == dict(flags=flags, state=version_state(*flags)), 'incorrect transition table')
        elif name == 'cases':
            flags = [bool(index & bit) for bit in (4,2,1)]
            i = priority(*flags)
            expected = [i if i < 4 else None, i == 4, ['eligibility',i], 'source unchanged']
            require(row == dict(flags=flags,result=i,outcome=expected), 'incorrect priority table')
        else:
            example = row['input']
            a,b,c,d,e,f,g = (int(example[k]) for k in 'abcdefg')
            require(example['p'] in ('True','False'), 'invalid boolean')
            checks = [a>0,b>0,c==a,d==b,e==a,f==b,g==0,example['p']=='True']
            require(checks == [i != index for i in range(8)], 'incorrect single release fault')


def compiler_identity(path):
    path = Path(path).resolve()
    return dict(path=str(path), digest=hashlib.sha256(path.read_bytes()).hexdigest())


def check_proofs(results, register):
    for table in ('cases','release_faults','transitions'):
        case_table(table, results[table])
    require(results['observations'].keys() == register['observations'].keys(), 'missing observations')
    for name, required in register['observations'].items():
        try:
            observation(required, results['observations'][name])
        except ValueError as exc:
            raise ValueError(f'{name}: {exc}, expected {required}, got {results["observations"][name]}') from exc
    membership(register['tests']['draft'], results['tests'])
    require(results['regressions'] == len(results['tests']), 'wrong regression count')
    require(results['proofs'].keys() == register['entries'].keys(), 'missing proof')
    for key, entry in register['entries'].items():
        row = results['proofs'][key]
        require(row['actual'] == row['expected'] == [-1, 1, 1] and row['function'] == entry['owner']
                and row['test'] == entry['test'] and row['removed'] and len(row['queries']) == 3,
                'incomplete proof result')
        query_record(entry['queries'], row['queries'])
        branches = {p[:-1]+'='+str(v) for p in entry['parameters'] if p.endswith('?') for v in (True,False)}
        require(row['branches'].keys() == branches, 'missing branch')
        for branch, example in row['branches'].items():
            param,value = branch.split('=')
            require(example[row['arguments'][param]] == value, 'wrong branch value')
        check_example(row['arguments'], row['valid'])
        check_example(row['arguments'], row['counterexample'])
        check_assertions(entry, row['assertions'])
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

`9e618edfecd88eca347c5add7b34383ee49b157238f835bbd8b732e6f7cee14e`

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
"verification/contracts.py" = ["8"]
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

`1da37cbc4b5aab832ec178f3401a8a218ab0c21fdddff9dac7e880658d8fe13b`

~~~~~~~~
"""WS-000 sections 1, 7, 9 and 10. Bind a completed run to its inputs."""
import hashlib
import shutil
from verification import contracts
import json
import os
import platform
import subprocess
import sys
import uuid
import re
from pathlib import Path

from verification.ws000 import decode_record, audit_draft, reviewed, priority, stages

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


def versions(full=None):
    tools = decode_record(Path('verification/toolchain.lock').read_text())['tools']
    result = {key: data['version'] for key, data in tools.items()}
    result['python'] = platform.python_version()
    for name in ('node', 'doxygen', 'cmake'):
        result[name] = subprocess.check_output([name, '--version'], text=True).splitlines()[0]
    vg = Path(os.environ.get('VANGUARD_DIR', '../Vanguard'))
    result['vanguard'] = digest(b''.join(f.read_bytes() for f in [vg/'vanguard.py', *sorted((vg/'vanguard').glob('*.py'))]))
    for folder in ['build', 'build/sanitised'] if (full if full is not None else os.getenv('WARSPITE_SANITISE') == 'ON') else ['build']:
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
    entries = decode_record((folder / 'compile_commands.json').read_text())
    if not entries or not all('-fsanitize=address,undefined' in item['command']
                              and '-fno-sanitize-recover=all' in item['command'] for item in entries):
        raise ValueError('missing sanitizer compiler options')
    binary = folder / 'warspite'
    symbols = subprocess.check_output(['nm', str(binary)], text=True)
    if '__asan_init' not in symbols or '__ubsan_handle_' not in symbols:
        raise ValueError('missing sanitizer instrumentation')
    return digest(binary.read_bytes())


def check_execution(output, name, binary, register):
    line, = [line for line in output.splitlines() if line.startswith(b'WS-EXEC ')]
    execution = decode_record(line[8:])
    contracts.membership(register['tests']['all'], execution['tests'])
    path = 'build/sanitised/warspite' if name == 'sanitised' else 'build/warspite'
    identity = dict(path=str(Path(path).resolve()), digest=binary)
    contracts.launches(execution['launches'], identity, register['launches'])


def valid_run(data):
    """Reject partial, stale, out-of-order and cross-run stage records."""
    try:
        run = data['run']
        if data['inputs'] != snapshot():
            return False
        if not re.fullmatch('[a-f0-9]{32}', run) or data['issue'] != '0.5':
            return False
        plan = CHECKS + EXTRA
        register = contracts.contract()
        contracts.check_tools(register['tools'], data['versions'])
        if data['versions'] != versions(full=True):
            return False
        contracts.check_proofs(data['results'], register)
        if any(digest((logs/run/'inputs'/file).read_bytes()) != expected
               for file, expected in data['inputs'].items()):
            return False
        rows = data['stages']
        if data['results']['run'] != run or not stages(len(plan), len(rows), 0):
            return False
        for name, stage in zip(plan, rows, strict=True):
            output = (logs/run/(name+'.log')).read_bytes()
            if name in ('conformance', 'sanitised'):
                check_execution(output, name, stage['binary'], register)
            if name == 'regression':
                ids = re.findall(r'^test_\w+ \(([^)]+)\)', output.decode(), re.M)
                contracts.membership(register['tests']['support'], ids)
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
    for source in inputs:
        dest = folder/'inputs'/source
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        if digest(dest.read_bytes()) != inputs[source]:
            raise SystemExit('changed input during archive')
    rows = []
    env = dict(os.environ, WS_RUN=run)
    env.pop('WARSPITE_TEST_BINARY', None)
    plan = CHECKS + (EXTRA if env.get('WARSPITE_SANITISE') == 'ON' else [])
    declared = contracts.contract()['commands']
    actual = {name: ['{python}' if v == sys.executable else '{vanguard}' if v.endswith('/vanguard.py') else v
                     for v in command] for name, command in commands().items()}
    if list(declared) != CHECKS + EXTRA or declared != actual:
        raise SystemExit('undeclared stage command')
    for name in plan:
        command = commands()[name]
        if name == 'sanitised':
            env['WARSPITE_TEST_BINARY'] = str(Path('build/sanitised/warspite').resolve())
        proc = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (folder/(name+'.log')).write_bytes(proc.stdout)
        if proc.returncode:
            failure = dict(run=run, stage=name, command=command, status=proc.returncode,
                           input=signature(inputs), output=digest(proc.stdout), completed=rows)
            (folder/'failure.json').write_text(json.dumps(failure, indent=2)+'\n')
        sys.stdout.buffer.write(proc.stdout)
        sys.stdout.buffer.flush()
        if proc.returncode:
            raise SystemExit(f'{name} failed with status {proc.returncode}')
        row = dict(stage=name, run=run, input=signature(inputs), command=command,
                   output=digest(proc.stdout), status=proc.returncode)
        if name in ('conformance', 'sanitised', 'regression'):
            if not re.search(rb'Ran [1-9]\d* tests? in .+?\s+OK\s*$', proc.stdout.partition(b'WS-EXEC ')[0]):
                raise SystemExit('missing test results')
        if name in ('rebuild', 'sanitised'):
            row['binary'] = instrumentation()
        if name in ('compile', 'conformance'):
            row['binary'] = digest(Path('build/warspite').read_bytes())
        if name in ('conformance', 'sanitised'):
            try:
                check_execution(proc.stdout, name, row['binary'], contracts.contract())
            except (ValueError, KeyError, TypeError) as error:
                failure = dict(**row, reason=str(error), completed=rows)
                (folder/'failure.json').write_text(json.dumps(failure, indent=2)+'\n')
                raise SystemExit(f'{name}: {error}') from error
        if name == 'sysml-verify':
            results = decode_record(proofs.read_text())
            if results['run'] != run:
                raise SystemExit('wrong proof run')
            row['proofs'] = signature(results)
        rows.append(row)
        if snapshot() != inputs:
            raise SystemExit(f'Inputs changed during {name}')
    data = dict(issue='0.5', run=run, inputs=inputs, stages=rows, versions=versions(),
                asan_options=env.get('ASAN_OPTIONS', ''), results=results)
    if 'sanitised' in plan:
        contracts.check_tools(contracts.contract()['tools'], data['versions'])
    if 'sanitised' in plan and not valid_run(data):
        raise SystemExit('incomplete run evidence')
    (folder / 'proofs.json').write_bytes(proofs.read_bytes())
    (folder / 'WS-000.md').write_bytes(Path('WS-000.md').read_bytes())
    (folder / 'evidence.json').write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
    report.write_bytes((folder / 'evidence.json').read_bytes())
    evaluate()


def read_object(path):
    data = decode_record(path.read_bytes())
    if not isinstance(data, dict):
        raise ValueError('expected an object')
    return data


def defect_history():
    """Every retained sequence must be a prefix of the current sequence."""
    known = {}
    for path in logs.glob('*/reviews/*.json'):
        outcome = read_object(path)
        if signature(outcome) != path.stem:
            raise ValueError('modified history')
        rows = outcome['review_record'].get('defects', [])
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get('id'),str) or not row['id'].strip():
                continue
            prior = known.setdefault(row['id'], [])
            events = row.get('events', [])
            if not isinstance(events,list):
                continue
            common = min(len(events),len(prior))
            if events[:common] != prior[:common]:
                raise ValueError('inconsistent defect history')
            if len(events) > len(prior):
                known[row['id']] = events
    return known


def publish(payload):
    temporary = decision.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    try:
        temporary.write_text(payload)
        temporary.replace(decision)
    finally:
        temporary.unlink(missing_ok=True)


def evaluate():
    """Evaluate in priority order. Never consult decisions after an evidence error."""
    decision.unlink(missing_ok=True)
    baseline = dict(text=None, evidence=None, passed=False)
    records = {}
    result = 1
    try:
        current = snapshot()
        raw = report.read_bytes()
        data = decode_record(raw)
        baseline.update(text=current['WS-000.md'], evidence=digest(raw))
        baseline['passed'] = (current == data['inputs'] and data['results'] == read_object(proofs)
                              and valid_run(data) and data['results']['proofs'].keys() == audit_draft(Path('.')))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        pass
    if baseline['passed']:
        try:
            records = read_object(Path('verification/decisions.json'))
        except (OSError, ValueError):
            records = {}
        result = 2
        if reviewed(baseline, dict(records, defects=[])):
            try:
                result = priority(False, False, not reviewed(baseline, records, defect_history()))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                result = 3
    outcome = dict(**baseline, eligible=result == 4, priority=result, review_record=records)
    payload = json.dumps(outcome, indent=2) + '\n'
    if baseline['passed']:
        history = logs/data['run']/'reviews'
        history.mkdir(exist_ok=True)
        (history/(signature(outcome)+'.json')).write_text(payload)
    publish(payload)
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

`b46dd842bf2b5a745304779e49d3c604034c6d9c8ae5180a14d9346433da15ae`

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
from verification import contracts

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


def query(expr, plan=None, captures=None):
    solver = z.Solver()
    solver.set(timeout=2000)
    solver.add(expr)
    submitted = [term.sexpr() for term in solver.assertions()]
    contracts.check_query(expr.sexpr(), submitted)
    if plan is not None:
        contracts.check_query(plan, submitted)
        captures.append(submitted[0])
    result = solver.check()
    if result == z.unsat:
        return -1, {}
    if result != z.sat:
        raise ValueError(solver.reason_unknown())
    model = solver.model()
    values = {str(x): str(model.eval(x, model_completion=True)) for x in z.z3util.get_vars(expr)}
    if not z.is_true(model.eval(expr, model_completion=True)):
        raise ValueError('invalid solver example')
    return 1, values


def verify(section, function, inputs, reject):
    name = function.__name__
    key = sections[str(section)][0]
    if register[key]['owner'] != name:
        raise ValueError('wrong section owner')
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
    declared_queries = register[key]['queries']
    captured = []
    disagreement, example = query(accept == reject, declared_queries[0], captured)
    witness, valid = query(z.And(accept, z.Not(reject)), declared_queries[1], captured)
    # Keep the domain and original property fixed. Only the implementation changes.
    fault_query = z.And(mutant(*inputs), reject, z.Not(accept))
    fault, counterexample = query(fault_query, declared_queries[2], captured)
    results = [disagreement, witness, fault]
    if results != [-1, 1, 1] or not rules.proof(*results):
        raise ValueError(f'{key} failed {results} {example}')
    records[key] = dict(section=section, function=name, test='test_'+name,
                        expected=[-1, 1, 1], actual=results, valid=valid, branches=examples,
                        arguments=dict(zip(inspect.signature(function).parameters, map(str, inputs))),
                        removed=removed, counterexample=counterexample,
                        queries=captured)
    saved = records[key]['counterexample']
    contracts.check_example(records[key]['arguments'], saved)
    values = [z.BoolVal({'True':True, 'False':False}[saved[str(v)]]) if z.is_bool(v)
              else z.IntVal(saved[str(v)]) for v in inputs]
    replay = z.And(mutant(*values), z.Not(function(*values)),
                   z.substitute(reject, *zip(inputs, values)))
    if not z.is_true(z.simplify(replay)):
        raise ValueError('fault example does not reproduce')


ids = rules.audit_draft(ROOT)
sections = rules.extract((ROOT/'WS-000.md').read_text(), 'WS-000')
register = contracts.contract()['entries']
a, b, c, d, e, f, g = z.Ints('a b c d e f g')
p, q, r = z.Bools('p q r')
verify(1, rules.document, (a, b), z.Or(a <= 0, a > 2**256, b != a))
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

# Compare the executable state selector with the table on all boolean combinations.
status = z.Int('status')
revision, released, breaking = z.Bools('revision released breaking')
invalid = z.Or(z.And(status == 0, released), z.And(status == 2, z.Not(released)),
               z.And(revision, status != 1))
state_rule = z.If(invalid, 5, z.If(status == 0, 0, z.If(revision, 1,
                  z.If(z.Not(released), 2, z.If(breaking, 4, 3)))))
transitions = []
for mask in range(32):
    flags = [('none', 'open', 'released', 'abandoned')[mask // 8],
             *[bool(mask & bit) for bit in (4, 2, 1)]]
    chosen = rules.version_state(*flags)
    binding = [status == mask // 8] + [v == flag for v, flag in zip((revision,released,breaking), flags[1:])]
    if query(z.And(*binding, state_rule != chosen))[0] != -1:
        raise ValueError('wrong version state')
    transitions.append(dict(flags=flags,state=chosen))

# A non-initial version has at least one positive component.
base = z.And(a >= 0, b >= 0, a + b > 0)
version_guards = [z.And(e == 0, a == 0, b == 0)] + [z.And(e == i, base) for i in range(1, 5)]
version_guards.append(z.Not(z.Or(version_guards)))
if query(z.Sum([z.If(x, 1, 0) for x in version_guards]) != 1)[0] != -1:
    raise ValueError('version cases overlap')
verify(11, rules.version, (a, b, c, d, e),
       z.Not(z.Or(z.And(version_guards[0], c == 0, d == 1),
                  z.And(version_guards[1], c == a, d == b),
                  z.And(z.Or(*version_guards[2:4]), c == a, d == b+1),
                  z.And(version_guards[4], c == a+1, d == 0))))
if query(z.And(rules.version(a,b,c,d,e), rules.version(a,b,f,g,e), z.Or(c != f, d != g)))[0] != -1:
    raise ValueError('two version results')
verify(12, rules.partition, (a, b), z.Or(a != 1, b != 1))
verify(13, rules.executed, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(14, rules.domain, (a, b, c), z.Or(a < 1, a != b, c != 0))
verify(15, rules.appointed, (a, b, c, p), z.Or(a <= 0, b <= 0, c <= 0, b == c, z.Not(p)))
verify(16, rules.stages, (a, b, c), z.Or(a < 1, a != b, c != 0))

verify(17, rules.authority, (p, q, r), z.Or(z.Not(p), z.And(q, z.Not(r))))
verify(18, rules.closure, (a, b, c), z.Or(a != 0, b != 0, c != 0))
verify(19, rules.duty, (a, p, q, r), z.Or(a != 1, z.Not(p), z.Not(q), z.Not(r)))
verify(20, rules.language, (a, b, c), z.Or(a < 0, b != a, c != 0))

verify(21, rules.launch_plan, (a, b, c), z.Or(a < 1, a != b, c != 0))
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
    matches = [[(i if i < 4 else None, i == 4, ('eligibility', i), 'source unchanged')]
               for i, guard in enumerate(guards, 1)
               if query(z.And(*assignment, guard))[0] == 1]
    if not rules.unique_outcome(matches) or matches[0][0][2][1] != selected:
        raise ValueError('ambiguous release outcome')
    cases.append(dict(flags=flags, result=selected, outcome=json.loads(json.dumps(matches[0][0]))))

class Observed(unittest.TextTestResult):
    """Capture returns and assertion outcomes from the named test itself."""
    def startTest(self, case):
        super().startTest(case)
        observed.append(case.id())
        self.pending = None
        self.events = []
        self.method = getattr(case, case._testMethodName).__code__
        self.key = case.shortDescription()
        name = records[self.key]['function']
        self.target = getattr(rules, name)
        self.primary = case._testMethodName == 'test_'+name
        self.active_case = case
        self.completed = []
        self.original = sys.getprofile()
        sys.setprofile(self.observe)

    def observe(self, frame, event, value):
        if event == 'return':
            if frame.f_code is unittest.case._AssertRaisesContext.__exit__.__code__ and value is True:
                self.completed.append(frame.f_locals['exc_type'].__name__)
            if frame.f_code.co_name.startswith('assert') and frame.f_locals.get('self') is self.active_case:
                self.completed.append(frame.f_code.co_name)
        if not self.primary or frame.f_back is None or frame.f_back.f_code is not self.method:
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
            if os.getenv('WS_RUN'):
                with (ROOT/'build/verification/runs'/os.environ['WS_RUN']/'assertions.jsonl').open('a') as log:
                    print(json.dumps(dict(key=self.key, test=self.method.co_name, index=len(self.events),
                                          run=os.environ['WS_RUN'], **self.events[-1])), file=log)
            self.pending = None

    def stopTest(self, case):
        sys.setprofile(self.original)
        observations[case.id()] = self.completed
        if self.primary:
            records[self.key]['assertions'] = self.events
        super().stopTest(case)


observed = []
observations = {}
suite = unittest.defaultTestLoader.loadTestsFromModule(test_ws000)
result = unittest.TextTestRunner(resultclass=Observed).run(suite)
if not result.wasSuccessful() or result.skipped or result.expectedFailures:
    raise ValueError('WS-000 regression failed')
for key, row in records.items():
    events = row.get('assertions', [])
    for event, declaration in zip(events, register[key]['cases'], strict=True):
        event['id'] = declaration['id']
    contracts.check_assertions(register[key], events)
    failures = sum(x['actual'] != x['expected'] for x in events)
    if not rules.executed(register[key]['assertions'], len(events), failures):
        raise ValueError(f'{key} expected {register[key]["assertions"]} assertions, observed {len(events)}')
target = ROOT / 'build/verification/ws000-proofs.json'
target.parent.mkdir(parents=True, exist_ok=True)
data = dict(observations=observations, proofs=records, tests=observed, regressions=result.testsRun,
    run=os.getenv('WS_RUN'), transitions=transitions, release_faults=release_faults, cases=cases)
contracts.check_proofs(data, contracts.contract())
target.write_text(json.dumps(data, indent=2) + '\n')
~~~~~~~~

## verification/standard.py

`8cd41caca832277c7ff0fb4ac5e13d8bf5c9a4a735eea5e9b9ef61cd7c9482eb`

~~~~~~~~
"""Check the Warspite-specific standard links before Vanguard validates SysML."""
import re
import json
import subprocess
from unittest.mock import patch
import os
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
    from verification import contracts
    observed, launches = [], []

    class Observed(unittest.TextTestResult):
        def startTest(self, case):
            super().startTest(case)
            observed.append(case.id())

    def launch(event, args):
        if event == 'subprocess.Popen' and Path(args[0]).name == 'warspite':
            launches.append(dict(contracts.compiler_identity(args[0]), test=observed[-1],
                                 position=len(launches)+1))

    execute = subprocess.run

    def track(*args, **kwargs):
        start = len(launches)
        result = execute(*args, **kwargs)
        if len(launches) != start:
            launches[start]['status'] = result.returncode
        return result

    sys.addaudithook(launch)
    with patch.object(subprocess, "run", track):
        result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    contracts.membership(contracts.contract()['tests']['all'], observed)
    expected = Path(os.environ.get('WARSPITE_TEST_BINARY', 'build/warspite'))
    contracts.launches(launches, contracts.compiler_identity(expected))
    print('WS-EXEC ' + json.dumps(dict(tests=observed, launches=launches)))
    require(result.wasSuccessful() and not result.skipped and not result.expectedFailures,
            'conformance tests must all pass')


if __name__ == '__main__':
    run()
~~~~~~~~

## verification/test_standard.py

`0f40184424cf39ebc0a6482a2c9f312e3e4d0d2e295f0862ba4e2d852c9396d4`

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
        spec.write_text(spec.read_text().replace('0.5 · Draft', '0.5 · Released'))
        with self.assertRaisesRegex(ValueError, 'release requires'):
            audit(self.root)

    def test_missing_decision_proof(self):
        traces = self.root / 'models/sysml/drafting_verification.sysml'
        traces.write_text(traces.read_text().replace('verification/smt/ws000.py', '', 1))
        with self.assertRaisesRegex(ValueError, 'missing decision proof'):
            audit(self.root)

    def test_duplicate_drafting_id(self):
        spec = self.root / 'WS-000.md'
        spec.write_text(spec.read_text().replace('REQ-WS-000-050', 'REQ-WS-000-049'))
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

`a0b73dd902c36f49ba463672ff42e383dbb1432b6aeee48a310fc062c89d690d`

~~~~~~~~
{
  "issue": "0.5",
  "previous": "0.4",
  "references": [
    [
      "writing rules and dictionary",
      "https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf"
    ],
    [
      "0.4",
      "history/WS-000/0.4/WS-000.md"
    ],
    [
      "register",
      "verification/ws000-register.json"
    ],
    [
      "verification record",
      "verification/WS-000.md"
    ],
    [
      "review",
      "docs/reviews/WS-000-0.4.md"
    ]
  ],
  "entries": {
    "REQ-WS-000-048": {
      "owner": "document",
      "criterion_digests": {
        "REQ-WS-000-048/1": "bf3c780fd69b8ceb931ae05ecb1a0e46c5832512de8b30a58cdeef16a672a49b",
        "REQ-WS-000-048/2": "916f1c3c91f658ea5f512a7d9e41de86e4cc5da548d4150fedcf6fb8446293b3",
        "REQ-WS-000-048/3": "c64e5c32ee196a75b67a86077f6155e6469abdc394a466650ac11b9db3b74cef",
        "REQ-WS-000-048/4": "9a4a12ea58d026e0e5bae2668f920cd5bc4f7e32e1af26b773adf541f4d2bba2",
        "REQ-WS-000-048/5": "4095163afdc29f26a33055ae6c8c8a5a1420b28b9685fdbdbe64fb41b6ddf852"
      },
      "reason": "The earlier comparison did not specify rejection above the largest encoded reference.",
      "parameters": [
        "recorded",
        "current"
      ],
      "test": "test_document",
      "sentence": "The editor must give each revision a reference to all its source bytes.",
      "assertions": 7,
      "cases": [
        {
          "id": "document-1",
          "input": {
            "recorded": 1,
            "current": 1
          },
          "expected": true
        },
        {
          "id": "document-2",
          "input": {
            "recorded": 1,
            "current": 2
          },
          "expected": false
        },
        {
          "id": "document-3",
          "input": {
            "recorded": 0,
            "current": 0
          },
          "expected": false
        },
        {
          "id": "document-4",
          "input": {
            "recorded": 2,
            "current": 2
          },
          "expected": true
        },
        {
          "id": "document-5",
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639935,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639935
          },
          "expected": true
        },
        {
          "id": "document-6",
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639936,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639936
          },
          "expected": true
        },
        {
          "id": "document-7",
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639937,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639937
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0)\n        (<= a\n            115792089237316195423570985008687907853269984665640564039457584007913129639936)\n        (= a b))\n   (or (<= a 0)\n       (> a\n          115792089237316195423570985008687907853269984665640564039457584007913129639936)\n       (distinct b a)))",
        "(and (> a 0)\n     (<= a\n         115792089237316195423570985008687907853269984665640564039457584007913129639936)\n     (= a b)\n     (not (or (<= a 0)\n              (> a\n                 115792089237316195423570985008687907853269984665640564039457584007913129639936)\n              (distinct b a))))",
        "(let ((a!1 (not (and (and (> a 0)\n                          (<= a\n                              115792089237316195423570985008687907853269984665640564039457584007913129639936))\n                     (= a b)))))\n  (and (and (> a 0)\n            (<= a\n                115792089237316195423570985008687907853269984665640564039457584007913129639936))\n       true\n       (or (<= a 0)\n           (> a\n              115792089237316195423570985008687907853269984665640564039457584007913129639936)\n           (distinct b a))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-028",
      "affected": [
        "REQ-WS-000-048/1",
        "REQ-WS-000-048/2",
        "REQ-WS-000-048/3",
        "REQ-WS-000-048/4",
        "REQ-WS-000-048/5"
      ],
      "previous_criteria": [
        "REQ-WS-000-028/1",
        "REQ-WS-000-028/2",
        "REQ-WS-000-028/3",
        "REQ-WS-000-028/4"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-048/5"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-028/2",
            "REQ-WS-000-048/2"
          ]
        ]
      }
    },
    "REQ-WS-000-049": {
      "owner": "identifier",
      "criterion_digests": {
        "REQ-WS-000-049/1": "6e314b985369a5d157162e08c0a344bc36fd0e840ffd74b27c84001ba5d92935",
        "REQ-WS-000-049/2": "963722cd2dc9b6144d920c8bd5a4717e7ce9e6d60f51d9f250ccef323a45cad3",
        "REQ-WS-000-049/3": "85aed489f68aeb4c2877d2e4b209d4a4eae16921a6ca2338bad2e704934861ed",
        "REQ-WS-000-049/4": "1543d73c943f5b5422b54c016b0ce784c62450ef8c7d1b9c23ee3a79f3171b98",
        "REQ-WS-000-049/5": "8fc28290847ce8c0b95e0c30d0ed3f0b188532a9483551ab0259aac53919dabc"
      },
      "reason": "A reader repair alone now requires an explicit distinction from a change of obligation.",
      "parameters": [
        "count",
        "previous_owner",
        "owner",
        "retired?"
      ],
      "test": "test_identifier",
      "sentence": "Each requirement must have a permanent identifier that no other requirement uses.",
      "assertions": 4,
      "cases": [
        {
          "id": "identifier-1",
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "expected": true
        },
        {
          "id": "identifier-2",
          "input": {
            "count": 2,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "expected": false
        },
        {
          "id": "identifier-3",
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 4,
            "retired": false
          },
          "expected": false
        },
        {
          "id": "identifier-4",
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": true
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)))\n   (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p))",
        "(let ((a!1 (not (or (distinct a 1)\n                    (<= c 0)\n                    (and (distinct b 0) (distinct b c))\n                    p))))\n  (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)) a!1))",
        "(let ((a!1 (not (and (and (= a 1) (> c 0)) (= p false) (or (= b 0) (= b c))))))\n  (and (and (= a 1) (> c 0))\n       true\n       (or (= b 0) (= b c))\n       (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p)\n       a!1))"
      ],
      "replaces": "REQ-WS-000-029",
      "affected": [
        "REQ-WS-000-049/1",
        "REQ-WS-000-049/2",
        "REQ-WS-000-049/3",
        "REQ-WS-000-049/4",
        "REQ-WS-000-049/5"
      ],
      "previous_criteria": [
        "REQ-WS-000-029/1",
        "REQ-WS-000-029/2",
        "REQ-WS-000-029/3",
        "REQ-WS-000-029/4"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-049/5"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-050": {
      "owner": "obligation",
      "criterion_digests": {
        "REQ-WS-000-050/1": "3c71a32db740e440419469235ab06545f6fe0cb944ab38c763a70eecdfbf545f",
        "REQ-WS-000-050/2": "180b717eb24707fa670891a90c784e023fa2d540e3cea18cc4233093457437a7"
      },
      "reason": "Two fields of one decision can now share an identifier even when each field can fail.",
      "parameters": [
        "sentences",
        "mandatory",
        "other",
        "duties"
      ],
      "test": "test_obligation",
      "sentence": "Each requirement must give one obligation in one sentence.",
      "assertions": 2,
      "cases": [
        {
          "id": "obligation-1",
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 1
          },
          "expected": true
        },
        {
          "id": "obligation-2",
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 2
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= d 1) (= a 1) (= b 1) (= c 0))\n   (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1)))",
        "(and (= d 1)\n     (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))))",
        "(let ((a!1 (and (= a 1) (= b 1) (= c 0))))\n  (and true\n       a!1\n       (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))\n       (not (and (= d 1) a!1))))"
      ],
      "replaces": "REQ-WS-000-030",
      "affected": [
        "REQ-WS-000-050/1",
        "REQ-WS-000-050/2"
      ],
      "previous_criteria": [
        "REQ-WS-000-030/1",
        "REQ-WS-000-030/2"
      ],
      "changes": {
        "added": [],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-030/2",
            "REQ-WS-000-050/2"
          ]
        ]
      }
    },
    "REQ-WS-000-051": {
      "owner": "complete",
      "criterion_digests": {
        "REQ-WS-000-051/1": "e5d11b51d2f7597a897826e10752c973a9a9ea695c2dc70da08033ce0967ee92",
        "REQ-WS-000-051/2": "84fe2bb7e79cee762d77aa46899e21e4e2c64481907c03f7d5cba503617de27c",
        "REQ-WS-000-051/3": "3f70b4ec274502e3ec757d67f6c12f7018ff204edd7f7f8c7898192c98270d1e",
        "REQ-WS-000-051/4": "1fb8df2c777389d93348863a322d7b5275696c73ebeeeae3517242a52f385b63",
        "REQ-WS-000-051/5": "80beefd56ea7de574f322f38c12bbe69be141c3f1d1dc3c9b775905c7051093c",
        "REQ-WS-000-051/6": "eae14444f40164489779ae603e53e7945c46e2a65065558455a0c1de7f318bf7"
      },
      "reason": "A numeric example alone no longer defines a general result.",
      "parameters": [
        "specified",
        "excluded",
        "reasons",
        "essential?"
      ],
      "test": "test_complete",
      "sentence": "The author must specify the result of each operation for all input conditions.",
      "assertions": 5,
      "cases": [
        {
          "id": "complete-1",
          "input": {
            "specified": 1,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "expected": true
        },
        {
          "id": "complete-2",
          "input": {
            "specified": 0,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "expected": false
        },
        {
          "id": "complete-3",
          "input": {
            "specified": 1,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "expected": false
        },
        {
          "id": "complete-4",
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": true
          },
          "expected": false
        },
        {
          "id": "complete-5",
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "expected": true
        }
      ],
      "queries": [
        "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (= (and (>= a 0) (>= b 0) (= (+ a b) 1) (= c b) (or (= p false) (= b 0))) a!1))",
        "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (and (>= a 0)\n       (>= b 0)\n       (= (+ a b) 1)\n       (= c b)\n       (or (= p false) (= b 0))\n       (not a!1)))",
        "(let ((a!1 (and (>= a 0) (>= b 0) (= (+ a b) 1)))\n      (a!2 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n(let ((a!3 (not (and a!1 (= c b) (or (= p false) (= b 0))))))\n  (and a!1 true (or (= p false) (= b 0)) a!2 a!3)))"
      ],
      "replaces": "REQ-WS-000-031",
      "affected": [
        "REQ-WS-000-051/1",
        "REQ-WS-000-051/2",
        "REQ-WS-000-051/3",
        "REQ-WS-000-051/4",
        "REQ-WS-000-051/5",
        "REQ-WS-000-051/6"
      ],
      "previous_criteria": [
        "REQ-WS-000-031/1",
        "REQ-WS-000-031/2",
        "REQ-WS-000-031/3",
        "REQ-WS-000-031/4",
        "REQ-WS-000-031/5"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-051/6"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-052": {
      "owner": "writing",
      "criterion_digests": {
        "REQ-WS-000-052/1": "cafa36fcc1ed3cf14e285b3914b401a0ad39b70478fdd85245b2fb4afd306267",
        "REQ-WS-000-052/2": "1ec97f37d179d310ed573f69390516efd460f66996d81b15c4e2f17108e00709",
        "REQ-WS-000-052/3": "9f2667d54b0f8d7047a653f4d602ae383a15dd31cb7938c84f68e196c152f586",
        "REQ-WS-000-052/4": "22e56acaf63053948c6d5bf5fe205bb1a91de6cecae9a4836cf8beb4d9cf4985",
        "REQ-WS-000-052/5": "c439013d7cb599a0d88cecaeb402dc5062be4a73e725b871abe01838828a8349",
        "REQ-WS-000-052/6": "6519d3daf5fef9489566796e57ee475a474f4705a5d09881559d31e25b8dbbc1"
      },
      "reason": "A term classification list is now necessary for review.",
      "parameters": [
        "instruction?",
        "words",
        "sentences"
      ],
      "test": "test_writing",
      "sentence": "The author must obey the rules of Simplified Technical English, Issue 9.",
      "assertions": 13,
      "cases": [
        {
          "id": "writing-1",
          "input": {
            "instruction": true,
            "words": 1,
            "sentences": 1
          },
          "expected": true
        },
        {
          "id": "writing-10",
          "input": {
            "instruction": true,
            "words": 0,
            "sentences": 1
          },
          "expected": false
        },
        {
          "id": "writing-11",
          "input": {
            "instruction": false,
            "words": 0,
            "sentences": 1
          },
          "expected": false
        },
        {
          "id": "writing-12",
          "input": {
            "instruction": true,
            "words": 1,
            "sentences": 0
          },
          "expected": false
        },
        {
          "id": "writing-13",
          "input": {
            "instruction": false,
            "words": 2,
            "sentences": 2
          },
          "expected": true
        },
        {
          "id": "writing-2",
          "input": {
            "instruction": true,
            "words": 19,
            "sentences": 5
          },
          "expected": true
        },
        {
          "id": "writing-3",
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 6
          },
          "expected": true
        },
        {
          "id": "writing-4",
          "input": {
            "instruction": true,
            "words": 21,
            "sentences": 6
          },
          "expected": false
        },
        {
          "id": "writing-5",
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 7
          },
          "expected": false
        },
        {
          "id": "writing-6",
          "input": {
            "instruction": false,
            "words": 24,
            "sentences": 5
          },
          "expected": true
        },
        {
          "id": "writing-7",
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 6
          },
          "expected": true
        },
        {
          "id": "writing-8",
          "input": {
            "instruction": false,
            "words": 26,
            "sentences": 6
          },
          "expected": false
        },
        {
          "id": "writing-9",
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 7
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6))\n   (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))",
        "(let ((a!1 (not (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))))\n  (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6) a!1))",
        "(let ((a!1 (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0))))\n  (and a!1\n       true\n       (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25)))\n       (not (and a!1 (<= b 6)))))"
      ],
      "replaces": "REQ-WS-000-032",
      "affected": [
        "REQ-WS-000-052/1",
        "REQ-WS-000-052/2",
        "REQ-WS-000-052/3",
        "REQ-WS-000-052/4",
        "REQ-WS-000-052/5",
        "REQ-WS-000-052/6"
      ],
      "previous_criteria": [
        "REQ-WS-000-032/1",
        "REQ-WS-000-032/2",
        "REQ-WS-000-032/3",
        "REQ-WS-000-032/4",
        "REQ-WS-000-032/5",
        "REQ-WS-000-032/6"
      ],
      "changes": {
        "added": [],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-032/4",
            "REQ-WS-000-052/4"
          ],
          [
            "REQ-WS-000-032/6",
            "REQ-WS-000-052/6"
          ]
        ]
      }
    },
    "REQ-WS-000-053": {
      "owner": "matching",
      "criterion_digests": {
        "REQ-WS-000-053/1": "97632d172b0efb65d0d8877d7a7a3c7d5642aec1d8624ca72f076dfb0c7b24ec",
        "REQ-WS-000-053/2": "8b1c94dc86e371dfb7a4d4c71d8b271b7bd3481aecda944f31b538e1bc4e0cbf",
        "REQ-WS-000-053/3": "0b3ceb426aab95f116c8a62113858873a742393cb45edb6f9b6d4e606e06b1a1",
        "REQ-WS-000-053/4": "f253d5cab5d6b11890dbce95785ed56d6c0c643ec91ea122d2a865ba69660675",
        "REQ-WS-000-053/5": "b2d374b6dc9db3f49faa95fdba5b1f25fdab75b87f665f7a710f6bf9d0c0fcf2",
        "REQ-WS-000-053/6": "97b677d9ed8021550bd3dd41616393b1368254555880413b581fa9c52ecb39c1",
        "REQ-WS-000-053/7": "76f09720feac2e25663561788282f4420e8cecf99035512c129ee75ad24dfe57"
      },
      "reason": "An extra empty line now needs an explicit rejection before block comparison.",
      "parameters": [
        "source_count",
        "model_count",
        "differences"
      ],
      "test": "test_matching",
      "sentence": "Each model entry must refer to one source requirement with its acceptance criteria.",
      "assertions": 4,
      "cases": [
        {
          "id": "matching-1",
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 0
          },
          "expected": true
        },
        {
          "id": "matching-2",
          "input": {
            "source_count": 0,
            "model_count": 1,
            "differences": 0
          },
          "expected": false
        },
        {
          "id": "matching-3",
          "input": {
            "source_count": 1,
            "model_count": 2,
            "differences": 0
          },
          "expected": false
        },
        {
          "id": "matching-4",
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 1) (= b 1) (= c 0))\n   (or (distinct a b) (distinct a 1) (distinct c 0)))",
        "(and (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a b) (distinct a 1) (distinct c 0))))",
        "(let ((a!1 (not (and (and (= a 1) (= b 1)) (= c 0)))))\n  (and (and (= a 1) (= b 1))\n       true\n       (or (distinct a b) (distinct a 1) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-033",
      "affected": [
        "REQ-WS-000-053/1",
        "REQ-WS-000-053/2",
        "REQ-WS-000-053/3",
        "REQ-WS-000-053/4",
        "REQ-WS-000-053/5",
        "REQ-WS-000-053/6",
        "REQ-WS-000-053/7"
      ],
      "previous_criteria": [
        "REQ-WS-000-033/1",
        "REQ-WS-000-033/2",
        "REQ-WS-000-033/3",
        "REQ-WS-000-033/4",
        "REQ-WS-000-033/5",
        "REQ-WS-000-033/6"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-053/7"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-033/2",
            "REQ-WS-000-053/2"
          ],
          [
            "REQ-WS-000-033/4",
            "REQ-WS-000-053/4"
          ],
          [
            "REQ-WS-000-033/5",
            "REQ-WS-000-053/5"
          ],
          [
            "REQ-WS-000-033/6",
            "REQ-WS-000-053/6"
          ]
        ]
      }
    },
    "REQ-WS-000-054": {
      "owner": "evidence",
      "criterion_digests": {
        "REQ-WS-000-054/1": "a594387c623ff6989172bb73f7227b6149494f7049024741eba3441cb44a753e",
        "REQ-WS-000-054/2": "68ab0a47c2fd14044a170d2ef453ab9148887dc26eea301c925799b3107221c1",
        "REQ-WS-000-054/3": "ada4f39a5b68068c89b53279783596f747d846c49306d3cd1887f7111bfe5d56",
        "REQ-WS-000-054/4": "58e672c07fc1ce5376dcb434aa6342c8f3a382d1c0762a6f0d610fe127adc272",
        "REQ-WS-000-054/5": "a0e293f70bae623a39e76b4390026f994e8c1568876bdab808fb7d7f47256597"
      },
      "reason": "A supplied tool version now needs comparison with the detected tool.",
      "parameters": [
        "traces",
        "owner",
        "proof_owner",
        "test_owner"
      ],
      "test": "test_evidence",
      "sentence": "The verifier must connect each requirement to the evidence for its own acceptance decision.",
      "assertions": 3,
      "cases": [
        {
          "id": "evidence-1",
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 4
          },
          "expected": true
        },
        {
          "id": "evidence-2",
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 10,
            "test_owner": 4
          },
          "expected": false
        },
        {
          "id": "evidence-3",
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 10
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 1) (> b 0) (= c b) (= d b))\n   (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b)))",
        "(and (= a 1)\n     (> b 0)\n     (= c b)\n     (= d b)\n     (not (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))))",
        "(let ((a!1 (and (= a 1) (> b 0) (= c b))))\n  (and a!1\n       true\n       (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))\n       (not (and a!1 (= d b)))))"
      ],
      "replaces": "REQ-WS-000-034",
      "affected": [
        "REQ-WS-000-054/1",
        "REQ-WS-000-054/2",
        "REQ-WS-000-054/3",
        "REQ-WS-000-054/4",
        "REQ-WS-000-054/5"
      ],
      "previous_criteria": [
        "REQ-WS-000-034/1",
        "REQ-WS-000-034/2",
        "REQ-WS-000-034/3",
        "REQ-WS-000-034/4"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-054/5"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-034/4",
            "REQ-WS-000-054/4"
          ]
        ]
      }
    },
    "REQ-WS-000-055": {
      "owner": "proof",
      "criterion_digests": {
        "REQ-WS-000-055/1": "e0fa58c467346ac947bca51be2a795e75e9663632858f3d14dcd7d3c0fd1a09f",
        "REQ-WS-000-055/2": "63ae27bd31cdb65c71736fd3c78e864ef241494e5ea5a3ca5770c479670686ba",
        "REQ-WS-000-055/3": "4129df2e06e53a55dfb59f6d27d16ba9c35cfa15f08911dca03098301c0917aa",
        "REQ-WS-000-055/4": "2b1ac5f184e3c067fb01188e57cbac818a170494aeab09602c0138a4de1d9a4d",
        "REQ-WS-000-055/5": "c5651ff8f75b1e659da369fa1c3e3bde0250d9f64025266e113e2c29e7670a60",
        "REQ-WS-000-055/6": "811ec75a8f575526e7faf82f5f0564d3ea93facc83976baf4c7dcc479c387c33"
      },
      "reason": "The saved query now needs a separate comparison with the solver input.",
      "parameters": [
        "counterexample",
        "witness",
        "fault"
      ],
      "test": "test_proof",
      "sentence": "The verifier must demonstrate that each proof detects a fault in its decision function.",
      "assertions": 10,
      "cases": [
        {
          "id": "proof-1",
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 1
          },
          "expected": true
        },
        {
          "id": "proof-2",
          "input": {
            "counterexample": null,
            "witness": 1,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-3",
          "input": {
            "counterexample": 0,
            "witness": 1,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-4",
          "input": {
            "counterexample": 1,
            "witness": 1,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-5",
          "input": {
            "counterexample": -1,
            "witness": null,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-6",
          "input": {
            "counterexample": -1,
            "witness": 0,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-7",
          "input": {
            "counterexample": -1,
            "witness": -1,
            "fault": 1
          },
          "expected": false
        },
        {
          "id": "proof-8",
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": null
          },
          "expected": false
        },
        {
          "id": "proof-9",
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 0
          },
          "expected": false
        },
        {
          "id": "proof-10",
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": -1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a (- 1)) (= b 1) (= c 1))\n   (or (distinct a (- 1)) (distinct b 1) (distinct c 1)))",
        "(and (= a (- 1))\n     (= b 1)\n     (= c 1)\n     (not (or (distinct a (- 1)) (distinct b 1) (distinct c 1))))",
        "(let ((a!1 (not (and (and (= a (- 1)) (= b 1)) (= c 1)))))\n  (and (and (= a (- 1)) (= b 1))\n       true\n       (or (distinct a (- 1)) (distinct b 1) (distinct c 1))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-035",
      "affected": [
        "REQ-WS-000-055/1",
        "REQ-WS-000-055/2",
        "REQ-WS-000-055/3",
        "REQ-WS-000-055/4",
        "REQ-WS-000-055/5",
        "REQ-WS-000-055/6"
      ],
      "previous_criteria": [
        "REQ-WS-000-035/1",
        "REQ-WS-000-035/2",
        "REQ-WS-000-035/3",
        "REQ-WS-000-035/4",
        "REQ-WS-000-035/5"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-055/6"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-035/4",
            "REQ-WS-000-055/4"
          ]
        ]
      }
    },
    "REQ-WS-000-056": {
      "owner": "change",
      "criterion_digests": {
        "REQ-WS-000-056/1": "c297bd6fc22a006918e94978f6be160c801a7d9969a429ff6d9beff8b1165802",
        "REQ-WS-000-056/2": "f678a74a4ff9243913a53cc7bc90537518c2527714b777e23e26dad3389437da",
        "REQ-WS-000-056/3": "69b32e344e213a0223029e4b165180aa064904b883ebd749c14dd2ca196756e7",
        "REQ-WS-000-056/4": "86d64bde8f66c98d17f42d0aee440256d9b8b2df1cb76c4f8af4b79044b6e8c4"
      },
      "reason": "A list of affected blocks alone no longer records additions and removals.",
      "parameters": [
        "previous",
        "expected",
        "missing",
        "extra"
      ],
      "test": "test_change",
      "sentence": "The editor must connect each change record to the last issue by digest.",
      "assertions": 3,
      "cases": [
        {
          "id": "change-1",
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 0,
            "extra": 0
          },
          "expected": true
        },
        {
          "id": "change-2",
          "input": {
            "previous": 1,
            "expected": 2,
            "missing": 0,
            "extra": 0
          },
          "expected": false
        },
        {
          "id": "change-3",
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 1,
            "extra": 0
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a b) (= c 0) (= d 0))\n   (or (distinct a b) (distinct c 0) (distinct d 0)))",
        "(and (= a b)\n     (= c 0)\n     (= d 0)\n     (not (or (distinct a b) (distinct c 0) (distinct d 0))))",
        "(let ((a!1 (not (and (and (= a b) (= c 0)) (= d 0)))))\n  (and (and (= a b) (= c 0))\n       true\n       (or (distinct a b) (distinct c 0) (distinct d 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-036",
      "affected": [
        "REQ-WS-000-056/1",
        "REQ-WS-000-056/2",
        "REQ-WS-000-056/3",
        "REQ-WS-000-056/4"
      ],
      "previous_criteria": [
        "REQ-WS-000-036/1",
        "REQ-WS-000-036/2",
        "REQ-WS-000-036/3"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-056/4"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-057": {
      "owner": "release",
      "criterion_digests": {
        "REQ-WS-000-057/1": "7b3eb9e12e583b84fcb31f41bc0f480d208dbde9439f7440f4a547c2c8a27bc1",
        "REQ-WS-000-057/2": "25b8edcf3ee7bc5e1f50fa2fb954eacb0163f63fdbb8b3a18485ab065ac1e57d",
        "REQ-WS-000-057/3": "94b6c770d2e9e35ecb2af9d1d0bdfb9ffbabcb2c483ce21dce18fc416f67a0a3",
        "REQ-WS-000-057/4": "885d0025c7a46b5e97f8b223911635886956544f21dcb782fbb470a97e16a518",
        "REQ-WS-000-057/5": "5159a0b6d6abe6cd2b9712dee1ec692810b54a7b245dd6d973632d9123e94deb",
        "REQ-WS-000-057/6": "05b722e8be2eeed27268f996ff658ac6fac1f137db17f48424f5fc629dac2975",
        "REQ-WS-000-057/7": "77336cba02acc7e5916946749245ba9ebe4370e3c5f0c3db7ff110f33e9763f4",
        "REQ-WS-000-057/8": "122ec7c466ba0cfdaf3d61a5b48ea9f6a1f3eb98dadde041ee9f01f99514801a"
      },
      "reason": "Two decisions with one field name now require rejection before conversion.",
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
      "sentence": "The editor must prevent release without approval of the same text and evidence.",
      "assertions": 9,
      "cases": [
        {
          "id": "release-1",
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
          "expected": true
        },
        {
          "id": "release-2",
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
          "expected": false
        },
        {
          "id": "release-3",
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
          "expected": false
        },
        {
          "id": "release-4",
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
          "expected": false
        },
        {
          "id": "release-5",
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
          "expected": false
        },
        {
          "id": "release-6",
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
          "expected": false
        },
        {
          "id": "release-7",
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
          "expected": false
        },
        {
          "id": "release-8",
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
          "expected": false
        },
        {
          "id": "release-9",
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
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f) (= g 0) p)\n   (or (<= a 0)\n       (<= b 0)\n       (distinct a c)\n       (distinct c e)\n       (distinct b d)\n       (distinct d f)\n       (distinct g 0)\n       (not p)))",
        "(and (> a 0)\n     (> b 0)\n     (= a c)\n     (= a e)\n     (= b d)\n     (= b f)\n     (= g 0)\n     p\n     (not (or (<= a 0)\n              (<= b 0)\n              (distinct a c)\n              (distinct c e)\n              (distinct b d)\n              (distinct d f)\n              (distinct g 0)\n              (not p))))",
        "(let ((a!1 (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f))))\n  (and a!1\n       true\n       p\n       (or (<= a 0)\n           (<= b 0)\n           (distinct a c)\n           (distinct c e)\n           (distinct b d)\n           (distinct d f)\n           (distinct g 0)\n           (not p))\n       (not (and a!1 (= g 0) p))))"
      ],
      "replaces": "REQ-WS-000-037",
      "affected": [
        "REQ-WS-000-057/1",
        "REQ-WS-000-057/2",
        "REQ-WS-000-057/3",
        "REQ-WS-000-057/4",
        "REQ-WS-000-057/5",
        "REQ-WS-000-057/6",
        "REQ-WS-000-057/7",
        "REQ-WS-000-057/8"
      ],
      "previous_criteria": [
        "REQ-WS-000-037/1",
        "REQ-WS-000-037/2",
        "REQ-WS-000-037/3",
        "REQ-WS-000-037/4",
        "REQ-WS-000-037/5",
        "REQ-WS-000-037/6"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-057/7",
          "REQ-WS-000-057/8"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-037/3",
            "REQ-WS-000-057/3"
          ],
          [
            "REQ-WS-000-037/4",
            "REQ-WS-000-057/4"
          ]
        ]
      }
    },
    "REQ-WS-000-058": {
      "owner": "version",
      "criterion_digests": {
        "REQ-WS-000-058/1": "902af3df662322abe618f05645d449821b51741117186c3361aedb10a5206f7a",
        "REQ-WS-000-058/2": "89895cd3374a96294acba9cff250ceb2a2d2d902fa5934f2e1f89526838c5ce1",
        "REQ-WS-000-058/3": "9778d2558b9e06efbe7c4bcc55c782117283407dd7bb28df9c20175e13a2fa15",
        "REQ-WS-000-058/4": "56b03304ae47109591df221da52667bdf7e70a67b2f7347cb52e37a7a18be759",
        "REQ-WS-000-058/5": "09aff60adeecbede91ded25e3e1ee8fbf7102e2806a2d5356d7798fdf44e7ca2",
        "REQ-WS-000-058/6": "a2d2b290b4036d96f71bfab3cd093ce29edf014df29de149a7a547a2dfb553ae",
        "REQ-WS-000-058/7": "7b93b37c7a7835f0f793e11eee5aa9ae3248a6a99b0edb8cd826e48c84f4531c"
      },
      "reason": "A revision on an abandoned assignment now selects error case 5.",
      "parameters": [
        "major",
        "minor",
        "next_major",
        "next_minor",
        "state"
      ],
      "test": "test_version",
      "sentence": "The editor must select the next version from the state of the last issue.",
      "assertions": 12,
      "cases": [
        {
          "id": "version-1",
          "input": {
            "major": 0,
            "minor": 0,
            "next_major": 0,
            "next_minor": 1,
            "state": 0
          },
          "expected": true
        },
        {
          "id": "version-2",
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 3,
            "state": 1
          },
          "expected": true
        },
        {
          "id": "version-3",
          "input": {
            "major": 0,
            "minor": 2,
            "next_major": 0,
            "next_minor": 3,
            "state": 2
          },
          "expected": true
        },
        {
          "id": "version-12",
          "input": {
            "major": 0,
            "minor": 4,
            "next_major": 0,
            "next_minor": 5,
            "state": 2
          },
          "expected": true
        },
        {
          "id": "version-4",
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 3,
            "state": 3
          },
          "expected": true
        },
        {
          "id": "version-5",
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 1,
            "next_minor": 0,
            "state": 2
          },
          "expected": false
        },
        {
          "id": "version-6",
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 5,
            "state": 2
          },
          "expected": false
        },
        {
          "id": "version-7",
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 4,
            "state": 5
          },
          "expected": false
        },
        {
          "id": "version-8",
          "input": {
            "major": 1,
            "minor": 1,
            "next_major": 2,
            "next_minor": 0,
            "state": 4
          },
          "expected": true
        },
        {
          "id": "version-9",
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 3,
            "state": 4
          },
          "expected": false
        },
        {
          "id": "version-10",
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 2,
            "next_minor": 1,
            "state": 4
          },
          "expected": false
        },
        {
          "id": "version-11",
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 2,
            "state": 3
          },
          "expected": false
        }
      ],
      "queries": [
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (= (and (>= a 0) (>= b 0) a!4) (not a!7)))))",
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and (>= a 0) (>= b 0) a!4 (not (not a!7))))))",
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and true (>= b 0) a!4 (not a!7) (not (and (>= a 0) (>= b 0) a!4))))))"
      ],
      "replaces": "REQ-WS-000-038",
      "affected": [
        "REQ-WS-000-058/1",
        "REQ-WS-000-058/2",
        "REQ-WS-000-058/3",
        "REQ-WS-000-058/4",
        "REQ-WS-000-058/5",
        "REQ-WS-000-058/6",
        "REQ-WS-000-058/7"
      ],
      "previous_criteria": [
        "REQ-WS-000-038/1",
        "REQ-WS-000-038/2",
        "REQ-WS-000-038/3",
        "REQ-WS-000-038/4",
        "REQ-WS-000-038/5",
        "REQ-WS-000-038/6"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-058/7"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-038/6",
            "REQ-WS-000-058/6"
          ]
        ]
      }
    },
    "REQ-WS-000-059": {
      "owner": "partition",
      "criterion_digests": {
        "REQ-WS-000-059/1": "62818b7edf4df6c7bc4110e31fc1e484963d4432dc2dc02154c013f6aa38716c",
        "REQ-WS-000-059/2": "3a7a9c23ea6630223a5994eee514b4bd953b8602d57cac3470f4373c3a0bac8c",
        "REQ-WS-000-059/3": "4d31a8cc55dcb01c0328e73bca78ce250dc67d797d675f7ddd59070865601525"
      },
      "reason": "Model flags alone no longer suffice for tests of file effects.",
      "parameters": [
        "cases",
        "results"
      ],
      "test": "test_partition",
      "sentence": "The verifier must show that each input selects only one case with one result.",
      "assertions": 4,
      "cases": [
        {
          "id": "partition-1",
          "input": {
            "cases": 1,
            "results": 1
          },
          "expected": true
        },
        {
          "id": "partition-2",
          "input": {
            "cases": 0,
            "results": 1
          },
          "expected": false
        },
        {
          "id": "partition-3",
          "input": {
            "cases": 2,
            "results": 1
          },
          "expected": false
        },
        {
          "id": "partition-4",
          "input": {
            "cases": 1,
            "results": 2
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 1) (= b 1)) (or (distinct a 1) (distinct b 1)))",
        "(and (= a 1) (= b 1) (not (or (distinct a 1) (distinct b 1))))",
        "(and true\n     (= b 1)\n     (or (distinct a 1) (distinct b 1))\n     (not (and (= a 1) (= b 1))))"
      ],
      "replaces": "REQ-WS-000-039",
      "affected": [
        "REQ-WS-000-059/1",
        "REQ-WS-000-059/2",
        "REQ-WS-000-059/3"
      ],
      "previous_criteria": [
        "REQ-WS-000-039/1",
        "REQ-WS-000-039/2"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-059/3"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-060": {
      "owner": "executed",
      "criterion_digests": {
        "REQ-WS-000-060/1": "2507716185e236b86dfb4a79fe5fa91cb2a80919fad34c047d104251a045e0cc",
        "REQ-WS-000-060/2": "959037e56b4ab27233af0a89de360ce0aa74155f633faf76a7144449634680f9",
        "REQ-WS-000-060/3": "7bc66d12a927f5aa7ca6411e87b46be5ac6fc9e28c44c7324b722e7871e35e14"
      },
      "reason": "A regression name alone no longer suffices for the test record.",
      "parameters": [
        "expected",
        "observed",
        "failures"
      ],
      "test": "test_executed",
      "sentence": "The verifier must record the execution of each required test assertion.",
      "assertions": 3,
      "cases": [
        {
          "id": "executed-1",
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 0
          },
          "expected": true
        },
        {
          "id": "executed-2",
          "input": {
            "expected": 2,
            "observed": 0,
            "failures": 0
          },
          "expected": false
        },
        {
          "id": "executed-3",
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-040",
      "affected": [
        "REQ-WS-000-060/1",
        "REQ-WS-000-060/2",
        "REQ-WS-000-060/3"
      ],
      "previous_criteria": [
        "REQ-WS-000-040/1",
        "REQ-WS-000-040/2"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-060/3"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-040/2",
            "REQ-WS-000-060/2"
          ]
        ]
      }
    },
    "REQ-WS-000-061": {
      "owner": "domain",
      "criterion_digests": {
        "REQ-WS-000-061/1": "43411cd6f42b33da96b17f25aa58dd2a2d555d033457138acb7d4dd348554401",
        "REQ-WS-000-061/2": "9f9e3ad25d2c9523c523071e136266f455bb4f8255a81ddfc9acfcf815e4b71a",
        "REQ-WS-000-061/3": "803f1c4f98e5e19793f14d68df5b187dd39745392f09c47d0e7757ef0d61b17e",
        "REQ-WS-000-061/4": "667d9e648ff696226d368d143636b21353338ebc07f45ca4e8389f41b01adc93"
      },
      "reason": "The caller now needs a prior declaration for each decision query.",
      "parameters": [
        "parameters",
        "distinct",
        "constants"
      ],
      "test": "test_domain",
      "sentence": "The verifier must use all declared inputs for each proof.",
      "assertions": 3,
      "cases": [
        {
          "id": "domain-1",
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 0
          },
          "expected": true
        },
        {
          "id": "domain-2",
          "input": {
            "parameters": 8,
            "distinct": 7,
            "constants": 0
          },
          "expected": false
        },
        {
          "id": "domain-3",
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-041",
      "affected": [
        "REQ-WS-000-061/1",
        "REQ-WS-000-061/2",
        "REQ-WS-000-061/3",
        "REQ-WS-000-061/4"
      ],
      "previous_criteria": [
        "REQ-WS-000-041/1",
        "REQ-WS-000-041/2",
        "REQ-WS-000-041/3"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-061/4"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-041/2",
            "REQ-WS-000-061/2"
          ]
        ]
      }
    },
    "REQ-WS-000-062": {
      "owner": "appointed",
      "criterion_digests": {
        "REQ-WS-000-062/1": "afd4cdae3f2f8b6f8a55bdbde95568dde48511be2c9189c455ea0fdc957858c7",
        "REQ-WS-000-062/2": "f1a599a066d0543cd816d0baaa1b5a1d928e31e99c2c3de6ccb971ddd2845c22",
        "REQ-WS-000-062/3": "762ee351a9fa941190af04cb0f4a45f1aa51ff823fd2c38a62a12b9e49d0660e"
      },
      "reason": "Compact calendar dates now require rejection by the normative rule.",
      "parameters": [
        "editor",
        "language",
        "technical",
        "accepted?"
      ],
      "test": "test_appointed",
      "sentence": "The editor must make sure that each reviewer has authority.",
      "assertions": 3,
      "cases": [
        {
          "id": "appointed-1",
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": true
          },
          "expected": true
        },
        {
          "id": "appointed-2",
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 2,
            "accepted": true
          },
          "expected": false
        },
        {
          "id": "appointed-3",
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": false
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (> b 0) (> c 0) (distinct b c) p)\n   (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p)))",
        "(and (> a 0)\n     (> b 0)\n     (> c 0)\n     (distinct b c)\n     p\n     (not (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))))",
        "(let ((a!1 (and (> a 0) (> b 0) (> c 0))))\n  (and a!1\n       true\n       p\n       (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))\n       (not (and a!1 (distinct b c) p))))"
      ],
      "replaces": "REQ-WS-000-042",
      "affected": [
        "REQ-WS-000-062/1",
        "REQ-WS-000-062/2",
        "REQ-WS-000-062/3"
      ],
      "previous_criteria": [
        "REQ-WS-000-042/1",
        "REQ-WS-000-042/2"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-062/3"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-063": {
      "owner": "stages",
      "criterion_digests": {
        "REQ-WS-000-063/1": "051bbca7e64016d229c6dfd85710309b0d06d594f09b0a236f4f35f99d3767dd",
        "REQ-WS-000-063/2": "c9d79d5af506afad4a2cd1661a0167e86dc04d0c17e15ad979c739e39af8cde4",
        "REQ-WS-000-063/3": "32d8e9d934e1c37680b870678cedd8a2b8b4616417d80a3bbf6fc1dee756cb3a",
        "REQ-WS-000-063/4": "d9d6e4778275d2f7bb79cc53382ec6258496c0d6b84d7cb0a871fa11e0ba8d79",
        "REQ-WS-000-063/5": "da3bc9252e9f288fdfa0953c363ed5629a6a27e3582c58b518b2db4626650d3e"
      },
      "reason": "The required outputs now include a failure record for an unsuccessful command.",
      "parameters": [
        "expected",
        "observed",
        "wrong"
      ],
      "test": "test_stages",
      "sentence": "The verifier must reject evidence that does not contain a result from each required stage of one run.",
      "assertions": 3,
      "cases": [
        {
          "id": "stages-1",
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 0
          },
          "expected": true
        },
        {
          "id": "stages-2",
          "input": {
            "expected": 9,
            "observed": 8,
            "wrong": 0
          },
          "expected": false
        },
        {
          "id": "stages-3",
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-043",
      "affected": [
        "REQ-WS-000-063/1",
        "REQ-WS-000-063/2",
        "REQ-WS-000-063/3",
        "REQ-WS-000-063/4",
        "REQ-WS-000-063/5"
      ],
      "previous_criteria": [
        "REQ-WS-000-043/1",
        "REQ-WS-000-043/2",
        "REQ-WS-000-043/3",
        "REQ-WS-000-043/4"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-063/5"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-043/3",
            "REQ-WS-000-063/3"
          ]
        ]
      }
    },
    "REQ-WS-000-064": {
      "owner": "authority",
      "criterion_digests": {
        "REQ-WS-000-064/1": "e61e1c2f583e94a4187321040a0ec43ea71439b7b07f948a584904ffcf278d8a",
        "REQ-WS-000-064/2": "9179d4e78aeb2b7da4c56367049c8c4fec9ba1b6d1a882f251e860bb23eff06c"
      },
      "reason": "Work after an internal conflict now requires a recorded resolution.",
      "parameters": [
        "standard_first?",
        "unresolved?",
        "stopped?"
      ],
      "test": "test_authority",
      "sentence": "The editor must resolve a conflict in favour of the standard.",
      "assertions": 3,
      "cases": [
        {
          "id": "authority-1",
          "input": {
            "standard_first": true,
            "unresolved": true,
            "stopped": true
          },
          "expected": true
        },
        {
          "id": "authority-2",
          "input": {
            "standard_first": false,
            "unresolved": false,
            "stopped": false
          },
          "expected": false
        },
        {
          "id": "authority-3",
          "input": {
            "standard_first": true,
            "unresolved": true,
            "stopped": false
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= p true) (or (= q false) r)) (or (not p) (and q (not r))))",
        "(let ((a!1 (not (or (not p) (and q (not r))))))\n  (and (= p true) (or (= q false) r) a!1))",
        "(let ((a!1 (not (and (= p true) (or (= q false) r)))))\n  (and true (or (= q false) r) (or (not p) (and q (not r))) a!1))"
      ],
      "replaces": "REQ-WS-000-044",
      "affected": [
        "REQ-WS-000-064/1",
        "REQ-WS-000-064/2"
      ],
      "previous_criteria": [
        "REQ-WS-000-044/1"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-064/2"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-065": {
      "owner": "closure",
      "criterion_digests": {
        "REQ-WS-000-065/1": "6e731546ebac227b140ca7b634969aa43cdb142e140a250973b45569b01b2eed",
        "REQ-WS-000-065/2": "f8f120570be0f0b9de1ba316c050a0ba80d63542eb511accd9fff2adb58eb160",
        "REQ-WS-000-065/3": "d7d9db60b9f72db3446f4f35b21dbea973861b682731657e9ace546ff954535a",
        "REQ-WS-000-065/4": "ec40085efb588d616663fbad85147d5aac80b85189f9a21a6bb8a1eec07487ac"
      },
      "reason": "A closure without an ordered event history now fails.",
      "parameters": [
        "lost",
        "open_count",
        "invalid"
      ],
      "test": "test_closure",
      "sentence": "The editor must preserve the history of each defect.",
      "assertions": 4,
      "cases": [
        {
          "id": "closure-1",
          "input": {
            "lost": 0,
            "open_count": 0,
            "invalid": 0
          },
          "expected": true
        },
        {
          "id": "closure-2",
          "input": {
            "lost": 1,
            "open_count": 0,
            "invalid": 0
          },
          "expected": false
        },
        {
          "id": "closure-3",
          "input": {
            "lost": 0,
            "open_count": 1,
            "invalid": 0
          },
          "expected": false
        },
        {
          "id": "closure-4",
          "input": {
            "lost": 0,
            "open_count": 0,
            "invalid": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 0) (= b 0) (= c 0))\n   (or (distinct a 0) (distinct b 0) (distinct c 0)))",
        "(and (= a 0)\n     (= b 0)\n     (= c 0)\n     (not (or (distinct a 0) (distinct b 0) (distinct c 0))))",
        "(let ((a!1 (not (and (and (= a 0) (= b 0)) (= c 0)))))\n  (and (and (= a 0) (= b 0))\n       true\n       (or (distinct a 0) (distinct b 0) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-045",
      "affected": [
        "REQ-WS-000-065/1",
        "REQ-WS-000-065/2",
        "REQ-WS-000-065/3",
        "REQ-WS-000-065/4"
      ],
      "previous_criteria": [
        "REQ-WS-000-045/1",
        "REQ-WS-000-045/2"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-065/3",
          "REQ-WS-000-065/4"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-045/2",
            "REQ-WS-000-065/2"
          ]
        ]
      }
    },
    "REQ-WS-000-066": {
      "owner": "duty",
      "criterion_digests": {
        "REQ-WS-000-066/1": "8b4e6c375f38bd136504ae156375ef4b6019f4931d52b068c79646a2ed72fa84",
        "REQ-WS-000-066/2": "62f910ea0607e6e20c3f92af56d76d1e29245dbe0df0df99ce5f6780d5427024"
      },
      "reason": "A changed duty reason now invalidates the technical decision.",
      "parameters": [
        "count",
        "action?",
        "reason?",
        "results?"
      ],
      "test": "test_duty",
      "sentence": "The technical reviewer must record one decision about the duty for each identifier.",
      "assertions": 5,
      "cases": [
        {
          "id": "duty-1",
          "input": {
            "count": 1,
            "action": true,
            "reason": true,
            "results": true
          },
          "expected": true
        },
        {
          "id": "duty-2",
          "input": {
            "count": 2,
            "action": true,
            "reason": true,
            "results": true
          },
          "expected": false
        },
        {
          "id": "duty-3",
          "input": {
            "count": 1,
            "action": false,
            "reason": true,
            "results": true
          },
          "expected": false
        },
        {
          "id": "duty-4",
          "input": {
            "count": 1,
            "action": true,
            "reason": false,
            "results": true
          },
          "expected": false
        },
        {
          "id": "duty-5",
          "input": {
            "count": 1,
            "action": true,
            "reason": true,
            "results": false
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (= a 1) p q r) (or (distinct a 1) (not p) (not q) (not r)))",
        "(and (= a 1) p q r (not (or (distinct a 1) (not p) (not q) (not r))))",
        "(and true\n     p\n     q\n     r\n     (or (distinct a 1) (not p) (not q) (not r))\n     (not (and (= a 1) p q r)))"
      ],
      "replaces": "REQ-WS-000-046",
      "affected": [
        "REQ-WS-000-066/1",
        "REQ-WS-000-066/2"
      ],
      "previous_criteria": [
        "REQ-WS-000-046/1"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-066/2"
        ],
        "removed": [],
        "changed": []
      }
    },
    "REQ-WS-000-067": {
      "owner": "language",
      "criterion_digests": {
        "REQ-WS-000-067/1": "715361db8a93304ef4416da39c17d62e7a45aef1283ad58edd51b4538cc02545",
        "REQ-WS-000-067/2": "35c555824d4249da50c6f2578a70c146476f55235f08b3e972ea1ef58a079ccc",
        "REQ-WS-000-067/3": "ad63608d56eee3641324ecbd39c836a1577e32903a1c8d9e975ff1b741cf5f17"
      },
      "reason": "A free text location now fails without a byte span and a matching quotation.",
      "parameters": [
        "uncertain",
        "decided",
        "errors"
      ],
      "test": "test_language",
      "sentence": "The language reviewer must resolve each uncertainty about the text.",
      "assertions": 3,
      "cases": [
        {
          "id": "language-1",
          "input": {
            "uncertain": 0,
            "decided": 0,
            "errors": 0
          },
          "expected": true
        },
        {
          "id": "language-2",
          "input": {
            "uncertain": 1,
            "decided": 0,
            "errors": 0
          },
          "expected": false
        },
        {
          "id": "language-3",
          "input": {
            "uncertain": 1,
            "decided": 1,
            "errors": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (>= a 0) (= a b) (= c 0)) (or (< a 0) (distinct b a) (distinct c 0)))",
        "(and (>= a 0) (= a b) (= c 0) (not (or (< a 0) (distinct b a) (distinct c 0))))",
        "(let ((a!1 (not (and (and (>= a 0) (= a b)) (= c 0)))))\n  (and (and (>= a 0) (= a b))\n       true\n       (or (< a 0) (distinct b a) (distinct c 0))\n       a!1))"
      ],
      "replaces": "REQ-WS-000-047",
      "affected": [
        "REQ-WS-000-067/1",
        "REQ-WS-000-067/2",
        "REQ-WS-000-067/3"
      ],
      "previous_criteria": [
        "REQ-WS-000-047/1"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-067/2",
          "REQ-WS-000-067/3"
        ],
        "removed": [],
        "changed": [
          [
            "REQ-WS-000-047/1",
            "REQ-WS-000-067/1"
          ]
        ]
      }
    },
    "REQ-WS-000-068": {
      "owner": "launch_plan",
      "criterion_digests": {
        "REQ-WS-000-068/1": "207fec37791d4a8f8db617948a88d7c6f88ee36c44ef6579057f58edd8065849"
      },
      "reason": "Each test now has a separate ordered compiler plan.",
      "parameters": [
        "expected",
        "observed",
        "differences"
      ],
      "test": "test_launch_plan",
      "sentence": "The verifier must compare all compiler launches with the test plan.",
      "assertions": 4,
      "cases": [
        {
          "id": "launch_plan-1",
          "input": {
            "expected": 1,
            "observed": 1,
            "differences": 0
          },
          "expected": true
        },
        {
          "id": "launch_plan-2",
          "input": {
            "expected": 0,
            "observed": 0,
            "differences": 0
          },
          "expected": false
        },
        {
          "id": "launch_plan-3",
          "input": {
            "expected": 2,
            "observed": 1,
            "differences": 0
          },
          "expected": false
        },
        {
          "id": "launch_plan-4",
          "input": {
            "expected": 1,
            "observed": 1,
            "differences": 1
          },
          "expected": false
        }
      ],
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "affected": [
        "REQ-WS-000-068/1"
      ],
      "changes": {
        "added": [
          "REQ-WS-000-068/1"
        ],
        "removed": [],
        "changed": []
      }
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
    },
    "0.3": {
      "digest": "b93e12b1815a9371d8d723c0f29afc73b183ac8af091a14b45f712251ebdf95f",
      "active": {
        "REQ-WS-000-011": "document",
        "REQ-WS-000-002": "identifier",
        "REQ-WS-000-003": "obligation",
        "REQ-WS-000-004": "complete",
        "REQ-WS-000-005": "writing",
        "REQ-WS-000-021": "matching",
        "REQ-WS-000-017": "evidence",
        "REQ-WS-000-018": "proof",
        "REQ-WS-000-019": "change",
        "REQ-WS-000-020": "release",
        "REQ-WS-000-022": "version",
        "REQ-WS-000-023": "partition",
        "REQ-WS-000-024": "executed",
        "REQ-WS-000-025": "domain",
        "REQ-WS-000-026": "appointed",
        "REQ-WS-000-027": "stages"
      }
    },
    "0.4": {
      "digest": "9be1634460f38a789ee8390fa9334fbd07c7282685894a4acc8657b9a1e342c5",
      "active": {
        "REQ-WS-000-028": "document",
        "REQ-WS-000-029": "identifier",
        "REQ-WS-000-030": "obligation",
        "REQ-WS-000-031": "complete",
        "REQ-WS-000-032": "writing",
        "REQ-WS-000-033": "matching",
        "REQ-WS-000-034": "evidence",
        "REQ-WS-000-035": "proof",
        "REQ-WS-000-036": "change",
        "REQ-WS-000-037": "release",
        "REQ-WS-000-038": "version",
        "REQ-WS-000-039": "partition",
        "REQ-WS-000-040": "executed",
        "REQ-WS-000-041": "domain",
        "REQ-WS-000-042": "appointed",
        "REQ-WS-000-043": "stages",
        "REQ-WS-000-044": "authority",
        "REQ-WS-000-045": "closure",
        "REQ-WS-000-046": "duty",
        "REQ-WS-000-047": "language"
      }
    }
  },
  "retired": [
    "REQ-WS-000-001",
    "REQ-WS-000-006",
    "REQ-WS-000-007",
    "REQ-WS-000-008",
    "REQ-WS-000-009",
    "REQ-WS-000-010",
    "REQ-WS-000-011",
    "REQ-WS-000-002",
    "REQ-WS-000-003",
    "REQ-WS-000-004",
    "REQ-WS-000-005",
    "REQ-WS-000-021",
    "REQ-WS-000-017",
    "REQ-WS-000-018",
    "REQ-WS-000-019",
    "REQ-WS-000-020",
    "REQ-WS-000-022",
    "REQ-WS-000-023",
    "REQ-WS-000-024",
    "REQ-WS-000-025",
    "REQ-WS-000-026",
    "REQ-WS-000-027",
    "REQ-WS-000-028",
    "REQ-WS-000-029",
    "REQ-WS-000-030",
    "REQ-WS-000-031",
    "REQ-WS-000-032",
    "REQ-WS-000-033",
    "REQ-WS-000-034",
    "REQ-WS-000-035",
    "REQ-WS-000-036",
    "REQ-WS-000-037",
    "REQ-WS-000-038",
    "REQ-WS-000-039",
    "REQ-WS-000-040",
    "REQ-WS-000-041",
    "REQ-WS-000-042",
    "REQ-WS-000-043",
    "REQ-WS-000-044",
    "REQ-WS-000-045",
    "REQ-WS-000-046",
    "REQ-WS-000-047"
  ],
  "text": "65b382e107e005529c30277fc0bb4b9a74f7936af2d08cb213e75ec83e716368",
  "tools": [
    "build",
    "build/sanitised",
    "cmake",
    "doxygen",
    "node",
    "python",
    "sysml_validator",
    "tlc",
    "vanguard",
    "z3"
  ],
  "commands": {
    "standard": [
      "{python}",
      "-m",
      "verification.standard",
      "--check"
    ],
    "ste100": [
      "{python}",
      "{vanguard}",
      "ste100",
      "."
    ],
    "regression": [
      "{python}",
      "-m",
      "unittest",
      "-v",
      "verification.test_standard"
    ],
    "configure": [
      "cmake",
      "-S",
      ".",
      "-B",
      "build",
      "-DWARSPITE_SANITISE=OFF"
    ],
    "compile": [
      "cmake",
      "--build",
      "build"
    ],
    "symbols": [
      "doxygen",
      "Doxyfile"
    ],
    "sysml-verify": [
      "{python}",
      "{vanguard}",
      "sysml-verify",
      ".",
      "build"
    ],
    "conformance": [
      "{python}",
      "-m",
      "verification.standard"
    ],
    "instrument": [
      "cmake",
      "-S",
      ".",
      "-B",
      "build/sanitised",
      "-DWARSPITE_SANITISE=ON",
      "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"
    ],
    "rebuild": [
      "cmake",
      "--build",
      "build/sanitised",
      "--clean-first"
    ],
    "sanitised": [
      "{python}",
      "-m",
      "verification.standard"
    ]
  },
  "tests": {
    "draft": [
      "test_ws000.Rules.test_04_f01_contradictory_result",
      "test_ws000.Rules.test_04_f02_old_reference",
      "test_ws000.Rules.test_04_f03_query_substitution",
      "test_ws000.Rules.test_04_f04_caller_restriction",
      "test_ws000.Rules.test_04_f05_missing_tables",
      "test_ws000.Rules.test_04_f06_early_return",
      "test_ws000.Rules.test_04_f07_short_launch_log",
      "test_ws000.Rules.test_04_f08_placeholder_versions",
      "test_ws000.Rules.test_04_f09_wrong_branch",
      "test_ws000.Rules.test_04_r01_spaces",
      "test_ws000.Rules.test_04_r02_duplicate_keys",
      "test_ws000.Rules.test_04_r03_closed_revision",
      "test_ws000.Rules.test_04_r04_date",
      "test_ws000.Rules.test_04_r05_status",
      "test_ws000.Rules.test_04_r06_passage",
      "test_ws000.Rules.test_appointed",
      "test_ws000.Rules.test_appointments_and_closure",
      "test_ws000.Rules.test_authority",
      "test_ws000.Rules.test_change",
      "test_ws000.Rules.test_closure",
      "test_ws000.Rules.test_compatibility",
      "test_ws000.Rules.test_complete",
      "test_ws000.Rules.test_conflicting_link",
      "test_ws000.Rules.test_coverage_keys",
      "test_ws000.Rules.test_document",
      "test_ws000.Rules.test_domain",
      "test_ws000.Rules.test_duty",
      "test_ws000.Rules.test_evidence",
      "test_ws000.Rules.test_executed",
      "test_ws000.Rules.test_f01_priority",
      "test_ws000.Rules.test_f02_only",
      "test_ws000.Rules.test_f03_dictionary",
      "test_ws000.Rules.test_f04_indirect_link",
      "test_ws000.Rules.test_f05_effect",
      "test_ws000.Rules.test_f06_duplicate_input",
      "test_ws000.Rules.test_f07_lost_example",
      "test_ws000.Rules.test_f08_one_test",
      "test_ws000.Rules.test_f09_wrong_binary",
      "test_ws000.Rules.test_f10_restricted_domain",
      "test_ws000.Rules.test_f11_missing_versions",
      "test_ws000.Rules.test_f12_removed_test",
      "test_ws000.Rules.test_history",
      "test_ws000.Rules.test_identifier",
      "test_ws000.Rules.test_inspect",
      "test_ws000.Rules.test_instruction",
      "test_ws000.Rules.test_language",
      "test_ws000.Rules.test_launch_plan",
      "test_ws000.Rules.test_matching",
      "test_ws000.Rules.test_no_detached_finalisation",
      "test_ws000.Rules.test_obligation",
      "test_ws000.Rules.test_owner_policy",
      "test_ws000.Rules.test_partition",
      "test_ws000.Rules.test_permission",
      "test_ws000.Rules.test_proof",
      "test_ws000.Rules.test_r1_history",
      "test_ws000.Rules.test_r2_pending_duty",
      "test_ws000.Rules.test_r3_pending_content",
      "test_ws000.Rules.test_r4_criterion_bytes",
      "test_ws000.Rules.test_reference_pair",
      "test_ws000.Rules.test_release",
      "test_ws000.Rules.test_release_priority",
      "test_ws000.Rules.test_review_files",
      "test_ws000.Rules.test_review_inputs",
      "test_ws000.Rules.test_section_move",
      "test_ws000.Rules.test_sign",
      "test_ws000.Rules.test_stages",
      "test_ws000.Rules.test_stale_decision",
      "test_ws000.Rules.test_uncontrolled_bold",
      "test_ws000.Rules.test_version",
      "test_ws000.Rules.test_version_state",
      "test_ws000.Rules.test_writing",
      "test_ws000.Rules.test_wrong_test_owner"
    ],
    "all": [
      "test_ws000.Rules.test_04_f01_contradictory_result",
      "test_ws000.Rules.test_04_f02_old_reference",
      "test_ws000.Rules.test_04_f03_query_substitution",
      "test_ws000.Rules.test_04_f04_caller_restriction",
      "test_ws000.Rules.test_04_f05_missing_tables",
      "test_ws000.Rules.test_04_f06_early_return",
      "test_ws000.Rules.test_04_f07_short_launch_log",
      "test_ws000.Rules.test_04_f08_placeholder_versions",
      "test_ws000.Rules.test_04_f09_wrong_branch",
      "test_ws000.Rules.test_04_r01_spaces",
      "test_ws000.Rules.test_04_r02_duplicate_keys",
      "test_ws000.Rules.test_04_r03_closed_revision",
      "test_ws000.Rules.test_04_r04_date",
      "test_ws000.Rules.test_04_r05_status",
      "test_ws000.Rules.test_04_r06_passage",
      "test_ws000.Rules.test_appointed",
      "test_ws000.Rules.test_appointments_and_closure",
      "test_ws000.Rules.test_authority",
      "test_ws000.Rules.test_change",
      "test_ws000.Rules.test_closure",
      "test_ws000.Rules.test_compatibility",
      "test_ws000.Rules.test_complete",
      "test_ws000.Rules.test_conflicting_link",
      "test_ws000.Rules.test_coverage_keys",
      "test_ws000.Rules.test_document",
      "test_ws000.Rules.test_domain",
      "test_ws000.Rules.test_duty",
      "test_ws000.Rules.test_evidence",
      "test_ws000.Rules.test_executed",
      "test_ws000.Rules.test_f01_priority",
      "test_ws000.Rules.test_f02_only",
      "test_ws000.Rules.test_f03_dictionary",
      "test_ws000.Rules.test_f04_indirect_link",
      "test_ws000.Rules.test_f05_effect",
      "test_ws000.Rules.test_f06_duplicate_input",
      "test_ws000.Rules.test_f07_lost_example",
      "test_ws000.Rules.test_f08_one_test",
      "test_ws000.Rules.test_f09_wrong_binary",
      "test_ws000.Rules.test_f10_restricted_domain",
      "test_ws000.Rules.test_f11_missing_versions",
      "test_ws000.Rules.test_f12_removed_test",
      "test_ws000.Rules.test_history",
      "test_ws000.Rules.test_identifier",
      "test_ws000.Rules.test_inspect",
      "test_ws000.Rules.test_instruction",
      "test_ws000.Rules.test_language",
      "test_ws000.Rules.test_launch_plan",
      "test_ws000.Rules.test_matching",
      "test_ws000.Rules.test_no_detached_finalisation",
      "test_ws000.Rules.test_obligation",
      "test_ws000.Rules.test_owner_policy",
      "test_ws000.Rules.test_partition",
      "test_ws000.Rules.test_permission",
      "test_ws000.Rules.test_proof",
      "test_ws000.Rules.test_r1_history",
      "test_ws000.Rules.test_r2_pending_duty",
      "test_ws000.Rules.test_r3_pending_content",
      "test_ws000.Rules.test_r4_criterion_bytes",
      "test_ws000.Rules.test_reference_pair",
      "test_ws000.Rules.test_release",
      "test_ws000.Rules.test_release_priority",
      "test_ws000.Rules.test_review_files",
      "test_ws000.Rules.test_review_inputs",
      "test_ws000.Rules.test_section_move",
      "test_ws000.Rules.test_sign",
      "test_ws000.Rules.test_stages",
      "test_ws000.Rules.test_stale_decision",
      "test_ws000.Rules.test_uncontrolled_bold",
      "test_ws000.Rules.test_version",
      "test_ws000.Rules.test_version_state",
      "test_ws000.Rules.test_writing",
      "test_ws000.Rules.test_wrong_test_owner",
      "test_warspite.Tests.test_depth_boundary",
      "test_warspite.Tests.test_grammar",
      "test_warspite.Tests.test_interface",
      "test_warspite.Tests.test_module",
      "test_warspite.Tests.test_rejections",
      "test_warspite.Tests.test_source_limits",
      "test_foundations.Foundations.test_authority",
      "test_foundations.Foundations.test_budget",
      "test_foundations.Foundations.test_repeatability",
      "test_foundations.Foundations.test_storage"
    ],
    "support": [
      "verification.test_standard.EvidenceTests.test_draft_cannot_claim_release",
      "verification.test_standard.EvidenceTests.test_duplicate_drafting_id",
      "verification.test_standard.EvidenceTests.test_invalid_reference",
      "verification.test_standard.EvidenceTests.test_missing_decision_proof",
      "verification.test_standard.EvidenceTests.test_requirement_wording",
      "verification.test_standard.EvidenceTests.test_uncovered_clause",
      "verification.test_standard.EvidenceTests.test_untraced_header"
    ]
  },
  "operations": {
    "version": {
      "0": {
        "Input": "No assignment, base 0.0. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "0.1 with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Test 0.0 for 0.1."
      },
      "1": {
        "Input": "Revision of an open assignment. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "major.minor with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Test 0.3 for 0.3."
      },
      "2": {
        "Input": "New draft before a release. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "major.(minor+1) with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Test 0.4 for 0.5."
      },
      "3": {
        "Input": "Compatible new draft after release. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "major.(minor+1) with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Test 1.2 for 1.3."
      },
      "4": {
        "Input": "Incompatible new draft after release. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "(major+1).0 with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Test 1.1 for 2.0."
      },
      "5": {
        "Input": "Incorrect syntax, state or base. The base is a pair of nonnegative integers unless the input is incorrect.",
        "Execution": "Read assignment history. Select the state before arithmetic.",
        "Result": "error with unchanged input history",
        "Limit": "No machine bound. Reject negative components or a zero base outside state 0.",
        "Error": "Reject syntax before state and state before arithmetic. Preserve history.",
        "Verification": "Reject a revision of a released issue."
      }
    },
    "release": {
      "1": {
        "Input": "File records and history with bad evidence",
        "Execution": "Read evidence, then reviews, then defect history. Stop at the first error.",
        "Result": "Write priority 1. Block permission.",
        "Limit": "One complete run, two different reviewers, zero open defects. Reject any shortfall.",
        "Error": "Use section 10 priority. Preserve source. Deny permission on output failure.",
        "Verification": "Test bad evidence. Expect priority 1."
      },
      "2": {
        "Input": "File records and history with good evidence and bad reviews",
        "Execution": "Read evidence, then reviews, then defect history. Stop at the first error.",
        "Result": "Write priority 2. Block permission.",
        "Limit": "One complete run, two different reviewers, zero open defects. Reject any shortfall.",
        "Error": "Use section 10 priority. Preserve source. Deny permission on output failure.",
        "Verification": "Test good evidence and bad reviews. Expect priority 2."
      },
      "3": {
        "Input": "File records and history with good evidence and reviews with an open or lost defect",
        "Execution": "Read evidence, then reviews, then defect history. Stop at the first error.",
        "Result": "Write priority 3. Block permission.",
        "Limit": "One complete run, two different reviewers, zero open defects. Reject any shortfall.",
        "Error": "Use section 10 priority. Preserve source. Deny permission on output failure.",
        "Verification": "Test good evidence and reviews with an open or lost defect. Expect priority 3."
      },
      "4": {
        "Input": "File records and history with complete evidence, approvals and closure",
        "Execution": "Read evidence, then reviews, then defect history. Stop at the first error.",
        "Result": "Write priority 4. Permit the editor to issue the record.",
        "Limit": "One complete run, two different reviewers, zero open defects. Reject any shortfall.",
        "Error": "Use section 10 priority. Preserve source. Deny permission on output failure.",
        "Verification": "Test complete evidence, approvals and closure. Expect priority 4."
      }
    }
  },
  "state": 2,
  "conflicts": [],
  "limits": {
    "reference": {
      "lower": 1,
      "upper": 115792089237316195423570985008687907853269984665640564039457584007913129639936,
      "test": "test_document"
    },
    "digest_digits": {
      "count": 64,
      "test": "test_document"
    },
    "instruction_words": {
      "lower": 1,
      "upper": 20,
      "test": "test_writing"
    },
    "description_words": {
      "lower": 1,
      "upper": 25,
      "test": "test_writing"
    },
    "paragraph_sentences": {
      "lower": 1,
      "upper": 6,
      "test": "test_writing"
    },
    "version_components": {
      "lower": 0,
      "test": "test_version_state",
      "upper_exclusion": "The model uses unbounded integers."
    },
    "reviewers": {
      "count": 2,
      "test": "test_permission"
    },
    "single_case": {
      "count": 1,
      "test": "test_partition"
    },
    "solver_time": {
      "milliseconds": 2000,
      "exclusion": "The host schedules the solver. A time limit rejects the result."
    }
  },
  "launches": [
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 1,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 2,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 3,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 4,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 5,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_depth_boundary",
      "position": 6,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_grammar",
      "position": 7,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_grammar",
      "position": 8,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_grammar",
      "position": 9,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 10,
      "status": 2
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 11,
      "status": 2
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 12,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 13,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 14,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_interface",
      "position": 15,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_module",
      "position": 16,
      "status": 0
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 17,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 18,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 19,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 20,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 21,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 22,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 23,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 24,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 25,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_rejections",
      "position": 26,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_source_limits",
      "position": 27,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_source_limits",
      "position": 28,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_source_limits",
      "position": 29,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_source_limits",
      "position": 30,
      "status": 1
    },
    {
      "test": "test_warspite.Tests.test_source_limits",
      "position": 31,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 32,
      "status": 1
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 33,
      "status": 1
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 34,
      "status": 1
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 35,
      "status": 1
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 36,
      "status": 1
    },
    {
      "test": "test_foundations.Foundations.test_authority",
      "position": 37,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_budget",
      "position": 38,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_repeatability",
      "position": 39,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_repeatability",
      "position": 40,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_repeatability",
      "position": 41,
      "status": 0
    },
    {
      "test": "test_foundations.Foundations.test_storage",
      "position": 42,
      "status": 0
    }
  ],
  "observations": {
    "test_ws000.Rules.test_04_f01_contradictory_result": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f02_old_reference": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f03_query_substitution": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f04_caller_restriction": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f05_missing_tables": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f06_early_return": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f07_short_launch_log": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f08_placeholder_versions": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f09_wrong_branch": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r01_spaces": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r02_duplicate_keys": [
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r03_closed_revision": [
      "assertEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_04_r04_date": [
      "assertTrue",
      "assertFalse"
    ],
    "test_ws000.Rules.test_04_r05_status": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_04_r06_passage": [
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_appointed": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_appointments_and_closure": [
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_authority": [
      "assertTrue",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_change": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_closure": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_compatibility": [
      "ValueError"
    ],
    "test_ws000.Rules.test_complete": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "ValueError",
      "ValueError"
    ],
    "test_ws000.Rules.test_conflicting_link": [
      "ValueError"
    ],
    "test_ws000.Rules.test_coverage_keys": [
      "ValueError"
    ],
    "test_ws000.Rules.test_document": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertEqual",
      "assertEqual",
      "ValueError",
      "ValueError"
    ],
    "test_ws000.Rules.test_domain": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_duty": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_evidence": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_executed": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_f01_priority": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f02_only": [
      "assertEqual",
      "ValueError"
    ],
    "test_ws000.Rules.test_f03_dictionary": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f04_indirect_link": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f05_effect": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f06_duplicate_input": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f07_lost_example": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f08_one_test": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f09_wrong_binary": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f10_restricted_domain": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f11_missing_versions": [
      "ValueError"
    ],
    "test_ws000.Rules.test_f12_removed_test": [
      "ValueError"
    ],
    "test_ws000.Rules.test_history": [
      "ValueError"
    ],
    "test_ws000.Rules.test_identifier": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_inspect": [
      "ValueError",
      "ValueError"
    ],
    "test_ws000.Rules.test_instruction": [
      "ValueError"
    ],
    "test_ws000.Rules.test_language": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse"
    ],
    "test_ws000.Rules.test_launch_plan": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_matching": [
      "assertTrue",
      "ValueError",
      "assertFalse"
    ],
    "test_ws000.Rules.test_no_detached_finalisation": [
      "assertNotEqual",
      "assertIn",
      "assertFalse"
    ],
    "test_ws000.Rules.test_obligation": [
      "assertTrue",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_owner_policy": [
      "ValueError"
    ],
    "test_ws000.Rules.test_partition": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "ValueError",
      "assertFalse"
    ],
    "test_ws000.Rules.test_permission": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_proof": [
      "assertTrue",
      "ValueError",
      "assertFalse"
    ],
    "test_ws000.Rules.test_r1_history": [
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_r2_pending_duty": [
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_r3_pending_content": [
      "ValueError"
    ],
    "test_ws000.Rules.test_r4_criterion_bytes": [
      "ValueError"
    ],
    "test_ws000.Rules.test_reference_pair": [
      "ValueError"
    ],
    "test_ws000.Rules.test_release": [
      "assertTrue",
      "ValueError",
      "assertFalse"
    ],
    "test_ws000.Rules.test_release_priority": [
      "assertEqual"
    ],
    "test_ws000.Rules.test_review_files": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertEqual",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "OSError"
    ],
    "test_ws000.Rules.test_review_inputs": [
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_section_move": [
      "assertNotEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_sign": [
      "ValueError"
    ],
    "test_ws000.Rules.test_stages": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_stale_decision": [
      "assertTrue",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_uncontrolled_bold": [
      "ValueError"
    ],
    "test_ws000.Rules.test_version": [
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "ValueError"
    ],
    "test_ws000.Rules.test_version_state": [
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "ValueError"
    ],
    "test_ws000.Rules.test_writing": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertEqual",
      "ValueError",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "ValueError",
      "ValueError",
      "ValueError"
    ],
    "test_ws000.Rules.test_wrong_test_owner": [
      "ValueError"
    ]
  }
}
~~~~~~~~

## verification/ws000.py

`b1a3296475acfff7c1324ef97d2b335d206a046078052ef890fdd50c77696ab3`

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
SECOND = 'history/WS-000/0.2/WS-000.md'
THIRD = 'history/WS-000/0.3/WS-000.md'
PREVIOUS = 'history/WS-000/0.4/WS-000.md'
ARCHIVE = 'history/WS-000/0.4/sources.md'
REGISTER = 'verification/ws000-register.json'
PRIOR_DIGEST = '8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd'
STE = 'https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf'
MODEL = 'models/sysml/drafting_requirements.sysml'
TRACES = 'models/sysml/drafting_verification.sysml'
PROOFS = 'verification/smt/ws000.py'
TESTS = 'test_ws000.py'
COMPONENT = 'verification/ws000.py'
INPUTS = ('WS-000.md', FIRST, SECOND, THIRD, PREVIOUS, ARCHIVE, REGISTER, MODEL, TRACES, PROOFS, TESTS, COMPONENT)
# Position is the clause, not the permanent serial number.
SERIALS = tuple(range(48, 69))
NAMES = ('document', 'identifier', 'obligation', 'complete', 'writing',
         'matching', 'evidence', 'proof', 'change', 'release', 'version', 'partition',
         'executed', 'domain', 'appointed', 'stages', 'authority', 'closure', 'duty', 'language', 'launch_plan')


def launch_plan(expected, observed, differences):
    """@satisfies REQ-WS-000-068"""
    return (expected > 0) & (expected == observed) & (differences == 0)


def unique_fields(pairs):
    """@satisfies REQ-WS-000-057"""
    result = {}
    for key, value in pairs:
        require(key not in result, f'duplicate field {key}')
        result[key] = value
    return result


def decode_record(raw):
    """@satisfies REQ-WS-000-057"""
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8')
    return json.loads(raw, object_pairs_hook=unique_fields, parse_constant=reject_constant)


def reject_constant(token):
    """@satisfies REQ-WS-000-057"""
    raise ValueError(f'invalid JSON constant {token}')


def digest_number(value):
    """@satisfies REQ-WS-000-048"""
    require(re.fullmatch('[0-9a-f]{64}', value), 'incorrect digest')
    return int(value, 16) + 1


def document(recorded, current):
    """@satisfies REQ-WS-000-048"""
    return (recorded > 0) & (recorded <= 2**256) & (recorded == current)


def partition(cases, results):
    """@satisfies REQ-WS-000-059"""
    return (cases == 1) & (results == 1)


def unique_outcome(matches):
    """Compare complete observable outcomes for each selected case.
    @satisfies REQ-WS-000-059"""
    return partition(len(matches), len({(error, value, effects, state)
                                        for outcomes in matches
                                        for error, value, effects, state in outcomes}))


def executed(expected, observed, failures):
    """@satisfies REQ-WS-000-060"""
    return (expected > 0) & (expected == observed) & (failures == 0)


def domain(parameters, distinct, constants):
    """@satisfies REQ-WS-000-061"""
    return (parameters > 0) & (parameters == distinct) & (constants == 0)


def appointed(editor, language, technical, accepted):
    """@satisfies REQ-WS-000-062"""
    return (editor > 0) & (language > 0) & (technical > 0) & (language != technical) & accepted


def stages(expected, observed, wrong):
    """@satisfies REQ-WS-000-063"""
    return (expected > 0) & (expected == observed) & (wrong == 0)


def authority(standard_first, unresolved, stopped):
    """@satisfies REQ-WS-000-064"""
    return (standard_first == True) & ((unresolved == False) | stopped)


def closure(lost, open_count, invalid):
    """@satisfies REQ-WS-000-065"""
    return (lost == 0) & (open_count == 0) & (invalid == 0)


def duty(count, action, reason, results):
    """@satisfies REQ-WS-000-066"""
    return (count == 1) & action & reason & results


def language(uncertain, decided, errors):
    """@satisfies REQ-WS-000-067"""
    return (uncertain >= 0) & (uncertain == decided) & (errors == 0)


def version_state(status, revision, released, breaking):
    """@satisfies REQ-WS-000-058"""
    if status == 'none':
        return 5 if revision or released else 0
    if status not in ('open', 'released', 'abandoned') or (status == 'released' and not released):
        return 5
    if revision:
        return 1 if status == 'open' else 5
    if not released:
        return 2
    return 4 if breaking else 3


def version_number(value):
    """@satisfies REQ-WS-000-058"""
    require(re.fullmatch(r'(0|[1-9][0-9]*)[.](0|[1-9][0-9]*)', value), 'invalid version syntax')
    # Accumulate decimal digits without a host string-to-integer digit limit.
    numbers = []
    for digits in value.split('.'):
        number = 0
        for digit in digits:
            number = 10 * number + int(digit)
        numbers.append(number)
    return tuple(numbers)


def version(major, minor, next_major, next_minor, state):
    """@satisfies REQ-WS-000-058"""
    positive = (major > 0) | (minor > 0)
    same = (next_major == major) & (next_minor == minor)
    increment = (next_major == major) & (next_minor == minor + 1)
    return ((major >= 0) & (minor >= 0) &
            (((state == 0) & (major == 0) & (minor == 0) & increment) |
             (positive & (((state == 1) & same) |
                          (((state == 2) | (state == 3)) & increment) |
                          ((state == 4) & (next_major == major + 1) & (next_minor == 0))))))


def identifier(count, previous_owner, owner, retired):
    """@satisfies REQ-WS-000-049"""
    return ((count == 1) & (owner > 0) & (retired == False)
            & ((previous_owner == 0) | (previous_owner == owner)))


def wording(sentences, mandatory, other):
    """@satisfies REQ-WS-000-050"""
    return (sentences == 1) & (mandatory == 1) & (other == 0)


def obligation(sentences, mandatory, other, duties):
    """@satisfies REQ-WS-000-050"""
    return (duties == 1) & wording(sentences, mandatory, other)


def complete(specified, excluded, reasons, essential):
    """Per key, with exclusions subject to technical review.
    @satisfies REQ-WS-000-051
    """
    return ((specified >= 0) & (excluded >= 0) & (specified + excluded == 1)
            & (reasons == excluded) & ((essential == False) | (excluded == 0)))


def writing(instruction, words, sentences):
    """@satisfies REQ-WS-000-052"""
    return ((words > 0) & (words <= 25) & ((instruction == False) | (words <= 20))
            & (sentences > 0) & (sentences <= 6))


def matching(source_count, model_count, differences):
    """@satisfies REQ-WS-000-053"""
    return (source_count == 1) & (model_count == 1) & (differences == 0)


def evidence(traces, owner, proof_owner, test_owner):
    """@satisfies REQ-WS-000-054"""
    return (traces == 1) & (owner > 0) & (proof_owner == owner) & (test_owner == owner)


def proof(counterexample, witness, fault):
    """@satisfies REQ-WS-000-055"""
    return (counterexample == -1) & (witness == 1) & (fault == 1)


def change(previous, expected, missing, extra):
    """@satisfies REQ-WS-000-056"""
    return (previous == expected) & (missing == 0) & (extra == 0)


def release(text, report, language_text, language_report, tech_text, tech_report, defects, passed):
    """@satisfies REQ-WS-000-057"""
    return ((text > 0) & (report > 0) & (text == language_text) & (text == tech_text)
            & (report == language_report) & (report == tech_report) & (defects == 0) & passed)


def eligible(baseline, reviews, defects):
    """Evaluate records supplied by the editor. This does not authenticate reviewers.
    @satisfies REQ-WS-000-057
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
            calendar_date(row['date'])
        keys = []
        for row in (baseline, roles['language'], roles['technical']):
            for field in ('text', 'evidence'):
                if not re.fullmatch('[0-9a-f]{64}', row[field]):
                    return False
                keys.append(digest_number(row[field]))
        return (document(keys[0], keys[2]) and document(keys[0], keys[4])
                and release(*keys, len(defects), baseline['passed']))
    except (KeyError, AttributeError, TypeError, ValueError):
        return False


def words(sentence):
    """Count the notation used in this draft. Reviewers resolve other forms.
    @satisfies REQ-WS-000-052
    """
    sentence = re.sub(r'\[([^]]+)\]\([^)]+\)', r'\1', sentence)
    sentence = re.sub(r'`[^`]+`|\([^()]*\)', 'token', sentence)
    return len(re.findall(r"\w+(?:[-.'’]\w+)*|[+×=<>≤≥]", sentence))


def prose(text):
    """Apply limits to paragraphs and list items, including unnumbered commands.
    @satisfies REQ-WS-000-052
    """
    require(not re.search(r'\bobtain(?:s|ed)?\b', text, re.I), 'dictionary: use get')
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
            subject = verb in {'a','an','the','this','these','it','each','its','no','one','all','they'}
            require(writing(verb in commands or not subject, words(sentence), len(sentences)),
                    f'text length outside limits: {sentence}')


def extract(text, document_id):
    """Read numbered clauses independently of the number of requirements.
    @satisfies REQ-WS-000-053 REQ-WS-000-050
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
    @satisfies REQ-WS-000-053 REQ-WS-000-050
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


def meaningful(value):
    """@satisfies REQ-WS-000-051"""
    return isinstance(value, str) and value.strip(' .\n\t').casefold() not in {
        '', 'pending', 'none', 'unknown', 'n/a', 'tbd', 'todo', '-', 'not assessed'}


def coverage(expected, rows):
    """Each row supplies a key, value and exclusion reason.
    @satisfies REQ-WS-000-051
    """
    require(expected and {key for key, _, _ in rows} == set(expected), 'coverage mismatch')
    for key in expected:
        group = [(value, reason) for k, value, reason in rows if k == key]
        require(len(group) == 1, 'duplicate coverage')
        value, reason = group[0]
        require(not value.strip() or meaningful(value), 'placeholder item')
        require(complete(int(bool(value.strip())), int(not value.strip()), int(meaningful(reason)),
                         key[-1] in ('Input', 'Result')), f'invalid coverage {key}')


def content(text):
    """Check the normative tables and the release prohibition.
    @satisfies REQ-WS-000-051 REQ-WS-000-052 REQ-WS-000-057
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
    require('[' not in re.sub(r'\[[^\]]+\]\([^)]+\)', '', text), 'unsupported reference')
    require(authority('The standard has priority over the implementation, examples and tests.' in text,
                      True, 'If two rules disagree, stop work on the affected operation.' in text),
            'authority conflict')
    prose_only = re.sub(r'^`REQ-WS-000-\d+`\n\n\*\*[^\n]+\*\*$', '', text, flags=re.M)
    for line in prose_only.splitlines():
        if re.fullmatch(r'- (One obligation|Two obligations)\. “[^”]+”', line):
            continue
        require(not re.search(r'\bmust\b', line.replace('`must`', '').replace('`must not`', ''), re.I),
                'uncontrolled obligation')
    prose(text)


def register_history(root, entries):
    """Rebuild permanent ownership from all earlier issues.
    @satisfies REQ-WS-000-049 REQ-WS-000-056
    """
    owners, active, retired = {}, set(), set()
    for issue, path in [('0.1', FIRST), ('0.2', SECOND), ('0.3', THIRD), ('0.4', PREVIOUS)]:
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
    """@satisfies REQ-WS-000-056 REQ-WS-000-049 REQ-WS-000-058"""
    owners, previous, retired = register_history(root, register['history'])
    record = text.split('**Change record**')[-1].split('| --- | --- |')[-1]
    rows = re.findall(r'^\| ([^|\n]+) \| ([^|\n]+) \|$', record, re.M)
    data = dict(rows)
    require(len(rows) == len(data) == 11 and data.get('Issue') == register['issue'] == '0.5'
            and data.get('Previous issue') == f'[0.4]({PREVIOUS})', 'incorrect revision')
    require(data['Compatibility'] in ('Compatible', 'Incompatible'), 'invalid compatibility')
    before = version_number(register['previous'])
    after = version_number(data['Issue'])
    state = version_state('open', False, False, data['Compatibility'] == 'Incompatible')
    require(state == register['state'] == 2, 'incorrect transition state')
    require(before == (0, 4) and version(*before, *after, state), 'invalid pre-release sequence')
    for field in ('Reason', 'Change', 'Effect'):
        require(meaningful(data.get(field)),
                f'invalid {field.lower()}')
    groups = []
    for field in ('Retained', 'Retired', 'Replacement', 'Additional'):
        keys = ['REQ-WS-000-'+n for n in re.findall(r'`(\d{3,})`', data.get(field, ''))]
        require(len(keys) == len(set(keys)), 'duplicate identifier in record')
        groups.append(set(keys))
    kept, removed, replacements, added = groups
    old_ids, new_ids = [re.findall(r'`(\d{3,})`', data[field]) for field in ('Retired', 'Replacement')]
    require(len(old_ids) == len(new_ids) and all(
        register['entries']['REQ-WS-000-'+new]['replaces'] == 'REQ-WS-000-'+old
        for old, new in zip(old_ids, new_ids)), 'wrong replacement order')
    active = {key for key, _ in rules.values()}
    require(len(active) == len(rules), 'duplicate identifier')
    require(not active.intersection(retired | removed), 'retired identifier')
    expected = register['entries'].keys()
    prior = register['history']['0.4']['digest']
    archive = (root/ARCHIVE).read_bytes().split(b'## verification/ws000-register.json\n\n',1)[1]
    payload = archive.split(b'~~~~~~~~\n',2)[1]
    require(hashlib.sha256(payload).hexdigest() == '8dfb7d41c103ea3cafe50cd76f001ba2e9bf7bad292cc50c2785357db831dd9a', 'wrong archived register')
    previous_register = decode_record(payload)
    require(previous_register['text'] == prior, 'wrong previous digest')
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
        if key in replacements:
            prior_key = entry['replaces']
            old_blocks = previous_register['entries'][prior_key]['criterion_digests']
            require(entry['previous_criteria'] == list(old_blocks), 'incorrect historical criteria')
            require(entry['changes'] == block_changes(old_blocks, entry['criterion_digests']), 'incorrect changes')
            require(prior_key in removed and owners[prior_key] == name and
                    entry['affected'] == list(entry['criterion_digests']), 'replacement criteria')
        require(meaningful(entry['reason']) and name in NAMES, 'missing owner or reason')
        old = owners.get(key)
        require(identifier(1, 0 if old is None else NAMES.index(old)+1,
                           NAMES.index(name)+1, key in retired), 'wrong owner')
    require({owners[k] for k in removed} == {register['entries'][k]['owner'] for k in replacements},
            'incorrect replacement')


def block_changes(old, new):
    """@satisfies REQ-WS-000-056"""
    return dict(added=list(new)[len(old):], removed=list(old)[len(new):],
                changed=[[a,b] for a,b in zip(old,new) if old[a] != new[b]])


def blocks(block):
    """Keep all bytes except the structural delimiters.
    @satisfies REQ-WS-000-053"""
    block = block.split('**Change record**')[0].split('**Informative examples**')[0]
    require(block.startswith('\n') and block.endswith('\n\n'), 'criterion delimiter')
    parts = block[1:-2].split('\n\n')
    require(all(part and not part.startswith('\n') and not part.endswith('\n') for part in parts),
            'criterion spacing')
    return parts[2:]


def criteria(text, register, rules):
    """Check the actual table and paragraph text against the independent register.
    @satisfies REQ-WS-000-053 REQ-WS-000-050"""
    require([list(pair) for pair in re.findall(r'\[([^\]]+)\]\(([^)]+)\)', text)]
            == register['references'], 'incorrect reference')
    parts = re.split(r'^## (\d+)\. [^\n]+\n', text, flags=re.M)
    for section, block in zip(parts[1::2], parts[2::2], strict=True):
        key, sentence = rules[section]
        entry = register['entries'][key]
        paragraphs = blocks(block)
        actual = {f'{key}/{i}':hashlib.sha256(part.encode()).hexdigest()
                  for i, part in enumerate(paragraphs, 1)}
        require(actual == entry['criterion_digests'] and sentence == entry['sentence'],
                f'criterion changed without register update {key}')


def bindings(root, rules, register):
    """Bind each trace to a specific function call, proof and executable test.
    @satisfies REQ-WS-000-054 REQ-WS-000-055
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
        require(SERIALS[NAMES.index(name)] == int(key.split('-')[-1]) and entry['test'] == 'test_'+name, 'incorrect binding')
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
        require(evidence(len(links), NAMES.index(name)+1, NAMES.index(proof_name)+1,
                         SERIALS.index(test_serial)+1), 'wrong link')


def audit_draft(root: Path):
    """Check the exact issue before the proof run. No release authority.
    @satisfies REQ-WS-000-048 REQ-WS-000-053 REQ-WS-000-057
    """
    raw_bytes = (root / 'WS-000.md').read_bytes()
    require(b'\r' not in raw_bytes, 'criterion line ending')
    text = raw_bytes.decode('utf-8')
    require(text.startswith('# `WS-000` · How to write and maintain Warspite standards\n\n'
                            '**Issue 0.5 · Draft**\n') and text.count('\n**Issue ') == 1
            and len(re.findall('^# ', text, re.M)) == 1, 'release requires separate approval')
    raw = extract(text, 'WS-000')
    require(set(raw) == {str(i) for i in range(1, len(SERIALS)+1)}, 'wrong clause set')
    register = decode_record((root / REGISTER).read_bytes())
    history(root, text, raw, register)
    content(text)
    rules = references(text, (root / MODEL).read_text(), 'WS-000', '0.5', 'WS-000.md')
    criteria(text, register, rules)
    bindings(root, rules, register)
    for entry in register['entries'].values():
        cases = entry['cases']
        require(len({case['id'] for case in cases}) == len(cases) == entry['assertions'] > 0
                and all(meaningful(case['id']) for case in cases), 'invalid assertion identifiers')
    require(hashlib.sha256(raw_bytes).hexdigest() == register['text'], 'unregistered source change')
    for operation, cases in {'version':range(6), 'release':range(1,5)}.items():
        items = 'Input Execution Result Limit Error Verification'.split()
        keys = [(operation, str(i), item) for i in cases for item in items]
        coverage(keys, [((operation, case, item), value, '')
                        for case, row in register['operations'][operation].items()
                        for item, value in row.items()])
    validate_operations(register['operations'])
    for conflict in register['conflicts']:
        require(conflict['rules'] and meaningful(conflict['resolution']) and meaningful(conflict['editor']),
                'unresolved conflict')
    return {key for key, _ in rules.values()}


def validate_operations(operations):
    """@satisfies REQ-WS-000-051"""
    formulas = ['0.1', 'major.minor', 'major.(minor+1)', 'major.(minor+1)', '(major+1).0', 'error']
    for state, formula in enumerate(formulas):
        row = operations['version'][str(state)]
        require(row['Result'] == formula + ' with unchanged input history', 'version operation result')
    for number in range(1, 5):
        row = operations['release'][str(number)]
        actual = priority(number == 1, number == 2, number == 3)
        action = 'Block permission.' if actual < 4 else 'Permit the editor to issue the record.'
        require(row['Result'] == f'Write priority {actual}. {action}' and
                row['Verification'].endswith(f'Expect priority {actual}.'), 'release operation result')


def calendar_date(value):
    """@satisfies REQ-WS-000-062"""
    require(re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',value), 'incorrect date')
    return date.fromisoformat(value)


def duty_digest(duties):
    """@satisfies REQ-WS-000-066"""
    data = json.dumps(duties, sort_keys=True, ensure_ascii=False, separators=(',',':'))
    return hashlib.sha256(data.encode()).hexdigest()


def authorised(records):
    """Check appointment records. The editor authenticates the people.
    @satisfies REQ-WS-000-062"""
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
                    or calendar_date(entry['date']) > calendar_date(review['date'])):
                return False
            names[role] = entry['name'].strip().casefold()
        return appointed(1, 2, 3 if names['language'] != names['technical'] else 2, True)
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def passage_bytes(location, row):
    """@satisfies REQ-WS-000-067"""
    register = decode_record(Path(REGISTER).read_bytes())
    if row['source'] in (MODEL, TRACES, 'WS-000.md', 'verification/WS-000.md'):
        data = Path(row['source']).read_bytes()
        digest = hashlib.sha256(data).hexdigest()
    else:
        owner, index = row['source'].split('/')
        digest = register['text']
        text = Path('WS-000.md').read_bytes().decode()
        require(hashlib.sha256(text.encode()).hexdigest() == digest, 'stale passage')
        section, = [part for part in re.split(r'^## [^\n]+\n', text, flags=re.M)[1:]
                    if part.startswith('\n`'+owner+'`\n')]
        data = blocks(section)[int(index)-1].encode()
        require(hashlib.sha256(data).hexdigest() == register['entries'][owner]['criterion_digests'][row['source']],
                'wrong passage')
    start, end = row['start'], row['end']
    require(type(start) is int and type(end) is int and 0 <= start < end <= len(data)
            and location == f"{row['source']}@{start}-{end}" and digest == row['digest'], 'invalid location')
    return data[start:end].decode()


def language_record(record):
    """@satisfies REQ-WS-000-067"""
    locations = record['uncertain']
    rows = record['language_decisions']
    if not isinstance(locations, list) or not isinstance(rows, dict) or set(locations) != rows.keys():
        return False
    try:
        for loc, row in rows.items():
            quote = passage_bytes(loc, row)
            instruction = row['type'] == 'instruction'
            if (row['quote'] != quote or not quote.strip() or row['decision'] != 'approve'
                    or row['rule'] != {'instruction':'5.1','description':'6.3'}[row['type']]
                    or type(row['words']) is not int or not writing(instruction,row['words'],1)
                    or (words(quote) != row['words'] and not meaningful(row.get('reason')))):
                return False
        return language(len(locations), len(rows), 0)
    except (IndexError, ValueError, KeyError, TypeError, AttributeError, OSError):
        return False


def closed_defect(row, reviewer, evidence, earlier):
    """@satisfies REQ-WS-000-065"""
    events = row.get('events')
    if (set(row) != {'id','events'} or not meaningful(row['id']) or not isinstance(events,list)
            or not events or events[:len(earlier)] != earlier):
        return False
    last_date = date.min
    for i,event in enumerate(events):
        expected = 'open' if i == 0 else ('closed' if i % 2 else 'reopened')
        fields = {'status','date','reviewer'}
        if expected == 'closed':
            fields.update(('correction','evidence'))
            if not meaningful(event['correction']) or not re.fullmatch('[a-f0-9]{64}',event['evidence']):
                return False
        current = calendar_date(event['date'])
        if (set(event) != fields or event['status'] != expected or current < last_date
                or not meaningful(event['reviewer'])):
            return False
        last_date = current
    return (events[-1]['status'] == 'closed' and events[-1]['reviewer'] == reviewer
            and events[-1]['evidence'] == evidence)


def reviewed(baseline, record, known=()):
    """@satisfies REQ-WS-000-050 REQ-WS-000-057 REQ-WS-000-062 REQ-WS-000-065 REQ-WS-000-066"""
    if not isinstance(record, dict) or not authorised(record):
        return False
    try:
        entries = decode_record(Path(REGISTER).read_bytes())['entries']
        duties = record['duties']
        if duties.keys() != entries.keys() or not language_record(record):
            return False
        for key, row in duties.items():
            entry = entries[key]
            results = {ref:'approve' for ref in entry['criterion_digests']}
            if (type(row['count']) is not int or not obligation(1, 1, 0, row['count'])
                    or not duty(row['count'], row['action'] == entry['sentence'], meaningful(row['reason']),
                                row['criteria'] == results)):
                return False
        technical, = [r for r in record['reviews'] if r['role'] == 'technical']
        if technical['duties'] != duty_digest(duties):
            return False
        reviewer = technical['name']
        defects = record['defects']
        if not isinstance(defects, list):
            return False
        ids = {d['id'] for d in defects}
        prior = known if isinstance(known,dict) else {}
        incomplete = sum(not closed_defect(d,reviewer,baseline['evidence'],prior.get(d['id'],[]))
                         for d in defects)
        if not closure(len(set(known)-ids), incomplete, len(defects)-len(ids)):
            return False
        return eligible(baseline, record['reviews'], [])
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def priority(bad_evidence, bad_review, defect):
    """@satisfies REQ-WS-000-059 REQ-WS-000-057"""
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

`cad724041337d94fea40c42308889fb550697eae34d8f0bd28e0e77e2cb8e02e`

~~~~~~~~
{
  "text": "65b382e107e005529c30277fc0bb4b9a74f7936af2d08cb213e75ec83e716368",
  "evidence": "aa97bb679733b528d6ecde92ed8aa44b859ce19facec3f183d22789b518d8c4c",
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

`aa97bb679733b528d6ecde92ed8aa44b859ce19facec3f183d22789b518d8c4c`

~~~~~~~~
{
  "asan_options": "detect_leaks=0",
  "inputs": {
    "CMakeLists.txt": "4484b0a98f58521f97f4938bcd605d544830bf5a53f21900a1cda69a40ecc1c5",
    "Doxyfile": "817e12f6f9ddb95c005877eb1bea03591fad67cfa3af94c7786c84a6f262aef8",
    "SPEC.md": "7012d925ecd63efeccdae3e7d2ac32d3d9de45abf4a6b648218e7f0005835005",
    "WS-000.md": "65b382e107e005529c30277fc0bb4b9a74f7936af2d08cb213e75ec83e716368",
    "examples/cart.wsp": "ca7e7e2c807909b19cb6a57e026cd60fb24151a9a6a278c89dbdcd4243f93e1c",
    "history/WS-000/0.1/WS-000.md": "8fc95a17f00151c177a8a69b7cc11d25db24eed1d435273f89d6e0e78a0228cd",
    "history/WS-000/0.1/evidence.md": "ff47ffc7313fee0b1d62277d4f8562ce79080f49280c1cbf7ca3564a56159f28",
    "history/WS-000/0.1/matrix.md": "7ae87f9012bace5996ad99a1617a69f8fdf69ce22a503b51f48fcc53c33d4d1b",
    "history/WS-000/0.1/sources.md": "da9a6a7fe07964c92cfda0beed9f118e8d891e80c72f9d78b9ebb3af02996e4f",
    "history/WS-000/0.2/WS-000.md": "531bc0ed1be8bb8835f1eb6ef9cc963042c66fe2f34512c293cb35081ea38d6a",
    "history/WS-000/0.2/evidence.md": "a26836f6d2daad44f8c87e0ce2d23d91e95b7ba5b343f0f6c57c82ebef28223c",
    "history/WS-000/0.2/matrix.md": "1e202d78fb4de0568881408738656cfc59e140e0c1dd1eedf8c734568e365d05",
    "history/WS-000/0.2/sources.md": "89e1b951c331725cc70cc3fbd0d07577ac51f9832cfb2f8b2230fd24de5c0e30",
    "history/WS-000/0.3/WS-000.md": "b93e12b1815a9371d8d723c0f29afc73b183ac8af091a14b45f712251ebdf95f",
    "history/WS-000/0.3/evidence.md": "ade8849e2bffbf369616d9250b7fa26def744b23ad60931910f7bce53a930e43",
    "history/WS-000/0.3/matrix.md": "d71845e797e0da9be504d23b14c16501e53a0609beae107f15a74a7fb338e1d6",
    "history/WS-000/0.3/sources.md": "9e1671323742cae9b3265b223ad204bc10a02e67da0f6518224ae02a63227cb0",
    "history/WS-000/0.4/WS-000.md": "9be1634460f38a789ee8390fa9334fbd07c7282685894a4acc8657b9a1e342c5",
    "history/WS-000/0.4/evidence.md": "94efe5e26fa2d1f82d05a238f3165901306899cf7cfe7feb1b5e4b35e133a138",
    "history/WS-000/0.4/matrix.md": "a4b85e088a299c0557f80e0294be23d8ef17244fa9ac3e873f531cafcb99c0d6",
    "history/WS-000/0.4/sources.md": "c322021d885feeade1ff5f2e6fc3edcabf4b6f7b6a90b15ae2998e605ffe79bc",
    "models/sysml/drafting_requirements.sysml": "03155a8439fec276da0d4824ee3a5a8dcb5ad2d5b4f291e2b95a1ef88b0967d0",
    "models/sysml/drafting_verification.sysml": "d62e8517933281aaf338ce1541b05f6cdf8f89b04df76bc969ce64c77ebd5704",
    "models/sysml/warspite_requirements.sysml": "13c45a1ba2ab704edb931e0102aa5b5d2e39eb55239a366f5ac542a123d46921",
    "models/sysml/warspite_verification.sysml": "d7e0a46a8b79871568412bfd520ae834be820a32ce3603fbfa584b4f0b9698a8",
    "src/compiler/main.cpp": "38a94495a3170d797cab728d10eb8cff0739832b5efa2ee2459df0f2b56449d3",
    "test_foundations.py": "bcb0bdbc74ff3e56107475e9eb6ea7ed70ddd98c4f097440f77c70346b3735e0",
    "test_warspite.py": "3c0d631e454d12445f74d3acdf4037cfdf0ca0393306a411b1be882fbf3f6623",
    "test_ws000.py": "d761b84a41b160a13549edf4ca1701920571b587771ffa006d9197abe29926bf",
    "vanguard.toml": "85f417a6e672397c07ecf637602ceedb313e3cd169385573c6ba365b6c8d66e1",
    "verification/WS-000-review.md": "75c6f98afbf327804c616addb70ff49eb39222db0415aa46e0ef9f14e9b1da73",
    "verification/WS-000.md": "850d156c38adf4d2228e2c30effcb7c170803b4983e6292f34f082e405863057",
    "verification/contracts.py": "bc9fbeeed485fd53be6da3da4b97b80a5bdd88cd7a916d1561187bff24083bd0",
    "verification/driver.py": "cc980eb531e6d1457f88e6cbe8a13d44ac0f26fe9ed6806598fa605226ffa90e",
    "verification/inventory.toml": "9e618edfecd88eca347c5add7b34383ee49b157238f835bbd8b732e6f7cee14e",
    "verification/obligation.py": "078e1cd243bbcccc9a826a5784f6992462a62ac12980296ac2e6799a2755f478",
    "verification/record.py": "1da37cbc4b5aab832ec178f3401a8a218ab0c21fdddff9dac7e880658d8fe13b",
    "verification/smt/authority.py": "5e1f6f7959c4fbabb1b4042f4b7e79642ca8f4de1c6c0fec9649ac9d9650c0b2",
    "verification/smt/budget.py": "68d0d4ed771798e9bc090b580642076850f7454650b13ecab4f5fb8344393b92",
    "verification/smt/determinism.py": "726a2c90b317d52e05480a1c9c93d31139791bae51ae0a63be10e1ae7f4b986d",
    "verification/smt/integer_range.py": "af5cc1131979598f324653402415c902f0cc30d70f635207584a38e23097c9c1",
    "verification/smt/memory.py": "93b28cde7ea0fad986206cb247ce95694befcc16cac812761df16812d31541e0",
    "verification/smt/ws000.py": "b46dd842bf2b5a745304779e49d3c604034c6d9c8ae5180a14d9346433da15ae",
    "verification/standard.py": "8cd41caca832277c7ff0fb4ac5e13d8bf5c9a4a735eea5e9b9ef61cd7c9482eb",
    "verification/test_standard.py": "0f40184424cf39ebc0a6482a2c9f312e3e4d0d2e295f0862ba4e2d852c9396d4",
    "verification/toolchain.lock": "2478377a2e54ebedd47a6c139b1d9c247e95cfb0729eecac946086a988774e74",
    "verification/ws000-register.json": "a0b73dd902c36f49ba463672ff42e383dbb1432b6aeee48a310fc062c89d690d",
    "verification/ws000.py": "b1a3296475acfff7c1324ef97d2b335d206a046078052ef890fdd50c77696ab3",
    "verify.sh": "e5168e4fe31be81e43c095cc1602de7267b0909bbf057f28475e3933c90676ae"
  },
  "issue": "0.5",
  "results": {
    "cases": [
      {
        "flags": [
          false,
          false,
          false
        ],
        "outcome": [
          null,
          true,
          [
            "eligibility",
            4
          ],
          "source unchanged"
        ],
        "result": 4
      },
      {
        "flags": [
          false,
          false,
          true
        ],
        "outcome": [
          3,
          false,
          [
            "eligibility",
            3
          ],
          "source unchanged"
        ],
        "result": 3
      },
      {
        "flags": [
          false,
          true,
          false
        ],
        "outcome": [
          2,
          false,
          [
            "eligibility",
            2
          ],
          "source unchanged"
        ],
        "result": 2
      },
      {
        "flags": [
          false,
          true,
          true
        ],
        "outcome": [
          2,
          false,
          [
            "eligibility",
            2
          ],
          "source unchanged"
        ],
        "result": 2
      },
      {
        "flags": [
          true,
          false,
          false
        ],
        "outcome": [
          1,
          false,
          [
            "eligibility",
            1
          ],
          "source unchanged"
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          false,
          true
        ],
        "outcome": [
          1,
          false,
          [
            "eligibility",
            1
          ],
          "source unchanged"
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          true,
          false
        ],
        "outcome": [
          1,
          false,
          [
            "eligibility",
            1
          ],
          "source unchanged"
        ],
        "result": 1
      },
      {
        "flags": [
          true,
          true,
          true
        ],
        "outcome": [
          1,
          false,
          [
            "eligibility",
            1
          ],
          "source unchanged"
        ],
        "result": 1
      }
    ],
    "observations": {
      "test_ws000.Rules.test_04_f01_contradictory_result": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f02_old_reference": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f03_query_substitution": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f04_caller_restriction": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f05_missing_tables": [
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f06_early_return": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f07_short_launch_log": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f08_placeholder_versions": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_f09_wrong_branch": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_r01_spaces": [
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_r02_duplicate_keys": [
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_04_r03_closed_revision": [
        "assertEqual",
        "assertEqual",
        "assertEqual"
      ],
      "test_ws000.Rules.test_04_r04_date": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_04_r05_status": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_04_r06_passage": [
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_appointed": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_appointments_and_closure": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_authority": [
        "assertTrue",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_change": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_closure": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_compatibility": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_complete": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertIn",
        "assertRaisesRegex",
        "ValueError",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_conflicting_link": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_coverage_keys": [
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError"
      ],
      "test_ws000.Rules.test_document": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertTrue",
        "assertTrue",
        "assertFalse",
        "assertEqual",
        "assertEqual",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_domain": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_duty": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_evidence": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_executed": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f01_priority": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f02_only": [
        "assertEqual",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f03_dictionary": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f04_indirect_link": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f05_effect": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f06_duplicate_input": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f07_lost_example": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f08_one_test": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f09_wrong_binary": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f10_restricted_domain": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f11_missing_versions": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_f12_removed_test": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_history": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_identifier": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_inspect": [
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_instruction": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_language": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertFalse"
      ],
      "test_ws000.Rules.test_launch_plan": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_matching": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_no_detached_finalisation": [
        "assertNotEqual",
        "assertIn",
        "assertFalse",
        "assertNotEqual",
        "assertIn",
        "assertFalse"
      ],
      "test_ws000.Rules.test_obligation": [
        "assertTrue",
        "assertFalse",
        "assertIn",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_owner_policy": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_partition": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_permission": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_proof": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_r1_history": [
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_r2_pending_duty": [
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_r3_pending_content": [
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_r4_criterion_bytes": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_reference_pair": [
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError",
        "assertRaises",
        "ValueError"
      ],
      "test_ws000.Rules.test_release": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_release_priority": [
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual"
      ],
      "test_ws000.Rules.test_review_files": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertFalse",
        "assertEqual",
        "assertFalse",
        "assertEqual",
        "assertRaises",
        "OSError",
        "assertFalse",
        "assertEqual",
        "assertFalse",
        "assertEqual",
        "assertFalse",
        "assertEqual",
        "assertIn",
        "assertFalse",
        "assertEqual",
        "assertIn",
        "assertTrue",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertFalse"
      ],
      "test_ws000.Rules.test_review_inputs": [
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_section_move": [
        "assertNotEqual",
        "assertEqual"
      ],
      "test_ws000.Rules.test_sign": [
        "assertIn",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_stages": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_stale_decision": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertFalse"
      ],
      "test_ws000.Rules.test_uncontrolled_bold": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_version": [
        "assertTrue",
        "assertTrue",
        "assertTrue",
        "assertTrue",
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_version_state": [
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertSequenceEqual",
        "assertTupleEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual",
        "assertEqual"
      ],
      "test_ws000.Rules.test_writing": [
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertTrue",
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertTrue",
        "assertTrue",
        "assertFalse",
        "assertFalse",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertRaisesRegex",
        "ValueError",
        "assertEqual",
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ],
      "test_ws000.Rules.test_wrong_test_owner": [
        "assertIn",
        "assertRaisesRegex",
        "ValueError"
      ]
    },
    "proofs": {
      "REQ-WS-000-048": {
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
            "id": "document-1",
            "input": {
              "current": 1,
              "recorded": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "document-2",
            "input": {
              "current": 2,
              "recorded": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "document-3",
            "input": {
              "current": 0,
              "recorded": 0
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "document-4",
            "input": {
              "current": 2,
              "recorded": 2
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "document-5",
            "input": {
              "current": 115792089237316195423570985008687907853269984665640564039457584007913129639935,
              "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639935
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "document-6",
            "input": {
              "current": 115792089237316195423570985008687907853269984665640564039457584007913129639936,
              "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639936
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "document-7",
            "input": {
              "current": 115792089237316195423570985008687907853269984665640564039457584007913129639937,
              "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639937
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "1",
          "b": "2"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "document",
        "queries": [
          "(= (and (> a 0)\n        (<= a\n            115792089237316195423570985008687907853269984665640564039457584007913129639936)\n        (= a b))\n   (or (<= a 0)\n       (> a\n          115792089237316195423570985008687907853269984665640564039457584007913129639936)\n       (distinct b a)))",
          "(and (> a 0)\n     (<= a\n         115792089237316195423570985008687907853269984665640564039457584007913129639936)\n     (= a b)\n     (not (or (<= a 0)\n              (> a\n                 115792089237316195423570985008687907853269984665640564039457584007913129639936)\n              (distinct b a))))",
          "(let ((a!1 (not (and (and (> a 0)\n                          (<= a\n                              115792089237316195423570985008687907853269984665640564039457584007913129639936))\n                     (= a b)))))\n  (and (and (> a 0)\n            (<= a\n                115792089237316195423570985008687907853269984665640564039457584007913129639936))\n       true\n       (or (<= a 0)\n           (> a\n              115792089237316195423570985008687907853269984665640564039457584007913129639936)\n           (distinct b a))\n       a!1))"
        ],
        "removed": "recorded == current",
        "section": 1,
        "test": "test_document",
        "valid": {
          "a": "1",
          "b": "1"
        }
      },
      "REQ-WS-000-049": {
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
            "id": "identifier-1",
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
            "id": "identifier-2",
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
            "id": "identifier-3",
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
            "id": "identifier-4",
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
            "a": "0",
            "b": "0",
            "c": "0",
            "p": "False"
          },
          "retired=True": {
            "a": "0",
            "b": "0",
            "c": "0",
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
        "queries": [
          "(= (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)))\n   (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p))",
          "(let ((a!1 (not (or (distinct a 1)\n                    (<= c 0)\n                    (and (distinct b 0) (distinct b c))\n                    p))))\n  (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)) a!1))",
          "(let ((a!1 (not (and (and (= a 1) (> c 0)) (= p false) (or (= b 0) (= b c))))))\n  (and (and (= a 1) (> c 0))\n       true\n       (or (= b 0) (= b c))\n       (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p)\n       a!1))"
        ],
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
      "REQ-WS-000-050": {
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
            "id": "obligation-1",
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
            "id": "obligation-2",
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
        "queries": [
          "(= (and (= d 1) (= a 1) (= b 1) (= c 0))\n   (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1)))",
          "(and (= d 1)\n     (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))))",
          "(let ((a!1 (and (= a 1) (= b 1) (= c 0))))\n  (and true\n       a!1\n       (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))\n       (not (and (= d 1) a!1))))"
        ],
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
      "REQ-WS-000-051": {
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
            "id": "complete-1",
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
            "id": "complete-2",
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
            "id": "complete-3",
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
            "id": "complete-4",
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
            "id": "complete-5",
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
        "queries": [
          "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (= (and (>= a 0) (>= b 0) (= (+ a b) 1) (= c b) (or (= p false) (= b 0))) a!1))",
          "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (and (>= a 0)\n       (>= b 0)\n       (= (+ a b) 1)\n       (= c b)\n       (or (= p false) (= b 0))\n       (not a!1)))",
          "(let ((a!1 (and (>= a 0) (>= b 0) (= (+ a b) 1)))\n      (a!2 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n(let ((a!3 (not (and a!1 (= c b) (or (= p false) (= b 0))))))\n  (and a!1 true (or (= p false) (= b 0)) a!2 a!3)))"
        ],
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
      "REQ-WS-000-052": {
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
            "id": "writing-1",
            "input": {
              "instruction": true,
              "sentences": 1,
              "words": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-10",
            "input": {
              "instruction": true,
              "sentences": 1,
              "words": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-11",
            "input": {
              "instruction": false,
              "sentences": 1,
              "words": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-12",
            "input": {
              "instruction": true,
              "sentences": 0,
              "words": 1
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "writing-13",
            "input": {
              "instruction": false,
              "sentences": 2,
              "words": 2
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "writing-2",
            "input": {
              "instruction": true,
              "sentences": 5,
              "words": 19
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "writing-3",
            "input": {
              "instruction": true,
              "sentences": 6,
              "words": 20
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-4",
            "input": {
              "instruction": true,
              "sentences": 6,
              "words": 21
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-5",
            "input": {
              "instruction": true,
              "sentences": 7,
              "words": 20
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "writing-6",
            "input": {
              "instruction": false,
              "sentences": 5,
              "words": 24
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "writing-7",
            "input": {
              "instruction": false,
              "sentences": 6,
              "words": 25
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-8",
            "input": {
              "instruction": false,
              "sentences": 6,
              "words": 26
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "writing-9",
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
        "queries": [
          "(= (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6))\n   (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))",
          "(let ((a!1 (not (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))))\n  (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6) a!1))",
          "(let ((a!1 (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0))))\n  (and a!1\n       true\n       (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25)))\n       (not (and a!1 (<= b 6)))))"
        ],
        "removed": "sentences <= 6",
        "section": 5,
        "test": "test_writing",
        "valid": {
          "a": "20",
          "b": "1",
          "p": "True"
        }
      },
      "REQ-WS-000-053": {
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
            "id": "matching-1",
            "input": {
              "differences": 0,
              "model_count": 1,
              "source_count": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "matching-2",
            "input": {
              "differences": 0,
              "model_count": 1,
              "source_count": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "matching-3",
            "input": {
              "differences": 0,
              "model_count": 2,
              "source_count": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "matching-4",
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
        "queries": [
          "(= (and (= a 1) (= b 1) (= c 0))\n   (or (distinct a b) (distinct a 1) (distinct c 0)))",
          "(and (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a b) (distinct a 1) (distinct c 0))))",
          "(let ((a!1 (not (and (and (= a 1) (= b 1)) (= c 0)))))\n  (and (and (= a 1) (= b 1))\n       true\n       (or (distinct a b) (distinct a 1) (distinct c 0))\n       a!1))"
        ],
        "removed": "differences == 0",
        "section": 6,
        "test": "test_matching",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-054": {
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
            "id": "evidence-1",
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
            "id": "evidence-2",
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
            "id": "evidence-3",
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
        "queries": [
          "(= (and (= a 1) (> b 0) (= c b) (= d b))\n   (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b)))",
          "(and (= a 1)\n     (> b 0)\n     (= c b)\n     (= d b)\n     (not (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))))",
          "(let ((a!1 (and (= a 1) (> b 0) (= c b))))\n  (and a!1\n       true\n       (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))\n       (not (and a!1 (= d b)))))"
        ],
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
      "REQ-WS-000-055": {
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
            "id": "proof-1",
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-2",
            "input": {
              "counterexample": null,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-3",
            "input": {
              "counterexample": 0,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-4",
            "input": {
              "counterexample": 1,
              "fault": 1,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-5",
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": null
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-6",
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-7",
            "input": {
              "counterexample": -1,
              "fault": 1,
              "witness": -1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-8",
            "input": {
              "counterexample": -1,
              "fault": null,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-9",
            "input": {
              "counterexample": -1,
              "fault": 0,
              "witness": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "proof-10",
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
        "queries": [
          "(= (and (= a (- 1)) (= b 1) (= c 1))\n   (or (distinct a (- 1)) (distinct b 1) (distinct c 1)))",
          "(and (= a (- 1))\n     (= b 1)\n     (= c 1)\n     (not (or (distinct a (- 1)) (distinct b 1) (distinct c 1))))",
          "(let ((a!1 (not (and (and (= a (- 1)) (= b 1)) (= c 1)))))\n  (and (and (= a (- 1)) (= b 1))\n       true\n       (or (distinct a (- 1)) (distinct b 1) (distinct c 1))\n       a!1))"
        ],
        "removed": "fault == 1",
        "section": 8,
        "test": "test_proof",
        "valid": {
          "a": "-1",
          "b": "1",
          "c": "1"
        }
      },
      "REQ-WS-000-056": {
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
            "id": "change-1",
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
            "id": "change-2",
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
            "id": "change-3",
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
        "queries": [
          "(= (and (= a b) (= c 0) (= d 0))\n   (or (distinct a b) (distinct c 0) (distinct d 0)))",
          "(and (= a b)\n     (= c 0)\n     (= d 0)\n     (not (or (distinct a b) (distinct c 0) (distinct d 0))))",
          "(let ((a!1 (not (and (and (= a b) (= c 0)) (= d 0)))))\n  (and (and (= a b) (= c 0))\n       true\n       (or (distinct a b) (distinct c 0) (distinct d 0))\n       a!1))"
        ],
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
      "REQ-WS-000-057": {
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
            "id": "release-1",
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
            "id": "release-2",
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
            "id": "release-3",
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
            "id": "release-4",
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
            "id": "release-5",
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
            "id": "release-6",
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
            "id": "release-7",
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
            "id": "release-8",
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
            "id": "release-9",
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
            "a": "0",
            "b": "0",
            "c": "0",
            "d": "0",
            "e": "0",
            "f": "0",
            "g": "0",
            "p": "False"
          },
          "passed=True": {
            "a": "1",
            "b": "1",
            "c": "0",
            "d": "2",
            "e": "2",
            "f": "3",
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
        "queries": [
          "(= (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f) (= g 0) p)\n   (or (<= a 0)\n       (<= b 0)\n       (distinct a c)\n       (distinct c e)\n       (distinct b d)\n       (distinct d f)\n       (distinct g 0)\n       (not p)))",
          "(and (> a 0)\n     (> b 0)\n     (= a c)\n     (= a e)\n     (= b d)\n     (= b f)\n     (= g 0)\n     p\n     (not (or (<= a 0)\n              (<= b 0)\n              (distinct a c)\n              (distinct c e)\n              (distinct b d)\n              (distinct d f)\n              (distinct g 0)\n              (not p))))",
          "(let ((a!1 (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f))))\n  (and a!1\n       true\n       p\n       (or (<= a 0)\n           (<= b 0)\n           (distinct a c)\n           (distinct c e)\n           (distinct b d)\n           (distinct d f)\n           (distinct g 0)\n           (not p))\n       (not (and a!1 (= g 0) p))))"
        ],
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
      "REQ-WS-000-058": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "major": "a",
          "minor": "b",
          "next_major": "c",
          "next_minor": "d",
          "state": "e"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "version-1",
            "input": {
              "major": 0,
              "minor": 0,
              "next_major": 0,
              "next_minor": 1,
              "state": 0
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "version-2",
            "input": {
              "major": 0,
              "minor": 3,
              "next_major": 0,
              "next_minor": 3,
              "state": 1
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "version-3",
            "input": {
              "major": 0,
              "minor": 2,
              "next_major": 0,
              "next_minor": 3,
              "state": 2
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "version-12",
            "input": {
              "major": 0,
              "minor": 4,
              "next_major": 0,
              "next_minor": 5,
              "state": 2
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "version-4",
            "input": {
              "major": 1,
              "minor": 2,
              "next_major": 1,
              "next_minor": 3,
              "state": 3
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-5",
            "input": {
              "major": 0,
              "minor": 3,
              "next_major": 1,
              "next_minor": 0,
              "state": 2
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-6",
            "input": {
              "major": 0,
              "minor": 3,
              "next_major": 0,
              "next_minor": 5,
              "state": 2
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-7",
            "input": {
              "major": 0,
              "minor": 3,
              "next_major": 0,
              "next_minor": 4,
              "state": 5
            }
          },
          {
            "actual": true,
            "expected": true,
            "id": "version-8",
            "input": {
              "major": 1,
              "minor": 1,
              "next_major": 2,
              "next_minor": 0,
              "state": 4
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-9",
            "input": {
              "major": 1,
              "minor": 2,
              "next_major": 1,
              "next_minor": 3,
              "state": 4
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-10",
            "input": {
              "major": 1,
              "minor": 2,
              "next_major": 2,
              "next_minor": 1,
              "state": 4
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "version-11",
            "input": {
              "major": 1,
              "minor": 2,
              "next_major": 1,
              "next_minor": 2,
              "state": 3
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "-1",
          "b": "2",
          "c": "-1",
          "d": "2",
          "e": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "version",
        "queries": [
          "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (= (and (>= a 0) (>= b 0) a!4) (not a!7)))))",
          "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and (>= a 0) (>= b 0) a!4 (not (not a!7))))))",
          "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and true (>= b 0) a!4 (not a!7) (not (and (>= a 0) (>= b 0) a!4))))))"
        ],
        "removed": "major >= 0",
        "section": 11,
        "test": "test_version",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "1",
          "d": "2",
          "e": "3"
        }
      },
      "REQ-WS-000-059": {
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
            "id": "partition-1",
            "input": {
              "cases": 1,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "partition-2",
            "input": {
              "cases": 0,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "partition-3",
            "input": {
              "cases": 2,
              "results": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "partition-4",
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
        "queries": [
          "(= (and (= a 1) (= b 1)) (or (distinct a 1) (distinct b 1)))",
          "(and (= a 1) (= b 1) (not (or (distinct a 1) (distinct b 1))))",
          "(and true\n     (= b 1)\n     (or (distinct a 1) (distinct b 1))\n     (not (and (= a 1) (= b 1))))"
        ],
        "removed": "cases == 1",
        "section": 12,
        "test": "test_partition",
        "valid": {
          "a": "1",
          "b": "1"
        }
      },
      "REQ-WS-000-060": {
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
            "id": "executed-1",
            "input": {
              "expected": 2,
              "failures": 0,
              "observed": 2
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "executed-2",
            "input": {
              "expected": 2,
              "failures": 0,
              "observed": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "executed-3",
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
        "queries": [
          "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
          "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
          "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
        ],
        "removed": "failures == 0",
        "section": 13,
        "test": "test_executed",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-061": {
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
            "id": "domain-1",
            "input": {
              "constants": 0,
              "distinct": 8,
              "parameters": 8
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "domain-2",
            "input": {
              "constants": 0,
              "distinct": 7,
              "parameters": 8
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "domain-3",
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
        "queries": [
          "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
          "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
          "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
        ],
        "removed": "constants == 0",
        "section": 14,
        "test": "test_domain",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-062": {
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
            "id": "appointed-1",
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
            "id": "appointed-2",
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
            "id": "appointed-3",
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
            "a": "0",
            "b": "0",
            "c": "0",
            "p": "False"
          },
          "accepted=True": {
            "a": "0",
            "b": "0",
            "c": "0",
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
        "queries": [
          "(= (and (> a 0) (> b 0) (> c 0) (distinct b c) p)\n   (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p)))",
          "(and (> a 0)\n     (> b 0)\n     (> c 0)\n     (distinct b c)\n     p\n     (not (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))))",
          "(let ((a!1 (and (> a 0) (> b 0) (> c 0))))\n  (and a!1\n       true\n       p\n       (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))\n       (not (and a!1 (distinct b c) p))))"
        ],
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
      "REQ-WS-000-063": {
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
            "id": "stages-1",
            "input": {
              "expected": 9,
              "observed": 9,
              "wrong": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "stages-2",
            "input": {
              "expected": 9,
              "observed": 8,
              "wrong": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "stages-3",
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
        "queries": [
          "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
          "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
          "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
        ],
        "removed": "wrong == 0",
        "section": 16,
        "test": "test_stages",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      },
      "REQ-WS-000-064": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "standard_first": "p",
          "stopped": "r",
          "unresolved": "q"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "authority-1",
            "input": {
              "standard_first": true,
              "stopped": true,
              "unresolved": true
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "authority-2",
            "input": {
              "standard_first": false,
              "stopped": false,
              "unresolved": false
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "authority-3",
            "input": {
              "standard_first": true,
              "stopped": false,
              "unresolved": true
            }
          }
        ],
        "branches": {
          "standard_first=False": {
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "standard_first=True": {
            "p": "True",
            "q": "False",
            "r": "False"
          },
          "stopped=False": {
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "stopped=True": {
            "p": "False",
            "q": "False",
            "r": "True"
          },
          "unresolved=False": {
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "unresolved=True": {
            "p": "False",
            "q": "True",
            "r": "False"
          }
        },
        "counterexample": {
          "p": "False",
          "q": "False",
          "r": "False"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "authority",
        "queries": [
          "(= (and (= p true) (or (= q false) r)) (or (not p) (and q (not r))))",
          "(let ((a!1 (not (or (not p) (and q (not r))))))\n  (and (= p true) (or (= q false) r) a!1))",
          "(let ((a!1 (not (and (= p true) (or (= q false) r)))))\n  (and true (or (= q false) r) (or (not p) (and q (not r))) a!1))"
        ],
        "removed": "standard_first == True",
        "section": 17,
        "test": "test_authority",
        "valid": {
          "p": "True",
          "q": "False",
          "r": "False"
        }
      },
      "REQ-WS-000-065": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "invalid": "c",
          "lost": "a",
          "open_count": "b"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "closure-1",
            "input": {
              "invalid": 0,
              "lost": 0,
              "open_count": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "closure-2",
            "input": {
              "invalid": 0,
              "lost": 1,
              "open_count": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "closure-3",
            "input": {
              "invalid": 0,
              "lost": 0,
              "open_count": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "closure-4",
            "input": {
              "invalid": 1,
              "lost": 0,
              "open_count": 0
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "0",
          "b": "0",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "closure",
        "queries": [
          "(= (and (= a 0) (= b 0) (= c 0))\n   (or (distinct a 0) (distinct b 0) (distinct c 0)))",
          "(and (= a 0)\n     (= b 0)\n     (= c 0)\n     (not (or (distinct a 0) (distinct b 0) (distinct c 0))))",
          "(let ((a!1 (not (and (and (= a 0) (= b 0)) (= c 0)))))\n  (and (and (= a 0) (= b 0))\n       true\n       (or (distinct a 0) (distinct b 0) (distinct c 0))\n       a!1))"
        ],
        "removed": "invalid == 0",
        "section": 18,
        "test": "test_closure",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0"
        }
      },
      "REQ-WS-000-066": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "action": "p",
          "count": "a",
          "reason": "q",
          "results": "r"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "duty-1",
            "input": {
              "action": true,
              "count": 1,
              "reason": true,
              "results": true
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "duty-2",
            "input": {
              "action": true,
              "count": 2,
              "reason": true,
              "results": true
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "duty-3",
            "input": {
              "action": false,
              "count": 1,
              "reason": true,
              "results": true
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "duty-4",
            "input": {
              "action": true,
              "count": 1,
              "reason": false,
              "results": true
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "duty-5",
            "input": {
              "action": true,
              "count": 1,
              "reason": true,
              "results": false
            }
          }
        ],
        "branches": {
          "action=False": {
            "a": "0",
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "action=True": {
            "a": "0",
            "p": "True",
            "q": "False",
            "r": "False"
          },
          "reason=False": {
            "a": "0",
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "reason=True": {
            "a": "0",
            "p": "False",
            "q": "True",
            "r": "False"
          },
          "results=False": {
            "a": "0",
            "p": "False",
            "q": "False",
            "r": "False"
          },
          "results=True": {
            "a": "0",
            "p": "False",
            "q": "False",
            "r": "True"
          }
        },
        "counterexample": {
          "a": "2",
          "p": "True",
          "q": "True",
          "r": "True"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "duty",
        "queries": [
          "(= (and (= a 1) p q r) (or (distinct a 1) (not p) (not q) (not r)))",
          "(and (= a 1) p q r (not (or (distinct a 1) (not p) (not q) (not r))))",
          "(and true\n     p\n     q\n     r\n     (or (distinct a 1) (not p) (not q) (not r))\n     (not (and (= a 1) p q r)))"
        ],
        "removed": "count == 1",
        "section": 19,
        "test": "test_duty",
        "valid": {
          "a": "1",
          "p": "True",
          "q": "True",
          "r": "True"
        }
      },
      "REQ-WS-000-067": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "decided": "b",
          "errors": "c",
          "uncertain": "a"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "language-1",
            "input": {
              "decided": 0,
              "errors": 0,
              "uncertain": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "language-2",
            "input": {
              "decided": 0,
              "errors": 0,
              "uncertain": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "language-3",
            "input": {
              "decided": 1,
              "errors": 1,
              "uncertain": 1
            }
          }
        ],
        "branches": {},
        "counterexample": {
          "a": "0",
          "b": "0",
          "c": "1"
        },
        "expected": [
          -1,
          1,
          1
        ],
        "function": "language",
        "queries": [
          "(= (and (>= a 0) (= a b) (= c 0)) (or (< a 0) (distinct b a) (distinct c 0)))",
          "(and (>= a 0) (= a b) (= c 0) (not (or (< a 0) (distinct b a) (distinct c 0))))",
          "(let ((a!1 (not (and (and (>= a 0) (= a b)) (= c 0)))))\n  (and (and (>= a 0) (= a b))\n       true\n       (or (< a 0) (distinct b a) (distinct c 0))\n       a!1))"
        ],
        "removed": "errors == 0",
        "section": 20,
        "test": "test_language",
        "valid": {
          "a": "0",
          "b": "0",
          "c": "0"
        }
      },
      "REQ-WS-000-068": {
        "actual": [
          -1,
          1,
          1
        ],
        "arguments": {
          "differences": "c",
          "expected": "a",
          "observed": "b"
        },
        "assertions": [
          {
            "actual": true,
            "expected": true,
            "id": "launch_plan-1",
            "input": {
              "differences": 0,
              "expected": 1,
              "observed": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "launch_plan-2",
            "input": {
              "differences": 0,
              "expected": 0,
              "observed": 0
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "launch_plan-3",
            "input": {
              "differences": 0,
              "expected": 2,
              "observed": 1
            }
          },
          {
            "actual": false,
            "expected": false,
            "id": "launch_plan-4",
            "input": {
              "differences": 1,
              "expected": 1,
              "observed": 1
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
        "function": "launch_plan",
        "queries": [
          "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
          "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
          "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
        ],
        "removed": "differences == 0",
        "section": 21,
        "test": "test_launch_plan",
        "valid": {
          "a": "1",
          "b": "1",
          "c": "0"
        }
      }
    },
    "regressions": 72,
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
    "run": "572d1c3276484215a7f27f459834acf5",
    "tests": [
      "test_ws000.Rules.test_04_f01_contradictory_result",
      "test_ws000.Rules.test_04_f02_old_reference",
      "test_ws000.Rules.test_04_f03_query_substitution",
      "test_ws000.Rules.test_04_f04_caller_restriction",
      "test_ws000.Rules.test_04_f05_missing_tables",
      "test_ws000.Rules.test_04_f06_early_return",
      "test_ws000.Rules.test_04_f07_short_launch_log",
      "test_ws000.Rules.test_04_f08_placeholder_versions",
      "test_ws000.Rules.test_04_f09_wrong_branch",
      "test_ws000.Rules.test_04_r01_spaces",
      "test_ws000.Rules.test_04_r02_duplicate_keys",
      "test_ws000.Rules.test_04_r03_closed_revision",
      "test_ws000.Rules.test_04_r04_date",
      "test_ws000.Rules.test_04_r05_status",
      "test_ws000.Rules.test_04_r06_passage",
      "test_ws000.Rules.test_appointed",
      "test_ws000.Rules.test_appointments_and_closure",
      "test_ws000.Rules.test_authority",
      "test_ws000.Rules.test_change",
      "test_ws000.Rules.test_closure",
      "test_ws000.Rules.test_compatibility",
      "test_ws000.Rules.test_complete",
      "test_ws000.Rules.test_conflicting_link",
      "test_ws000.Rules.test_coverage_keys",
      "test_ws000.Rules.test_document",
      "test_ws000.Rules.test_domain",
      "test_ws000.Rules.test_duty",
      "test_ws000.Rules.test_evidence",
      "test_ws000.Rules.test_executed",
      "test_ws000.Rules.test_f01_priority",
      "test_ws000.Rules.test_f02_only",
      "test_ws000.Rules.test_f03_dictionary",
      "test_ws000.Rules.test_f04_indirect_link",
      "test_ws000.Rules.test_f05_effect",
      "test_ws000.Rules.test_f06_duplicate_input",
      "test_ws000.Rules.test_f07_lost_example",
      "test_ws000.Rules.test_f08_one_test",
      "test_ws000.Rules.test_f09_wrong_binary",
      "test_ws000.Rules.test_f10_restricted_domain",
      "test_ws000.Rules.test_f11_missing_versions",
      "test_ws000.Rules.test_f12_removed_test",
      "test_ws000.Rules.test_history",
      "test_ws000.Rules.test_identifier",
      "test_ws000.Rules.test_inspect",
      "test_ws000.Rules.test_instruction",
      "test_ws000.Rules.test_language",
      "test_ws000.Rules.test_launch_plan",
      "test_ws000.Rules.test_matching",
      "test_ws000.Rules.test_no_detached_finalisation",
      "test_ws000.Rules.test_obligation",
      "test_ws000.Rules.test_owner_policy",
      "test_ws000.Rules.test_partition",
      "test_ws000.Rules.test_permission",
      "test_ws000.Rules.test_proof",
      "test_ws000.Rules.test_r1_history",
      "test_ws000.Rules.test_r2_pending_duty",
      "test_ws000.Rules.test_r3_pending_content",
      "test_ws000.Rules.test_r4_criterion_bytes",
      "test_ws000.Rules.test_reference_pair",
      "test_ws000.Rules.test_release",
      "test_ws000.Rules.test_release_priority",
      "test_ws000.Rules.test_review_files",
      "test_ws000.Rules.test_review_inputs",
      "test_ws000.Rules.test_section_move",
      "test_ws000.Rules.test_sign",
      "test_ws000.Rules.test_stages",
      "test_ws000.Rules.test_stale_decision",
      "test_ws000.Rules.test_uncontrolled_bold",
      "test_ws000.Rules.test_version",
      "test_ws000.Rules.test_version_state",
      "test_ws000.Rules.test_writing",
      "test_ws000.Rules.test_wrong_test_owner"
    ],
    "transitions": [
      {
        "flags": [
          "none",
          false,
          false,
          false
        ],
        "state": 0
      },
      {
        "flags": [
          "none",
          false,
          false,
          true
        ],
        "state": 0
      },
      {
        "flags": [
          "none",
          false,
          true,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "none",
          false,
          true,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "none",
          true,
          false,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "none",
          true,
          false,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "none",
          true,
          true,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "none",
          true,
          true,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "open",
          false,
          false,
          false
        ],
        "state": 2
      },
      {
        "flags": [
          "open",
          false,
          false,
          true
        ],
        "state": 2
      },
      {
        "flags": [
          "open",
          false,
          true,
          false
        ],
        "state": 3
      },
      {
        "flags": [
          "open",
          false,
          true,
          true
        ],
        "state": 4
      },
      {
        "flags": [
          "open",
          true,
          false,
          false
        ],
        "state": 1
      },
      {
        "flags": [
          "open",
          true,
          false,
          true
        ],
        "state": 1
      },
      {
        "flags": [
          "open",
          true,
          true,
          false
        ],
        "state": 1
      },
      {
        "flags": [
          "open",
          true,
          true,
          true
        ],
        "state": 1
      },
      {
        "flags": [
          "released",
          false,
          false,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "released",
          false,
          false,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "released",
          false,
          true,
          false
        ],
        "state": 3
      },
      {
        "flags": [
          "released",
          false,
          true,
          true
        ],
        "state": 4
      },
      {
        "flags": [
          "released",
          true,
          false,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "released",
          true,
          false,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "released",
          true,
          true,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "released",
          true,
          true,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "abandoned",
          false,
          false,
          false
        ],
        "state": 2
      },
      {
        "flags": [
          "abandoned",
          false,
          false,
          true
        ],
        "state": 2
      },
      {
        "flags": [
          "abandoned",
          false,
          true,
          false
        ],
        "state": 3
      },
      {
        "flags": [
          "abandoned",
          false,
          true,
          true
        ],
        "state": 4
      },
      {
        "flags": [
          "abandoned",
          true,
          false,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "abandoned",
          true,
          false,
          true
        ],
        "state": 5
      },
      {
        "flags": [
          "abandoned",
          true,
          true,
          false
        ],
        "state": 5
      },
      {
        "flags": [
          "abandoned",
          true,
          true,
          true
        ],
        "state": 5
      }
    ]
  },
  "run": "572d1c3276484215a7f27f459834acf5",
  "stages": [
    {
      "command": [
        "/home/jon/.venv/bin/python3",
        "-m",
        "verification.standard",
        "--check"
      ],
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "9f8f244b0f446bf3397e7f7fdd2f54989dd92b7ed944c921e692eef199fb1bba",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "03ab6bffb3c0d076be1d34a00f7ded0e491a9d64786d39ab005238bfe3bc2065",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "84448bf7f20e71505670e9dddc96e37a5b7be724428b32587b008f4bfc778007",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "bc08a56f38f154e72b164c61631ac6b25c3158bd8f2f5ebb8e31da07c8bbbc71",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "a877d11ea6fbbef1163704d19a1853002550d90ffded63b5d49c756fffc8f3ea",
      "run": "572d1c3276484215a7f27f459834acf5",
      "stage": "compile",
      "status": 0
    },
    {
      "command": [
        "doxygen",
        "Doxyfile"
      ],
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "5e1bcfc759332dfb81e63848588f3428152eab5abf328c4a3e667da1a5780a16",
      "proofs": "0fbc8652bebfc000478ddbace40a743fa27f71decc389d0e5ecf0184a8211249",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "18c6d07baa4f1e99920d47a7c91b6e2d59ec185165f1c55ac3dd2270b805e7c0",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "0eb02f42e2130c162551d71e3b010636948b20e5aeedf26462ccb922005c3593",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "c9f9b2d452f8c5257efeae26a4b92a7516423b061096d8fc34d728befc13cd37",
      "run": "572d1c3276484215a7f27f459834acf5",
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
      "input": "916e6e5d481d9faa6d62e877dddad9331bb59c5e0ee7433f7a7dcfe0fcfba35c",
      "output": "e97fe1f29abdcd297d2964cb6dcab8bf3155d30aff5058d46ddf7399d5905976",
      "run": "572d1c3276484215a7f27f459834acf5",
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

`34ae3475f62b1d60987f4506a8f9e8c72f37b36a22bec6fe57318684403401f8`

~~~~~~~~
{
  "observations": {
    "test_ws000.Rules.test_04_f01_contradictory_result": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f02_old_reference": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f03_query_substitution": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f04_caller_restriction": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f05_missing_tables": [
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f06_early_return": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f07_short_launch_log": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f08_placeholder_versions": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_f09_wrong_branch": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r01_spaces": [
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r02_duplicate_keys": [
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_04_r03_closed_revision": [
      "assertEqual",
      "assertEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_04_r04_date": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_04_r05_status": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_04_r06_passage": [
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_appointed": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_appointments_and_closure": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_authority": [
      "assertTrue",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_change": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_closure": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_compatibility": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_complete": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertIn",
      "assertRaisesRegex",
      "ValueError",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_conflicting_link": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_coverage_keys": [
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError"
    ],
    "test_ws000.Rules.test_document": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertEqual",
      "assertEqual",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_domain": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_duty": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_evidence": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_executed": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f01_priority": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f02_only": [
      "assertEqual",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f03_dictionary": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f04_indirect_link": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f05_effect": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f06_duplicate_input": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f07_lost_example": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f08_one_test": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f09_wrong_binary": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f10_restricted_domain": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f11_missing_versions": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_f12_removed_test": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_history": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_identifier": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_inspect": [
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_instruction": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_language": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse"
    ],
    "test_ws000.Rules.test_launch_plan": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_matching": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_no_detached_finalisation": [
      "assertNotEqual",
      "assertIn",
      "assertFalse",
      "assertNotEqual",
      "assertIn",
      "assertFalse"
    ],
    "test_ws000.Rules.test_obligation": [
      "assertTrue",
      "assertFalse",
      "assertIn",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_owner_policy": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_partition": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_permission": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_proof": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_r1_history": [
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_r2_pending_duty": [
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_r3_pending_content": [
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_r4_criterion_bytes": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_reference_pair": [
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError",
      "assertRaises",
      "ValueError"
    ],
    "test_ws000.Rules.test_release": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_release_priority": [
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_review_files": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertRaises",
      "OSError",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertFalse",
      "assertEqual",
      "assertIn",
      "assertFalse",
      "assertEqual",
      "assertIn",
      "assertTrue",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertFalse"
    ],
    "test_ws000.Rules.test_review_inputs": [
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_section_move": [
      "assertNotEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_sign": [
      "assertIn",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_stages": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_stale_decision": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertFalse"
    ],
    "test_ws000.Rules.test_uncontrolled_bold": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_version": [
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_version_state": [
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertSequenceEqual",
      "assertTupleEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual",
      "assertEqual"
    ],
    "test_ws000.Rules.test_writing": [
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertTrue",
      "assertTrue",
      "assertFalse",
      "assertFalse",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertRaisesRegex",
      "ValueError",
      "assertEqual",
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ],
    "test_ws000.Rules.test_wrong_test_owner": [
      "assertIn",
      "assertRaisesRegex",
      "ValueError"
    ]
  },
  "proofs": {
    "REQ-WS-000-048": {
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
        "a": "1",
        "b": "1"
      },
      "branches": {},
      "arguments": {
        "recorded": "a",
        "current": "b"
      },
      "removed": "recorded == current",
      "counterexample": {
        "a": "1",
        "b": "2"
      },
      "queries": [
        "(= (and (> a 0)\n        (<= a\n            115792089237316195423570985008687907853269984665640564039457584007913129639936)\n        (= a b))\n   (or (<= a 0)\n       (> a\n          115792089237316195423570985008687907853269984665640564039457584007913129639936)\n       (distinct b a)))",
        "(and (> a 0)\n     (<= a\n         115792089237316195423570985008687907853269984665640564039457584007913129639936)\n     (= a b)\n     (not (or (<= a 0)\n              (> a\n                 115792089237316195423570985008687907853269984665640564039457584007913129639936)\n              (distinct b a))))",
        "(let ((a!1 (not (and (and (> a 0)\n                          (<= a\n                              115792089237316195423570985008687907853269984665640564039457584007913129639936))\n                     (= a b)))))\n  (and (and (> a 0)\n            (<= a\n                115792089237316195423570985008687907853269984665640564039457584007913129639936))\n       true\n       (or (<= a 0)\n           (> a\n              115792089237316195423570985008687907853269984665640564039457584007913129639936)\n           (distinct b a))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "recorded": 1,
            "current": 1
          },
          "actual": true,
          "expected": true,
          "id": "document-1"
        },
        {
          "input": {
            "recorded": 1,
            "current": 2
          },
          "actual": false,
          "expected": false,
          "id": "document-2"
        },
        {
          "input": {
            "recorded": 0,
            "current": 0
          },
          "actual": false,
          "expected": false,
          "id": "document-3"
        },
        {
          "input": {
            "recorded": 2,
            "current": 2
          },
          "actual": true,
          "expected": true,
          "id": "document-4"
        },
        {
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639935,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639935
          },
          "actual": true,
          "expected": true,
          "id": "document-5"
        },
        {
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639936,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639936
          },
          "actual": true,
          "expected": true,
          "id": "document-6"
        },
        {
          "input": {
            "recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639937,
            "current": 115792089237316195423570985008687907853269984665640564039457584007913129639937
          },
          "actual": false,
          "expected": false,
          "id": "document-7"
        }
      ]
    },
    "REQ-WS-000-049": {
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
        "a": "1",
        "c": "1",
        "p": "False",
        "b": "1"
      },
      "branches": {
        "retired=False": {
          "p": "False",
          "a": "0",
          "c": "0",
          "b": "0"
        },
        "retired=True": {
          "p": "True",
          "a": "0",
          "c": "0",
          "b": "0"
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
        "a": "1",
        "c": "1",
        "b": "1",
        "p": "True"
      },
      "queries": [
        "(= (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)))\n   (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p))",
        "(let ((a!1 (not (or (distinct a 1)\n                    (<= c 0)\n                    (and (distinct b 0) (distinct b c))\n                    p))))\n  (and (= a 1) (> c 0) (= p false) (or (= b 0) (= b c)) a!1))",
        "(let ((a!1 (not (and (and (= a 1) (> c 0)) (= p false) (or (= b 0) (= b c))))))\n  (and (and (= a 1) (> c 0))\n       true\n       (or (= b 0) (= b c))\n       (or (distinct a 1) (<= c 0) (and (distinct b 0) (distinct b c)) p)\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "actual": true,
          "expected": true,
          "id": "identifier-1"
        },
        {
          "input": {
            "count": 2,
            "previous_owner": 3,
            "owner": 3,
            "retired": false
          },
          "actual": false,
          "expected": false,
          "id": "identifier-2"
        },
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 4,
            "retired": false
          },
          "actual": false,
          "expected": false,
          "id": "identifier-3"
        },
        {
          "input": {
            "count": 1,
            "previous_owner": 3,
            "owner": 3,
            "retired": true
          },
          "actual": false,
          "expected": false,
          "id": "identifier-4"
        }
      ]
    },
    "REQ-WS-000-050": {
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
        "d": "1",
        "a": "1",
        "b": "1",
        "c": "0"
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
        "a": "1",
        "b": "1",
        "c": "0",
        "d": "2"
      },
      "queries": [
        "(= (and (= d 1) (= a 1) (= b 1) (= c 0))\n   (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1)))",
        "(and (= d 1)\n     (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))))",
        "(let ((a!1 (and (= a 1) (= b 1) (= c 0))))\n  (and true\n       a!1\n       (or (distinct a 1) (distinct b 1) (distinct c 0) (distinct d 1))\n       (not (and (= d 1) a!1))))"
      ],
      "assertions": [
        {
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 1
          },
          "actual": true,
          "expected": true,
          "id": "obligation-1"
        },
        {
          "input": {
            "sentences": 1,
            "mandatory": 1,
            "other": 0,
            "duties": 2
          },
          "actual": false,
          "expected": false,
          "id": "obligation-2"
        }
      ]
    },
    "REQ-WS-000-051": {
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
        "a": "1",
        "b": "0",
        "c": "0",
        "p": "False"
      },
      "branches": {
        "essential=False": {
          "p": "False",
          "a": "0",
          "b": "1",
          "c": "1"
        },
        "essential=True": {
          "p": "True",
          "a": "1",
          "b": "0",
          "c": "0"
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
        "a": "1",
        "b": "0",
        "p": "False",
        "c": "2"
      },
      "queries": [
        "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (= (and (>= a 0) (>= b 0) (= (+ a b) 1) (= c b) (or (= p false) (= b 0))) a!1))",
        "(let ((a!1 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n  (and (>= a 0)\n       (>= b 0)\n       (= (+ a b) 1)\n       (= c b)\n       (or (= p false) (= b 0))\n       (not a!1)))",
        "(let ((a!1 (and (>= a 0) (>= b 0) (= (+ a b) 1)))\n      (a!2 (not (or (and (= a 1) (= b 0) (= c 0))\n                    (and (not p) (= a 0) (= b 1) (= c 1))))))\n(let ((a!3 (not (and a!1 (= c b) (or (= p false) (= b 0))))))\n  (and a!1 true (or (= p false) (= b 0)) a!2 a!3)))"
      ],
      "assertions": [
        {
          "input": {
            "specified": 1,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "actual": true,
          "expected": true,
          "id": "complete-1"
        },
        {
          "input": {
            "specified": 0,
            "excluded": 0,
            "reasons": 0,
            "essential": false
          },
          "actual": false,
          "expected": false,
          "id": "complete-2"
        },
        {
          "input": {
            "specified": 1,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "actual": false,
          "expected": false,
          "id": "complete-3"
        },
        {
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": true
          },
          "actual": false,
          "expected": false,
          "id": "complete-4"
        },
        {
          "input": {
            "specified": 0,
            "excluded": 1,
            "reasons": 1,
            "essential": false
          },
          "actual": true,
          "expected": true,
          "id": "complete-5"
        }
      ]
    },
    "REQ-WS-000-052": {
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
        "a": "20",
        "p": "True",
        "b": "1"
      },
      "branches": {
        "instruction=False": {
          "p": "False",
          "a": "0",
          "b": "0"
        },
        "instruction=True": {
          "p": "True",
          "a": "1",
          "b": "1"
        }
      },
      "arguments": {
        "instruction": "p",
        "words": "a",
        "sentences": "b"
      },
      "removed": "sentences <= 6",
      "counterexample": {
        "a": "21",
        "p": "False",
        "b": "7"
      },
      "queries": [
        "(= (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6))\n   (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))",
        "(let ((a!1 (not (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25))))))\n  (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0) (<= b 6) a!1))",
        "(let ((a!1 (and (> a 0) (<= a 25) (or (= p false) (<= a 20)) (> b 0))))\n  (and a!1\n       true\n       (or (< a 1) (< b 1) (> b 6) (> a (ite p 20 25)))\n       (not (and a!1 (<= b 6)))))"
      ],
      "assertions": [
        {
          "input": {
            "instruction": true,
            "words": 1,
            "sentences": 1
          },
          "actual": true,
          "expected": true,
          "id": "writing-1"
        },
        {
          "input": {
            "instruction": true,
            "words": 0,
            "sentences": 1
          },
          "actual": false,
          "expected": false,
          "id": "writing-10"
        },
        {
          "input": {
            "instruction": false,
            "words": 0,
            "sentences": 1
          },
          "actual": false,
          "expected": false,
          "id": "writing-11"
        },
        {
          "input": {
            "instruction": true,
            "words": 1,
            "sentences": 0
          },
          "actual": false,
          "expected": false,
          "id": "writing-12"
        },
        {
          "input": {
            "instruction": false,
            "words": 2,
            "sentences": 2
          },
          "actual": true,
          "expected": true,
          "id": "writing-13"
        },
        {
          "input": {
            "instruction": true,
            "words": 19,
            "sentences": 5
          },
          "actual": true,
          "expected": true,
          "id": "writing-2"
        },
        {
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 6
          },
          "actual": true,
          "expected": true,
          "id": "writing-3"
        },
        {
          "input": {
            "instruction": true,
            "words": 21,
            "sentences": 6
          },
          "actual": false,
          "expected": false,
          "id": "writing-4"
        },
        {
          "input": {
            "instruction": true,
            "words": 20,
            "sentences": 7
          },
          "actual": false,
          "expected": false,
          "id": "writing-5"
        },
        {
          "input": {
            "instruction": false,
            "words": 24,
            "sentences": 5
          },
          "actual": true,
          "expected": true,
          "id": "writing-6"
        },
        {
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 6
          },
          "actual": true,
          "expected": true,
          "id": "writing-7"
        },
        {
          "input": {
            "instruction": false,
            "words": 26,
            "sentences": 6
          },
          "actual": false,
          "expected": false,
          "id": "writing-8"
        },
        {
          "input": {
            "instruction": false,
            "words": 25,
            "sentences": 7
          },
          "actual": false,
          "expected": false,
          "id": "writing-9"
        }
      ]
    },
    "REQ-WS-000-053": {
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
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "queries": [
        "(= (and (= a 1) (= b 1) (= c 0))\n   (or (distinct a b) (distinct a 1) (distinct c 0)))",
        "(and (= a 1)\n     (= b 1)\n     (= c 0)\n     (not (or (distinct a b) (distinct a 1) (distinct c 0))))",
        "(let ((a!1 (not (and (and (= a 1) (= b 1)) (= c 0)))))\n  (and (and (= a 1) (= b 1))\n       true\n       (or (distinct a b) (distinct a 1) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 0
          },
          "actual": true,
          "expected": true,
          "id": "matching-1"
        },
        {
          "input": {
            "source_count": 0,
            "model_count": 1,
            "differences": 0
          },
          "actual": false,
          "expected": false,
          "id": "matching-2"
        },
        {
          "input": {
            "source_count": 1,
            "model_count": 2,
            "differences": 0
          },
          "actual": false,
          "expected": false,
          "id": "matching-3"
        },
        {
          "input": {
            "source_count": 1,
            "model_count": 1,
            "differences": 1
          },
          "actual": false,
          "expected": false,
          "id": "matching-4"
        }
      ]
    },
    "REQ-WS-000-054": {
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
        "a": "1",
        "b": "1",
        "c": "1",
        "d": "1"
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
        "a": "1",
        "b": "1",
        "c": "1",
        "d": "2"
      },
      "queries": [
        "(= (and (= a 1) (> b 0) (= c b) (= d b))\n   (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b)))",
        "(and (= a 1)\n     (> b 0)\n     (= c b)\n     (= d b)\n     (not (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))))",
        "(let ((a!1 (and (= a 1) (> b 0) (= c b))))\n  (and a!1\n       true\n       (or (distinct a 1) (<= b 0) (distinct c d) (distinct d b))\n       (not (and a!1 (= d b)))))"
      ],
      "assertions": [
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 4
          },
          "actual": true,
          "expected": true,
          "id": "evidence-1"
        },
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 10,
            "test_owner": 4
          },
          "actual": false,
          "expected": false,
          "id": "evidence-2"
        },
        {
          "input": {
            "traces": 1,
            "owner": 4,
            "proof_owner": 4,
            "test_owner": 10
          },
          "actual": false,
          "expected": false,
          "id": "evidence-3"
        }
      ]
    },
    "REQ-WS-000-055": {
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
        "a": "-1",
        "b": "1",
        "c": "2"
      },
      "queries": [
        "(= (and (= a (- 1)) (= b 1) (= c 1))\n   (or (distinct a (- 1)) (distinct b 1) (distinct c 1)))",
        "(and (= a (- 1))\n     (= b 1)\n     (= c 1)\n     (not (or (distinct a (- 1)) (distinct b 1) (distinct c 1))))",
        "(let ((a!1 (not (and (and (= a (- 1)) (= b 1)) (= c 1)))))\n  (and (and (= a (- 1)) (= b 1))\n       true\n       (or (distinct a (- 1)) (distinct b 1) (distinct c 1))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 1
          },
          "actual": true,
          "expected": true,
          "id": "proof-1"
        },
        {
          "input": {
            "counterexample": null,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-2"
        },
        {
          "input": {
            "counterexample": 0,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-3"
        },
        {
          "input": {
            "counterexample": 1,
            "witness": 1,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-4"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": null,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-5"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 0,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-6"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": -1,
            "fault": 1
          },
          "actual": false,
          "expected": false,
          "id": "proof-7"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": null
          },
          "actual": false,
          "expected": false,
          "id": "proof-8"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": 0
          },
          "actual": false,
          "expected": false,
          "id": "proof-9"
        },
        {
          "input": {
            "counterexample": -1,
            "witness": 1,
            "fault": -1
          },
          "actual": false,
          "expected": false,
          "id": "proof-10"
        }
      ]
    },
    "REQ-WS-000-056": {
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
        "a": "0",
        "b": "0",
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
        "a": "0",
        "b": "0",
        "c": "0",
        "d": "1"
      },
      "queries": [
        "(= (and (= a b) (= c 0) (= d 0))\n   (or (distinct a b) (distinct c 0) (distinct d 0)))",
        "(and (= a b)\n     (= c 0)\n     (= d 0)\n     (not (or (distinct a b) (distinct c 0) (distinct d 0))))",
        "(let ((a!1 (not (and (and (= a b) (= c 0)) (= d 0)))))\n  (and (and (= a b) (= c 0))\n       true\n       (or (distinct a b) (distinct c 0) (distinct d 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 0,
            "extra": 0
          },
          "actual": true,
          "expected": true,
          "id": "change-1"
        },
        {
          "input": {
            "previous": 1,
            "expected": 2,
            "missing": 0,
            "extra": 0
          },
          "actual": false,
          "expected": false,
          "id": "change-2"
        },
        {
          "input": {
            "previous": 1,
            "expected": 1,
            "missing": 1,
            "extra": 0
          },
          "actual": false,
          "expected": false,
          "id": "change-3"
        }
      ]
    },
    "REQ-WS-000-057": {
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
        "a": "1",
        "b": "1",
        "c": "1",
        "e": "1",
        "d": "1",
        "f": "1",
        "g": "0",
        "p": "True"
      },
      "branches": {
        "passed=False": {
          "p": "False",
          "a": "0",
          "b": "0",
          "c": "0",
          "e": "0",
          "d": "0",
          "f": "0",
          "g": "0"
        },
        "passed=True": {
          "p": "True",
          "a": "1",
          "b": "1",
          "c": "0",
          "e": "2",
          "d": "2",
          "f": "3",
          "g": "0"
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
        "a": "1",
        "b": "1",
        "c": "1",
        "e": "1",
        "d": "1",
        "f": "1",
        "p": "True",
        "g": "1"
      },
      "queries": [
        "(= (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f) (= g 0) p)\n   (or (<= a 0)\n       (<= b 0)\n       (distinct a c)\n       (distinct c e)\n       (distinct b d)\n       (distinct d f)\n       (distinct g 0)\n       (not p)))",
        "(and (> a 0)\n     (> b 0)\n     (= a c)\n     (= a e)\n     (= b d)\n     (= b f)\n     (= g 0)\n     p\n     (not (or (<= a 0)\n              (<= b 0)\n              (distinct a c)\n              (distinct c e)\n              (distinct b d)\n              (distinct d f)\n              (distinct g 0)\n              (not p))))",
        "(let ((a!1 (and (> a 0) (> b 0) (= a c) (= a e) (= b d) (= b f))))\n  (and a!1\n       true\n       p\n       (or (<= a 0)\n           (<= b 0)\n           (distinct a c)\n           (distinct c e)\n           (distinct b d)\n           (distinct d f)\n           (distinct g 0)\n           (not p))\n       (not (and a!1 (= g 0) p))))"
      ],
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
          "expected": true,
          "id": "release-1"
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
          "expected": false,
          "id": "release-2"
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
          "expected": false,
          "id": "release-3"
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
          "expected": false,
          "id": "release-4"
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
          "expected": false,
          "id": "release-5"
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
          "expected": false,
          "id": "release-6"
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
          "expected": false,
          "id": "release-7"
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
          "expected": false,
          "id": "release-8"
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
          "expected": false,
          "id": "release-9"
        }
      ]
    },
    "REQ-WS-000-058": {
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
        "a": "1",
        "b": "1",
        "e": "3",
        "c": "1",
        "d": "2"
      },
      "branches": {},
      "arguments": {
        "major": "a",
        "minor": "b",
        "next_major": "c",
        "next_minor": "d",
        "state": "e"
      },
      "removed": "major >= 0",
      "counterexample": {
        "b": "2",
        "e": "1",
        "a": "-1",
        "c": "-1",
        "d": "2"
      },
      "queries": [
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (= (and (>= a 0) (>= b 0) a!4) (not a!7)))))",
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and (>= a 0) (>= b 0) a!4 (not (not a!7))))))",
        "(let ((a!1 (and (= e 0) (= a 0) (= b 0) (and (= c a) (= d (+ b 1)))))\n      (a!2 (and (or (= e 2) (= e 3)) (and (= c a) (= d (+ b 1)))))\n      (a!5 (and (>= a 0) (>= b 0) (> (+ a b) 0))))\n(let ((a!3 (or (and (= e 1) (= c a) (= d b))\n               a!2\n               (and (= e 4) (= c (+ a 1)) (= d 0))))\n      (a!6 (and (or (and (= e 2) a!5) (and (= e 3) a!5)) (= c a) (= d (+ b 1)))))\n(let ((a!4 (or a!1 (and (or (> a 0) (> b 0)) a!3)))\n      (a!7 (or (and (= e 0) (= a 0) (= b 0) (= c 0) (= d 1))\n               (and (= e 1) a!5 (= c a) (= d b))\n               a!6\n               (and (= e 4) a!5 (= c (+ a 1)) (= d 0)))))\n  (and true (>= b 0) a!4 (not a!7) (not (and (>= a 0) (>= b 0) a!4))))))"
      ],
      "assertions": [
        {
          "input": {
            "major": 0,
            "minor": 0,
            "next_major": 0,
            "next_minor": 1,
            "state": 0
          },
          "actual": true,
          "expected": true,
          "id": "version-1"
        },
        {
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 3,
            "state": 1
          },
          "actual": true,
          "expected": true,
          "id": "version-2"
        },
        {
          "input": {
            "major": 0,
            "minor": 2,
            "next_major": 0,
            "next_minor": 3,
            "state": 2
          },
          "actual": true,
          "expected": true,
          "id": "version-3"
        },
        {
          "input": {
            "major": 0,
            "minor": 4,
            "next_major": 0,
            "next_minor": 5,
            "state": 2
          },
          "actual": true,
          "expected": true,
          "id": "version-12"
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 3,
            "state": 3
          },
          "actual": true,
          "expected": true,
          "id": "version-4"
        },
        {
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 1,
            "next_minor": 0,
            "state": 2
          },
          "actual": false,
          "expected": false,
          "id": "version-5"
        },
        {
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 5,
            "state": 2
          },
          "actual": false,
          "expected": false,
          "id": "version-6"
        },
        {
          "input": {
            "major": 0,
            "minor": 3,
            "next_major": 0,
            "next_minor": 4,
            "state": 5
          },
          "actual": false,
          "expected": false,
          "id": "version-7"
        },
        {
          "input": {
            "major": 1,
            "minor": 1,
            "next_major": 2,
            "next_minor": 0,
            "state": 4
          },
          "actual": true,
          "expected": true,
          "id": "version-8"
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 3,
            "state": 4
          },
          "actual": false,
          "expected": false,
          "id": "version-9"
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 2,
            "next_minor": 1,
            "state": 4
          },
          "actual": false,
          "expected": false,
          "id": "version-10"
        },
        {
          "input": {
            "major": 1,
            "minor": 2,
            "next_major": 1,
            "next_minor": 2,
            "state": 3
          },
          "actual": false,
          "expected": false,
          "id": "version-11"
        }
      ]
    },
    "REQ-WS-000-059": {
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
        "b": "1",
        "a": "2"
      },
      "queries": [
        "(= (and (= a 1) (= b 1)) (or (distinct a 1) (distinct b 1)))",
        "(and (= a 1) (= b 1) (not (or (distinct a 1) (distinct b 1))))",
        "(and true\n     (= b 1)\n     (or (distinct a 1) (distinct b 1))\n     (not (and (= a 1) (= b 1))))"
      ],
      "assertions": [
        {
          "input": {
            "cases": 1,
            "results": 1
          },
          "actual": true,
          "expected": true,
          "id": "partition-1"
        },
        {
          "input": {
            "cases": 0,
            "results": 1
          },
          "actual": false,
          "expected": false,
          "id": "partition-2"
        },
        {
          "input": {
            "cases": 2,
            "results": 1
          },
          "actual": false,
          "expected": false,
          "id": "partition-3"
        },
        {
          "input": {
            "cases": 1,
            "results": 2
          },
          "actual": false,
          "expected": false,
          "id": "partition-4"
        }
      ]
    },
    "REQ-WS-000-060": {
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
        "a": "1",
        "b": "1",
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
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 0
          },
          "actual": true,
          "expected": true,
          "id": "executed-1"
        },
        {
          "input": {
            "expected": 2,
            "observed": 0,
            "failures": 0
          },
          "actual": false,
          "expected": false,
          "id": "executed-2"
        },
        {
          "input": {
            "expected": 2,
            "observed": 2,
            "failures": 1
          },
          "actual": false,
          "expected": false,
          "id": "executed-3"
        }
      ]
    },
    "REQ-WS-000-061": {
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
        "a": "1",
        "b": "1",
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
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 0
          },
          "actual": true,
          "expected": true,
          "id": "domain-1"
        },
        {
          "input": {
            "parameters": 8,
            "distinct": 7,
            "constants": 0
          },
          "actual": false,
          "expected": false,
          "id": "domain-2"
        },
        {
          "input": {
            "parameters": 8,
            "distinct": 8,
            "constants": 1
          },
          "actual": false,
          "expected": false,
          "id": "domain-3"
        }
      ]
    },
    "REQ-WS-000-062": {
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
          "p": "False",
          "a": "0",
          "b": "0",
          "c": "0"
        },
        "accepted=True": {
          "p": "True",
          "a": "0",
          "b": "0",
          "c": "0"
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
        "a": "1",
        "b": "1",
        "c": "1",
        "p": "True"
      },
      "queries": [
        "(= (and (> a 0) (> b 0) (> c 0) (distinct b c) p)\n   (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p)))",
        "(and (> a 0)\n     (> b 0)\n     (> c 0)\n     (distinct b c)\n     p\n     (not (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))))",
        "(let ((a!1 (and (> a 0) (> b 0) (> c 0))))\n  (and a!1\n       true\n       p\n       (or (<= a 0) (<= b 0) (<= c 0) (= b c) (not p))\n       (not (and a!1 (distinct b c) p))))"
      ],
      "assertions": [
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": true
          },
          "actual": true,
          "expected": true,
          "id": "appointed-1"
        },
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 2,
            "accepted": true
          },
          "actual": false,
          "expected": false,
          "id": "appointed-2"
        },
        {
          "input": {
            "editor": 1,
            "language": 2,
            "technical": 3,
            "accepted": false
          },
          "actual": false,
          "expected": false,
          "id": "appointed-3"
        }
      ]
    },
    "REQ-WS-000-063": {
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
        "a": "1",
        "b": "1",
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
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 0
          },
          "actual": true,
          "expected": true,
          "id": "stages-1"
        },
        {
          "input": {
            "expected": 9,
            "observed": 8,
            "wrong": 0
          },
          "actual": false,
          "expected": false,
          "id": "stages-2"
        },
        {
          "input": {
            "expected": 9,
            "observed": 9,
            "wrong": 1
          },
          "actual": false,
          "expected": false,
          "id": "stages-3"
        }
      ]
    },
    "REQ-WS-000-064": {
      "section": 17,
      "function": "authority",
      "test": "test_authority",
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
        "q": "False",
        "r": "False"
      },
      "branches": {
        "standard_first=False": {
          "p": "False",
          "q": "False",
          "r": "False"
        },
        "standard_first=True": {
          "p": "True",
          "q": "False",
          "r": "False"
        },
        "unresolved=False": {
          "q": "False",
          "p": "False",
          "r": "False"
        },
        "unresolved=True": {
          "q": "True",
          "p": "False",
          "r": "False"
        },
        "stopped=False": {
          "r": "False",
          "p": "False",
          "q": "False"
        },
        "stopped=True": {
          "r": "True",
          "p": "False",
          "q": "False"
        }
      },
      "arguments": {
        "standard_first": "p",
        "unresolved": "q",
        "stopped": "r"
      },
      "removed": "standard_first == True",
      "counterexample": {
        "q": "False",
        "r": "False",
        "p": "False"
      },
      "queries": [
        "(= (and (= p true) (or (= q false) r)) (or (not p) (and q (not r))))",
        "(let ((a!1 (not (or (not p) (and q (not r))))))\n  (and (= p true) (or (= q false) r) a!1))",
        "(let ((a!1 (not (and (= p true) (or (= q false) r)))))\n  (and true (or (= q false) r) (or (not p) (and q (not r))) a!1))"
      ],
      "assertions": [
        {
          "input": {
            "standard_first": true,
            "unresolved": true,
            "stopped": true
          },
          "actual": true,
          "expected": true,
          "id": "authority-1"
        },
        {
          "input": {
            "standard_first": false,
            "unresolved": false,
            "stopped": false
          },
          "actual": false,
          "expected": false,
          "id": "authority-2"
        },
        {
          "input": {
            "standard_first": true,
            "unresolved": true,
            "stopped": false
          },
          "actual": false,
          "expected": false,
          "id": "authority-3"
        }
      ]
    },
    "REQ-WS-000-065": {
      "section": 18,
      "function": "closure",
      "test": "test_closure",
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
        "a": "0",
        "b": "0",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "lost": "a",
        "open_count": "b",
        "invalid": "c"
      },
      "removed": "invalid == 0",
      "counterexample": {
        "a": "0",
        "b": "0",
        "c": "1"
      },
      "queries": [
        "(= (and (= a 0) (= b 0) (= c 0))\n   (or (distinct a 0) (distinct b 0) (distinct c 0)))",
        "(and (= a 0)\n     (= b 0)\n     (= c 0)\n     (not (or (distinct a 0) (distinct b 0) (distinct c 0))))",
        "(let ((a!1 (not (and (and (= a 0) (= b 0)) (= c 0)))))\n  (and (and (= a 0) (= b 0))\n       true\n       (or (distinct a 0) (distinct b 0) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "lost": 0,
            "open_count": 0,
            "invalid": 0
          },
          "actual": true,
          "expected": true,
          "id": "closure-1"
        },
        {
          "input": {
            "lost": 1,
            "open_count": 0,
            "invalid": 0
          },
          "actual": false,
          "expected": false,
          "id": "closure-2"
        },
        {
          "input": {
            "lost": 0,
            "open_count": 1,
            "invalid": 0
          },
          "actual": false,
          "expected": false,
          "id": "closure-3"
        },
        {
          "input": {
            "lost": 0,
            "open_count": 0,
            "invalid": 1
          },
          "actual": false,
          "expected": false,
          "id": "closure-4"
        }
      ]
    },
    "REQ-WS-000-066": {
      "section": 19,
      "function": "duty",
      "test": "test_duty",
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
        "p": "True",
        "q": "True",
        "r": "True"
      },
      "branches": {
        "action=False": {
          "p": "False",
          "a": "0",
          "q": "False",
          "r": "False"
        },
        "action=True": {
          "p": "True",
          "a": "0",
          "q": "False",
          "r": "False"
        },
        "reason=False": {
          "q": "False",
          "a": "0",
          "p": "False",
          "r": "False"
        },
        "reason=True": {
          "q": "True",
          "a": "0",
          "p": "False",
          "r": "False"
        },
        "results=False": {
          "r": "False",
          "a": "0",
          "p": "False",
          "q": "False"
        },
        "results=True": {
          "r": "True",
          "a": "0",
          "p": "False",
          "q": "False"
        }
      },
      "arguments": {
        "count": "a",
        "action": "p",
        "reason": "q",
        "results": "r"
      },
      "removed": "count == 1",
      "counterexample": {
        "p": "True",
        "q": "True",
        "r": "True",
        "a": "2"
      },
      "queries": [
        "(= (and (= a 1) p q r) (or (distinct a 1) (not p) (not q) (not r)))",
        "(and (= a 1) p q r (not (or (distinct a 1) (not p) (not q) (not r))))",
        "(and true\n     p\n     q\n     r\n     (or (distinct a 1) (not p) (not q) (not r))\n     (not (and (= a 1) p q r)))"
      ],
      "assertions": [
        {
          "input": {
            "count": 1,
            "action": true,
            "reason": true,
            "results": true
          },
          "actual": true,
          "expected": true,
          "id": "duty-1"
        },
        {
          "input": {
            "count": 2,
            "action": true,
            "reason": true,
            "results": true
          },
          "actual": false,
          "expected": false,
          "id": "duty-2"
        },
        {
          "input": {
            "count": 1,
            "action": false,
            "reason": true,
            "results": true
          },
          "actual": false,
          "expected": false,
          "id": "duty-3"
        },
        {
          "input": {
            "count": 1,
            "action": true,
            "reason": false,
            "results": true
          },
          "actual": false,
          "expected": false,
          "id": "duty-4"
        },
        {
          "input": {
            "count": 1,
            "action": true,
            "reason": true,
            "results": false
          },
          "actual": false,
          "expected": false,
          "id": "duty-5"
        }
      ]
    },
    "REQ-WS-000-067": {
      "section": 20,
      "function": "language",
      "test": "test_language",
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
        "a": "0",
        "b": "0",
        "c": "0"
      },
      "branches": {},
      "arguments": {
        "uncertain": "a",
        "decided": "b",
        "errors": "c"
      },
      "removed": "errors == 0",
      "counterexample": {
        "a": "0",
        "b": "0",
        "c": "1"
      },
      "queries": [
        "(= (and (>= a 0) (= a b) (= c 0)) (or (< a 0) (distinct b a) (distinct c 0)))",
        "(and (>= a 0) (= a b) (= c 0) (not (or (< a 0) (distinct b a) (distinct c 0))))",
        "(let ((a!1 (not (and (and (>= a 0) (= a b)) (= c 0)))))\n  (and (and (>= a 0) (= a b))\n       true\n       (or (< a 0) (distinct b a) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "uncertain": 0,
            "decided": 0,
            "errors": 0
          },
          "actual": true,
          "expected": true,
          "id": "language-1"
        },
        {
          "input": {
            "uncertain": 1,
            "decided": 0,
            "errors": 0
          },
          "actual": false,
          "expected": false,
          "id": "language-2"
        },
        {
          "input": {
            "uncertain": 1,
            "decided": 1,
            "errors": 1
          },
          "actual": false,
          "expected": false,
          "id": "language-3"
        }
      ]
    },
    "REQ-WS-000-068": {
      "section": 21,
      "function": "launch_plan",
      "test": "test_launch_plan",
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
        "expected": "a",
        "observed": "b",
        "differences": "c"
      },
      "removed": "differences == 0",
      "counterexample": {
        "a": "1",
        "b": "1",
        "c": "1"
      },
      "queries": [
        "(= (and (> a 0) (= a b) (= c 0)) (or (< a 1) (distinct a b) (distinct c 0)))",
        "(and (> a 0) (= a b) (= c 0) (not (or (< a 1) (distinct a b) (distinct c 0))))",
        "(let ((a!1 (not (and (and (> a 0) (= a b)) (= c 0)))))\n  (and (and (> a 0) (= a b))\n       true\n       (or (< a 1) (distinct a b) (distinct c 0))\n       a!1))"
      ],
      "assertions": [
        {
          "input": {
            "expected": 1,
            "observed": 1,
            "differences": 0
          },
          "actual": true,
          "expected": true,
          "id": "launch_plan-1"
        },
        {
          "input": {
            "expected": 0,
            "observed": 0,
            "differences": 0
          },
          "actual": false,
          "expected": false,
          "id": "launch_plan-2"
        },
        {
          "input": {
            "expected": 2,
            "observed": 1,
            "differences": 0
          },
          "actual": false,
          "expected": false,
          "id": "launch_plan-3"
        },
        {
          "input": {
            "expected": 1,
            "observed": 1,
            "differences": 1
          },
          "actual": false,
          "expected": false,
          "id": "launch_plan-4"
        }
      ]
    }
  },
  "tests": [
    "test_ws000.Rules.test_04_f01_contradictory_result",
    "test_ws000.Rules.test_04_f02_old_reference",
    "test_ws000.Rules.test_04_f03_query_substitution",
    "test_ws000.Rules.test_04_f04_caller_restriction",
    "test_ws000.Rules.test_04_f05_missing_tables",
    "test_ws000.Rules.test_04_f06_early_return",
    "test_ws000.Rules.test_04_f07_short_launch_log",
    "test_ws000.Rules.test_04_f08_placeholder_versions",
    "test_ws000.Rules.test_04_f09_wrong_branch",
    "test_ws000.Rules.test_04_r01_spaces",
    "test_ws000.Rules.test_04_r02_duplicate_keys",
    "test_ws000.Rules.test_04_r03_closed_revision",
    "test_ws000.Rules.test_04_r04_date",
    "test_ws000.Rules.test_04_r05_status",
    "test_ws000.Rules.test_04_r06_passage",
    "test_ws000.Rules.test_appointed",
    "test_ws000.Rules.test_appointments_and_closure",
    "test_ws000.Rules.test_authority",
    "test_ws000.Rules.test_change",
    "test_ws000.Rules.test_closure",
    "test_ws000.Rules.test_compatibility",
    "test_ws000.Rules.test_complete",
    "test_ws000.Rules.test_conflicting_link",
    "test_ws000.Rules.test_coverage_keys",
    "test_ws000.Rules.test_document",
    "test_ws000.Rules.test_domain",
    "test_ws000.Rules.test_duty",
    "test_ws000.Rules.test_evidence",
    "test_ws000.Rules.test_executed",
    "test_ws000.Rules.test_f01_priority",
    "test_ws000.Rules.test_f02_only",
    "test_ws000.Rules.test_f03_dictionary",
    "test_ws000.Rules.test_f04_indirect_link",
    "test_ws000.Rules.test_f05_effect",
    "test_ws000.Rules.test_f06_duplicate_input",
    "test_ws000.Rules.test_f07_lost_example",
    "test_ws000.Rules.test_f08_one_test",
    "test_ws000.Rules.test_f09_wrong_binary",
    "test_ws000.Rules.test_f10_restricted_domain",
    "test_ws000.Rules.test_f11_missing_versions",
    "test_ws000.Rules.test_f12_removed_test",
    "test_ws000.Rules.test_history",
    "test_ws000.Rules.test_identifier",
    "test_ws000.Rules.test_inspect",
    "test_ws000.Rules.test_instruction",
    "test_ws000.Rules.test_language",
    "test_ws000.Rules.test_launch_plan",
    "test_ws000.Rules.test_matching",
    "test_ws000.Rules.test_no_detached_finalisation",
    "test_ws000.Rules.test_obligation",
    "test_ws000.Rules.test_owner_policy",
    "test_ws000.Rules.test_partition",
    "test_ws000.Rules.test_permission",
    "test_ws000.Rules.test_proof",
    "test_ws000.Rules.test_r1_history",
    "test_ws000.Rules.test_r2_pending_duty",
    "test_ws000.Rules.test_r3_pending_content",
    "test_ws000.Rules.test_r4_criterion_bytes",
    "test_ws000.Rules.test_reference_pair",
    "test_ws000.Rules.test_release",
    "test_ws000.Rules.test_release_priority",
    "test_ws000.Rules.test_review_files",
    "test_ws000.Rules.test_review_inputs",
    "test_ws000.Rules.test_section_move",
    "test_ws000.Rules.test_sign",
    "test_ws000.Rules.test_stages",
    "test_ws000.Rules.test_stale_decision",
    "test_ws000.Rules.test_uncontrolled_bold",
    "test_ws000.Rules.test_version",
    "test_ws000.Rules.test_version_state",
    "test_ws000.Rules.test_writing",
    "test_ws000.Rules.test_wrong_test_owner"
  ],
  "regressions": 72,
  "run": "572d1c3276484215a7f27f459834acf5",
  "transitions": [
    {
      "flags": [
        "none",
        false,
        false,
        false
      ],
      "state": 0
    },
    {
      "flags": [
        "none",
        false,
        false,
        true
      ],
      "state": 0
    },
    {
      "flags": [
        "none",
        false,
        true,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "none",
        false,
        true,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "none",
        true,
        false,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "none",
        true,
        false,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "none",
        true,
        true,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "none",
        true,
        true,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "open",
        false,
        false,
        false
      ],
      "state": 2
    },
    {
      "flags": [
        "open",
        false,
        false,
        true
      ],
      "state": 2
    },
    {
      "flags": [
        "open",
        false,
        true,
        false
      ],
      "state": 3
    },
    {
      "flags": [
        "open",
        false,
        true,
        true
      ],
      "state": 4
    },
    {
      "flags": [
        "open",
        true,
        false,
        false
      ],
      "state": 1
    },
    {
      "flags": [
        "open",
        true,
        false,
        true
      ],
      "state": 1
    },
    {
      "flags": [
        "open",
        true,
        true,
        false
      ],
      "state": 1
    },
    {
      "flags": [
        "open",
        true,
        true,
        true
      ],
      "state": 1
    },
    {
      "flags": [
        "released",
        false,
        false,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "released",
        false,
        false,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "released",
        false,
        true,
        false
      ],
      "state": 3
    },
    {
      "flags": [
        "released",
        false,
        true,
        true
      ],
      "state": 4
    },
    {
      "flags": [
        "released",
        true,
        false,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "released",
        true,
        false,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "released",
        true,
        true,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "released",
        true,
        true,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "abandoned",
        false,
        false,
        false
      ],
      "state": 2
    },
    {
      "flags": [
        "abandoned",
        false,
        false,
        true
      ],
      "state": 2
    },
    {
      "flags": [
        "abandoned",
        false,
        true,
        false
      ],
      "state": 3
    },
    {
      "flags": [
        "abandoned",
        false,
        true,
        true
      ],
      "state": 4
    },
    {
      "flags": [
        "abandoned",
        true,
        false,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "abandoned",
        true,
        false,
        true
      ],
      "state": 5
    },
    {
      "flags": [
        "abandoned",
        true,
        true,
        false
      ],
      "state": 5
    },
    {
      "flags": [
        "abandoned",
        true,
        true,
        true
      ],
      "state": 5
    }
  ],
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
  "cases": [
    {
      "flags": [
        false,
        false,
        false
      ],
      "result": 4,
      "outcome": [
        null,
        true,
        [
          "eligibility",
          4
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        false,
        false,
        true
      ],
      "result": 3,
      "outcome": [
        3,
        false,
        [
          "eligibility",
          3
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        false,
        true,
        false
      ],
      "result": 2,
      "outcome": [
        2,
        false,
        [
          "eligibility",
          2
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        false,
        true,
        true
      ],
      "result": 2,
      "outcome": [
        2,
        false,
        [
          "eligibility",
          2
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        true,
        false,
        false
      ],
      "result": 1,
      "outcome": [
        1,
        false,
        [
          "eligibility",
          1
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        true,
        false,
        true
      ],
      "result": 1,
      "outcome": [
        1,
        false,
        [
          "eligibility",
          1
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        true,
        true,
        false
      ],
      "result": 1,
      "outcome": [
        1,
        false,
        [
          "eligibility",
          1
        ],
        "source unchanged"
      ]
    },
    {
      "flags": [
        true,
        true,
        true
      ],
      "result": 1,
      "outcome": [
        1,
        false,
        [
          "eligibility",
          1
        ],
        "source unchanged"
      ]
    }
  ]
}
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/compile.log

`a877d11ea6fbbef1163704d19a1853002550d90ffded63b5d49c756fffc8f3ea`

~~~~~~~~
[100%] Built target warspite
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/configure.log

`bc08a56f38f154e72b164c61631ac6b25c3158bd8f2f5ebb8e31da07c8bbbc71`

~~~~~~~~
-- Configuring done (0.0s)
-- Generating done (0.0s)
-- Build files have been written to: /home/jon/Documents/Code/JNUKAi/Warspite/build
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/conformance.log

`18c6d07baa4f1e99920d47a7c91b6e2d59ec185165f1c55ac3dd2270b805e7c0`

~~~~~~~~
test_04_f01_contradictory_result (test_ws000.Rules.test_04_f01_contradictory_result)
REQ-WS-000-051 ... ok
test_04_f02_old_reference (test_ws000.Rules.test_04_f02_old_reference)
REQ-WS-000-056 ... ok
test_04_f03_query_substitution (test_ws000.Rules.test_04_f03_query_substitution)
REQ-WS-000-055 ... ok
test_04_f04_caller_restriction (test_ws000.Rules.test_04_f04_caller_restriction)
REQ-WS-000-061 ... ok
test_04_f05_missing_tables (test_ws000.Rules.test_04_f05_missing_tables)
REQ-WS-000-055 ... ok
test_04_f06_early_return (test_ws000.Rules.test_04_f06_early_return)
REQ-WS-000-060 ... ok
test_04_f07_short_launch_log (test_ws000.Rules.test_04_f07_short_launch_log)
REQ-WS-000-068 ... ok
test_04_f08_placeholder_versions (test_ws000.Rules.test_04_f08_placeholder_versions)
REQ-WS-000-054 ... ok
test_04_f09_wrong_branch (test_ws000.Rules.test_04_f09_wrong_branch)
REQ-WS-000-058 ... ok
test_04_r01_spaces (test_ws000.Rules.test_04_r01_spaces)
REQ-WS-000-053 ... ok
test_04_r02_duplicate_keys (test_ws000.Rules.test_04_r02_duplicate_keys)
REQ-WS-000-057 ... ok
test_04_r03_closed_revision (test_ws000.Rules.test_04_r03_closed_revision)
REQ-WS-000-058 ... ok
test_04_r04_date (test_ws000.Rules.test_04_r04_date)
REQ-WS-000-062 ... ok
test_04_r05_status (test_ws000.Rules.test_04_r05_status)
REQ-WS-000-065 ... ok
test_04_r06_passage (test_ws000.Rules.test_04_r06_passage)
REQ-WS-000-067 ... ok
test_appointed (test_ws000.Rules.test_appointed)
REQ-WS-000-062 ... ok
test_appointments_and_closure (test_ws000.Rules.test_appointments_and_closure)
REQ-WS-000-062 ... ok
test_authority (test_ws000.Rules.test_authority)
REQ-WS-000-064 ... ok
test_change (test_ws000.Rules.test_change)
REQ-WS-000-056 ... ok
test_closure (test_ws000.Rules.test_closure)
REQ-WS-000-065 ... ok
test_compatibility (test_ws000.Rules.test_compatibility)
REQ-WS-000-056 ... ok
test_complete (test_ws000.Rules.test_complete)
REQ-WS-000-051 ... ok
test_conflicting_link (test_ws000.Rules.test_conflicting_link)
REQ-WS-000-053 ... ok
test_coverage_keys (test_ws000.Rules.test_coverage_keys)
REQ-WS-000-051 ... ok
test_document (test_ws000.Rules.test_document)
REQ-WS-000-048 ... ok
test_domain (test_ws000.Rules.test_domain)
REQ-WS-000-061 ... ok
test_duty (test_ws000.Rules.test_duty)
REQ-WS-000-066 ... ok
test_evidence (test_ws000.Rules.test_evidence)
REQ-WS-000-054 ... ok
test_executed (test_ws000.Rules.test_executed)
REQ-WS-000-060 ... ok
test_f01_priority (test_ws000.Rules.test_f01_priority)
REQ-WS-000-064 ... ok
test_f02_only (test_ws000.Rules.test_f02_only)
REQ-WS-000-052 ... ok
test_f03_dictionary (test_ws000.Rules.test_f03_dictionary)
REQ-WS-000-052 ... ok
test_f04_indirect_link (test_ws000.Rules.test_f04_indirect_link)
REQ-WS-000-053 ... ok
test_f05_effect (test_ws000.Rules.test_f05_effect)
REQ-WS-000-056 ... ok
test_f06_duplicate_input (test_ws000.Rules.test_f06_duplicate_input)
REQ-WS-000-060 ... ok
test_f07_lost_example (test_ws000.Rules.test_f07_lost_example)
REQ-WS-000-055 ... ok
test_f08_one_test (test_ws000.Rules.test_f08_one_test)
REQ-WS-000-063 ... ok
test_f09_wrong_binary (test_ws000.Rules.test_f09_wrong_binary)
REQ-WS-000-063 ... ok
test_f10_restricted_domain (test_ws000.Rules.test_f10_restricted_domain)
REQ-WS-000-061 ... ok
test_f11_missing_versions (test_ws000.Rules.test_f11_missing_versions)
REQ-WS-000-054 ... ok
test_f12_removed_test (test_ws000.Rules.test_f12_removed_test)
REQ-WS-000-060 ... ok
test_history (test_ws000.Rules.test_history)
REQ-WS-000-056 ... ok
test_identifier (test_ws000.Rules.test_identifier)
REQ-WS-000-049 ... ok
test_inspect (test_ws000.Rules.test_inspect)
REQ-WS-000-052 ... ok
test_instruction (test_ws000.Rules.test_instruction)
REQ-WS-000-052 ... ok
test_language (test_ws000.Rules.test_language)
REQ-WS-000-067 ... ok
test_launch_plan (test_ws000.Rules.test_launch_plan)
REQ-WS-000-068 ... ok
test_matching (test_ws000.Rules.test_matching)
REQ-WS-000-053 ... ok
test_no_detached_finalisation (test_ws000.Rules.test_no_detached_finalisation)
REQ-WS-000-063 ... ok
test_obligation (test_ws000.Rules.test_obligation)
REQ-WS-000-050 ... ok
test_owner_policy (test_ws000.Rules.test_owner_policy)
REQ-WS-000-049 ... ok
test_partition (test_ws000.Rules.test_partition)
REQ-WS-000-059 ... ok
test_permission (test_ws000.Rules.test_permission)
REQ-WS-000-057 ... ok
test_proof (test_ws000.Rules.test_proof)
REQ-WS-000-055 ... ok
test_r1_history (test_ws000.Rules.test_r1_history)
REQ-WS-000-065 ... ok
test_r2_pending_duty (test_ws000.Rules.test_r2_pending_duty)
REQ-WS-000-066 ... ok
test_r3_pending_content (test_ws000.Rules.test_r3_pending_content)
REQ-WS-000-051 ... ok
test_r4_criterion_bytes (test_ws000.Rules.test_r4_criterion_bytes)
REQ-WS-000-053 ... ok
test_reference_pair (test_ws000.Rules.test_reference_pair)
REQ-WS-000-053 ... ok
test_release (test_ws000.Rules.test_release)
REQ-WS-000-057 ... ok
test_release_priority (test_ws000.Rules.test_release_priority)
REQ-WS-000-059 ... ok
test_review_files (test_ws000.Rules.test_review_files)
REQ-WS-000-057 ... ok
test_review_inputs (test_ws000.Rules.test_review_inputs)
REQ-WS-000-057 ... ok
test_section_move (test_ws000.Rules.test_section_move)
REQ-WS-000-049 ... ok
test_sign (test_ws000.Rules.test_sign)
REQ-WS-000-050 ... ok
test_stages (test_ws000.Rules.test_stages)
REQ-WS-000-063 ... ok
test_stale_decision (test_ws000.Rules.test_stale_decision)
REQ-WS-000-057 ... ok
test_uncontrolled_bold (test_ws000.Rules.test_uncontrolled_bold)
REQ-WS-000-050 ... ok
test_version (test_ws000.Rules.test_version)
REQ-WS-000-058 ... ok
test_version_state (test_ws000.Rules.test_version_state)
REQ-WS-000-058 ... ok
test_writing (test_ws000.Rules.test_writing)
REQ-WS-000-052 ... ok
test_wrong_test_owner (test_ws000.Rules.test_wrong_test_owner)
REQ-WS-000-054 ... ok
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
Ran 82 tests in 2.178s

OK
WS-EXEC {"tests": ["test_ws000.Rules.test_04_f01_contradictory_result", "test_ws000.Rules.test_04_f02_old_reference", "test_ws000.Rules.test_04_f03_query_substitution", "test_ws000.Rules.test_04_f04_caller_restriction", "test_ws000.Rules.test_04_f05_missing_tables", "test_ws000.Rules.test_04_f06_early_return", "test_ws000.Rules.test_04_f07_short_launch_log", "test_ws000.Rules.test_04_f08_placeholder_versions", "test_ws000.Rules.test_04_f09_wrong_branch", "test_ws000.Rules.test_04_r01_spaces", "test_ws000.Rules.test_04_r02_duplicate_keys", "test_ws000.Rules.test_04_r03_closed_revision", "test_ws000.Rules.test_04_r04_date", "test_ws000.Rules.test_04_r05_status", "test_ws000.Rules.test_04_r06_passage", "test_ws000.Rules.test_appointed", "test_ws000.Rules.test_appointments_and_closure", "test_ws000.Rules.test_authority", "test_ws000.Rules.test_change", "test_ws000.Rules.test_closure", "test_ws000.Rules.test_compatibility", "test_ws000.Rules.test_complete", "test_ws000.Rules.test_conflicting_link", "test_ws000.Rules.test_coverage_keys", "test_ws000.Rules.test_document", "test_ws000.Rules.test_domain", "test_ws000.Rules.test_duty", "test_ws000.Rules.test_evidence", "test_ws000.Rules.test_executed", "test_ws000.Rules.test_f01_priority", "test_ws000.Rules.test_f02_only", "test_ws000.Rules.test_f03_dictionary", "test_ws000.Rules.test_f04_indirect_link", "test_ws000.Rules.test_f05_effect", "test_ws000.Rules.test_f06_duplicate_input", "test_ws000.Rules.test_f07_lost_example", "test_ws000.Rules.test_f08_one_test", "test_ws000.Rules.test_f09_wrong_binary", "test_ws000.Rules.test_f10_restricted_domain", "test_ws000.Rules.test_f11_missing_versions", "test_ws000.Rules.test_f12_removed_test", "test_ws000.Rules.test_history", "test_ws000.Rules.test_identifier", "test_ws000.Rules.test_inspect", "test_ws000.Rules.test_instruction", "test_ws000.Rules.test_language", "test_ws000.Rules.test_launch_plan", "test_ws000.Rules.test_matching", "test_ws000.Rules.test_no_detached_finalisation", "test_ws000.Rules.test_obligation", "test_ws000.Rules.test_owner_policy", "test_ws000.Rules.test_partition", "test_ws000.Rules.test_permission", "test_ws000.Rules.test_proof", "test_ws000.Rules.test_r1_history", "test_ws000.Rules.test_r2_pending_duty", "test_ws000.Rules.test_r3_pending_content", "test_ws000.Rules.test_r4_criterion_bytes", "test_ws000.Rules.test_reference_pair", "test_ws000.Rules.test_release", "test_ws000.Rules.test_release_priority", "test_ws000.Rules.test_review_files", "test_ws000.Rules.test_review_inputs", "test_ws000.Rules.test_section_move", "test_ws000.Rules.test_sign", "test_ws000.Rules.test_stages", "test_ws000.Rules.test_stale_decision", "test_ws000.Rules.test_uncontrolled_bold", "test_ws000.Rules.test_version", "test_ws000.Rules.test_version_state", "test_ws000.Rules.test_writing", "test_ws000.Rules.test_wrong_test_owner", "test_warspite.Tests.test_depth_boundary", "test_warspite.Tests.test_grammar", "test_warspite.Tests.test_interface", "test_warspite.Tests.test_module", "test_warspite.Tests.test_rejections", "test_warspite.Tests.test_source_limits", "test_foundations.Foundations.test_authority", "test_foundations.Foundations.test_budget", "test_foundations.Foundations.test_repeatability", "test_foundations.Foundations.test_storage"], "launches": [{"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 1, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 2, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 3, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 4, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 5, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_depth_boundary", "position": 6, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_grammar", "position": 7, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_grammar", "position": 8, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_grammar", "position": 9, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 10, "status": 2}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 11, "status": 2}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 12, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 13, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 14, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_interface", "position": 15, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_module", "position": 16, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 17, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 18, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 19, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 20, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 21, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 22, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 23, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 24, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 25, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_rejections", "position": 26, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_source_limits", "position": 27, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_source_limits", "position": 28, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_source_limits", "position": 29, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_source_limits", "position": 30, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_warspite.Tests.test_source_limits", "position": 31, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 32, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 33, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 34, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 35, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 36, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_authority", "position": 37, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_budget", "position": 38, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_repeatability", "position": 39, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_repeatability", "position": 40, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_repeatability", "position": 41, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/warspite", "digest": "4f436b69aa8498c5adb0d054cef1a614a5e18c9a0eaa9909e6c15a24601157f4", "test": "test_foundations.Foundations.test_storage", "position": 42, "status": 0}]}
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/instrument.log

`0eb02f42e2130c162551d71e3b010636948b20e5aeedf26462ccb922005c3593`

~~~~~~~~
-- Configuring done (0.0s)
-- Generating done (0.0s)
-- Build files have been written to: /home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/rebuild.log

`c9f9b2d452f8c5257efeae26a4b92a7516423b061096d8fc34d728befc13cd37`

~~~~~~~~
[ 50%] Building CXX object CMakeFiles/warspite.dir/src/compiler/main.cpp.o
[100%] Linking CXX executable warspite
[100%] Built target warspite
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/regression.log

`84448bf7f20e71505670e9dddc96e37a5b7be724428b32587b008f4bfc778007`

~~~~~~~~
test_draft_cannot_claim_release (verification.test_standard.EvidenceTests.test_draft_cannot_claim_release) ... ok
test_duplicate_drafting_id (verification.test_standard.EvidenceTests.test_duplicate_drafting_id) ... ok
test_invalid_reference (verification.test_standard.EvidenceTests.test_invalid_reference) ... ok
test_missing_decision_proof (verification.test_standard.EvidenceTests.test_missing_decision_proof) ... ok
test_requirement_wording (verification.test_standard.EvidenceTests.test_requirement_wording) ... ok
test_uncovered_clause (verification.test_standard.EvidenceTests.test_uncovered_clause) ... ok
test_untraced_header (verification.test_standard.EvidenceTests.test_untraced_header) ... ok

----------------------------------------------------------------------
Ran 7 tests in 0.350s

OK
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/sanitised.log

`e97fe1f29abdcd297d2964cb6dcab8bf3155d30aff5058d46ddf7399d5905976`

~~~~~~~~
test_04_f01_contradictory_result (test_ws000.Rules.test_04_f01_contradictory_result)
REQ-WS-000-051 ... ok
test_04_f02_old_reference (test_ws000.Rules.test_04_f02_old_reference)
REQ-WS-000-056 ... ok
test_04_f03_query_substitution (test_ws000.Rules.test_04_f03_query_substitution)
REQ-WS-000-055 ... ok
test_04_f04_caller_restriction (test_ws000.Rules.test_04_f04_caller_restriction)
REQ-WS-000-061 ... ok
test_04_f05_missing_tables (test_ws000.Rules.test_04_f05_missing_tables)
REQ-WS-000-055 ... ok
test_04_f06_early_return (test_ws000.Rules.test_04_f06_early_return)
REQ-WS-000-060 ... ok
test_04_f07_short_launch_log (test_ws000.Rules.test_04_f07_short_launch_log)
REQ-WS-000-068 ... ok
test_04_f08_placeholder_versions (test_ws000.Rules.test_04_f08_placeholder_versions)
REQ-WS-000-054 ... ok
test_04_f09_wrong_branch (test_ws000.Rules.test_04_f09_wrong_branch)
REQ-WS-000-058 ... ok
test_04_r01_spaces (test_ws000.Rules.test_04_r01_spaces)
REQ-WS-000-053 ... ok
test_04_r02_duplicate_keys (test_ws000.Rules.test_04_r02_duplicate_keys)
REQ-WS-000-057 ... ok
test_04_r03_closed_revision (test_ws000.Rules.test_04_r03_closed_revision)
REQ-WS-000-058 ... ok
test_04_r04_date (test_ws000.Rules.test_04_r04_date)
REQ-WS-000-062 ... ok
test_04_r05_status (test_ws000.Rules.test_04_r05_status)
REQ-WS-000-065 ... ok
test_04_r06_passage (test_ws000.Rules.test_04_r06_passage)
REQ-WS-000-067 ... ok
test_appointed (test_ws000.Rules.test_appointed)
REQ-WS-000-062 ... ok
test_appointments_and_closure (test_ws000.Rules.test_appointments_and_closure)
REQ-WS-000-062 ... ok
test_authority (test_ws000.Rules.test_authority)
REQ-WS-000-064 ... ok
test_change (test_ws000.Rules.test_change)
REQ-WS-000-056 ... ok
test_closure (test_ws000.Rules.test_closure)
REQ-WS-000-065 ... ok
test_compatibility (test_ws000.Rules.test_compatibility)
REQ-WS-000-056 ... ok
test_complete (test_ws000.Rules.test_complete)
REQ-WS-000-051 ... ok
test_conflicting_link (test_ws000.Rules.test_conflicting_link)
REQ-WS-000-053 ... ok
test_coverage_keys (test_ws000.Rules.test_coverage_keys)
REQ-WS-000-051 ... ok
test_document (test_ws000.Rules.test_document)
REQ-WS-000-048 ... ok
test_domain (test_ws000.Rules.test_domain)
REQ-WS-000-061 ... ok
test_duty (test_ws000.Rules.test_duty)
REQ-WS-000-066 ... ok
test_evidence (test_ws000.Rules.test_evidence)
REQ-WS-000-054 ... ok
test_executed (test_ws000.Rules.test_executed)
REQ-WS-000-060 ... ok
test_f01_priority (test_ws000.Rules.test_f01_priority)
REQ-WS-000-064 ... ok
test_f02_only (test_ws000.Rules.test_f02_only)
REQ-WS-000-052 ... ok
test_f03_dictionary (test_ws000.Rules.test_f03_dictionary)
REQ-WS-000-052 ... ok
test_f04_indirect_link (test_ws000.Rules.test_f04_indirect_link)
REQ-WS-000-053 ... ok
test_f05_effect (test_ws000.Rules.test_f05_effect)
REQ-WS-000-056 ... ok
test_f06_duplicate_input (test_ws000.Rules.test_f06_duplicate_input)
REQ-WS-000-060 ... ok
test_f07_lost_example (test_ws000.Rules.test_f07_lost_example)
REQ-WS-000-055 ... ok
test_f08_one_test (test_ws000.Rules.test_f08_one_test)
REQ-WS-000-063 ... ok
test_f09_wrong_binary (test_ws000.Rules.test_f09_wrong_binary)
REQ-WS-000-063 ... ok
test_f10_restricted_domain (test_ws000.Rules.test_f10_restricted_domain)
REQ-WS-000-061 ... ok
test_f11_missing_versions (test_ws000.Rules.test_f11_missing_versions)
REQ-WS-000-054 ... ok
test_f12_removed_test (test_ws000.Rules.test_f12_removed_test)
REQ-WS-000-060 ... ok
test_history (test_ws000.Rules.test_history)
REQ-WS-000-056 ... ok
test_identifier (test_ws000.Rules.test_identifier)
REQ-WS-000-049 ... ok
test_inspect (test_ws000.Rules.test_inspect)
REQ-WS-000-052 ... ok
test_instruction (test_ws000.Rules.test_instruction)
REQ-WS-000-052 ... ok
test_language (test_ws000.Rules.test_language)
REQ-WS-000-067 ... ok
test_launch_plan (test_ws000.Rules.test_launch_plan)
REQ-WS-000-068 ... ok
test_matching (test_ws000.Rules.test_matching)
REQ-WS-000-053 ... ok
test_no_detached_finalisation (test_ws000.Rules.test_no_detached_finalisation)
REQ-WS-000-063 ... ok
test_obligation (test_ws000.Rules.test_obligation)
REQ-WS-000-050 ... ok
test_owner_policy (test_ws000.Rules.test_owner_policy)
REQ-WS-000-049 ... ok
test_partition (test_ws000.Rules.test_partition)
REQ-WS-000-059 ... ok
test_permission (test_ws000.Rules.test_permission)
REQ-WS-000-057 ... ok
test_proof (test_ws000.Rules.test_proof)
REQ-WS-000-055 ... ok
test_r1_history (test_ws000.Rules.test_r1_history)
REQ-WS-000-065 ... ok
test_r2_pending_duty (test_ws000.Rules.test_r2_pending_duty)
REQ-WS-000-066 ... ok
test_r3_pending_content (test_ws000.Rules.test_r3_pending_content)
REQ-WS-000-051 ... ok
test_r4_criterion_bytes (test_ws000.Rules.test_r4_criterion_bytes)
REQ-WS-000-053 ... ok
test_reference_pair (test_ws000.Rules.test_reference_pair)
REQ-WS-000-053 ... ok
test_release (test_ws000.Rules.test_release)
REQ-WS-000-057 ... ok
test_release_priority (test_ws000.Rules.test_release_priority)
REQ-WS-000-059 ... ok
test_review_files (test_ws000.Rules.test_review_files)
REQ-WS-000-057 ... ok
test_review_inputs (test_ws000.Rules.test_review_inputs)
REQ-WS-000-057 ... ok
test_section_move (test_ws000.Rules.test_section_move)
REQ-WS-000-049 ... ok
test_sign (test_ws000.Rules.test_sign)
REQ-WS-000-050 ... ok
test_stages (test_ws000.Rules.test_stages)
REQ-WS-000-063 ... ok
test_stale_decision (test_ws000.Rules.test_stale_decision)
REQ-WS-000-057 ... ok
test_uncontrolled_bold (test_ws000.Rules.test_uncontrolled_bold)
REQ-WS-000-050 ... ok
test_version (test_ws000.Rules.test_version)
REQ-WS-000-058 ... ok
test_version_state (test_ws000.Rules.test_version_state)
REQ-WS-000-058 ... ok
test_writing (test_ws000.Rules.test_writing)
REQ-WS-000-052 ... ok
test_wrong_test_owner (test_ws000.Rules.test_wrong_test_owner)
REQ-WS-000-054 ... ok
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
Ran 82 tests in 2.234s

OK
WS-EXEC {"tests": ["test_ws000.Rules.test_04_f01_contradictory_result", "test_ws000.Rules.test_04_f02_old_reference", "test_ws000.Rules.test_04_f03_query_substitution", "test_ws000.Rules.test_04_f04_caller_restriction", "test_ws000.Rules.test_04_f05_missing_tables", "test_ws000.Rules.test_04_f06_early_return", "test_ws000.Rules.test_04_f07_short_launch_log", "test_ws000.Rules.test_04_f08_placeholder_versions", "test_ws000.Rules.test_04_f09_wrong_branch", "test_ws000.Rules.test_04_r01_spaces", "test_ws000.Rules.test_04_r02_duplicate_keys", "test_ws000.Rules.test_04_r03_closed_revision", "test_ws000.Rules.test_04_r04_date", "test_ws000.Rules.test_04_r05_status", "test_ws000.Rules.test_04_r06_passage", "test_ws000.Rules.test_appointed", "test_ws000.Rules.test_appointments_and_closure", "test_ws000.Rules.test_authority", "test_ws000.Rules.test_change", "test_ws000.Rules.test_closure", "test_ws000.Rules.test_compatibility", "test_ws000.Rules.test_complete", "test_ws000.Rules.test_conflicting_link", "test_ws000.Rules.test_coverage_keys", "test_ws000.Rules.test_document", "test_ws000.Rules.test_domain", "test_ws000.Rules.test_duty", "test_ws000.Rules.test_evidence", "test_ws000.Rules.test_executed", "test_ws000.Rules.test_f01_priority", "test_ws000.Rules.test_f02_only", "test_ws000.Rules.test_f03_dictionary", "test_ws000.Rules.test_f04_indirect_link", "test_ws000.Rules.test_f05_effect", "test_ws000.Rules.test_f06_duplicate_input", "test_ws000.Rules.test_f07_lost_example", "test_ws000.Rules.test_f08_one_test", "test_ws000.Rules.test_f09_wrong_binary", "test_ws000.Rules.test_f10_restricted_domain", "test_ws000.Rules.test_f11_missing_versions", "test_ws000.Rules.test_f12_removed_test", "test_ws000.Rules.test_history", "test_ws000.Rules.test_identifier", "test_ws000.Rules.test_inspect", "test_ws000.Rules.test_instruction", "test_ws000.Rules.test_language", "test_ws000.Rules.test_launch_plan", "test_ws000.Rules.test_matching", "test_ws000.Rules.test_no_detached_finalisation", "test_ws000.Rules.test_obligation", "test_ws000.Rules.test_owner_policy", "test_ws000.Rules.test_partition", "test_ws000.Rules.test_permission", "test_ws000.Rules.test_proof", "test_ws000.Rules.test_r1_history", "test_ws000.Rules.test_r2_pending_duty", "test_ws000.Rules.test_r3_pending_content", "test_ws000.Rules.test_r4_criterion_bytes", "test_ws000.Rules.test_reference_pair", "test_ws000.Rules.test_release", "test_ws000.Rules.test_release_priority", "test_ws000.Rules.test_review_files", "test_ws000.Rules.test_review_inputs", "test_ws000.Rules.test_section_move", "test_ws000.Rules.test_sign", "test_ws000.Rules.test_stages", "test_ws000.Rules.test_stale_decision", "test_ws000.Rules.test_uncontrolled_bold", "test_ws000.Rules.test_version", "test_ws000.Rules.test_version_state", "test_ws000.Rules.test_writing", "test_ws000.Rules.test_wrong_test_owner", "test_warspite.Tests.test_depth_boundary", "test_warspite.Tests.test_grammar", "test_warspite.Tests.test_interface", "test_warspite.Tests.test_module", "test_warspite.Tests.test_rejections", "test_warspite.Tests.test_source_limits", "test_foundations.Foundations.test_authority", "test_foundations.Foundations.test_budget", "test_foundations.Foundations.test_repeatability", "test_foundations.Foundations.test_storage"], "launches": [{"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 1, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 2, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 3, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 4, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 5, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_depth_boundary", "position": 6, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_grammar", "position": 7, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_grammar", "position": 8, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_grammar", "position": 9, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 10, "status": 2}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 11, "status": 2}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 12, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 13, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 14, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_interface", "position": 15, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_module", "position": 16, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 17, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 18, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 19, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 20, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 21, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 22, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 23, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 24, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 25, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_rejections", "position": 26, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_source_limits", "position": 27, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_source_limits", "position": 28, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_source_limits", "position": 29, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_source_limits", "position": 30, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_warspite.Tests.test_source_limits", "position": 31, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 32, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 33, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 34, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 35, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 36, "status": 1}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_authority", "position": 37, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_budget", "position": 38, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_repeatability", "position": 39, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_repeatability", "position": 40, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_repeatability", "position": 41, "status": 0}, {"path": "/home/jon/Documents/Code/JNUKAi/Warspite/build/sanitised/warspite", "digest": "60e74ececc44fd7127429737edb51456596a7294c7b49b2b40a1b245c5919af6", "test": "test_foundations.Foundations.test_storage", "position": 42, "status": 0}]}
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/standard.log

`9f8f244b0f446bf3397e7f7fdd2f54989dd92b7ed944c921e692eef199fb1bba`

~~~~~~~~
[PASS] Standard references and inventory checked, 82 linked tests
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/ste100.log

`03ab6bffb3c0d076be1d34a00f7ded0e491a9d64786d39ab005238bfe3bc2065`

~~~~~~~~
ASD-STE100 check passed (7 files, 791 sentences checked).
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/symbols.log

`e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`

~~~~~~~~
~~~~~~~~

## build/verification/runs/572d1c3276484215a7f27f459834acf5/sysml-verify.log

`5e1bcfc759332dfb81e63848588f3428152eab5abf328c4a3e667da1a5780a16`

~~~~~~~~
[PASS] toolchain.lock verified (3 tools pinned)
[PASS] SysML v2 validation passed via syster (5 files, 0 component model dir(s))
[PASS] @NormativeRef and traceability verified (35 requirements, 100% cited)
[PASS] Zero orphan implementation code verified (2 files checked, 76 symbols traced)
[PASS] SMT verification/smt/authority.py (0.081 s)
[PASS] SMT verification/smt/budget.py (0.09 s)
[PASS] SMT verification/smt/determinism.py (0.09 s)
[PASS] SMT verification/smt/integer_range.py (0.091 s)
[PASS] SMT verification/smt/memory.py (0.086 s)
[PASS] SMT verification/smt/ws000.py (4.484 s)

Traceability Summary: 35 total | verified: 26 | audited_tcb: 0 | runtime: 9 | planned: 0 ()
Traceability Matrix (Requirement -> Standard & Clause -> Component -> Formal Proof -> Runtime Test):
  [verified:Phase 1] REQ-WS-000-048 -> WS-000 (1) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-049 -> WS-000 (2) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-050 -> WS-000 (3) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-051 -> WS-000 (4) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-052 -> WS-000 (5) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-053 -> WS-000 (6) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-054 -> WS-000 (7) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-055 -> WS-000 (8) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-056 -> WS-000 (9) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-057 -> WS-000 (10) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-058 -> WS-000 (11) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-059 -> WS-000 (12) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-060 -> WS-000 (13) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-061 -> WS-000 (14) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-062 -> WS-000 (15) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-063 -> WS-000 (16) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-064 -> WS-000 (17) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-065 -> WS-000 (18) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-066 -> WS-000 (19) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-067 -> WS-000 (20) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
  [verified:Phase 1] REQ-WS-000-068 -> WS-000 (21) -> verification/ws000.py -> [verification/smt/ws000.py] -> test_ws000.py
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

## build/verification/runs/572d1c3276484215a7f27f459834acf5/assertions.jsonl

`cd2924a854b307143fa17d483c21ba10c2ab6a02fc825ef5b758c47970bd6487`

~~~~~~~~
{"key": "REQ-WS-000-062", "test": "test_appointed", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"editor": 1, "language": 2, "technical": 3, "accepted": true}, "actual": true, "expected": true}
{"key": "REQ-WS-000-062", "test": "test_appointed", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"editor": 1, "language": 2, "technical": 2, "accepted": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-062", "test": "test_appointed", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"editor": 1, "language": 2, "technical": 3, "accepted": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-064", "test": "test_authority", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"standard_first": true, "unresolved": true, "stopped": true}, "actual": true, "expected": true}
{"key": "REQ-WS-000-064", "test": "test_authority", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"standard_first": false, "unresolved": false, "stopped": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-064", "test": "test_authority", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"standard_first": true, "unresolved": true, "stopped": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-056", "test": "test_change", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"previous": 1, "expected": 1, "missing": 0, "extra": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-056", "test": "test_change", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"previous": 1, "expected": 2, "missing": 0, "extra": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-056", "test": "test_change", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"previous": 1, "expected": 1, "missing": 1, "extra": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-065", "test": "test_closure", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"lost": 0, "open_count": 0, "invalid": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-065", "test": "test_closure", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"lost": 1, "open_count": 0, "invalid": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-065", "test": "test_closure", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"lost": 0, "open_count": 1, "invalid": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-065", "test": "test_closure", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"lost": 0, "open_count": 0, "invalid": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-051", "test": "test_complete", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"specified": 1, "excluded": 0, "reasons": 0, "essential": false}, "actual": true, "expected": true}
{"key": "REQ-WS-000-051", "test": "test_complete", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"specified": 0, "excluded": 0, "reasons": 0, "essential": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-051", "test": "test_complete", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"specified": 1, "excluded": 1, "reasons": 1, "essential": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-051", "test": "test_complete", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"specified": 0, "excluded": 1, "reasons": 1, "essential": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-051", "test": "test_complete", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"specified": 0, "excluded": 1, "reasons": 1, "essential": false}, "actual": true, "expected": true}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 1, "current": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 1, "current": 2}, "actual": false, "expected": false}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 0, "current": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 2, "current": 2}, "actual": true, "expected": true}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639935, "current": 115792089237316195423570985008687907853269984665640564039457584007913129639935}, "actual": true, "expected": true}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 6, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639936, "current": 115792089237316195423570985008687907853269984665640564039457584007913129639936}, "actual": true, "expected": true}
{"key": "REQ-WS-000-048", "test": "test_document", "index": 7, "run": "572d1c3276484215a7f27f459834acf5", "input": {"recorded": 115792089237316195423570985008687907853269984665640564039457584007913129639937, "current": 115792089237316195423570985008687907853269984665640564039457584007913129639937}, "actual": false, "expected": false}
{"key": "REQ-WS-000-061", "test": "test_domain", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"parameters": 8, "distinct": 8, "constants": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-061", "test": "test_domain", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"parameters": 8, "distinct": 7, "constants": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-061", "test": "test_domain", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"parameters": 8, "distinct": 8, "constants": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-066", "test": "test_duty", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "action": true, "reason": true, "results": true}, "actual": true, "expected": true}
{"key": "REQ-WS-000-066", "test": "test_duty", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 2, "action": true, "reason": true, "results": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-066", "test": "test_duty", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "action": false, "reason": true, "results": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-066", "test": "test_duty", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "action": true, "reason": false, "results": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-066", "test": "test_duty", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "action": true, "reason": true, "results": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-054", "test": "test_evidence", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"traces": 1, "owner": 4, "proof_owner": 4, "test_owner": 4}, "actual": true, "expected": true}
{"key": "REQ-WS-000-054", "test": "test_evidence", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"traces": 1, "owner": 4, "proof_owner": 10, "test_owner": 4}, "actual": false, "expected": false}
{"key": "REQ-WS-000-054", "test": "test_evidence", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"traces": 1, "owner": 4, "proof_owner": 4, "test_owner": 10}, "actual": false, "expected": false}
{"key": "REQ-WS-000-060", "test": "test_executed", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 2, "observed": 2, "failures": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-060", "test": "test_executed", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 2, "observed": 0, "failures": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-060", "test": "test_executed", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 2, "observed": 2, "failures": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-049", "test": "test_identifier", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "previous_owner": 3, "owner": 3, "retired": false}, "actual": true, "expected": true}
{"key": "REQ-WS-000-049", "test": "test_identifier", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 2, "previous_owner": 3, "owner": 3, "retired": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-049", "test": "test_identifier", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "previous_owner": 3, "owner": 4, "retired": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-049", "test": "test_identifier", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"count": 1, "previous_owner": 3, "owner": 3, "retired": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-067", "test": "test_language", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"uncertain": 0, "decided": 0, "errors": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-067", "test": "test_language", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"uncertain": 1, "decided": 0, "errors": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-067", "test": "test_language", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"uncertain": 1, "decided": 1, "errors": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-068", "test": "test_launch_plan", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 1, "observed": 1, "differences": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-068", "test": "test_launch_plan", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 0, "observed": 0, "differences": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-068", "test": "test_launch_plan", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 2, "observed": 1, "differences": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-068", "test": "test_launch_plan", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 1, "observed": 1, "differences": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-053", "test": "test_matching", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"source_count": 1, "model_count": 1, "differences": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-053", "test": "test_matching", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"source_count": 0, "model_count": 1, "differences": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-053", "test": "test_matching", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"source_count": 1, "model_count": 2, "differences": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-053", "test": "test_matching", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"source_count": 1, "model_count": 1, "differences": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-050", "test": "test_obligation", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"sentences": 1, "mandatory": 1, "other": 0, "duties": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-050", "test": "test_obligation", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"sentences": 1, "mandatory": 1, "other": 0, "duties": 2}, "actual": false, "expected": false}
{"key": "REQ-WS-000-059", "test": "test_partition", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"cases": 1, "results": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-059", "test": "test_partition", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"cases": 0, "results": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-059", "test": "test_partition", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"cases": 2, "results": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-059", "test": "test_partition", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"cases": 1, "results": 2}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": 1, "fault": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": null, "witness": 1, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": 0, "witness": 1, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": 1, "witness": 1, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": null, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 6, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": 0, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 7, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": -1, "fault": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 8, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": 1, "fault": null}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 9, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": 1, "fault": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-055", "test": "test_proof", "index": 10, "run": "572d1c3276484215a7f27f459834acf5", "input": {"counterexample": -1, "witness": 1, "fault": -1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": true}, "actual": true, "expected": true}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 3, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 3, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 3, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 3, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 6, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 3, "tech_report": 2, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 7, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 3, "defects": 0, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 8, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 3, "passed": true}, "actual": false, "expected": false}
{"key": "REQ-WS-000-057", "test": "test_release", "index": 9, "run": "572d1c3276484215a7f27f459834acf5", "input": {"text": 1, "report": 2, "language_text": 1, "language_report": 2, "tech_text": 1, "tech_report": 2, "defects": 0, "passed": false}, "actual": false, "expected": false}
{"key": "REQ-WS-000-063", "test": "test_stages", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 9, "observed": 9, "wrong": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-063", "test": "test_stages", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 9, "observed": 8, "wrong": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-063", "test": "test_stages", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"expected": 9, "observed": 9, "wrong": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 0, "next_major": 0, "next_minor": 1, "state": 0}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 3, "next_major": 0, "next_minor": 3, "state": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 2, "next_major": 0, "next_minor": 3, "state": 2}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 4, "next_major": 0, "next_minor": 5, "state": 2}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 1, "minor": 2, "next_major": 1, "next_minor": 3, "state": 3}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 6, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 3, "next_major": 1, "next_minor": 0, "state": 2}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 7, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 3, "next_major": 0, "next_minor": 5, "state": 2}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 8, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 0, "minor": 3, "next_major": 0, "next_minor": 4, "state": 5}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 9, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 1, "minor": 1, "next_major": 2, "next_minor": 0, "state": 4}, "actual": true, "expected": true}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 10, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 1, "minor": 2, "next_major": 1, "next_minor": 3, "state": 4}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 11, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 1, "minor": 2, "next_major": 2, "next_minor": 1, "state": 4}, "actual": false, "expected": false}
{"key": "REQ-WS-000-058", "test": "test_version", "index": 12, "run": "572d1c3276484215a7f27f459834acf5", "input": {"major": 1, "minor": 2, "next_major": 1, "next_minor": 2, "state": 3}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 1, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 1, "sentences": 1}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 2, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 0, "sentences": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 3, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 0, "sentences": 1}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 4, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 1, "sentences": 0}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 5, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 2, "sentences": 2}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 6, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 19, "sentences": 5}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 7, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 20, "sentences": 6}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 8, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 21, "sentences": 6}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 9, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": true, "words": 20, "sentences": 7}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 10, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 24, "sentences": 5}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 11, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 25, "sentences": 6}, "actual": true, "expected": true}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 12, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 26, "sentences": 6}, "actual": false, "expected": false}
{"key": "REQ-WS-000-052", "test": "test_writing", "index": 13, "run": "572d1c3276484215a7f27f459834acf5", "input": {"instruction": false, "words": 25, "sentences": 7}, "actual": false, "expected": false}
~~~~~~~~
