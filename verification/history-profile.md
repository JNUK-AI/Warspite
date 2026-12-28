# Assurance history application profile 0.1 (WS-01)

This proposal uses [WS-001](../WS-001.md) Issue 0.6 without language changes.
The [executable interface](../examples/history.ws) describes one invocation.
The [contract tests](../tests/history.mjs) supply memory only.
WS-02 owns real host bindings. `VG-02` owns report semantics.
Keep the Python command as the comparison through Phase 6.

## 1. Arguments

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

**The application shall reject invalid UTF-8 in each observation.**

Read each listed position once in order. Decode with Bytes::to_utf8 without replacement or newline changes.
Stop on the first transport or encoding failure. The probe checks readability only.

## 4. Output

**The launcher shall emit the result on only the selected stream.**

Return a Reply with status and one text line with a final line feed. Encode as UTF-8 without a byte order mark.
Use standard output for zero and standard error otherwise. Do not print file data or untrusted arguments on host errors.
A failed write or runtime trap ends with status 1. Do not retry a partial write.

## 5. Failure

**The application shall distinguish usage errors from input failures.**

Return 2 with `[FAIL] usage` for bad arguments. Return 1 with `[FAIL] ` and one of
`denied`, `input`, `limit` or `encoding` for host or decoding failures.
On success the conformance probe returns 0 with `[PASS] history readable`.
The probe does not claim a valid report.

## Pilot operation map

Compare Vanguard v1 fixtures in `data/assurance-history/v1` with
`vanguard/cli.py` and `vanguard/assurance_history.py`.

| Python operation | Warspite provision and owner |
| --- | --- |
| Dispatch, parse paths, load config and select directory | Existing list and text operations, proposed Request and WS-02 launcher. Configuration affects root selection only for this report. |
| Resolve, check directory, glob, sort and read | Proposed History.open and History.read under clause 2. No ambient filesystem. |
| Decode text, parse JSON and skip non-objects | Existing bytes and text, proposed `VO-01` JSON evaluation. Preserve malformed input as an error. |
| Convert and trim IDs, reject blank IDs, compare canonical sorted JSON and `SHA-256` identities | Proposed `VG-02` application logic and shared library support. Collapse identical duplicates and reject conflicts. |
| Create directory and write missing canonical copies under truncated ID hashes | Excluded. Record the Python created-file delta separately. Never grant writes for comparison. |
| Sum numeric fields excluding booleans, count observations and compute eleven measures | Existing scalar arithmetic and records. `VG-02` supplies availability, six-place rounding, schema 1 and disabled composite score. |
| Format counts and errors, return process status | Proposed Reply and WS-02 stream binding. `VG-02` supplies decimal formatting, exact `PASS` summary and ordered `FAIL` lines for report errors. |

Exercise valid, single, empty, missing, duplicate, conflict, malformed and missing_id at report parity.
The transport probe uses the frozen single input. It deliberately stops before parsing.
