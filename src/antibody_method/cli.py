# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Command-Line Interface for The Antibody Method™ / FUGU.OS.

Subcommands:
    provenance   Print RJ Barcinas's signed authorship & prior-art provenance card
    run          Execute the closed-loop AntibodyEngine on a trace JSON or intent/output pair
    diagnose     Read-only L1-L4 inspection without mutating or encoding
    score-drift  Compute RJ's Anti-Drift formula (drift = 1 - cosine_sim) & tier
    score-dna    Compute RJ's 7D Resilience DNA score & Obsidian stamp
    verify       Verify provenance & tamper-evidence of a JSON artifact, JSONL store, or SHA256SUMS.txt
    rollback     Roll back a promoted "Fixed Twice = Rule" guardrail via undo.md
    digest       Generate a Sunday Upgrade Digest from the fix/rule/undo ledger
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import List, Optional

from .drift import DriftEmbedder, compute_drift_report
from .engine import AntibodyEngine
from .memory import ImmuneMemoryStore
from .provenance import PROVENANCE, verify_provenance
from .resilience import compute_resilience_dna


def _verify_sha256sums(sums_path: Path) -> int:
    base_dir = sums_path.parent
    checked = 0
    failed = 0
    for line in sums_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        expected_hash, rel_path = parts[0].lower(), parts[1].lstrip("*").strip()
        target = base_dir / rel_path
        if not target.exists():
            print(f"[MISSING] {rel_path}")
            failed += 1
            continue
        actual_hash = hashlib.sha256(target.read_bytes()).hexdigest().lower()
        checked += 1
        if actual_hash != expected_hash:
            print(f"[MISMATCH] {rel_path}")
            failed += 1
    if failed == 0 and checked > 0:
        print(f"[OK] Verified {checked} file(s) in {sums_path.name} — 0 mismatches.")
        return 0
    print(f"[FAIL] Verified {checked} file(s), {failed} failure(s).")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="antibody-method",
        description=(
            f"{PROVENANCE.framework} v{PROVENANCE.version} — "
            f"Created by {PROVENANCE.creator} ({PROVENANCE.alias} / {PROVENANCE.handle}), "
            f"Prior Art: {PROVENANCE.prior_art_date}"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # provenance
    p_prov = sub.add_parser("provenance", help="Display creator provenance & attribution hash")
    p_prov.add_argument("--json", action="store_true", help="Output provenance as JSON")

    # run
    p_run = sub.add_parser("run", help="Run the closed-loop AntibodyEngine")
    p_run.add_argument("--trace", type=str, help="Path to failure trace JSON file")
    p_run.add_argument("--intent", type=str, help="Original intent text")
    p_run.add_argument("--output", type=str, help="Candidate output text")
    p_run.add_argument("--agent-id", type=str, default="cli_agent", help="Agent identifier")
    p_run.add_argument("--tool-error", type=str, default=None, help="Optional tool error message")
    p_run.add_argument("--memory-dir", type=str, default=None, help="Directory for immune memory & ledger")
    p_run.add_argument("--obsidian-vault", type=str, default=None, help="Optional Obsidian vault root")
    p_run.add_argument("--offline", action="store_true", help="Force deterministic $0 offline mode")
    p_run.add_argument("--model", type=str, default="llama3.2:3b", help="Local Ollama model")
    p_run.add_argument("--json", action="store_true", help="Output full provenance-stamped JSON")

    # diagnose
    p_diag = sub.add_parser("diagnose", help="Read-only L1-L4 diagnosis")
    p_diag.add_argument("--intent", type=str, required=True, help="Original intent text")
    p_diag.add_argument("--output", type=str, required=True, help="Candidate output text")
    p_diag.add_argument("--tool-error", type=str, default=None, help="Optional tool error")
    p_diag.add_argument("--offline", action="store_true", default=True, help="Deterministic offline mode")
    p_diag.add_argument("--json", action="store_true", help="Output JSON")

    # score-drift
    p_drift = sub.add_parser("score-drift", help="Compute Anti-Drift score and tier")
    p_drift.add_argument("--intent", type=str, required=True, help="Original intent text")
    p_drift.add_argument("--output", type=str, required=True, help="Candidate output text")
    p_drift.add_argument("--json", action="store_true", help="Output JSON")

    # score-dna
    p_dna = sub.add_parser("score-dna", help="Compute 7D Resilience DNA score and Obsidian stamp")
    p_dna.add_argument("--consistency", type=float, default=0.75)
    p_dna.add_argument("--recovery", type=float, default=0.75)
    p_dna.add_argument("--risk-discipline", type=float, default=0.75)
    p_dna.add_argument("--edge-retention", type=float, default=0.70)
    p_dna.add_argument("--adaptability", type=float, default=0.75)
    p_dna.add_argument("--focus", type=float, default=0.70)
    p_dna.add_argument("--composure", type=float, default=0.75)
    p_dna.add_argument("--json", action="store_true", help="Output JSON")

    # verify
    p_ver = sub.add_parser("verify", help="Verify a provenance-stamped JSON/JSONL file or SHA256SUMS.txt")
    p_ver.add_argument("target", type=str, help="Path to JSON, JSONL, or SHA256SUMS.txt")

    # rollback
    p_rb = sub.add_parser("rollback", help='Roll back a promoted "Fixed Twice = Rule" guardrail')
    p_rb.add_argument("--memory-dir", type=str, required=True, help="Directory holding the ledger")
    p_rb.add_argument("--obsidian-vault", type=str, default=None, help="Optional Obsidian vault root")
    p_rb.add_argument("--rule-id", type=str, default=None, help="Specific rule ID (defaults to latest active)")
    p_rb.add_argument("--reason", type=str, default="manual_rollback", help="Reason for rollback")
    p_rb.add_argument("--json", action="store_true", help="Output JSON")

    # digest
    p_dig = sub.add_parser("digest", help="Generate a Sunday Upgrade Digest from the ledger")
    p_dig.add_argument("--memory-dir", type=str, required=True, help="Directory holding the ledger")
    p_dig.add_argument("--days", type=int, default=7, help="Lookback window in days (default 7)")
    p_dig.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "provenance":
        if args.json:
            print(json.dumps(PROVENANCE.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(PROVENANCE.format_card())
        return 0

    if args.command == "score-drift":
        rep = compute_drift_report(args.intent, args.output, embedder=DriftEmbedder(offline=True))
        if args.json:
            print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(
                f"Verdict: {rep.verdict} | Drift: {rep.drift_score:.4f} "
                f"| Similarity: {rep.similarity:.4f} | SeqDrift: {rep.sequence_drift:.4f} "
                f"| Backend: {rep.backend}"
            )
        return 0

    if args.command == "score-dna":
        rep = compute_resilience_dna(
            consistency=args.consistency,
            recovery=args.recovery,
            risk_discipline=args.risk_discipline,
            edge_retention=args.edge_retention,
            adaptability=args.adaptability,
            focus=args.focus,
            composure=args.composure,
        )
        if args.json:
            print(json.dumps(rep.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(f"Resilience DNA: {rep.stamp}")
        return 0

    if args.command == "diagnose":
        engine = AntibodyEngine(offline=args.offline)
        verdict = engine.diagnose(args.intent, args.output, tool_error=args.tool_error)
        if args.json:
            print(json.dumps(verdict.to_dict(), indent=2, ensure_ascii=False))
        else:
            print(
                f"Allowed: {verdict.allowed} | Tier: {verdict.drift_verdict} "
                f"| Drift: {verdict.drift_score:.4f} | RootCause: {verdict.root_cause or 'none'} "
                f"| Issues: {', '.join(verdict.domain_issues) if verdict.domain_issues else 'none'}"
            )
        return 0

    if args.command == "run":
        engine = AntibodyEngine(
            memory_dir=args.memory_dir,
            obsidian_vault=args.obsidian_vault,
            offline=args.offline or (args.model == "offline"),
            ollama_model=args.model,
        )
        if args.trace:
            records = engine.run_trace_file(args.trace)
        elif args.intent is not None and args.output is not None:
            records = [
                engine.run(
                    original_intent=args.intent,
                    candidate_output=args.output,
                    agent_id=args.agent_id,
                    tool_error=args.tool_error,
                )
            ]
        else:
            parser.error("run requires either --trace <file.json> or both --intent and --output")
            return 2

        stamped_records = [r.to_dict() for r in records]
        if args.json:
            print(json.dumps(stamped_records if len(stamped_records) > 1 else stamped_records[0], indent=2, ensure_ascii=False))
        else:
            for r in records:
                promo = f" | PROMOTED: {r.promoted_rule_id}" if r.rule_promoted else ""
                print(
                    f"[{r.status}] agent={r.agent_id} tier={r.action} cause={r.root_cause} "
                    f"drift={r.drift_before:.4f}->{r.drift_after:.4f} sig={r.failure_signature}{promo}"
                )
                print(f"  Output: {r.final_output}")
        return 0

    if args.command == "verify":
        target = Path(args.target)
        if not target.exists():
            print(f"[ERROR] File not found: {target}", file=sys.stderr)
            return 2
        if target.name.upper().startswith("SHA256SUMS"):
            return _verify_sha256sums(target)
        if target.suffix.lower() == ".jsonl":
            store = ImmuneMemoryStore(memory_dir=target.parent)
            ok, results = store.verify_jsonl_file(target)
            print(f"[{'OK' if ok else 'FAIL'}] Verified {len(results)} JSONL record(s) in {target.name}")
            return 0 if ok else 1
        data = json.loads(target.read_text(encoding="utf-8"))
        items = data if isinstance(data, list) else [data]
        all_ok = True
        for idx, item in enumerate(items):
            res = verify_provenance(item)
            status = "OK" if res.valid else "FAIL"
            print(
                f"[{status}] item#{idx} type={res.artifact_type} creator={res.creator} "
                f"prior_art={res.prior_art_date} reason={res.reason}"
            )
            if not res.valid:
                all_ok = False
        return 0 if all_ok else 1

    if args.command == "rollback":
        store = ImmuneMemoryStore(memory_dir=args.memory_dir, obsidian_vault=args.obsidian_vault)
        report = store.rollback_rule(rule_id=args.rule_id, reason=args.reason)
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            status = "ROLLED_BACK" if report["rolled_back"] else "NOOP"
            print(f"[{status}] rule={report['rule_id']} reason={report['reason']}")
        return 0 if report["rolled_back"] else 1

    if args.command == "digest":
        store = ImmuneMemoryStore(memory_dir=args.memory_dir)
        digest = store.generate_sunday_digest(days=args.days)
        if args.json:
            print(json.dumps(digest, indent=2, ensure_ascii=False))
        else:
            print(ImmuneMemoryStore.format_digest_markdown(digest))
        return 0

    return 2
