# Portable applications and bytecode compatibility

## Executive Summary

The history and scene applications need explicit grants for each operation.
The native runtime and generated modules now share a compatibility corpus.
The compiler also preserves the continuation after an empty default arm.

## Architecture and Behaviour

```mermaid
flowchart LR
    Source --> Compiler
    Compiler --> Bytecode
    Compiler --> ECMAScript
    Bytecode --> Replay
    ECMAScript --> Replay
```

## Formal Model and Analysis

The frozen corpus contains thirteen calls and nine invalid modules. The regression checks both outcomes of the optional value.

$$
N = 13 + 9 = 22
$$

## Quantitative Results

```mermaid
xychart-beta
    title "Reference counts"
    x-axis ["Calls", "Invalid modules"]
    y-axis "Count" 0 --> 13
    bar [13, 9]
```

## Verification Evidence

Both normal and sanitised verification passed 408 tests. The matrix passed all 22 gates.
The [incident record](../../../verification/escapes/ESC-2026-001.json) describes the default arm regression.
The history gate checks both outcomes with a deadline and exact resource charges.

## Risks and Limits

The prior compiler requires explicit alternatives in the shared history pilot. Human review remains open.
