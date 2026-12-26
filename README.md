![Warspite emblem](docs/assets/warspite-emblem.webp)

# Warspite

**Warspite** is an experimental programming language and clean-slate strawman for replacing JavaScript in the modern world. It targets full functional parity with JavaScript whilst being engineered from first principles for efficiency, architectural cleanliness, deterministic safety, and long-term expansion.

Warspite is also built deliberately for **AI-era software engineering**. JavaScript's implicit type coercions, `null`/`undefined` traps, ambient global authority, and accumulated historical quirks make both human maintenance and AI code generation error-prone. Warspite replaces those hazards with a compact unambiguous grammar, explicit function signatures, checked arithmetic, zero ambient authority, and machine-checked contracts — enabling humans and AI agents to generate, compose, and formally verify code without silent wrong answers.

The Warspite 0.6 language specification lives in [WS-001.md](WS-001.md) (`Issue 0.6` draft), migrated from [SPEC.md](SPEC.md) (now a migration notice), with its [register](verification/ws001-register.json) and [verification record](verification/WS-001.md). The meta-standard [WS-000.md](WS-000.md) (`Issue 0.16` draft), [verification record](verification/WS-000.md), and [Issue 0.16 review](docs/reviews/WS-000-0.16.md) govern how standards are written, proved, and reviewed. The informative design proposals and re-reviews live in [docs/proposals/WS-001-0.3-capabilities.md](docs/proposals/WS-001-0.3-capabilities.md), [docs/reviews/WS-001-0.3-capabilities.md](docs/reviews/WS-001-0.3-capabilities.md), [docs/proposals/WS-001-0.4-collections.md](docs/proposals/WS-001-0.4-collections.md), [docs/reviews/WS-001-0.4-collections.md](docs/reviews/WS-001-0.4-collections.md), [docs/proposals/WS-001-0.5-bytes-maps.md](docs/proposals/WS-001-0.5-bytes-maps.md), [docs/reviews/WS-001-0.5-bytes-maps.md](docs/reviews/WS-001-0.5-bytes-maps.md), [docs/proposals/WS-001-0.6-bytecode-vm.md](docs/proposals/WS-001-0.6-bytecode-vm.md), and [docs/reviews/WS-001-0.6-bytecode-vm.md](docs/reviews/WS-001-0.6-bytecode-vm.md). The controlled artificial intelligence and runtime benchmark specification lives in [WS-002.md](WS-002.md) (`Issue 0.1` draft), with its [register](verification/ws002-register.json), [verification record](verification/WS-002.md), [design proposal](docs/proposals/WS-002-0.1-benchmarks.md), and [review](docs/reviews/WS-002-0.1-benchmarks.md). Contributors should follow [AGENTS.md](AGENTS.md).

## Architectural Principles

- **Coercion-free determinism:** Static types (`int`, `i64`, `f64`, `bool`, `text`, `bytes`, immutable `record` and monomorphic `union` declarations, built-in `Option<T>` and `Result<T, E>`, nested homogeneous lists `[T]`, and canonical associative maps `Map<K, V>`), explicit boolean conditions, fixed left-to-right evaluation order, no `null` or `undefined`, and zero implicit numeric conversions (`Int::*`, `I64::*`, and `F64::*` intrinsics with `IEEE-754` ties-to-even rounding). Non-empty list literals (`[e1, e2, ...]`), typed `List<T>::empty()` and `Map<K, V>::empty()`, and pure `List::*`, `Text::*` (`UTF-16` code-unit), `Bytes::*` (including lossless pure `ECMAScript 2022` `RFC 3629` `UTF-8` bridges), and `Map::*` intrinsics return `Option` on bounds checks without exceptions. Structural `==` and `!=` apply inductively across any `Equatable` data type (excluding `f64` leaves at every depth) via iterative index-cursor traversal without reference-identity shortcuts. Integer arithmetic (`int` and `i64`) traps with `RangeError` on overflow, `/ 0`, `% 0`, or `MIN / -1`. Floating-point `f64` values are finite-only with `-0.0` normalised to `0.0`, and `==`, `!=`, and `%` are rejected statically in favour of explicit `F64::near` tolerances.
- **AI-friendly local reasoning:** Explicit function signatures let a person or AI model call and review helpers from their interface alone without reading bodies. Inferred locals (`let` for immutable values, `var` for mutable bindings, both requiring immediate initialisation) cut visual and token clutter. Declaration-before-use ordering for both types and functions eliminates recursive type and call cycles, exhaustive `match` statements with optional non-redundant `else` prevent unhandled variants, and a small EBNF grammar eliminates syntactic ambiguity.
- **Explicit object-capability authority and bounded execution:** Functions with zero `capability` parameters are statically guaranteed pure across all call chains ([WS-001.md section 42](WS-001.md#42-explicit-capabilities)). Host effects require second-class `capability` parameters invoked via handle receiver calls (`cap.op(...)`), snapshotted into frozen null-prototype dispatch tables and guarded by per-module non-reentrancy flags (`$Active`, `$Reentered`) with isolated trap containment and symmetrical return validation. Composite inputs (`bytes`, `Map<K, V>`, `[T]`, `record`, `union`, `Option<T>`, and `Result<T, E>`) and mutable outputs are validated against closed shapes and internal slots without invoking getters, copied privately via `$Check` and iterative `$Out`. Separate compile-time nesting caps (`128` levels for blocks, expressions, and types; [sections 44–46](WS-001.md#44-block-nesting-limit)) protect the compiler, and a per-invocation budget (`65536` charged events; [section 39](WS-001.md#39-resource-limit)) bounds execution against runaway loops, host calls, and oversized inputs.
- **Pragmatic migration path beyond JavaScript:** The modular C++23 compiler under `src/compiler/` ([src/compiler/main.cpp](src/compiler/main.cpp)) emits both self-contained ECMAScript modules (`.mjs`, `--target=js`) with exact boundary mappings (`Number` for `int`/`f64`, `BigInt` for `i64`, private `Uint8Array` copies for `bytes`, canonical `Map` copies for `Map<K, V>`, and frozen plain objects and arrays for composites) and canonical deterministic bytecode modules (`.wsbc` v1, `--target=bc`) executed by an embedded iterative C++23 virtual machine and JSON standard-I/O runner (`--run`, `--run-bc`) after mandatory static structural verification. Both backends answer to the same `SysML` contract and differential parity suite.

## Quick Start

The compiler requires C++23 and CMake 3.20 or later, with no Python or Node.js runtime dependency at compile time. Node.js 22 is used below to execute the emitted module.

```sh
cmake -S . -B build
cmake --build build
build/warspite examples/cart.ws > build/cart.mjs
node --input-type=module -e 'import {shipping} from "./build/cart.mjs"; console.log(shipping([2500, 2499], false))'
```

Expected output is `495`; passing `[2500, 2500]` returns `0`. Warspite source files use the `.ws` extension. Use `build/warspite -` to compile from standard input. Keep `.ws` files as the source of truth rather than editing emitted `.mjs` files.

To compile canonical `.wsbc` bytecode and execute it directly on the embedded deterministic C++23 virtual machine (no Node.js required):

```sh
build/warspite --target=bc examples/cart.ws > build/cart.wsbc
printf '{"source":"fn add(a: int, b: int) -> int { return a + b; }","calls":[{"fn":"add","args":[{"t":"int","v":20},{"t":"int","v":22}]}]}\n' \
  | build/warspite --run -
```

Use `--run-bc -` with a `bc_hex` JSON envelope to run precompiled `.wsbc` bytes through the static bytecode verifier and virtual machine.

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

Warspite `0.2` also supports immutable `record` types, `Result<T, E>`, explicit `f64` tolerance comparisons via `F64::near`, and exhaustive `match` statements (compiled directly from standard input with `build/warspite -`):

```text
record Reading {
  value_kg: f64,
}

fn check_reading(reading: Reading, target_kg: f64) -> Result<bool, text> {
  if target_kg < 0.0 {
    return Result<bool, text>::Err("target must be non-negative");
  }
  return Result<bool, text>::Ok(F64::near(reading.value_kg, target_kg, 0.01));
}

fn is_ok(result: Result<bool, text>) -> bool {
  match result {
    Result::Ok(matched) {
      return matched;
    }
    Result::Err(reason) {
      return false;
    }
  }
}
```

## Roadmap Towards Full Parity

Version `0.6` establishes rich numerics, immutable structured data, exhaustive pattern matching, second-class object-capability host effects, collection and text intrinsics, immutable byte buffers with strict `RFC 3629` `UTF-8` bridges, canonical associative maps, composite structural equality, canonical `.wsbc` bytecode emission, static structural bytecode verification, and an embedded deterministic C++23 virtual machine with formal proof obligations and conformance testing. The planned expansion tracks both functional parity with JavaScript and measurable AI-engineering outcomes:

| Milestone | Decision or Capability |
| --- | --- |
| **Named records, rich numerics, and tagged results (`0.2` — Delivered in draft)** | Support `i64`, finite `f64` with explicit tolerances, `record`, `union`, `Option<T>`, `Result<T, E>`, exhaustive `match`, and nested `[T]` without `null`, exceptions, or unchecked field access. |
| **Capability-typed host effects (`0.3` — Delivered in draft)** | Express clocks, storage, logging, UI events, and host bridges via second-class `capability` parameters, null-prototype snapshots, non-reentrant dispatch, and transcript determinism. |
| **Collection and text primitives (`0.4` — Delivered in draft)** | Add non-empty list literals, `List<T>::empty()`, pure `List::*` and `Text::*` (`UTF-16` code-unit) intrinsics returning `Option` on bounds checks, and structural `==` / `!=` on `Equatable` composites. |
| **Byte buffers and associative maps (`0.5` — Delivered in draft)** | Add immutable `bytes` buffers, lossless `RFC 3629` `UTF-8` bridges, canonical sorted `Map<K, V>` collections, zero-getter internal-slot boundary validation, and iterative `$Out` cloning. |
| **Second non-JavaScript backend (`0.6` — Delivered in draft)** | Lower validated modules to canonical `.wsbc` v1 bytecode, run mandatory static declaration and control-flow verification, execute on an iterative stack virtual machine under the `HostValue` boundary profile, and prove differential parity with the `.mjs` backend. |
| **Controlled AI and runtime benchmarks (`WS-002 0.1` — Delivered in draft)** | Compare `12` matched tasks (`T01`–`T12` across `6` domains) on `4` targets (`ws_js`, `ws_bc`, `js`, and pinned `TypeScript 5.8.3`) using isolated prompts, a `5`-class silent-wrong-answer taxonomy, offline verification, and replayable `20`-key `JSON` Lines transcripts. |

For long-lived software, semantic versioning and executable conformance examples must evolve together. Declaring `1.0` requires explicit version selection, independent conformance suites, and a migration path for breaking changes.

## Verification

After cloning with `git submodule update --init`, `sh verify.sh` builds the compiler, extracts Doxygen XML symbol traces, validates the [SysML requirements](models/sysml/warspite_requirements.sysml) and [verification traces](models/sysml/warspite_verification.sysml) against [WS-001.md](WS-001.md) and [WS-000.md](WS-000.md), runs the `Z3` proofs, and executes the Python and Node conformance tests ([test_warspite.py](test_warspite.py), [test_foundations.py](test_foundations.py)). Setting `WARSPITE_SANITISE=ON` repeats the test suite on a separate `AddressSanitizer`, `UndefinedBehaviorSanitizer`, and `LeakSanitizer` build. The [traceability matrix](build/verification/traceability_matrix.md) reports requirement-to-evidence links. See [AGENTS.md](AGENTS.md) for the contributor workflow and tooling setup.

| Property | Solver Obligation (`Z3`) | Deliberate Fault Variant |
| --- | --- | --- |
| [Integer range](verification/smt/integer_range.py) | Emitted bounds match lossless signed narrowing from 64-bit to 32-bit integers | Raise the upper bound by one |
| [`i64` arithmetic](verification/smt/i64_arithmetic.py) | Emitted `i64` bounds, lossless `int` widening, and `/` and `%` trap guards | Omit the minimum-divided-by-negative-one check |
| [Finite `f64`](verification/smt/f64_finite.py) | Finite binary64 admission, `-0.0` normalisation, ties-to-even rounding, `f64` to `i64` bounds, and `F64::near` magnitude ordering | Accept `NaN`, skip `-0.0` normalisation, or omit magnitude ordering |
| [Composite snapshot](verification/smt/composite_snapshot.py) | Closed-shape key partitioning for frozen `[T]`, `record`, `union`, `Option`, and `Result` inputs | Permit extra or mismatched keys on snapshot entry |
| [Match determinism](verification/smt/match_determinism.py) | Every union, `Option`, or `Result` tag dispatches to exactly one arm with one successor state | Allow duplicate arm matches or missing fallback transition |
| [Collection bounds](verification/smt/collection_bounds.py) | Bounds safety and `Option` returns for `List::*` and `Text::*` (`UTF-16` code-unit) intrinsics with exact `$ChargeN` accounting | Accept out-of-bounds indices, skip `$ChargeN`, or omit length checks |
| [Bytes and UTF-8](verification/smt/bytes_utf8.py) | Strict `RFC 3629` `UTF-8` validity, length pre-check inequality, pre-scan `Bytes::from_list` charging, and pure `ECMAScript 2022` codecs | Accept overlong or surrogate sequences, charge after scanning, or use `TextEncoder`/`TextDecoder` |
| [Canonical maps](verification/smt/canonical_map.py) | Strict total key order, uncharged boundary sorting, binary-search probe charging, and absent-key zero allocation | Charge inside `Array.prototype.sort`, allow duplicate keys, or allocate on absent removal |
| [Structural equality](verification/smt/structural_equality.py) | Inductive `Equatable` exclusion of `f64` leaves and iterative index-cursor `$Eq` termination without `===` shortcuts | Permit `f64` inside composites, skip field/element charges, or short-circuit by reference identity |
| [Resource bound](verification/smt/budget.py) | Initialisation and preservation of the `65536` charged-event counter invariant across all `0.5` events | Admit an event at zero |
| [Determinism](verification/smt/determinism.py) | Entry precedence and single outcome for every `0.5` event and transcript step | Allow both re-entrancy rejection and entry, or check arity first |
| [Authority](verification/smt/authority.py) | Inductive call-graph handle confinement, pure-function theorem, and second-class non-escape | Leak ungranted sibling handle or allow capability in a record |
| [Capability boundary](verification/smt/capability_boundary.py) | Two-flag non-reentrancy, return `RangeError` preservation, and null-prototype frozen snapshots | Omit `$Reentered`, wrap `$Check` in `try/catch`, or use `{}` |
| [Bytecode verifier](verification/smt/bytecode_verifier.py) | Static stack-height balance, branch target agreement, refinement-state consistency, and `CAP_CALL` confinement | Allow unbalanced join height, invalid target, or mismatched refinement state |
| [Backend equivalence](verification/smt/backend_equivalence.py) | Parity of error precedence, numeric traps, budget accounting, and `HostValue` outcomes across `.mjs` and `.wsbc` backends | Diverge on trap class, charge order, or non-reentrancy precedence |
| [Benchmark isolation](verification/smt/benchmark_isolation.py) | Disjoint public and hidden suites, prompt sentinel exclusion, and bounded retry stopping | Leak a hidden sentinel or allow retry after public pass |
| [Outcome taxonomy](verification/smt/outcome_taxonomy.py) | Exhaustive disjoint five-class partitioning, prefix transcript trap checks, and zero-denominator metric safety | Fold wrong-category traps into pass or divide by zero |
| [Runtime statistics](verification/smt/runtime_statistics.py) | Nearest-rank quantile ordering, non-negative interquartile spread, and clamped batch-slope monotonicity | Emit negative spread or inverted percentiles |

The archived `0.1` list-snapshot proof ([memory.py](verification/smt/memory.py)) and the `WS-000` governance decision-model proof ([ws000.py](verification/smt/ws000.py)) also run in the same `Z3` suite (`20` scripts total). Each proof requires an unsatisfiable counterexample query, a satisfiable witness, and a satisfiable faulty case alongside representative compiler regression checks. These are model proofs paired with runtime tests — they do not prove that every emitted module or bytecode image implements the model. The C++ compiler, bytecode verifier, virtual machine, proof encoding, JavaScript engine, and host environment remain part of the trusted computing base.

## Naming

**Warspite** is named after **HMS *Warspite* (03)** (*"The Grand Old Lady"*, motto *Belli Dura Despicio* — *"I despise the hard knocks of war"*), in keeping with the [JNUK-AI](https://github.com/JNUK-AI) Royal Navy naming tradition. Like the battleship, the project pairs resilience under heavy loads with clean foundational engineering designed for thorough modernisation over time — replacing fragile legacy conventions with precision, determinism, and verifiable safety.

## Licence

Warspite (including its compiler, standards, models, and proofs) is released under the [MIT License](LICENSE). ECMAScript modules emitted by the Warspite compiler, including embedded runtime guards, are unencumbered by Warspite's copyright notice requirement.
