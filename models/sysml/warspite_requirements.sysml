package WarspiteRequirements {
    doc /* Normative requirements for Warspite. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-001-019'> SourceEncoding {
        doc /* The compiler shall reject invalid `UTF-8` input. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "1";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-035'> LineEndingNormalisation {
        doc /* The compiler shall replace carriage return sequences with single line feeds before tokenisation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "2";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-020'> SourceSyntax {
        doc /* The compiler shall select the longest valid token at each source position. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "3";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-036'> NumericLiterals {
        doc /* The compiler shall reject malformed or out-of-range numeric literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "4";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-021'> NameSyntax {
        doc /* The compiler shall reject invalid value names, type names, or reserved names. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "5";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-004'> TextSyntax {
        doc /* The compiler shall reject invalid text literals. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "6";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-022'> Grammar {
        doc /* The compiler shall reject modules that do not obey the defined grammar. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "7";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-023'> BindingScope {
        doc /* The compiler shall reject duplicate value names or type names in visible scopes. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "8";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-034'> BindingMutability {
        doc /* The compiler shall reject assignment to an immutable binding or record field. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "9";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-024'> ControlFlow {
        doc /* The compiler shall reject functions that can finish without a return statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "10";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-025'> TypeSafety {
        doc /* The compiler shall reject expressions, calls, or assignments with incompatible types. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "11";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-037'> EvaluationOrder {
        doc /* The compiler shall preserve left-to-right operand evaluation and logical short-circuiting. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "12";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-026'> CheckedArithmetic {
        doc /* The compiler shall emit range checks for each `int` and `i64` arithmetic operation. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "13";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-038'> IntegerDivisionRemainder {
        doc /* The integer division helpers shall trap zero divisors and signed minimum overflow. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "14";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-039'> F64OperatorRestrictions {
        doc /* The compiler shall reject equality and remainder operators on `f64` operands. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "15";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-040'> F64RuntimeExecution {
        doc /* The floating-point runtime shall produce canonical finite `IEEE-754` results for arithmetic and tolerance operations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "16";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-041'> ConversionRejection {
        doc /* The compiler shall reject automatic conversions between `int`, `i64`, and `f64`. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "17";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-042'> RuntimeConversions {
        doc /* The conversion helpers shall enforce ties-to-even rounding and target integer range bounds. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "18";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-027'> IntegerRange {
        doc /* The integer guard shall accept only signed 32-bit integer values from `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "19";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-043'> I64RangeGuard {
        doc /* The signed 64-bit integer guard shall accept only signed 64-bit values from `BigInt` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "20";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-044'> F64RangeGuard {
        doc /* The floating-point guard shall accept only finite `IEEE-754` `Number` inputs. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "21";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-045'> RecordDeclarations {
        doc /* The compiler shall reject empty, cyclic, or reserved-field `record` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "22";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-046'> RecordExpressions {
        doc /* The compiler shall reject invalid `record` literals or unknown field accesses. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "23";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-047'> UnionDeclarations {
        doc /* The compiler shall reject empty, duplicate-variant, or cyclic `union` declarations. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "24";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-048'> VariantConstruction {
        doc /* The compiler shall reject invalid union, `Option`, or `Result` variant constructors. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "25";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-049'> OptionResultTypes {
        doc /* The compiler shall validate type arguments on `Option` and `Result` type expressions. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "26";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-050'> MatchExhaustiveness {
        doc /* The compiler shall reject non-exhaustive, duplicate, or redundant `match` arms. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "27";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-028'> ModuleBoundary {
        doc /* The compiler shall emit argument count and value checks for each exported function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "28";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-029'> ResourceBound {
        doc /* An invocation shall consume at most 65536 charged events across boundary checks, calls, and loops. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "29";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-030'> MemorySafety {
        doc /* The boundary model shall preserve caller storage and copy only own data properties. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "30";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-031'> DeterministicExecution {
        doc /* The execution model shall give each state and scheduled event one outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "31";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-032'> ExplicitCapabilities {
        doc /* The dispatch model shall permit host effects only with an explicit grant. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "32";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-033'> TranslationLimits {
        doc /* The compiler shall reject block nesting above 128 levels inside a function. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "33";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-051'> ExpressionNestingLimit {
        doc /* The compiler shall reject expression nesting above 128 levels inside a statement. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "34";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-052'> TypeNestingLimit {
        doc /* The compiler shall reject type nesting above 128 levels in a type expression. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "35";
            normType = "shall";
            uri = "WS-001.md";
        }
    }

    requirement def <'REQ-WS-001-017'> CompilerInterface {
        doc /* The compiler shall report the specified exit status and output for each command line outcome. */
        @NormativeRef {
            'standard' = "WS-001";
            volume = "0.2";
            clause = "36";
            normType = "shall";
            uri = "WS-001.md";
        }
    }
}
