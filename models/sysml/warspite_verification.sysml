package WarspiteVerification {
    doc /* Verification traces for Warspite. */
    private import VanguardNormative::*;

    verification def VerifySourceEncoding {
        doc /* This trace links the requirement for invalid `UTF-8` input to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-019";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyLineEndingNormalisation {
        doc /* This trace links the requirement for line ending normalisation to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-035";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifySourceSyntax {
        doc /* This trace links the requirement for maximal-munch token scanning to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-020";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyNumericLiterals {
        doc /* This trace links the requirement for numeric literal checks to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-036";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyNameSyntax {
        doc /* This trace links the requirement for value, type, and reserved names to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-090";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyTextSyntax {
        doc /* This trace links the requirement for invalid text literals to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-004";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/lexer.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyGrammar {
        doc /* This trace links the requirement for module syntax to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-091";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/parser.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyBindingScope {
        doc /* This trace links the requirement for duplicate value, type, and capability names to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-055";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyBindingMutability {
        doc /* This trace links the requirement for binding mutability and local capability rejection to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-062";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyControlFlow {
        doc /* This trace links the requirement for return paths to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-024";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/parser.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyTypeSafety {
        doc /* This trace links the requirement for compatible types to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-092";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/collections.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyEvaluationOrder {
        doc /* This trace links the requirement for operand order and short-circuiting to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-079";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/expr.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCheckedArithmetic {
        doc /* This trace links the requirement for checked integer arithmetic to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-026";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/collections.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyIntegerDivisionRemainder {
        doc /* This trace links the requirement for integer division and remainder traps to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-038";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/i64_arithmetic.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyF64OperatorRestrictions {
        doc /* This trace links the requirement for floating-point operator checks to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-039";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/collections.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyF64RuntimeExecution {
        doc /* This trace links the requirement for finite floating-point execution to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-040";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/f64_finite.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyConversionRejection {
        doc /* This trace links the requirement for rejecting automatic numeric conversions to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-041";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/calls.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyRuntimeConversions {
        doc /* This trace links the requirement for runtime conversion rounding and bounds to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-042";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/f64_finite.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyIntegerRange {
        doc /* This trace links the requirement for the integer guard to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-027";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/integer_range.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyI64RangeGuard {
        doc /* This trace links the requirement for the signed 64-bit integer guard to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-043";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/i64_arithmetic.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyF64RangeGuard {
        doc /* This trace links the requirement for the floating-point guard to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-044";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/f64_finite.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyRecordDeclarations {
        doc /* This trace links the requirement for record declarations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-045";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyRecordExpressions {
        doc /* This trace links the requirement for record literals, field accesses, and method rejection to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-064";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/expr.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyUnionDeclarations {
        doc /* This trace links the requirement for union declarations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-047";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyVariantConstruction {
        doc /* This trace links the requirement for union and built-in constructors to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-048";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/expr.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyOptionResultTypes {
        doc /* This trace links the requirement for parameterised built-in data types to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-097";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyMatchExhaustiveness {
        doc /* This trace links the requirement for exhaustive match checks to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-050";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/parser.hpp";
            smtProof = "verification/smt/match_determinism.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCapabilityDeclarations {
        doc /* This trace links the requirement for capability declarations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-067";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCapabilityConfinement {
        doc /* This trace links the requirement for second-class capability confinement to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-098";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "verification/smt/authority.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCapabilityCalls {
        doc /* This trace links the requirement for capability receiver calls to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-069";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/calls.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyListConstructionAndIntrinsics {
        doc /* This trace links the requirement for list literals and intrinsics to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-099";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/collections.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyTextIntrinsics {
        doc /* This trace links the requirement for qualified text intrinsics to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-084";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/calls.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCompositeStructuralEquality {
        doc /* This trace links the requirement for composite structural equality to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-100";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "verification/smt/structural_equality.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyCollectionAndEqualityRuntime {
        doc /* This trace links the requirement for collection and equality runtime checks to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-101";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime_collections.hpp";
            smtProof = "verification/smt/collection_bounds.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyBytesAndUtf8Intrinsics {
        doc /* This trace links the requirement for qualified byte intrinsics to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-102";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/calls.hpp";
            smtProof = "verification/smt/bytes_utf8.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyAssociativeMapIntrinsics {
        doc /* This trace links the requirement for associative map types and intrinsics to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-103";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/collections.hpp";
            smtProof = "verification/smt/canonical_map.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyBytesAndMapRuntime {
        doc /* This trace links the requirement for the bytes and map runtime to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-104";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime_collections.hpp";
            smtProof = "verification/smt/canonical_map.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyModuleBoundary {
        doc /* This trace links the requirement for exported wrapper guards to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-105";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyResourceBound {
        doc /* This trace links the requirement for the event limit to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-106";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/budget.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyMemorySafety {
        doc /* This trace links the requirement for composite and capability snapshots to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-107";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/composite_snapshot.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyDeterministicExecution {
        doc /* This trace links the requirement for scheduled event and transcript outcomes to the runtime, test, and proof. Updated Vanguard policies also link equality fuzzing and recovery gates to this requirement. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-108";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/determinism.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz,resilience,security";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers,draft_resilience,draft_security";
        }

    }
    verification def VerifyExplicitCapabilities {
        doc /* This trace links the requirement for explicit capability dispatch to the compiler, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-096";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/calls.hpp";
            smtProof = "verification/smt/authority.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }

    }
    verification def VerifyCapabilityRuntime {
        doc /* This trace links the requirement for capability runtime checks to the runtime, test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-109";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/runtime.hpp";
            smtProof = "verification/smt/capability_boundary.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyTranslationLimits {
        doc /* This trace links the requirement for block nesting limits to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-033";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/parser.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyExpressionNestingLimit {
        doc /* This trace links the requirement for expression nesting limits to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-081";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/expr.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyTypeNestingLimit {
        doc /* This trace links the requirement for type nesting limits to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-089";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/types.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }

    }
    verification def VerifyIrExpressionLowering {
        doc /* This trace links the requirement for expression arena lowering to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-111";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/ir.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyIrStatementLowering {
        doc /* This trace links the requirement for statement arena lowering to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-112";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/ir.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyIrModuleAssembly {
        doc /* This trace links the requirement for intermediate module assembly to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-113";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/ir.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyBytecodeModuleSchema {
        doc /* This trace links the requirement for bytecode module schema to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-114";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_format.hpp";
            smtProof = "verification/smt/bytecode_verifier.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyBytecodeFunctionLowering {
        doc /* This trace links the requirement for bytecode function lowering to the compiler and test. Test both the explicit payload and an empty default continuation. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-115";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_format.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz,security";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers,draft_security";
        }
    }

    verification def VerifyBytecodeEmissionAndEncoding {
        doc /* This trace links the requirement for bytecode emission and encoding to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-116";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_format.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyBytecodeBinaryDecoding {
        doc /* This trace links bytecode binary decoding to the compiler, unused-operand proof, and adverse decoder tests. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-117";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_verify.hpp";
            smtProof = "verification/smt/bytecode_verifier.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyBytecodeDeclarationVerification {
        doc /* This trace links the requirement for bytecode declaration verification to the compiler, cyclic declaration test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-118";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_verify.hpp";
            smtProof = "verification/smt/bytecode_verifier.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyBytecodeFlowVerification {
        doc /* This trace links bytecode flow verification to the compiler, join-refinement proof, and adverse verifier tests. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-119";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/bc_flow.hpp";
            smtProof = "verification/smt/bytecode_verifier.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmValueRepresentation {
        doc /* This trace links the requirement for virtual machine value representation to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-120";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_values.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmIntegerOperations {
        doc /* This trace links the requirement for virtual machine integer operations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-121";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_values.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmFloatAndConversionOperations {
        doc /* This trace links the requirement for virtual machine float operations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-122";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_values.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmListAndTextOperations {
        doc /* This trace links the requirement for virtual machine list and text operations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-123";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_ops.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmBytesAndUtf8Operations {
        doc /* This trace links the requirement for virtual machine bytes and UTF-8 operations to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-124";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_ops.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmMapAndEqualityOperations {
        doc /* This trace links the requirement for virtual machine map and equality operations to the compiler, adverse cursor test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-125";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_ops.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmInputBoundaryValidation {
        doc /* This trace links virtual machine input boundary validation to the compiler, finite float checks, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-126";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_exec.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmOutputBoundaryCloning {
        doc /* This trace links virtual machine output boundary cloning to the cached type-flag implementation and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-127";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_exec.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmInterpreterAndCapabilities {
        doc /* This trace links the requirement for virtual machine interpreter and capabilities to the compiler, adverse opcode test, and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-128";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_exec.hpp";
            smtProof = "verification/smt/backend_equivalence.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyVmJsonParsing {
        doc /* This trace links the requirement for request JSON parser to the compiler and test. Explicit digit checks cover the updated Vanguard policy. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-129";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_json_parse.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }

    verification def VerifyVmJsonValueCodec {
        doc /* This trace links the requirement for request JSON value codec to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-130";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_stdio.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }

    verification def VerifyVmStdioRunner {
        doc /* This trace links the standard-input bytecode runner to protocol error checks and scripted capability tests. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-131";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_stdio.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }

    verification def VerifyVmJsonScalarScanning {
        doc /* This trace links the atomic JSON scalar scanner to its parser component and executable regression test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-132";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_json_parse.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }

    verification def VerifyVmHostJsonOutput {
        doc /* This trace links the atomic host JSON output encoder to its component and executable regression test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-133";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/vm_out_json.hpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }

    verification def VerifyCompilerInterface {
        doc /* This trace links the requirement for the command line interface to the compiler and test. Explicit output checks cover the updated Vanguard policy. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-110";
            subsystem = "Core";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system,coverage,integration";
            testTargets = "compiler_system,compiler_coverage,compiler_ctest";
        }
    }
}
