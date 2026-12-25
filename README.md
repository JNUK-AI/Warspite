![Warspite emblem](docs/assets/warspite-emblem.webp)

# Warspite

**Warspite** is an experimental programming language and clean-slate strawman for replacing JavaScript in the modern world. It targets full functional parity with JavaScript whilst being engineered from first principles for efficiency, architectural cleanliness, deterministic safety, and long-term expansion.

Warspite is also built deliberately for **AI-era software engineering**. JavaScript's implicit type coercions, `null`/`undefined` traps, ambient global authority, and accumulated historical quirks make both human maintenance and AI code generation error-prone. Warspite replaces those hazards with a compact unambiguous grammar, explicit function signatures, checked arithmetic, zero ambient authority, and machine-checked contracts — enabling humans and AI agents to generate, compose, and formally verify code without silent wrong answers.

The Warspite 0.1 language specification lives in [WS-001.md](WS-001.md) (`Issue 0.1` draft), migrated from [SPEC.md](SPEC.md) (now a migration notice), with its [register](verification/ws001-register.json) and [verification record](verification/WS-001.md). The meta-standard [WS-000.md](WS-000.md) (`Issue 0.16` draft), [verification record](verification/WS-000.md), and [Issue 0.16 review](docs/reviews/WS-000-0.16.md) govern how standards are written, proved, and reviewed. Contributors should follow [AGENTS.md](AGENTS.md).

## Architectural Principles

- **Coercion-free determinism:** Static types (`int`, `bool`, `text`, and homogeneous lists `[T]`), explicit boolean conditions, fixed left-to-right evaluation order, no `null` or `undefined`, and checked signed 32-bit integer arithmetic (`RangeError` on overflow instead of silent precision loss or `NaN`).
- **AI-friendly local reasoning:** Explicit function signatures let a person or AI model call and review helpers from their interface alone without reading bodies. Inferred locals (`let` for immutable values, `var` for mutable bindings, both requiring immediate initialisation) cut visual and token clutter. Forward-only calls make call cycles impossible, and a small EBNF grammar eliminates syntactic ambiguity.
- **Zero ambient authority and bounded execution:** Functions are pure data-in, data-out computations unless the host explicitly grants capabilities ([WS-001.md section 16](WS-001.md#16-explicit-capabilities)). List inputs are snapshotted immutably without unchecked indexing. A compile-time nesting cap (`128` levels) protects the parser stack, and a per-invocation budget (`65536` charged events) bounds execution against runaway loops.
- **Pragmatic migration path beyond JavaScript:** The C++23 compiler ([src/compiler/main.cpp](src/compiler/main.cpp)) currently emits self-contained ECMAScript modules (`.mjs`) so applications and AI agents can adopt Warspite incrementally in browsers and Node.js. Language semantics remain independent of JavaScript to support future native and bytecode backends under the same specification.

## Quick Start

The compiler requires C++23 and CMake 3.20 or later, with no Python or Node.js runtime dependency at compile time. Node.js 22 is used below to execute the emitted module.

```sh
cmake -S . -B build
cmake --build build
build/warspite examples/cart.ws > build/cart.mjs
node --input-type=module -e 'import {shipping} from "./build/cart.mjs"; console.log(shipping([2500, 2499], false))'
```

Expected output is `495`; passing `[2500, 2500]` returns `0`. Warspite source files use the `.ws` extension. Use `build/warspite -` to compile from standard input. Keep `.ws` files as the source of truth rather than editing emitted `.mjs` files.

The example in [examples/cart.ws](examples/cart.ws) demonstrates checked integer arithmetic (using minor currency units to avoid floating-point rounding), immutable `let` and mutable `var` locals, list iteration without unchecked indexing, and deterministic evaluation order:

```text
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
```

Because `let total = subtotal(items);` executes before the conditional short-circuit, Warspite validates every list element and checks intermediate addition overflow even when `member` is `true` — rejecting corrupt inputs deterministically rather than masking them.

## Roadmap Towards Full Parity

Version `0.1` deliberately starts small whilst locking down safety contracts, proof obligations, and conformance testing. The planned expansion tracks both functional parity with JavaScript and measurable AI-engineering outcomes:

| Milestone | Decision or Capability |
| --- | --- |
| **Named records and tagged results** | Represent structured application data and typed errors without `null`, exceptions, or unchecked field access. |
| **Capability-typed host effects** | Express UI events, network calls, storage, and rendering via explicit host capability grants instead of ambient globals. |
| **Second non-JavaScript backend** | Run the same conformance suite on an independent interpreter or bytecode engine to prove backend independence under the shared `SysML` contract. |
| **Controlled AI and runtime benchmarks** | Compare matched tasks against JavaScript and TypeScript using fixed models, tokenisers, prompts, retry budgets, and hidden tests — measuring first-pass correctness, repair tokens, silent-wrong-answer rates, cold start, memory, and warm latency. |

For long-lived software, semantic versioning and executable conformance examples must evolve together. Declaring `1.0` requires explicit version selection, independent conformance suites, and a migration path for breaking changes.

## Verification

After cloning with `git submodule update --init`, `sh verify.sh` builds the compiler, extracts Doxygen XML symbol traces, validates the [SysML requirements](models/sysml/warspite_requirements.sysml) and [verification traces](models/sysml/warspite_verification.sysml) against [WS-001.md](WS-001.md) and [WS-000.md](WS-000.md), runs the `Z3` proofs, and executes the Python and Node conformance tests ([test_warspite.py](test_warspite.py), [test_foundations.py](test_foundations.py)). Setting `WARSPITE_SANITISE=ON` repeats the test suite on a separate `AddressSanitizer` and `UndefinedBehaviorSanitizer` build. The [traceability matrix](build/verification/traceability_matrix.md) reports requirement-to-evidence links. See [AGENTS.md](AGENTS.md) for the contributor workflow and tooling setup.

| Property | Solver Obligation (`Z3`) | Deliberate Fault Variant |
| --- | --- | --- |
| [Integer range](verification/smt/integer_range.py) | Emitted bounds match lossless signed narrowing from 64-bit to 32-bit integers | Raise the upper bound by one |
| [Resource bound](verification/smt/budget.py) | Initialisation and preservation of the `65536` charged-event counter invariant | Admit an event at zero |
| [Snapshot safety](verification/smt/memory.py) | Preserve every validated prefix element and original input storage | Read one past the end or mutate input |
| [Determinism](verification/smt/determinism.py) | Exactly one control action for every modelled event and state | Evaluate both OR paths on `true` |
| [Authority](verification/smt/authority.py) | No host dispatch permitted with empty capability grants | Allow unresolved calls to escape |

Each proof requires an unsatisfiable counterexample query, a satisfiable witness, and a satisfiable faulty case alongside representative compiler regression checks. These are model proofs paired with runtime tests — they do not prove that every emitted module implements the model. The C++ compiler, proof encoding, JavaScript engine, and host environment remain part of the trusted computing base.

## Naming

**Warspite** is named after **HMS *Warspite* (03)** (*"The Grand Old Lady"*, motto *Belli Dura Despicio* — *"I despise the hard knocks of war"*), in keeping with the [JNUK-AI](https://github.com/JNUK-AI) Royal Navy naming tradition. Like the battleship, the project pairs resilience under heavy loads with clean foundational engineering designed for thorough modernisation over time — replacing fragile legacy conventions with precision, determinism, and verifiable safety.

## Licence

Warspite (including its compiler, standards, models, and proofs) is released under the [MIT License](LICENSE). ECMAScript modules emitted by the Warspite compiler, including embedded runtime guards, are unencumbered by Warspite's copyright notice requirement.
