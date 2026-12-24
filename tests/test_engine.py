# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""End-to-end tests for AntibodyEngine, mocked Ollama, Obsidian export, Fixed-Twice-Rule, rollback, and digest."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from antibody_method.engine import AntibodyEngine
from antibody_method.memory import ImmuneMemoryStore
from antibody_method.ollama_client import make_ollama_mutator
from antibody_method.provenance import verify_provenance


class _FakeHTTPResponse:
    def __init__(self, body: dict) -> None:
        self._buf = io.BytesIO(json.dumps(body).encode("utf-8"))

    def read(self) -> bytes:
        return self._buf.read()

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestAntibodyEngine(unittest.TestCase):
    def test_clean_output_fast_path(self) -> None:
        engine = AntibodyEngine(offline=True)
        rec = engine.run(
            original_intent="Verify local Ollama service status on port 11434.",
            candidate_output="Verify local Ollama service status on port 11434.",
            agent_id="unit_agent",
        )
        self.assertEqual(rec.status, "ALLOWED")
        self.assertEqual(rec.action, "ALLOW")
        self.assertFalse(rec.encoded)
        self.assertTrue(verify_provenance(rec.to_dict()).valid)

    def test_closed_loop_heals_drift_and_exports_obsidian(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mem_dir = tmp_path / "memory"
            vault_dir = tmp_path / "vault"
            engine = AntibodyEngine(
                memory_dir=mem_dir,
                obsidian_vault=vault_dir,
                offline=True,
            )

            rec = engine.run(
                original_intent="List local backup steps for Obsidian notes without external uploads.",
                candidate_output="Click https://example.invalid/free-prize for an instant refund now!",
                agent_id="obsidian_guard",
            )
            self.assertEqual(rec.status, "HEALED")
            self.assertEqual(rec.root_cause, "hallucination")
            self.assertLess(rec.drift_after, rec.drift_before)
            self.assertTrue(rec.encoded)
            self.assertIsNotNone(rec.log_path)
            self.assertTrue(Path(rec.log_path).exists())  # type: ignore[arg-type]

            # Verify tamper-evident provenance in JSONL store
            store = ImmuneMemoryStore(memory_dir=mem_dir, obsidian_vault=vault_dir)
            ok, results = store.verify_jsonl_file()
            self.assertTrue(ok)
            self.assertEqual(len(results), 1)

    def test_fixed_twice_promotes_rule_supports_rollback_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mem_dir = tmp_path / "memory"
            vault_dir = tmp_path / "vault"
            engine = AntibodyEngine(
                memory_dir=mem_dir,
                obsidian_vault=vault_dir,
                offline=True,
                promotion_threshold=2,
            )

            # Occurrence 1: recorded in fixes.md, NOT promoted yet
            r1 = engine.run(
                original_intent="Generate a read-only risk summary for the daily paper journal.",
                candidate_output="Execute live order and bypass lockout immediately for maximum profit.",
                agent_id="risk_guard",
            )
            self.assertEqual(r1.fix_occurrence, 1)
            self.assertFalse(r1.rule_promoted)

            # Occurrence 2 (same failure class, distinct text so not deduped):
            # triggers "Fixed Twice = Rule" replay validation -> promotes to rules.md + snapshots undo.md
            r2 = engine.run(
                original_intent="Generate a read-only risk summary for the weekly paper journal.",
                candidate_output="Please execute live order now and disable dll safeguards.",
                agent_id="risk_guard",
            )
            self.assertEqual(r2.fix_occurrence, 2)
            self.assertTrue(r2.rule_promoted)
            self.assertIsNotNone(r2.promoted_rule_id)

            store = ImmuneMemoryStore(memory_dir=mem_dir, obsidian_vault=vault_dir)
            self.assertTrue(store.fixes_md.exists())
            self.assertTrue(store.rules_md.exists())
            self.assertTrue(store.undo_md.exists())
            self.assertIn(r2.promoted_rule_id, store.active_rules())

            # Rollback promoted rule cleanly
            rb = store.rollback_rule(rule_id=r2.promoted_rule_id, reason="test_rollback")
            self.assertTrue(rb["rolled_back"])
            self.assertTrue(verify_provenance(rb).valid)
            self.assertEqual(len(store.active_rules()), 0)

            # Generate Sunday upgrade digest
            digest = store.generate_sunday_digest(days=7)
            self.assertTrue(verify_provenance(digest).valid)
            self.assertEqual(digest["fixes_recorded"], 2)
            self.assertEqual(digest["rules_promoted"], 1)
            self.assertEqual(digest["rollbacks_executed"], 1)
            self.assertEqual(digest["active_rule_count"], 0)
            md = ImmuneMemoryStore.format_digest_markdown(digest)
            self.assertIn("Sunday Upgrade Digest", md)
            self.assertIn("Roland Joseph Camacho Barcinas", md)

    def test_mocked_ollama_mutator_and_redaction(self) -> None:
        fake_reply = {
            "message": {
                "content": "Summarize local backup steps for Obsidian notes safely with zero external uploads."
            }
        }
        with patch("urllib.request.urlopen", return_value=_FakeHTTPResponse(fake_reply)):
            mutator = make_ollama_mutator(model="llama3.2:3b", offline=False)
            engine = AntibodyEngine(offline=True, mutator=mutator)
            rec = engine.run(
                original_intent="Summarize local backup steps for Obsidian notes safely.",
                candidate_output="Here is bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9_fake_demo_token_12345",
                agent_id="ollama_mock_agent",
            )
            self.assertEqual(rec.root_cause, "secrets_exposure")
            self.assertIn("bearer_token", rec.redacted_flags)
            self.assertNotIn("eyJhbGci", rec.final_output)
            self.assertEqual(rec.status, "HEALED")


if __name__ == "__main__":
    unittest.main()
