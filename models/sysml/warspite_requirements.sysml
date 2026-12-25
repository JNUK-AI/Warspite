package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001-001'> SourceEncoding {
        doc /* The compiler shall reject invalid `UTF-8` input. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-002'> SourceSyntax {
        doc /* The compiler shall reject invalid tokens in source expressions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "2";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-003'> NameSyntax {
        doc /* The compiler shall reject invalid names. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "3";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-004'> TextSyntax {
        doc /* The compiler shall reject invalid text literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-005'> Grammar {
        doc /* The compiler shall reject modules that violate the grammar. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "5";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-006'> BindingScope {
        doc /* The compiler shall reject duplicate names in visible scopes. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "6";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-018'> BindingMutability {
        doc /* The compiler shall reject assignment to an immutable binding. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "7";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-007'> ControlFlow {
        doc /* The compiler shall reject functions with a path to the end without a return statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "8";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-008'> TypeSafety {
        doc /* The compiler shall reject operands with incompatible types. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "9";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-009'> CheckedArithmetic {
        doc /* The compiler shall emit a range check for each integer arithmetic operation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "10";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-010'> IntegerRange {
        doc /* The integer guard shall accept exactly the signed 32-bit values among signed 64-bit integers. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "11";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-011'> ModuleBoundary {
        doc /* The compiler shall emit argument checks for each exported function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "12";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-012'> ResourceBound {
        doc /* An invocation shall consume at most 65536 charged events across validation, function entries and loop iterations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "13";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-013'> MemorySafety {
        doc /* The list model shall preserve input storage and access only initialised elements within bounds. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "14";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-014'> DeterministicExecution {
        doc /* The execution model shall give each state and scheduled event exactly one successor or terminal outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "15";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-015'> ExplicitCapabilities {
        doc /* The dispatch model shall permit host effects only with an explicit grant. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "16";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-016'> TranslationLimits {
        doc /* The compiler shall reject block or expression nesting above 128 levels. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "17";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-017'> CompilerInterface {
        doc /* The compiler shall report the specified exit status and output for each command line outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.1";
            clause = "18";
            normType = "shall";
            uri = "WS-001.md";
        }
    }
}
