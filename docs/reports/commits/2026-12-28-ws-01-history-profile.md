# Assurance history profile (WS-01)

## Executive Summary

The history probe checks arguments before it requests a read grant.
Thirty integration cases exercise the compiled Warspite application with a memory host.
The profile maps each pilot operation to an existing capability or a later work package.

## Architecture and Behaviour

```mermaid
flowchart LR
    Args[Arguments] --> Check{Valid request}
    Check -->|No| Usage[Usage error]
    Check -->|Yes| Grant[Open snapshot]
    Grant --> Read[Read by index]
    Read --> Decode[Decode text]
    Decode --> Reply[Return status and line]
```

## Formal Model and Analysis

Four Boolean conditions control a single read in the test model.
The host needs an open snapshot, a matching grant, a valid position and permission to read.

$$
N = 2^4 = 16, \qquad N_{allowed}=1
$$

## Quantitative Results

```mermaid
xychart-beta
    title "Read outcomes in the bounded model"
    x-axis ["Allowed", "Denied"]
    y-axis "Cases" 0 --> 16
    bar [1, 15]
```

## Verification Evidence

Both verification profiles passed 408 conformance tests.
The full matrix passed all 20 gates. The integration gate measured 30 application cases.
The [review record](../../reviews/WS-01-history.md) lists the toolchain and run identifiers.

## Risks and Limits

The memory host cannot establish filesystem isolation or process output behaviour.
The next host implementation must check path selection and snapshot lifetime on real files.
The technical result leaves the human review decision open.
