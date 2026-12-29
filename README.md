![Warspite emblem](docs/assets/warspite-emblem.webp)

# Warspite

**Warspite** is an experimental programming language and a clean-slate candidate for replacing JavaScript. It targets eventual functional parity through explicit types, checked arithmetic, zero ambient authority, deterministic execution, and machine-checked contracts.

It is also designed for **AI-era software engineering**. A compact, unambiguous grammar and explicit interfaces help people and AI agents review, generate, compose, and verify code without silent coercions or wrong answers. Version `0.6` is a draft, not a finished JavaScript replacement.

## At a Glance

| Dimension | Current position |
| :--- | :--- |
| **Language** | [WS-001 `0.6`](WS-001.md): static types, immutable data, explicit capabilities, collections, bytes, and maps |
| **Backends** | ECMAScript `.mjs` modules and canonical `.wsbc` bytecode with a deterministic C++23 virtual machine |
| **Compatibility** | [WSBC v1 corpus and host contract](verification/wsbc/v1/README.md) for compiler and standalone host replay |
| **Application pilot** | [WS-01 assurance history profile](verification/history-profile.md) and [WS-02 Linux bindings](examples/history-host.mjs) with VictoriOS JSON |
| **Benchmarks** | [WS-002 `0.1`](WS-002.md): controlled AI and runtime comparisons with replayable transcripts |
| **Evidence** | SysML traces, Z3 model proofs, differential tests, fuzzing, coverage, sanitisers, and accessibility checks |

---

## Quick Start

The compiler requires C++23 and CMake 3.20 or later. Node.js 22 executes the emitted JavaScript module; it is not a compiler dependency.

```sh
cmake -S . -B build
cmake --build build
build/warspite examples/cart.ws > build/cart.mjs
node --input-type=module -e 'import {shipping} from "./build/cart.mjs"; console.log(shipping([2500, 2499], false))'
```

The expected output is `495`. Calling `shipping([2500, 2500], false)` returns `0`. Warspite source uses the `.ws` extension and remains the source of truth; do not edit generated `.mjs` files. Use `build/warspite -` to compile from standard input.

To emit canonical bytecode instead:

```sh
build/warspite --target=bc examples/cart.ws > build/cart.wsbc
```

Use `--run -` for source JSON calls and `--run-bc -` with a `bc_hex` envelope for verified bytecode execution. The embedded virtual machine needs no Node.js runtime.

### Read an assurance history directory (WS-02)

Use Linux with `/proc`, Node.js 22 and a C++23 compiler.
The [build script](examples/build-history.sh) uses `../victorios/userspace/libs/json`.
Set `VICTORIOS_JSON_DIR` to select a different checkout of that library.

```sh
sh examples/build-history.sh
mkdir -p build/history-demo
printf '%s' '{"observation_id":"OBS-1","escapes_total":3,"escapes_prevented":2}' >build/history-demo/0.json
WARSPITE_HISTORY_GRANT='{"source":".","build":"","config":"","history":"build/history-demo"}' \
    node examples/history-cli.mjs . --history-dir build/history-demo
node tests/history.mjs build/warspite build/history-json
```

The command prints `[PASS] history decoded`. Omit the grant to exercise `[FAIL] denied`.
The command checks readability and syntax. VG-02 owns the report and observation policy.

The trusted launcher supplies all four fields of one authorised request, including empty strings.
Validate configuration before supplying the grant. The host treats its name as a label.
Keep the grant separate from untrusted arguments. Anyone who controls the process environment controls the grant.
The [application profile](verification/history-profile.md) defines path precedence, snapshot limits and status codes.

Applications can import [runHistory and historyCodec](examples/history-host.mjs) and supply their own trusted entry point.
The [Warspite source](examples/history.ws) exports `probe` for transport, `document` for typed decoding and `check` for both.
The host starts one local VictoriOS codec process per document. It sends the file bytes through standard input.
The generated ECMAScript module keeps its 65536-unit execution budget. This can stop a call before the file size limit.
The standard matrix exercises real files and uses a test codec when the sibling library is absent.
Pass the helper path explicitly as above to require native decoding.

---

## One Compiler, Two Execution Paths

![Warspite source lowering to ECMAScript and verified bytecode backends](docs/assets/warspite-backends.svg)

- **JavaScript path:** the compiler emits self-contained ECMAScript modules with explicit numeric, collection, and host-boundary mappings.
- **Bytecode path:** canonical `.wsbc` modules pass mandatory static verification before iterative execution on the C++23 virtual machine.
- **Shared contract:** both backends answer to the same SysML requirements and differential parity suite.

### Four Design Rules

| Rule | What it means |
| :--- | :--- |
| **Explicit types** | No `null`, `undefined`, or implicit numeric conversions. Integer overflow traps; finite `f64` comparisons use `F64::near`. |
| **Local reasoning** | Explicit signatures, immediate `let`/`var` initialisation, declaration-before-use, and exhaustive `match` keep interfaces reviewable. |
| **Explicit authority** | Functions without `capability` parameters are pure. Host effects use second-class handles with non-reentrant dispatch ([section 42](WS-001.md#42-explicit-capabilities)). |
| **Bounded execution** | Left-to-right evaluation, nesting limits, validated composite boundaries, and a `65536`-event invocation budget make behaviour deterministic ([section 39](WS-001.md#39-resource-limit)). |

### One Small Example

[examples/cart.ws](examples/cart.ws) uses minor currency units, immutable and mutable locals, and list iteration:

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

`subtotal(items)` runs before the conditional short-circuit. Every element and intermediate addition is therefore checked even when `member` is `true`.

---

## Language and Roadmap

| Milestone | Delivered in the current draft |
| :--- | :--- |
| **`0.2`–`0.5`** | Records, unions, rich numerics, tagged results, capabilities, collections, text, immutable bytes, and canonical maps |
| **`0.6`** | Canonical bytecode, static structural verification, an iterative virtual machine, and backend differential evidence |
| **WS-002 `0.1`** | `12` matched tasks on `4` targets, a `5`-class wrong-answer taxonomy, and replayable `20`-key JSON Lines transcripts |

Declaring `1.0` requires explicit version selection, independent conformance suites, and a migration path for breaking changes. Full JavaScript parity remains a target rather than a current claim.

---

## Verification

![Warspite standards, proofs, execution, backend comparison, and review flow](docs/assets/warspite-verification.svg)

After cloning, initialise Vanguard and run both verification profiles:

```sh
git submodule update --init tools/vanguard
sh verify.sh
WARSPITE_SANITISE=ON sh verify.sh
```

The runner builds the compiler, generates Doxygen XML, checks SysML traces, runs Z3 proofs, and executes Python and Node conformance tests. The sanitised profile uses a separate AddressSanitizer and UndefinedBehaviorSanitizer build. See [AGENTS.md](AGENTS.md) for tool paths and the contributor workflow.

The `19` scripts in [verification/smt](verification/smt/) cover numeric safety, finite floating point, composite snapshots, canonical maps, structural equality, resource bounds, determinism, capabilities, bytecode verification, backend equivalence, benchmark isolation, outcome taxonomy, runtime statistics, and WS-000 governance. Model proofs require a counterexample query, a witness, and a faulty variant alongside runtime regressions.

These proofs do not show that every emitted module implements its model. The compiler, verifier, virtual machine, proof encoding, JavaScript engine, and host remain part of the trusted computing base. The [traceability matrix](build/verification/traceability_matrix.md) links requirements to evidence; current gaps and external blockers are recorded in [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md).

---

## Standards and Contributor Documents

- **Language:** [WS-001](WS-001.md), its [register](verification/ws001-register.json), and its [verification record](verification/WS-001.md).
- **Standards process:** [WS-000](WS-000.md), its [verification record](verification/WS-000.md), and the [Issue 0.16 review](docs/reviews/WS-000-0.16.md).
- **Controlled benchmarks:** [WS-002](WS-002.md), its [register](verification/ws002-register.json), and its [verification record](verification/WS-002.md).
- **Contributors:** [AGENTS.md](AGENTS.md), [design proposals](docs/proposals/), and [design reviews](docs/reviews/).

---

## Naming

**Warspite** is named after **HMS *Warspite* (03)** (*"The Grand Old Lady"*, motto *Belli Dura Despicio* — *"I despise the hard knocks of war"*).

Like the battleship, the project pairs resilience under heavy loads with clean foundational engineering designed for thorough modernisation over time — replacing fragile legacy conventions with precision, determinism, and verifiable safety.

## Licence

Warspite, including its compiler, standards, models, and proofs, is released under the [MIT License](LICENSE). Emitted ECMAScript modules, including embedded runtime guards, are unencumbered by Warspite's copyright notice requirement.
