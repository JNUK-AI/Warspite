package BenchmarkRequirements {
    doc /* Normative requirements for Warspite controlled artificial intelligence and runtime benchmarks. */
    private import VanguardNormative::*;

    requirement def <'REQ-WS-002-001'> BenchmarkCorpus {
        doc /* The benchmark corpus shall define twelve matched tasks across six domains with identical semantic contracts. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "1";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-002'> BenchmarkToolchain {
        doc /* The toolchain check shall verify pinned compiler, runtime, and TypeScript library digests before benchmark execution. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "2";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-003'> PromptIsolation {
        doc /* The prompt builder shall exclude sealed hidden test vectors and digests from every model prompt. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "3";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-004'> NumericTaskSuite {
        doc /* The numeric task suite shall test checked integer bounds, 64-bit precision, and finite floating-point tolerances. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "4";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-005'> StructuredTaskSuite {
        doc /* The structured task suite shall test exhaustive variant matching, structural equality, and bounded sequence slicing. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "5";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-006'> BinaryTaskSuite {
        doc /* The binary task suite shall test lossless `UTF-8` conversion and canonical associative map ordering. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "6";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-007'> CapabilityTaskSuite {
        doc /* The capability task suite shall test handle confinement, non-reentrant dispatch, and defensive boundary cloning. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "7";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-008'> RetryController {
        doc /* The retry controller shall stop candidate repair after compilation and public smoke tests pass. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "8";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-009'> OutcomeClassifier {
        doc /* The outcome classifier shall assign each candidate attempt to one of five disjoint outcome classes. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "9";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-010'> MetricAggregator {
        doc /* The metric aggregator shall compute first-pass accuracy, repair token totals, and silent-wrong-answer rates. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "10";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-011'> ReferenceVerifier {
        doc /* The reference verifier shall confirm identical public and hidden outcomes across all four target baselines. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "11";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-012'> ColdStartHarness {
        doc /* The cold-start harness shall record positive compile duration, process latency, artefact bytes, and peak memory. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "12";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-013'> WarmLatencyHarness {
        doc /* The warm-latency harness shall compute deterministic integer nanosecond quantiles after discarding warm-up iterations. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "13";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-014'> TranscriptValidator {
        doc /* The transcript validator shall reject malformed, tampered, or digest-mismatched trial records. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "14";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-015'> TrialRecorder {
        doc /* The trial recorder shall write deterministic `JSON` Lines transcripts with pinned model and prompt digests. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "15";
            normType = "shall";
            uri = "WS-002.md";
        }
    }

    requirement def <'REQ-WS-002-016'> BenchmarkCli {
        doc /* The benchmark command line interface shall report the specified exit status and output for each mode. */
        @NormativeRef {
            'standard' = "WS-002";
            volume = "0.1";
            clause = "16";
            normType = "shall";
            uri = "WS-002.md";
        }
    }
}
