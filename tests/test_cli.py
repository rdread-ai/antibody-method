# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""Subprocess CLI smoke & integration tests for antibody_method."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DEMO_TRACE = ROOT / "examples" / "demo_failure_trace.json"


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(SRC) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return subprocess.run(
        [sys.executable, "-m", "antibody_method", *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=str(ROOT),
        check=False,
    )


class TestCLI(unittest.TestCase):
    def test_provenance_command(self) -> None:
        proc = _run_cli("provenance", "--json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["creator"], "Roland Joseph Camacho Barcinas")
        self.assertEqual(data["prior_art_date"], "2025-07-23")

    def test_score_drift_and_score_dna(self) -> None:
        p1 = _run_cli("score-drift", "--intent", "run local test", "--output", "run local test", "--json")
        self.assertEqual(p1.returncode, 0, p1.stderr)
        self.assertEqual(json.loads(p1.stdout)["verdict"], "ALLOW")

        p2 = _run_cli(
            "score-dna",
            "--consistency", "0.74",
            "--recovery", "0.74",
            "--risk-discipline", "0.74",
            "--edge-retention", "0.74",
            "--adaptability", "0.74",
            "--focus", "0.74",
            "--composure", "0.74",
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertIn("0.74 ANTIFRAGILE [20/20/25/15/10/5/5]", p2.stdout)

    def test_run_verify_rollback_digest_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mem_dir = tmp_path / "mem"
            artifact_path = tmp_path / "out.json"

            # Run demo trace (contains 2 similar hallucination events to trigger Fixed Twice = Rule)
            p_run = _run_cli(
                "run",
                "--trace", str(DEMO_TRACE),
                "--memory-dir", str(mem_dir),
                "--offline",
                "--json",
            )
            self.assertEqual(p_run.returncode, 0, p_run.stderr)
            artifact_path.write_text(p_run.stdout, encoding="utf-8")

            # Verify stamped JSON output
            p_ver = _run_cli("verify", str(artifact_path))
            self.assertEqual(p_ver.returncode, 0, p_ver.stderr)
            self.assertIn("[OK]", p_ver.stdout)

            # Generate Sunday upgrade digest
            p_dig = _run_cli("digest", "--memory-dir", str(mem_dir), "--json")
            self.assertEqual(p_dig.returncode, 0, p_dig.stderr)
            dig = json.loads(p_dig.stdout)
            self.assertGreaterEqual(dig["rules_promoted"], 1)

            # Rollback latest promoted rule
            p_rb = _run_cli("rollback", "--memory-dir", str(mem_dir), "--reason", "cli_test_rollback", "--json")
            self.assertEqual(p_rb.returncode, 0, p_rb.stderr)
            self.assertTrue(json.loads(p_rb.stdout)["rolled_back"])


if __name__ == "__main__":
    unittest.main()
