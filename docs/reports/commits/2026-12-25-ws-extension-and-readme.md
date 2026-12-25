## Executive Summary

This commit adopts `.ws` as the conventional Warspite source file extension in `SPEC.md` section 7.2, renames `examples/cart.wsp` to `examples/cart.ws`, updates compiler usage diagnostics, CMake, tests, and launch records, and adds the HMS *Warspite* emblem at `docs/assets/warspite-emblem.webp`. It also rewrites `README.md` to present Warspite as an experimental JavaScript replacement built for AI-era code generation and verification, moves contributor workflow directives into `AGENTS.md`, and updates `verification/standard.py` to permit visual assets under `docs/assets/`.

## Architecture and CLI Interface Flow

The compiler accepts either a file path (conventionally `.ws`) or `-` for standard input, emits a standalone ECMAScript module (`.mjs`) on success, and enforces deterministic exit statuses (`0`, `1`, `2`). Repository file auditing delegates non-manifest checks to `informative_path`, accepting `.webp`, `.svg`, and `.png` assets under `docs/assets/` whilst rejecting stray untraced files and keeping `audit_files` within the `CC-004` complexity limit (`<= 12`).

```mermaid
flowchart TD
    Args["CLI invocation: warspite <arg>"] --> Check{"argc == 2?"}
    Check -->|No| Usage["stderr: usage: warspite file.ws | - (exit 2)"]
    Check -->|Yes| Source{"arg == '-'?"}
    Source -->|Yes| Stdin["Read standard input"]
    Source -->|No| File["Open file path (e.g. examples/cart.ws)"]
    File -->|Missing| Err["stderr: <path>:cannot open input (exit 1)"]
    Stdin --> Compile["Compiler::compile(source)"]
    File --> Compile
    Compile -->|Valid| Out["stdout: ES module .mjs (exit 0)"]
    Compile -->|Invalid| Err2["stderr: diagnostic (exit 1)"]
```

## Formal Verification Model

The `verification/ws000-register.json` launch plan binds every compiler invocation in `test_warspite.py` and `test_foundations.py` to exact arguments, input SHA-256 digests, output digests, diagnostic digests, and exit statuses. Updating the usage string (`file.ws`) and example path (`examples/cart.ws`) preserves equivalence between file and stream execution:

$$
N_{\text{launches}} = 45, \quad H(\text{out}(\text{examples/cart.ws})) = H(\text{out}(\text{stdin}))
$$

Updated diagnostic hashes match the exact UTF-8 byte outputs emitted by `src/compiler/main.cpp` for positions 10, 11, and 12:

$$
H(\text{usage}) = \text{6e98eef9\ldots 47aa}, \quad H(\text{missing}) = \text{a90c27df\ldots c7d3}
$$

Because line count and branch structure in `src/compiler/main.cpp` remain unchanged, the host coverage denominators remain invariant:

$$
L = 313, \quad F = 30, \quad B = 1004
$$

## Quantitative Findings and Metrics

```mermaid
xychart-beta
    title "Verified Counts After .ws Extension Update"
    x-axis ["Linked tests", "Z3 searches", "Traced symbols", "CLI launches", "STE100 files"]
    y-axis "Count" 0 --> 400
    bar [384, 325, 140, 45, 26]
```

| Metric | Value | Notes |
| --- | --- | --- |
| Remaining `.wsp` occurrences | 0 | Active codebase excluding immutable `history/` and `docs/reviews/` |
| `ASD-STE100` prose check | 26 files, 2165 sentences | +1 sentence in `SPEC.md` section 7.2 |
| Python / C++23 coding standards | 16 Python, 3 C++23 | 0 findings, 0 exemptions on both `libclang` and `json` backends |
| `Z3` `ws000.py` proof time | 75.821 s | 325 searches; 2000 ms per query; 90 s cap |
| Full test matrix | 15 gates, 11/11 categories | 0 waivers; peak RSS 256992 kB (`compiler_sanitisers`) |

## Verification Evidence

- **Red-before-green tests**: `python3 -m unittest -v verification.test_standard` failed on `docs/assets/warspite-emblem.webp` before adding `informative_path` in `verification/standard.py`, and `python3 -m unittest -v test_warspite.Tests.test_interface` failed on `usage: warspite file.wsp | -` before updating `src/compiler/main.cpp`.
- **Unit, CTest, and format checks**: `test_warspite` (7/7), `verification.test_standard` (7/7), `ctest -L compiler` (`cart_module`), and WebKit formatting (3 files) all passed.
- **Dual C++23 AST backend parity (`clang++` 22.1.8)**: Both `libclang` and `json` (with `clang_timeout_s = 120.0`) reported `python=16, cpp=3, cpp23_exemptions=0, findings=0`.
- **Full sanitised run**: `ASAN_OPTIONS=detect_leaks=0 WARSPITE_SANITISE=ON CXX=/usr/bin/clang++ sh verify.sh` exited 0 across all 39 requirements, 140 traced symbols, 6 SMT scripts, 15 matrix gates, and all five independent Vanguard checks (`format`, `doxygen`, `code-standards`, `coverage`, `sanitisers`).
- **Release decision**: `build/verification/ws000-decision.json` records `passed: true`, `complete: true`, `eligible: false`, and `priority: 2` (awaiting human review). Memory leak detection remained disabled (`ASAN_OPTIONS=detect_leaks=0`).
