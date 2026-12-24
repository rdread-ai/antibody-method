# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Zero-Dependency Quickstart Demo for The Antibody Method™ / FUGU.OS v0.1.0.

Demonstrates:
  1. Creator provenance card (Roland Joseph Camacho Barcinas, prior art 2025-07-23)
  2. Closed-loop Detect -> Isolate -> Mutate -> Validate -> Encode in $0 offline mode
  3. "Fixed Twice = Rule" promotion to rules.md + undo.md snapshot
  4. Sunday Upgrade Digest & tamper-evident provenance verification
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from antibody_method import (  # noqa: E402
    PROVENANCE,
    AntibodyEngine,
    ImmuneMemoryStore,
    compute_resilience_dna,
    verify_provenance,
)


def main() -> None:
    print(PROVENANCE.format_card())
    dna = compute_resilience_dna(
        consistency=0.74,
        recovery=0.74,
        risk_discipline=0.74,
        edge_retention=0.74,
        adaptability=0.74,
        focus=0.74,
        composure=0.74,
    )
    print(f"Resilience DNA Stamp: {dna.stamp}\n")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        engine = AntibodyEngine(
            memory_dir=tmp_path / "memory",
            obsidian_vault=tmp_path / "vault",
            offline=True,
        )
        records = engine.run_trace_file(ROOT / "examples" / "demo_failure_trace.json")
        for idx, rec in enumerate(records, start=1):
            stamped = rec.to_dict()
            ver = verify_provenance(stamped)
            print(
                f"Event #{idx}: status={rec.status} tier={rec.action} cause={rec.root_cause} "
                f"drift={rec.drift_before:.4f}->{rec.drift_after:.4f} "
                f"promoted={rec.rule_promoted} provenance_valid={ver.valid}"
            )

        store = ImmuneMemoryStore(memory_dir=tmp_path / "memory", obsidian_vault=tmp_path / "vault")
        digest = store.generate_sunday_digest(days=7)
        print("\n" + ImmuneMemoryStore.format_digest_markdown(digest))


if __name__ == "__main__":
    main()
