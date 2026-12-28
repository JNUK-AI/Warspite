# WS-01 assurance history contract verification

This engineering record covers the [application profile](../../verification/history-profile.md).
The Warspite baseline was `8560a24`. Vanguard was `4aaa70e59005e1c3584669ef3e1dd5796cb43840`.
Use the toolchain in `build/vanguard-tools` for this workspace. The shared Syster digest differed from the lock.

```sh
export VANGUARD_DIR="$PWD/tools/vanguard"
export VANGUARD_TOOLS_DIR="$PWD/build/vanguard-tools"
sh verify.sh
WARSPITE_SANITISE=ON sh verify.sh
node tests/history.mjs build/sanitised/warspite
```

| Run | Observed result |
| --- | --- |
| Normal `764046cb9f8e489b9b40e4736200d203` | 408 conformance tests passed |
| Sanitised `bedc9433e7544b4abcc19df45fee2531` | 408 conformance tests passed again with instrumentation |
| Both matrices | 20 gates passed across 11 categories without waivers. Each measured 30 history cases. |
| Independent checks | Format, Doxygen, code standards, coverage and sanitisers passed. The libclang inventory covered 22 C++ files. Python covered 50 files. |

All five runtime traces link to the history integration gate.
The additional read model covers 16 combinations of open state, grant match, index validity and permission.
One combination permits data. Omitting the permission check admits one forbidden case.
The probe also passed 30 cases with the sanitised compiler directly.
The single input matches the previously delegated Vanguard fixture byte for byte.
The approved routing table has no WS-01 task.

The memory host tests the interface and generated JavaScript. It cannot establish filesystem isolation or real process output behaviour.
WS-02 needs to check path selection, file replacement, grant lifetime and stream failures on the actual host.
The report comparison belongs to VG-02. The WS-000 decision records a technical pass and no human reviews.
Release eligibility remains blocked.
