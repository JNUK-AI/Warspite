package DraftingRequirements {
    doc /* Requirements for the preparation of Warspite standards. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-000-048'> DocumentRule {
        doc /* The editor shall give each revision a reference to all its source bytes. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "1";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-193'> IdentifierRule {
        doc /* The editor shall give each requirement a permanent identifier that no other requirement uses. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "2";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-160'> ObligationRule {
        doc /* The author shall give one obligation in one sentence for each requirement. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "3";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-128'> CompleteRule {
        doc /* The author shall give the result of each operation for all input conditions. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "4";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-161'> WritingRule {
        doc /* The author shall use Simplified Technical English, Issue 9, with the exception for the obligation verb. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "5";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-162'> MatchingRule {
        doc /* The author shall connect each model entry to one source requirement with its acceptance criteria. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "6";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-194'> EvidenceRule {
        doc /* The verifier shall connect each requirement to the evidence for its own acceptance decision. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "7";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-195'> ProofRule {
        doc /* The verifier shall show that each proof finds a fault in its decision function. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "8";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-178'> ChangeRule {
        doc /* The editor shall connect each change record to the last issue by digest. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "9";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-196'> ReleaseRule {
        doc /* The editor shall prevent release without approval of the same text and evidence. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "10";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-197'> VersionRule {
        doc /* The editor shall select the next version from the state of the last issue. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "11";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-198'> PartitionRule {
        doc /* The verifier shall show that each input selects only one case with one result. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "12";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-152'> ExecutedRule {
        doc /* The verifier shall record the execution of each necessary test assertion. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "13";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-199'> DomainRule {
        doc /* The verifier shall use all declared inputs for each proof. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "14";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-200'> AppointedRule {
        doc /* The editor shall make sure that each reviewer has permission. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "15";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-189'> StagesRule {
        doc /* The verifier shall reject evidence that does not contain a result from each necessary stage of one run. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "16";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-190'> AuthorityRule {
        doc /* The editor shall resolve a conflict in favour of the standard. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "17";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-201'> ClosureRule {
        doc /* The editor shall keep the history of each defect. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "18";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-202'> DutyRule {
        doc /* The technical reviewer shall record one decision about the duty for each identifier. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "19";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-157'> LanguageRule {
        doc /* The language reviewer shall resolve each uncertainty about the text. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "20";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-173'> Launch_PlanRule {
        doc /* The verifier shall compare all compiler launches with the test plan. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "21";
            normType = "shall";
            uri = "WS-000.md";
        }
    }

    requirement def <'REQ-WS-000-203'> AuditRule {
        doc /* The editor shall keep an audit copy of each review submission after the evidence check passes. */
        @NormativeRef {
            'standard' = "WS-000";
            volume = "0.16";
            clause = "22";
            normType = "shall";
            uri = "WS-000.md";
        }
    }
}
