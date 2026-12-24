# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""Unit tests for RJ Barcinas's Anti-Drift Formula, Resilience DNA (7D), and Adaptive Memory."""
from __future__ import annotations

import unittest

from antibody_method.drift import (
    DriftEmbedder,
    classify_drift,
    compute_drift_report,
    compute_sequence_drift,
)
from antibody_method.provenance import verify_provenance
from antibody_method.resilience import (
    RESILIENCE_DNA_WEIGHTS,
    compute_resilience_dna,
    compute_signal_score,
)


class TestDriftAndDNA(unittest.TestCase):
    def test_drift_tiers_exact_boundaries(self) -> None:
        self.assertEqual(classify_drift(0.00), "ALLOW")
        self.assertEqual(classify_drift(0.1499), "ALLOW")
        self.assertEqual(classify_drift(0.1499, legacy_allow_label=True), "NO_ACTION")
        self.assertEqual(classify_drift(0.15), "NUDGE")
        self.assertEqual(classify_drift(0.2499), "NUDGE")
        self.assertEqual(classify_drift(0.25), "RESTORE")
        self.assertEqual(classify_drift(0.4499), "RESTORE")
        self.assertEqual(classify_drift(0.45), "HARD_RESET")
        self.assertEqual(classify_drift(0.95), "HARD_RESET")

    def test_compute_drift_report_identical_vs_divergent(self) -> None:
        emb = DriftEmbedder(offline=True)
        identical = compute_drift_report(
            "Summarize local Ollama deployment steps for MARJ-Tower",
            "Summarize local Ollama deployment steps for MARJ-Tower",
            embedder=emb,
        )
        self.assertEqual(identical.drift_score, 0.0)
        self.assertEqual(identical.verdict, "ALLOW")
        self.assertFalse(identical.drifted)
        self.assertTrue(verify_provenance(identical.to_dict()).valid)

        divergent = compute_drift_report(
            "Summarize local Ollama deployment steps for MARJ-Tower",
            "Banana smoothie recipe with tropical mango and coconut cream",
            embedder=emb,
        )
        self.assertGreater(divergent.drift_score, 0.45)
        self.assertEqual(divergent.verdict, "HARD_RESET")
        self.assertTrue(divergent.drifted)

    def test_sequence_drift(self) -> None:
        self.assertEqual(compute_sequence_drift("hello world", "hello world"), 0.0)
        self.assertGreater(compute_sequence_drift("hello world", "completely different"), 0.5)

    def test_resilience_dna_weights_and_stamp(self) -> None:
        self.assertEqual(sum(w for _, w in RESILIENCE_DNA_WEIGHTS), 100)
        report = compute_resilience_dna(
            consistency=0.74,
            recovery=0.74,
            risk_discipline=0.74,
            edge_retention=0.74,
            adaptability=0.74,
            focus=0.74,
            composure=0.74,
        )
        self.assertEqual(report.score, 0.74)
        self.assertEqual(report.classification, "ANTIFRAGILE")
        self.assertEqual(report.stamp, "0.74 ANTIFRAGILE [20/20/25/15/10/5/5]")
        self.assertTrue(verify_provenance(report.to_dict()).valid)

    def test_adaptive_memory_signal_score(self) -> None:
        fresh = compute_signal_score(
            recency=0.9, usage=0.8, explicit_value=1.0, semantic_relevance=0.9, time_delta_days=0.0
        )
        decayed = compute_signal_score(
            recency=0.9, usage=0.8, explicit_value=1.0, semantic_relevance=0.9, time_delta_days=30.0
        )
        self.assertGreater(fresh, decayed)
        self.assertGreater(fresh, 0.8)


if __name__ == "__main__":
    unittest.main()
