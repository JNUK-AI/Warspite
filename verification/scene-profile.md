# Scene capability profile (WS-05)

Each function takes one host object with exactly one operation of the same name.
Selection and highlighting use an integer identifier from zero to 4096. Zero clears the state.

Filtering uses a mask from zero to seven. The low bits enable component, requirement and evidence views.

Reject invalid arguments before dispatch. The host checks membership and permission before mutation.
It returns false for an unavailable identifier or a denied operation.

A missing grant raises a boundary error. Neither case changes the scene.
Use the same identifiers for manual commands, bytecode and generated browser rules.
