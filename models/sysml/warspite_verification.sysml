package WarspiteVerification {
    doc /* Verification traces for Warspite. */
    private import VanguardNormative::*;

    verification def VerifySourceEncoding {
        doc /* This trace links the requirement for invalid `UTF-8` input to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-001";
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

    verification def VerifySourceSyntax {
        doc /* This trace links the requirement for invalid tokens to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-002";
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

    verification def VerifyNameSyntax {
        doc /* This trace links the requirement for invalid names to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-003";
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

    verification def VerifyTextSyntax {
        doc /* This trace links the requirement for invalid text literals to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-004";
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

    verification def VerifyGrammar {
        doc /* This trace links the requirement for module syntax to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-005";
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

    verification def VerifyBindingScope {
        doc /* This trace links the requirement for duplicate names to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-006";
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

    verification def VerifyBindingMutability {
        doc /* This trace links the requirement for immutable bindings to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-018";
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

    verification def VerifyControlFlow {
        doc /* This trace links the requirement for return paths to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-007";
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

    verification def VerifyTypeSafety {
        doc /* This trace links the requirement for operand types to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-008";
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

    verification def VerifyCheckedArithmetic {
        doc /* This trace links the requirement for arithmetic results to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-009";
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

    verification def VerifyIntegerRange {
        doc /* This trace links the requirement for the integer range to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-010";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/integer_range.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_warspite.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }
    }

    verification def VerifyModuleBoundary {
        doc /* This trace links the requirement for function arguments to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-011";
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
        doc /* This trace links the requirement for the limit on events to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-012";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/budget.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }
    }

    verification def VerifyMemorySafety {
        doc /* This trace links the requirement for list storage to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-013";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/memory.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }
    }

    verification def VerifyDeterministicExecution {
        doc /* This trace links the requirement for the next action for each event to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-014";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/determinism.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system,coverage,fuzz";
            testTargets = "compiler_system,compiler_coverage,compiler_sanitisers";
        }
    }

    verification def VerifyExplicitCapabilities {
        doc /* This trace links the requirement for permission for host operations to the compiler, test and proof. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-015";
            subsystem = "Core";
            status = "verified";
            targetPhase = "Phase 1";
            component = "src/compiler/main.cpp";
            smtProof = "verification/smt/authority.py";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "test_foundations.py";
            testCategories = "system";
            testTargets = "compiler_system";
        }
    }

    verification def VerifyTranslationLimits {
        doc /* This trace links the requirement for the limits on nesting to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-016";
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

    verification def VerifyCompilerInterface {
        doc /* This trace links the requirement for the command line interface to the compiler and test. */
        @VerificationTrace {
            requirementId = "REQ-WS-001-017";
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
