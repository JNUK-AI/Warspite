package HistoryRequirements {
    doc /* Assurance history application profile for Phase 1. */
    private import VanguardNormative::*;

    requirement def <'REQ-HIST-001'> HistoryArguments {
        doc /* The application shall reject invalid arguments before any history operation. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-002'> HistoryAuthority {
        doc /* The host shall deny access outside the granted history snapshot. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "2";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-003'> HistoryText {
        doc /* The application shall reject invalid UTF-8 in each observation. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "3";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-004'> HistoryOutput {
        doc /* The launcher shall emit the result on only the selected stream. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-005'> HistoryFailure {
        doc /* The application shall distinguish usage errors from input failures. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "5";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-006'> HistoryLifetime {
        doc /* The launcher shall revoke the snapshot when each invocation returns or traps. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "6";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }

    requirement def <'REQ-HIST-007'> HistoryDecoding {
        doc /* The decoder shall preserve syntax failures separately from transport and encoding failures. */
        @NormativeRef {
            'standard' = "History Application Profile";
            volume = "0.1";
            clause = "7";
            normType = "shall";
            uri = "verification/history-profile.md";
        }
    }
}
