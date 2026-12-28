package SceneRequirements {
    doc /* Host operations for the workbench scene. */
    private import VanguardNormative::*;

    requirement def <'REQ-SCENE-001'> SceneSelect {
        doc /* The scene application shall request selection only through an explicit selection grant. */
        @NormativeRef {
            'standard' = "JNUK-AI delivery plan";
            volume = "Phase 4";
            clause = "WS-05";
            normType = "shall";
            uri = "verification/scene-profile.md";
        }
    }

    requirement def <'REQ-SCENE-002'> SceneFilter {
        doc /* The scene application shall reject masks outside zero to seven before dispatch. */
        @NormativeRef {
            'standard' = "JNUK-AI delivery plan";
            volume = "Phase 4";
            clause = "WS-05";
            normType = "shall";
            uri = "verification/scene-profile.md";
        }
    }

    requirement def <'REQ-SCENE-003'> SceneHighlight {
        doc /* The scene application shall reject unknown highlight identifiers without changing the scene. */
        @NormativeRef {
            'standard' = "JNUK-AI delivery plan";
            volume = "Phase 4";
            clause = "WS-05";
            normType = "shall";
            uri = "verification/scene-profile.md";
        }
    }
}
