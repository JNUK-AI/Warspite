# Executive Summary

**WS-000 Issue 0.11 · Draft**  
The [source](../../../WS-000.md#L114) and [model](../../../models/sysml/drafting_requirements.sysml) now use the same obligation verb. Vanguard takes priority over the dictionary for this one word. Use `shall` for an obligation and `shall not` for a prohibition. The change gives no release permission.

## Comparison

```mermaid
flowchart LR
    S[Source requirement] --> V{One shall?}
    V -->|Yes| C{Same sentence?}
    M[Model comment] --> C
    V -->|No| R[Reject]
    C -->|No| R
    C -->|Yes| T[Check reference fields]
```

The reader compares the two sentences after removal of the outer markup. For source sentence \(s\) and model sentence \(m\), require \(s=m\). Removing the negative word changes this result.

```mermaid
xychart-beta
    title "Requirement identifiers"
    x-axis ["Retained", "Replaced"]
    y-axis "Count" 0 --> 22
    bar [19, 3]
```

The [verification record](../../../verification/WS-000.md#L31) identifies the three changed decisions. The [results](../../reviews/WS-000-0.11-verification.md) distinguish formal decisions from tests of actual sentences. The [archive](../../../history/WS-000/0.10/sources.md) preserves the earlier wording and evidence.
