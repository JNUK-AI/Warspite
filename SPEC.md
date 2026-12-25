# Warspite 0.1 · draft specification

This standard gives the rules for Warspite and its JavaScript interface. The compiler automatically selects version 0.1. The word **shall** identifies a requirement.

A static error is an error that the compiler finds before execution. If the compiler finds a static error, it shall reject the complete module. This rule also applies to code that cannot run.

## 1. Source

The source shall use the Unicode encoding `UTF-8`. Before the compiler reads tokens, it replaces each carriage return and line feed pair with one line feed. It also replaces each remaining carriage return with a line feed.

A token is a unit of source text. The compiler selects the longest valid token at each position. Outside text literals, the compiler ignores spaces, horizontal tabs, line feeds and comments. A comment starts with `//` and continues to the end of the line.

A name starts with a lowercase letter from `a` to `z`. The remaining characters can be letters in this range, digits from `0` to `9` or underscores. A keyword cannot be a name.

**Keywords**

`fn`, `let`, `var`, `if`, `else`, `for`, `in`, `return`, `true`, `false`, `int`, `bool`, `text`

**Integers**

An integer token includes all consecutive digits from `0` to `9`. Its decimal value shall be between 0 and 2147483647 inclusive. Only the token `0` can start with zero. The minus sign is a separate operator. The expression `-2147483647 - 1` gives the minimum integer value.

**Text**

Double quotation marks enclose a text literal. The literal cannot contain unescaped quotation marks, backslashes or characters from `U+0000` to `U+001F`. The compiler accepts only the escape sequences in this table.

| Escape sequence | Character |
| --- | --- |
| `\"` | Double quotation mark |
| `\\` | Backslash |
| `\n` | Line feed |
| `\r` | Carriage return |
| `\t` | Horizontal tab |

The compiler does not evaluate expressions inside text literals. It does not apply Unicode normalisation. Section 2 gives the remaining tokens. The compiler shall reject all other input.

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

Each function name shall be unique in its module. A function can call only a function that occurs earlier in the module. The number, order and types of arguments shall agree with the parameters. Each call has separate local variables. Warspite has no global variables. A function cannot be a value.

**Variables**

A scope is the part of a program where a name is visible. Each block starts a new scope. A parameter, local variable or loop variable cannot have the same name as a visible name. This rule includes the current function and all earlier functions.

A local variable becomes visible after its initial expression. This expression gives the variable its type. Only a variable with `var` can change its value. The new value shall have the same type. An assignment cannot change the contents of a list.

**Execution**

Statements run in source order. An `if` statement evaluates its boolean condition once. It runs only the block that agrees with the condition.

A `for` statement evaluates the list expression once. Each iteration uses a new loop variable for the next element in list order. The loop variable cannot change during the iteration. A new assignment to the source variable does not change the list for this loop. An empty list causes zero iterations.

**Return checks**

A `return` statement immediately ends the function call. The value shall have the return type of the function.

The compiler shall reject a function body that does not always return. The compiler ignores constant values in this check.

- A `return` statement always returns.
- If both branches of an `if` statement exist and always return, the statement always returns. In all other cases, the statement fails this check.
- No other statement always returns.
- If a statement always returns, it shall be the last statement in its block. The block then always returns. All other blocks fail the check for an unconditional return.

## 4. Values and expressions

| Type | Values |
| --- | --- |
| `int` | Signed 32-bit integer from −2147483648 to 2147483647 inclusive |
| `bool` | `true` or `false` |
| `text` | Sequence of Unicode code units in `UTF-16` |
| List | Finite sequence of values of one scalar type |

The scalar types are `int`, `bool` and `text`. The compiler converts source characters to `UTF-16` for text values. Lists come from parameters. Their contents cannot change. Each variable shall have a value. Warspite has no automatic type conversions.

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

Equality compares values. Two text values are equal only when they have the same sequence of code units. Each arithmetic operation shall give a result in the range of `int`. A result outside this range causes an immediate overflow error. This rule also applies to intermediate results and function calls.

## 5. JavaScript interface

The compiler exports each function by name in an ECMAScript module. The compiler shall reject the function name `then`. A dynamic import can interpret this name as a method of a promise.

The host shall supply ordinary arrays and primitive values. The host shall use the standard JavaScript functions without changes. Section 6.2 gives the checks for array elements. The rules do not cover JavaScript proxies.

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

If the counter is zero, the event cannot start. The interface shall raise a `RangeError` with the message `budget exhausted`. Otherwise, the counter decreases by one before the event. A return does not increase the counter. Execution can finish with zero units.

An empty list uses no units for elements or iterations. For example, a function copies one list of 65,535 valid elements and returns it directly. The element checks and the function entry use all 65,536 units. With 65,536 elements, the function body cannot start.

**Limits of the calculation**

The sum of the remaining units and the consumed units is always 65,536. Neither quantity can be negative. Each cycle includes a counter check. Thus, a fixed module has a maximum of 65,537 sections of work between checks, including the initial and final sections.

Let `S` be the maximum number of operations in one such section, including the longest branch. Count each primitive operation once. The limit is `65537 × S` operations plus the counter checks.

This calculation gives no limit for compilation, text comparison time, processor instructions, stack space, heap memory or elapsed time. For code from an untrusted source, the host shall provide isolation and a means to stop execution.

### 6.2 Memory safety · `REQ-WS-009`

The interface makes a private copy of each input list. The input and the copy use separate storage. The interface never writes to the input.

The interface starts at position zero. At position `i`, the copy contains all valid elements before `i`. The interface inspects a position only when `0 ≤ i < length`. It checks the property descriptor on the array itself.

If an element is missing or has an accessor, the interface raises a `TypeError` without a call to a getter. Otherwise, the interface checks the scalar value before it adds the value to the copy. It continues in order of increasing position. On failure, it discards the incomplete copy. On success, it freezes the copy before the function body starts.

A loop reads this copy in order. It stops after the last element. Warspite has no raw pointers, direct indexing, writes to elements or explicit release of memory. The model assumes correct garbage collection and array iteration by the host.

### 6.3 Deterministic execution · `REQ-WS-010`

The same module and equal inputs shall give the same value or the same first error category. The error categories are an empty counter, integer range error, incorrect argument count and invalid data. Object identity, stack traces and time do not affect this comparison.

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

A function call shall refer to an earlier function in the same module. If that function does not exist, the compiler shall reject the call. It cannot select a host function with the same name.

Programs have no access to networks, files, clocks, random numbers, processes or the document object model. Programs cannot execute text as code.

**Proof model**

The model uses the declaration number to identify a function. A missing name has the value −1. Two 32-bit masks represent the request and the permissions. A request shall contain at least one permission. The host shall have given all permissions in the request.

The permission mask is zero. Thus, no request can pass this check. The masks occur only in the proof. Warspite has no syntax for calls to the host.

The model assumes correct scalar checks, list copies, iteration, array freezing and error creation. The host shall meet the conditions in section 5. A proxy can run code during a property check.

## 7. Compiler conformance

### 7.1 Translation limits

The compiler counts block depth and expression depth separately. Each depth has a maximum of 128. If either depth exceeds 128, the compiler shall report a static error.

The function body counts as one block. Each block inside another block increases the depth by one. At the end of the inner block, the depth decreases by one.

An expression in a statement starts at depth one. Each of these items adds one level while the compiler reads it.

- An expression in parentheses
- The operand of a prefix operator
- An argument of a function call
- The right operand of a binary operator

For a binary operator, the right operand includes only binary operators of higher precedence at the same parenthesis level. When the operand ends, the compiler continues at the previous depth.

### 7.2 Command line

The compiler accepts one argument. This argument is a file path or a single dash for standard input. Source files use the file extension `.ws`. The table assumes that the host streams operate correctly and the host has sufficient resources.

| Condition | Exit status | Standard output | Standard error |
| --- | --- | --- | --- |
| Success | 0 | One ECMAScript module | None |
| Invalid source or failure to open the input file | 1 | None | Error message |
| Incorrect number of arguments | 2 | None | Instructions for use |

The exact words of a diagnostic message are informative.

## 8. Authority and evidence of conformance

**Priority of the standard**

This standard has priority over requirements, programs, tools and tests. The implementation cannot introduce a language rule. If a rule is missing or two rules disagree, revise the standard before implementation. Keep the previous contract or identify the change as incompatible.

The standard shall specify the inputs, results, effects, order of execution and errors for each operation. The compiler shall reject unsupported forms. The C++ implementation shall prevent undefined behaviour for valid and invalid inputs. A condition on the host cannot excuse an unsafe implementation. A defect or missing evidence prevents a claim of conformance.

**Writing rules**

This standard uses the systems modelling language (`SysML`). The prose in this standard and the model descriptions shall follow [Simplified Technical English, Issue 9](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf) (`ASD-STE100`).

- Use one term for each technical concept.
- Use the dictionary to check the meaning and part of speech of each word.
- Use a maximum of 25 words in a descriptive sentence.
- Use a maximum of 20 words in an instruction.
- Give one instruction in each sentence.
- Put the condition before the instruction.
- Use `shall` for a requirement.

Code, grammar symbols and mathematical expressions keep their exact notation. The reviewer shall check technical terms, word meanings and instructions against the writing rules. An automatic check alone cannot establish conformance.

**Traceability**

Each numbered language or compiler clause shall have a corresponding requirement in the model. Each requirement shall identify this document, its version and the applicable clause. Each requirement shall have a link to the implementation component and an executable test.

Each implementation symbol shall identify its requirements. The requirements of a source template also apply to the functions that it generates.

**Verification**

The build process shall compile the C++23 implementation. Doxygen shall extract the symbol references for Vanguard. Verification shall stop on an incorrect link, a failed proof or a failed test.

Test drivers shall run the compiler from the build. Each test shall identify the requirements that it checks. Each example shall have an executable check of its results.

Each formal proof shall identify the assumptions of the model. The solver shall show that no counterexample exists. It shall also find a valid example and detect a change that introduces a fault.

The [inventory](verification/inventory.toml) shall link project support files to their clauses. The inventory excludes build output and external dependencies. Reviewers shall check the assumptions for these items separately.

Reviewers shall compare the requirements with the implementation and evidence. This check shall include all error paths. Reviewers shall reject claims that the evidence does not support.
