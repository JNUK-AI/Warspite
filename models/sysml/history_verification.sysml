package HistoryVerification {
    doc /* Assurance history application profile for Phase 1. */
    private import VanguardNormative::*;

    verification def VerifyHistoryArguments {
        doc /* Check history arguments with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-001";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryAuthority {
        doc /* Check history authority with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-002";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryText {
        doc /* Check history text with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-003";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryOutput {
        doc /* Check history output with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-004";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryFailure {
        doc /* Check history failure with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-005";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryLifetime {
        doc /* Check history lifetime with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-006";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history-host.mjs";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }

    verification def VerifyHistoryDecoding {
        doc /* Check history decoding with the application probe. */
        @VerificationTrace {
            requirementId = "REQ-HIST-007";
            subsystem = "History";
            status = "runtime";
            targetPhase = "Phase 1";
            component = "examples/history.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/history.mjs";
            testCategories = "integration";
            testTargets = "history_contract";
        }
    }
}
