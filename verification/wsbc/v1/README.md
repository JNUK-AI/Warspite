# WSBC compatibility corpus v1 (WS-03)

The reference is Warspite `7de0b949540564188ad6406ad62866a3cda06def`.
[WS-001 issue 0.6](../../../WS-001.md) sections 50 to 67 govern encoding, verification and host calls.
This corpus freezes observations. It grants no authority to change the language.

## Host contract

1. Decode the complete little-endian version 1 module with zero flags.
2. Verify declarations and control flow before invoking an export or callback.
3. Bind only the capability arguments in each call. Dispatch synchronously in transcript order.
4. Start each call with 65536 units. Return the charged amount on success and on traps.
5. Preserve completed host operations on failure. Clear the active frame and invocation state before the next call.
6. Compare tagged values exactly, including signed integer strings, byte data and Unicode code units.

The JSON transport uses `--run-bc -`. Send one object with `bc_hex` and `calls` on standard input.
A verified batch returns status zero and a single object with an `outcomes` array.
Check each outcome against the matching entry in `corpus.json`. Compare the entire transcript including arguments and results.
For each rejected module require process status 1, no standard output and a diagnostic.
No callback may run for a rejected module. A call error inside a valid batch remains an outcome.

## Replay

```sh
node verification/wsbc/replay.mjs build/warspite
```

Add a standalone host executable as the second argument to replay frozen bytes in another implementation.
Use a dash as the first argument to omit compiler checks for a standalone deployment.
The replay never regenerates expected results. Preserve this directory when publishing a new version.
