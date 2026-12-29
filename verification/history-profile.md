# Assurance history application profile 0.1 (WS-01)

**Issue 0.1 · Draft**

This proposal uses [WS-001](../WS-001.md) Issue 0.6 without language changes.
The [executable interface](../examples/history.ws) describes one invocation.
The [contract tests](../tests/history.mjs) use memory and the [Linux host](../examples/history-host.mjs).
WS-02 supplies the host bindings. `VG-02` owns report semantics.
Keep the Python command as the comparison through Phase 6.

## 1. Arguments

`REQ-HIST-001`

**The application shall reject invalid arguments before any history operation.**

After command dispatch, pass one immutable `[text]` in this order.

```
SOURCE [BUILD] [--config CONFIG] [--history-dir HISTORY]
```

A value contains 1 to 4096 UTF-16 code units, represents Unicode scalars and does not start with a hyphen.
The launcher rejects invalid UTF-8 or a null character before entry.
Reject other orders, repeated flags, missing values and extra tokens.
This subset excludes Python option abbreviations and help. The launcher owns help.
Use an empty field for each absent operand in `Request`.

Select `HISTORY` first, then `BUILD/verification/history`, then `SOURCE/build/verification/history`.
The host supplies the selected directory and validated configuration as one explicit grant.
The application cannot use paths to create grants.

## 2. Authority

`REQ-HIST-002`

**The host shall deny access outside the granted history snapshot.**

Use one fresh History per call. Match all four request fields exactly against a trusted grant before checking existence.
Do not resolve aliases or follow symbolic links. Bind entries to the snapshot to prevent replacement between listing and reading.

`open(Request)` returns Names in Unicode scalar order for direct, regular, case-sensitive `*.json` entries only.
Include hidden names. An authorised absent directory or non-directory gives an empty list.
`read(int)` takes the zero-based position in that list. Return a copy of the bytes.

Deny reads before open, after expiry, outside the list or without entry permission.
A second open invalidates access. Discard the grant on return or trap.
Use Denied for permission failures, Fault for other input errors and Limit for exceeded host budgets.

For this trial allow 256 names, 4096 code units per name and 1048576 bytes per file.
Enforce bounds before transfer. WS-001 runtime limits still apply.

## 3. Text

`REQ-HIST-003`

**The application shall reject invalid UTF-8 in each observation.**

Read each listed position once in order. Decode with Bytes::to_utf8 without replacement or newline changes.
Stop on the first transport or encoding failure. The probe checks readability only.

## 4. Output

`REQ-HIST-004`

**The launcher shall emit the result on only the selected stream.**

Return a Reply with status and one text line with a final line feed. Encode as UTF-8 without a byte order mark.
Use standard output for zero and standard error otherwise. Do not print file data or untrusted arguments on host errors.
A failed write or runtime trap ends with status 1. Do not retry a partial write.

## 5. Failure

`REQ-HIST-005`

**The application shall distinguish usage errors from input failures.**

Return 2 with `[FAIL] usage` for bad arguments. Return 1 with `[FAIL] ` and one of
`denied`, `input`, `limit` or `encoding` for host or decoding failures.
On success the conformance probe returns 0 with `[PASS] history readable`.
The probe does not claim a valid report.

## 6. Invocation lifetime

`REQ-HIST-006`

**The launcher shall revoke the snapshot when each invocation returns or traps.**

The trusted caller supplies a separate, complete Request. A missing grant denies access.
The caller validates configuration before granting the tuple. The host treats the configuration field as a label.
Never read the configuration file through History.

Use Linux directory descriptors to anchor each component. Reject parent traversal and symbolic links.
Capture regular files in sorted order before returning names. A read returns the saved bytes or saved error.
A failed open consumes the grant. Each invocation gets independent state.

Map execution budget exhaustion to limit and other traps to input. Never retry a failed stream write.

## 7. Document decoding

`REQ-HIST-007`

**The decoder shall preserve syntax failures separately from transport and encoding failures.**

The optional Codec accepts one validated document. The VictoriOS JSON parser returns fields for an object and Skip for other roots.
Preserve signed integers, finite floating values, strings and booleans. Represent other field values as serialised JSON text.
A syntax failure carries the native reason, zero-based byte offset and the pilot character position.

For a trailing object comma select the comma before whitespace and the closing brace. Count Unicode scalars before that position.
The check command stops on the first failed document with status 1 and `[FAIL] syntax` for a syntax error.
It returns `[PASS] history decoded` on success. Keep the original transport probe available independently.
The caller formats report diagnostics in `VG-02`.

The optional bridge [history-json.cpp](../examples/history-json.cpp) builds through [build-history.sh](../examples/build-history.sh) outside the standalone compiler inventory.

## Pilot operation map

Compare Vanguard v1 fixtures in `data/assurance-history/v1` with
`vanguard/cli.py` and `vanguard/assurance_history.py`.

| Python operation | Warspite provision and owner |
| --- | --- |
| Dispatch, parse paths, load config and select directory | Existing list and text operations, Request and WS-02 launcher. Configuration affects root selection only for this report. |
| Resolve, check directory, glob, sort and read | History.open and History.read under clause 2. No ambient filesystem. |
| Decode text, parse JSON and skip non-objects | Existing bytes and text, VictoriOS JSON through Codec. Preserve malformed input as an error. |
| Convert and trim IDs, reject blank IDs, compare canonical sorted JSON and `SHA-256` identities | Proposed `VG-02` application logic and shared library support. Collapse identical duplicates and reject conflicts. |
| Create directory and write missing canonical copies under truncated ID hashes | Excluded. Record the Python created-file delta separately. Never grant writes for comparison. |
| Sum numeric fields excluding booleans, count observations and compute eleven measures | Existing scalar arithmetic and records. `VG-02` supplies availability, six-place rounding, schema 1 and disabled composite score. |
| Format counts and errors, return process status | Reply and WS-02 stream binding. `VG-02` supplies decimal formatting, exact `PASS` summary and ordered `FAIL` lines for report errors. |

Exercise valid, single, empty, missing, duplicate, conflict, malformed and missing_id at report parity.
The transport probe uses the frozen single input. It deliberately stops before parsing.
