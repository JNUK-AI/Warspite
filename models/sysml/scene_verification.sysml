package SceneVerification {
    doc /* Host operations for the workbench scene. */
    private import VanguardNormative::*;

    verification def VerifySceneSelect {
        doc /* Check the select grant and failure paths. */
        @VerificationTrace {
            requirementId = "REQ-SCENE-001";
            subsystem = "Scene";
            status = "runtime";
            targetPhase = "Phase 4";
            component = "examples/scene.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/scene.mjs";
            testCategories = "integration";
            testTargets = "scene_contract";
        }
    }

    verification def VerifySceneFilter {
        doc /* Check the filter grant and failure paths. */
        @VerificationTrace {
            requirementId = "REQ-SCENE-002";
            subsystem = "Scene";
            status = "runtime";
            targetPhase = "Phase 4";
            component = "examples/scene.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/scene.mjs";
            testCategories = "integration";
            testTargets = "scene_contract";
        }
    }

    verification def VerifySceneHighlight {
        doc /* Check the highlight grant and failure paths. */
        @VerificationTrace {
            requirementId = "REQ-SCENE-003";
            subsystem = "Scene";
            status = "runtime";
            targetPhase = "Phase 4";
            component = "examples/scene.ws";
            smtProof = "";
            bmcProof = "";
            tlaModel = "";
            runtimeTest = "tests/scene.mjs";
            testCategories = "integration";
            testTargets = "scene_contract";
        }
    }
}
