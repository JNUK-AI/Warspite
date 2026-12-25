package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001'> SourceSyntax {
        doc /* The compiler shall reject invalid tokens in source expressions. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-015'> SourceEncoding {
        doc /* The compiler shall reject invalid `UTF-8` input. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-016'> NameSyntax {
        doc /* The compiler shall reject invalid names. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-017'> TextSyntax {
        doc /* The compiler shall reject invalid text literals. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-002'> BindingScope {
        doc /* The compiler shall reject duplicate names in visible scopes. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "3";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-003'> TypeSafety {
        doc /* The compiler shall reject operands with incompatible types. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-004'> ControlFlow {
        doc /* The compiler shall reject functions with a path to the end without a return statement. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "3";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-005'> CheckedArithmetic {
        doc /* The compiler shall emit a range check for each integer arithmetic operation. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-006'> ModuleBoundary {
        doc /* The compiler shall emit argument checks for each exported function. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "5";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-007'> IntegerRange {
        doc /* The integer guard shall accept exactly the signed 32-bit values among signed 64-bit integers. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-008'> ResourceBound {
        doc /* An invocation shall consume at most 65536 charged events across validation, function entries and loop iterations. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-009'> MemorySafety {
        doc /* The list model shall preserve input storage and access only initialised elements within bounds. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.2";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-010'> DeterministicExecution {
        doc /* The execution model shall give each state and scheduled event exactly one successor or terminal outcome. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.3";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-011'> ExplicitCapabilities {
        doc /* The dispatch model shall permit host effects only with an explicit grant. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "6.4";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-012'> Grammar {
        doc /* The compiler shall reject modules that violate the grammar. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "2";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-013'> TranslationLimits {
        doc /* The compiler shall reject block or expression nesting above 128 levels. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "7.1";
            normType = "shall";
            uri = "SPEC.md";
        }
    }

    requirement def <'REQ-WS-014'> CompilerInterface {
        doc /* The compiler shall report the specified exit status and output for each command line outcome. */
        @NormativeRef {
            'standard' = "Warspite";
            volume = "0.1";
            clause = "7.2";
            normType = "shall";
            uri = "SPEC.md";
        }
    }
}
