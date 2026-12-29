# Scene capability profile (WS-05)

**Issue 0.1 · Draft**

Each function takes one host object with exactly one operation of the same name.
Use the same identifiers for manual commands, bytecode and generated browser rules.

## 1. Selection

`REQ-SCENE-001`

**The scene application shall request selection only through an explicit selection grant.**

Selection uses an integer identifier from zero to 4096. Zero clears the state.
A missing grant raises a boundary error and does not change the scene.

## 2. Filtering

`REQ-SCENE-002`

**The scene application shall reject masks outside zero to seven before dispatch.**

Filtering uses a mask from zero to seven. The low bits enable component, requirement and evidence views.
Reject invalid arguments before dispatch.

## 3. Highlighting

`REQ-SCENE-003`

**The scene application shall reject unknown highlight identifiers without changing the scene.**

Highlighting uses an integer identifier from zero to 4096. Zero clears the state.
The Warspite module rejects identifiers outside zero to 4096 before dispatch.
The host checks identifier membership and permission before mutation.
The host returns false for an unavailable identifier or a denied operation without changing the scene.
