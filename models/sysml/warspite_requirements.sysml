package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001-019'> SourceEncoding {
        doc /* The compiler shall reject invalid `UTF-8` input. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "1";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-035'> LineEndingNormalisation {
        doc /* The compiler shall replace carriage return sequences with single line feeds before tokenisation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "2";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-020'> SourceSyntax {
        doc /* The compiler shall select the longest valid token at each source position. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "3";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-036'> NumericLiterals {
        doc /* The compiler shall reject malformed or out-of-range numeric literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "4";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-053'> NameSyntax {
        doc /* The compiler shall reject invalid value names, type names, or reserved names. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "5";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-004'> TextSyntax {
        doc /* The compiler shall reject invalid text literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "6";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-054'> Grammar {
        doc /* The compiler shall reject modules that do not obey the defined grammar. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "7";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-055'> BindingScope {
        doc /* The compiler shall reject duplicate value names, type names, or capability names in visible scopes. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "8";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-062'> BindingMutability {
        doc /* The compiler shall reject local capability bindings and assignment to an immutable binding or record field. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "9";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-024'> ControlFlow {
        doc /* The compiler shall reject functions that can finish without a return statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "10";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-056'> TypeSafety {
        doc /* The compiler shall reject expressions, calls, or assignments with incompatible types. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "11";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-063'> EvaluationOrder {
        doc /* The compiler shall preserve left-to-right operand evaluation and logical short-circuiting. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "12";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-026'> CheckedArithmetic {
        doc /* The compiler shall emit range checks for each `int` and `i64` arithmetic operation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "13";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-038'> IntegerDivisionRemainder {
        doc /* The integer division helpers shall trap zero divisors and signed minimum overflow. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "14";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-039'> F64OperatorRestrictions {
        doc /* The compiler shall reject equality and remainder operators on `f64` operands. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "15";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-040'> F64RuntimeExecution {
        doc /* The floating-point runtime shall produce canonical finite `IEEE-754` results for arithmetic and tolerance operations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "16";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-041'> ConversionRejection {
        doc /* The compiler shall reject automatic conversions between `int`, `i64`, and `f64`. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "17";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-042'> RuntimeConversions {
        doc /* The conversion helpers shall enforce ties-to-even rounding and target integer range bounds. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "18";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-027'> IntegerRange {
        doc /* The integer guard shall accept only signed 32-bit integer values from `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "19";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-043'> I64RangeGuard {
        doc /* The signed 64-bit integer guard shall accept only signed 64-bit values from `BigInt` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "20";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-044'> F64RangeGuard {
        doc /* The floating-point guard shall accept only finite `IEEE-754` `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "21";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-045'> RecordDeclarations {
        doc /* The compiler shall reject empty, cyclic, or reserved-field `record` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "22";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-064'> RecordExpressions {
        doc /* The compiler shall reject invalid `record` literals, unknown field accesses, or record method calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "23";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-047'> UnionDeclarations {
        doc /* The compiler shall reject empty, duplicate-variant, or cyclic `union` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "24";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-048'> VariantConstruction {
        doc /* The compiler shall reject invalid union, `Option`, or `Result` variant constructors. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "25";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-065'> OptionResultTypes {
        doc /* The compiler shall validate data type arguments on `Option` and `Result` type expressions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "26";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-050'> MatchExhaustiveness {
        doc /* The compiler shall reject non-exhaustive, duplicate, or redundant `match` arms. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "27";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-067'> CapabilityDeclarations {
        doc /* The compiler shall reject empty, duplicate-operation, reserved-operation, or capability-typed `capability` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "28";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-068'> CapabilityConfinement {
        doc /* The compiler shall reject `capability` types outside module function parameter lists. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "29";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-069'> CapabilityCalls {
        doc /* The compiler shall validate receiver capability types, operation names, and argument types on capability calls. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "30";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-057'> ModuleBoundary {
        doc /* The compiler shall emit re-entrancy, argument count, and value checks for each exported function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "31";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-058'> ResourceBound {
        doc /* An invocation shall consume at most 65536 charged events across boundary checks, calls, and loops. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "32";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-059'> MemorySafety {
        doc /* The boundary model shall preserve caller storage and copy only own data or function properties. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "33";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-060'> DeterministicExecution {
        doc /* The execution model shall give each state, scheduled event, and transcript step one outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "34";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-061'> ExplicitCapabilities {
        doc /* The dispatch model shall permit host effects only through an explicit capability parameter. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "35";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-070'> CapabilityRuntime {
        doc /* The capability runtime shall reject re-entrant module calls, host exceptions, and invalid capability return values. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "36";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-033'> TranslationLimits {
        doc /* The compiler shall reject block nesting above 128 levels inside a function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "37";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-066'> ExpressionNestingLimit {
        doc /* The compiler shall reject expression nesting above 128 levels inside a statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "38";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-052'> TypeNestingLimit {
        doc /* The compiler shall reject type nesting above 128 levels in a type expression. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "39";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-017'> CompilerInterface {
        doc /* The compiler shall report the specified exit status and output for each command line outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.3";
            clause = "40";
            normType = "shall";
            uri = "WS-001.md";
        }
    }
}
