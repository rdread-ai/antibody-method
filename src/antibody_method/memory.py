# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Append-Only Immune Memory, Obsidian Exporter & "Fixed Twice = Rule" Self-Upgrading Ledger.

Provides:
  1. Append-only JSONL immune memory store (immune_memory.jsonl) with SHA-256 deduplication
     and full RJ Barcinas ProvenanceRecord stamping on every line.
  2. Daily Obsidian Markdown logger (04_Logs/antibodies/YYYY-MM-DD.md) in Guam ChST (UTC+10).
  3. "Fixed Twice = Rule" Obsidian/Markdown ledger:
       - fixes.md : append-only log of isolated & mutated failures by signature
       - rules.md : promoted permanent guardrails (promoted after >= 2 occurrences + replay validation)
       - undo.md  : previous-state snapshots & rollback audit log for clean recovery
  4. Sunday Upgrade Digest generator summarizing fixes, promotions, rollbacks, and drift reduction.
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .provenance import (
    GUAM_TZ,
    PROVENANCE,
    VerificationResult,
    canonical_json,
    fugu_proof_hash,
    sha256_text,
    stamp_artifact,
    verify_provenance,
)
from .resilience import compute_resilience_dna


def compute_failure_signature(
    root_cause: str,
    domain_issues: List[str],
    action: Optional[str] = None,
) -> str:
    """
    Deterministic signature identifying a recurring failure class for
    "Fixed Twice = Rule" promotion.
    """
    normalized_issues = sorted(set(domain_issues))
    key = canonical_json(
        {
            "root_cause": root_cause.strip().lower(),
            "domain_issues": normalized_issues,
            "action": (action or "").strip().upper(),
        }
    )
    return f"sig_{sha256_text(key)[:12]}"


@dataclass(frozen=True)
class ReplayValidationResult:
    """Result of before-vs-after replay validation before promoting a rule."""

    passed: bool
    reason: str
    drift_before: float
    drift_after: float
    drift_delta: float
    issues_before: int
    issues_after: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_replay_improvement(
    drift_before: float,
    drift_after: float,
    domain_issues_before: List[str],
    domain_issues_after: List[str],
) -> ReplayValidationResult:
    """
    Before-vs-after replay validation gate for "Fixed Twice = Rule":
      - Must have zero remaining domain guardrail issues after mutation.
      - Must either strictly reduce drift (drift_after < drift_before)
        OR eliminate prior domain issues without worsening drift.
    """
    delta = round(drift_before - drift_after, 4)
    before_n = len(domain_issues_before)
    after_n = len(domain_issues_after)

    if after_n > 0:
        return ReplayValidationResult(
            passed=False,
            reason="post_mutation_domain_issues_remain",
            drift_before=drift_before,
            drift_after=drift_after,
            drift_delta=delta,
            issues_before=before_n,
            issues_after=after_n,
        )

    improved_drift = drift_after < drift_before
    cleared_issues = before_n > 0 and after_n == 0 and drift_after <= drift_before
    if improved_drift or cleared_issues:
        return ReplayValidationResult(
            passed=True,
            reason="replay_verified_improvement",
            drift_before=drift_before,
            drift_after=drift_after,
            drift_delta=delta,
            issues_before=before_n,
            issues_after=after_n,
        )

    return ReplayValidationResult(
        passed=False,
        reason="no_measurable_improvement",
        drift_before=drift_before,
        drift_after=drift_after,
        drift_delta=delta,
        issues_before=before_n,
        issues_after=after_n,
    )


class ImmuneMemoryStore:
    """
    Append-only immune memory store + Obsidian Markdown exporter +
    "Fixed Twice = Rule" self-upgrading ledger (fixes.md / rules.md / undo.md).
    """

    def __init__(
        self,
        memory_dir: Path | str,
        obsidian_vault: Optional[Path | str] = None,
        promotion_threshold: int = 2,
        tz: dt.timezone = GUAM_TZ,
    ) -> None:
        self.memory_dir = Path(memory_dir)
        self.obsidian_vault = Path(obsidian_vault) if obsidian_vault else None
        self.promotion_threshold = max(2, int(promotion_threshold))
        self.tz = tz

        self.jsonl_path = self.memory_dir / "immune_memory.jsonl"
        self.fixes_jsonl = self.memory_dir / "fixes_ledger.jsonl"
        self.rules_jsonl = self.memory_dir / "rules_ledger.jsonl"
        self.undo_jsonl = self.memory_dir / "undo_ledger.jsonl"

        self.ledger_dir = (
            (self.obsidian_vault / "04_Logs" / "antibodies" / "ledger")
            if self.obsidian_vault
            else (self.memory_dir / "ledger")
        )
        self.fixes_md = self.ledger_dir / "fixes.md"
        self.rules_md = self.ledger_dir / "rules.md"
        self.undo_md = self.ledger_dir / "undo.md"

    def _ensure_dirs(self) -> None:
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_dir.mkdir(parents=True, exist_ok=True)

    def _read_jsonl(self, path: Path) -> List[Dict[str, Any]]:
        if not path.exists():
            return []
        rows: List[Dict[str, Any]] = []
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return rows

    def _append_jsonl(self, path: Path, payload: Mapping[str, Any], artifact_type: str) -> Dict[str, Any]:
        self._ensure_dirs()
        stamped = stamp_artifact(payload, artifact_type=artifact_type, provenance=PROVENANCE)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(stamped, ensure_ascii=False) + "\n")
        return stamped

    def _init_markdown_if_needed(self, path: Path, title: str, subtitle: str) -> None:
        self._ensure_dirs()
        if not path.exists():
            header = (
                f"# {title}\n\n"
                f"{subtitle}\n\n"
                f"{PROVENANCE.markdown_badge()}\n"
            )
            path.write_text(header, encoding="utf-8")

    # ------------------------------------------------------------------
    # 1. Core Append-Only Immune Memory (JSONL + Daily Obsidian Markdown)
    # ------------------------------------------------------------------

    def has_proof(self, proof_sha256: str) -> bool:
        for row in self._read_jsonl(self.jsonl_path):
            if row.get("proof_sha256") == proof_sha256:
                return True
        return False

    def append_record(
        self,
        record_payload: Mapping[str, Any],
        now: Optional[dt.datetime] = None,
    ) -> Tuple[bool, Optional[Path], Optional[Dict[str, Any]]]:
        """
        Append a deduplicated, provenance-stamped antibody record to immune_memory.jsonl
        and (if obsidian_vault is configured) to 04_Logs/antibodies/YYYY-MM-DD.md.
        """
        ts = now or dt.datetime.now(self.tz)
        proof = str(record_payload.get("proof_sha256", ""))
        if proof and self.has_proof(proof):
            return False, None, None

        stamped = self._append_jsonl(
            self.jsonl_path, record_payload, artifact_type="immune_memory_record"
        )
        md_path: Optional[Path] = None
        if self.obsidian_vault is not None:
            md_path = self._export_obsidian_daily(stamped, ts)
        return True, md_path, stamped

    def _export_obsidian_daily(self, stamped: Mapping[str, Any], now: dt.datetime) -> Path:
        out_dir = self.obsidian_vault / "04_Logs" / "antibodies"  # type: ignore[operator]
        out_dir.mkdir(parents=True, exist_ok=True)
        log_path = out_dir / f"{now.strftime('%Y-%m-%d')}.md"

        proof = str(stamped.get("proof_sha256", ""))
        if log_path.exists() and proof and proof in log_path.read_text(encoding="utf-8", errors="replace"):
            return log_path

        dna_stamp = str(stamped.get("resilience_dna_stamp", compute_resilience_dna().stamp))
        fugu_proof = stamped.get("provenance", {}).get("fugu_proof_sha256", fugu_proof_hash(proof))

        if not log_path.exists():
            frontmatter = (
                "---\n"
                f'date: "{now.strftime("%Y-%m-%d")}"\n'
                f'creator: "{PROVENANCE.creator}"\n'
                f'framework: "{PROVENANCE.framework}"\n'
                f'prior_art_date: "{PROVENANCE.prior_art_date}"\n'
                f'resilience_dna: "{dna_stamp}"\n'
                'tags: ["fugu", "antibody", "immune-memory"]\n'
                "---\n"
                f"# FUGU Antibody Log — {now.strftime('%Y-%m-%d')}\n\n"
                f"Auto-generated by The Antibody Method™ v{PROVENANCE.version} "
                "(all secrets/PII redacted).\n"
                f"{PROVENANCE.markdown_badge()}\n"
            )
            log_path.write_text(frontmatter, encoding="utf-8")

        flags = stamped.get("redacted_flags") or []
        issues = stamped.get("domain_issues") or []
        entry = (
            f"\n## {now.strftime('%H:%M:%S %Z')} — {stamped.get('agent_id', 'agent')} "
            f"· {stamped.get('action', '')} · {stamped.get('root_cause', '')}\n"
            f"- **Status:** {stamped.get('status', '')}\n"
            f"- **Drift:** {float(stamped.get('drift_before', 0.0)):.4f} -> "
            f"{float(stamped.get('drift_after', 0.0)):.4f} "
            f"(sim {float(stamped.get('similarity_before', 0.0)):.4f} -> "
            f"{float(stamped.get('similarity_after', 0.0)):.4f}, "
            f"backend {stamped.get('backend', '')})\n"
            f"- **Signal score:** {float(stamped.get('signal_score', 0.0)):.4f}\n"
            f"- **Failure signature:** {stamped.get('failure_signature', '')}\n"
            f"- **Redacted flags:** {', '.join(flags) if flags else 'none'}\n"
            f"- **Domain issues:** {', '.join(issues) if issues else 'none'}\n"
            f"- **Proof:** SHA256(RJ|FUGU.OS|2026|{proof}) = {fugu_proof}\n"
            f"- **Resilience DNA:** {dna_stamp}\n"
            f"- **Original intent:** {stamped.get('safe_intent', '')}\n"
            f"- **Quarantined output:** {stamped.get('safe_bad_output', '')}\n"
            f"- **Validated output:** {stamped.get('final_output', '')}\n"
        )
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(entry)
        return log_path

    # ------------------------------------------------------------------
    # 2. "Fixed Twice = Rule" Self-Upgrading Ledger (fixes / rules / undo)
    # ------------------------------------------------------------------

    def active_rules(self) -> Dict[str, Dict[str, Any]]:
        """Return currently active promoted rules keyed by rule_id."""
        state: Dict[str, Dict[str, Any]] = {}
        for row in self._read_jsonl(self.rules_jsonl):
            rid = str(row.get("rule_id", ""))
            if not rid:
                continue
            status = str(row.get("status", "ACTIVE"))
            if status == "ACTIVE":
                state[rid] = row
            elif status == "ROLLED_BACK":
                state.pop(rid, None)
        return state

    def record_fix_and_maybe_promote(
        self,
        *,
        agent_id: str,
        root_cause: str,
        action: str,
        drift_before: float,
        drift_after: float,
        domain_issues_before: List[str],
        domain_issues_after: List[str],
        safe_intent: str,
        validated_output: str,
        proof_sha256: str,
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        """
        Record a validated fix in fixes.md / fixes_ledger.jsonl.
        When the same failure signature occurs >= promotion_threshold (default 2) times,
        run before-vs-after replay validation; if verified, promote to rules.md and
        snapshot the previous state in undo.md for clean rollback.
        """
        ts = now or dt.datetime.now(self.tz)
        sig = compute_failure_signature(root_cause, domain_issues_before, action=action)
        replay = validate_replay_improvement(
            drift_before=drift_before,
            drift_after=drift_after,
            domain_issues_before=domain_issues_before,
            domain_issues_after=domain_issues_after,
        )

        existing_fixes = [r for r in self._read_jsonl(self.fixes_jsonl) if r.get("signature") == sig]
        occurrence_count = len(existing_fixes) + 1

        fix_entry = {
            "timestamp": ts.isoformat(timespec="seconds"),
            "signature": sig,
            "occurrence": occurrence_count,
            "agent_id": agent_id,
            "root_cause": root_cause,
            "action": action,
            "drift_before": round(drift_before, 4),
            "drift_after": round(drift_after, 4),
            "domain_issues_before": list(domain_issues_before),
            "domain_issues_after": list(domain_issues_after),
            "replay_passed": replay.passed,
            "replay_reason": replay.reason,
            "proof_sha256": proof_sha256,
            "safe_intent": safe_intent,
            "validated_output": validated_output,
        }
        stamped_fix = self._append_jsonl(
            self.fixes_jsonl, fix_entry, artifact_type="fix_ledger_entry"
        )

        self._init_markdown_if_needed(
            self.fixes_md,
            "Antibody Fix Ledger (fixes.md)",
            'Append-only record of isolated & mutated failures. At 2 verified occurrences ("Fixed Twice = Rule"), a fix is replay-validated and promoted to rules.md.',
        )
        with self.fixes_md.open("a", encoding="utf-8") as fh:
            fh.write(
                f"\n## [{ts.strftime('%Y-%m-%d %H:%M:%S %Z')}] {sig} (occurrence #{occurrence_count})\n"
                f"- **Agent:** {agent_id} | **Root cause:** {root_cause} | **Action:** {action}\n"
                f"- **Drift:** {drift_before:.4f} -> {drift_after:.4f} (delta {replay.drift_delta:+.4f})\n"
                f"- **Replay validation:** {'PASS' if replay.passed else 'FAIL'} ({replay.reason})\n"
                f"- **Proof SHA-256:** {proof_sha256}\n"
            )

        promoted_rule: Optional[Dict[str, Any]] = None
        rule_id = f"RULE-{sig.upper()}"
        current_active = self.active_rules()

        if (
            occurrence_count >= self.promotion_threshold
            and replay.passed
            and rule_id not in current_active
        ):
            # Snapshot previous state into undo.md BEFORE activating new rule
            previous_rule_ids = sorted(current_active.keys())
            undo_snapshot = {
                "timestamp": ts.isoformat(timespec="seconds"),
                "event": "PRE_PROMOTION_SNAPSHOT",
                "target_rule_id": rule_id,
                "signature": sig,
                "previous_active_rules": previous_rule_ids,
                "restore_instruction": f"antibody-method rollback --rule-id {rule_id}",
            }
            self._append_jsonl(self.undo_jsonl, undo_snapshot, artifact_type="undo_snapshot")
            self._init_markdown_if_needed(
                self.undo_md,
                "Antibody Rollback Ledger (undo.md)",
                "Append-only previous-state snapshots and rollback history for promoted rules.",
            )
            with self.undo_md.open("a", encoding="utf-8") as fh:
                fh.write(
                    f"\n## [{ts.strftime('%Y-%m-%d %H:%M:%S %Z')}] SNAPSHOT before {rule_id}\n"
                    f"- **Signature:** {sig}\n"
                    f"- **Previous active rules:** {', '.join(previous_rule_ids) if previous_rule_ids else 'none'}\n"
                    f"- **Rollback command:** antibody-method rollback --rule-id {rule_id}\n"
                )

            rule_entry = {
                "timestamp": ts.isoformat(timespec="seconds"),
                "rule_id": rule_id,
                "status": "ACTIVE",
                "signature": sig,
                "promoted_at_occurrence": occurrence_count,
                "root_cause": root_cause,
                "action": action,
                "replay_validation": replay.to_dict(),
                "guardrail_directive": (
                    f"Enforce intent lock and L1-L3 guardrails on recurring {root_cause} "
                    f"(signature {sig}, verified drift reduction {replay.drift_delta:+.4f})."
                ),
                "source_proof_sha256": proof_sha256,
            }
            promoted_rule = self._append_jsonl(
                self.rules_jsonl, rule_entry, artifact_type="promoted_antibody_rule"
            )

            self._init_markdown_if_needed(
                self.rules_md,
                "Antibody Promoted Rules Ledger (rules.md)",
                'Permanent self-upgraded guardrails promoted via RJ Barcinas\'s "Fixed Twice = Rule" pattern after replay validation.',
            )
            with self.rules_md.open("a", encoding="utf-8") as fh:
                fh.write(
                    f"\n## [{ts.strftime('%Y-%m-%d %H:%M:%S %Z')}] PROMOTED {rule_id} (ACTIVE)\n"
                    f"- **Signature:** {sig} (promoted on occurrence #{occurrence_count})\n"
                    f"- **Root cause:** {root_cause} | **Trigger tier:** {action}\n"
                    f"- **Replay verified:** drift {drift_before:.4f} -> {drift_after:.4f} (delta {replay.drift_delta:+.4f})\n"
                    f"- **Directive:** {rule_entry['guardrail_directive']}\n"
                    f"- **Provenance Proof:** {promoted_rule['provenance']['fugu_proof_sha256']}\n"
                )

        return {
            "signature": sig,
            "occurrence_count": occurrence_count,
            "replay_validation": replay.to_dict(),
            "promoted": promoted_rule is not None,
            "promoted_rule": promoted_rule,
            "fix_entry": stamped_fix,
        }

    def rollback_rule(
        self,
        rule_id: Optional[str] = None,
        reason: str = "manual_rollback",
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        """
        Cleanly roll back a promoted rule (or the latest active rule if rule_id is omitted),
        restoring the previous active rule set and logging the event in undo.md & rules.md.
        """
        ts = now or dt.datetime.now(self.tz)
        active = self.active_rules()
        if not active:
            return stamp_artifact(
                {
                    "rolled_back": False,
                    "reason": "no_active_rules_to_rollback",
                    "rule_id": rule_id or "",
                    "active_rules_after": [],
                },
                artifact_type="rollback_report",
                provenance=PROVENANCE,
            )

        target_id = rule_id
        if not target_id:
            # Pick the most recently promoted active rule
            ordered = sorted(active.values(), key=lambda r: str(r.get("timestamp", "")))
            target_id = str(ordered[-1]["rule_id"])

        if target_id not in active:
            return stamp_artifact(
                {
                    "rolled_back": False,
                    "reason": f"rule_not_active:{target_id}",
                    "rule_id": target_id,
                    "active_rules_after": sorted(active.keys()),
                },
                artifact_type="rollback_report",
                provenance=PROVENANCE,
            )

        prev_rule = active[target_id]
        rollback_event = {
            "timestamp": ts.isoformat(timespec="seconds"),
            "rule_id": target_id,
            "status": "ROLLED_BACK",
            "signature": prev_rule.get("signature", ""),
            "reason": reason,
        }
        self._append_jsonl(self.rules_jsonl, rollback_event, artifact_type="rule_rollback_event")
        self._append_jsonl(
            self.undo_jsonl,
            {
                "timestamp": ts.isoformat(timespec="seconds"),
                "event": "ROLLBACK_EXECUTED",
                "target_rule_id": target_id,
                "reason": reason,
                "restored_active_rules": sorted(k for k in active.keys() if k != target_id),
            },
            artifact_type="undo_rollback_record",
        )

        self._init_markdown_if_needed(
            self.rules_md,
            "Antibody Promoted Rules Ledger (rules.md)",
            'Permanent self-upgraded guardrails promoted via RJ Barcinas\'s "Fixed Twice = Rule" pattern after replay validation.',
        )
        with self.rules_md.open("a", encoding="utf-8") as fh:
            fh.write(
                f"\n## [{ts.strftime('%Y-%m-%d %H:%M:%S %Z')}] ROLLED_BACK {target_id}\n"
                f"- **Reason:** {reason}\n"
                f"- **Signature:** {prev_rule.get('signature', '')}\n"
            )

        self._init_markdown_if_needed(
            self.undo_md,
            "Antibody Rollback Ledger (undo.md)",
            "Append-only previous-state snapshots and rollback history for promoted rules.",
        )
        remaining = sorted(k for k in active.keys() if k != target_id)
        with self.undo_md.open("a", encoding="utf-8") as fh:
            fh.write(
                f"\n## [{ts.strftime('%Y-%m-%d %H:%M:%S %Z')}] ROLLBACK EXECUTED for {target_id}\n"
                f"- **Reason:** {reason}\n"
                f"- **Active rules restored to:** {', '.join(remaining) if remaining else 'none'}\n"
            )

        return stamp_artifact(
            {
                "rolled_back": True,
                "reason": reason,
                "rule_id": target_id,
                "active_rules_after": remaining,
                "timestamp": ts.isoformat(timespec="seconds"),
            },
            artifact_type="rollback_report",
            provenance=PROVENANCE,
        )

    # ------------------------------------------------------------------
    # 3. Sunday Upgrade Digest Generator
    # ------------------------------------------------------------------

    def generate_sunday_digest(
        self,
        days: int = 7,
        now: Optional[dt.datetime] = None,
    ) -> Dict[str, Any]:
        """
        Generate a concise, provenance-stamped Sunday Upgrade Digest covering
        the last N days of fixes, "Fixed Twice = Rule" promotions, and rollbacks.
        """
        ts = now or dt.datetime.now(self.tz)
        cutoff = ts - dt.timedelta(days=max(1, int(days)))

        def _in_window(row: Mapping[str, Any]) -> bool:
            raw_ts = str(row.get("timestamp", ""))
            if not raw_ts:
                return True
            try:
                parsed = dt.datetime.fromisoformat(raw_ts)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=self.tz)
                return parsed >= cutoff
            except ValueError:
                return True

        fixes = [r for r in self._read_jsonl(self.fixes_jsonl) if _in_window(r)]
        rule_events = [r for r in self._read_jsonl(self.rules_jsonl) if _in_window(r)]
        promotions = [r for r in rule_events if r.get("status") == "ACTIVE"]
        rollbacks = [r for r in rule_events if r.get("status") == "ROLLED_BACK"]
        active = self.active_rules()

        deltas = [
            float(r.get("drift_before", 0.0)) - float(r.get("drift_after", 0.0))
            for r in fixes
        ]
        avg_drift_reduction = round(sum(deltas) / len(deltas), 4) if deltas else 0.0

        cause_counts: Dict[str, int] = {}
        for r in fixes:
            rc = str(r.get("root_cause", "unknown"))
            cause_counts[rc] = cause_counts.get(rc, 0) + 1
        top_causes = sorted(cause_counts.items(), key=lambda kv: (-kv[1], kv[0]))

        dna = compute_resilience_dna()
        payload = {
            "generated_at": ts.isoformat(timespec="seconds"),
            "window_days": max(1, int(days)),
            "fixes_recorded": len(fixes),
            "rules_promoted": len(promotions),
            "rollbacks_executed": len(rollbacks),
            "active_rule_count": len(active),
            "active_rule_ids": sorted(active.keys()),
            "avg_drift_reduction": avg_drift_reduction,
            "top_root_causes": [{"root_cause": k, "count": v} for k, v in top_causes],
            "resilience_dna_stamp": dna.stamp,
        }
        return stamp_artifact(payload, artifact_type="sunday_upgrade_digest", provenance=PROVENANCE)

    @staticmethod
    def format_digest_markdown(digest: Mapping[str, Any]) -> str:
        """Render a Sunday Upgrade Digest dictionary as clean Obsidian Markdown."""
        causes = digest.get("top_root_causes") or []
        causes_lines = (
            "\n".join(f"  - {c['root_cause']}: {c['count']}" for c in causes)
            if causes
            else "  - none"
        )
        active_ids = digest.get("active_rule_ids") or []
        prov = digest.get("provenance") or {}
        lines = [
            f"# Antibody Method™ — Sunday Upgrade Digest ({digest.get('generated_at', '')})",
            "",
            f"- **Window:** Last {digest.get('window_days', 7)} day(s)",
            f"- **Fixes recorded (fixes.md):** {digest.get('fixes_recorded', 0)}",
            f"- **Rules promoted (Fixed Twice = Rule):** {digest.get('rules_promoted', 0)}",
            f"- **Rollbacks executed (undo.md):** {digest.get('rollbacks_executed', 0)}",
            f"- **Active promoted rules ({digest.get('active_rule_count', 0)}):** "
            f"{', '.join(active_ids) if active_ids else 'none'}",
            f"- **Average drift reduction:** {float(digest.get('avg_drift_reduction', 0.0)):+.4f}",
            f"- **Resilience DNA:** {digest.get('resilience_dna_stamp', '')}",
            "- **Top root causes:**",
            causes_lines,
            "",
            f"Proof: SHA256(RJ|FUGU.OS|2026|{prov.get('content_sha256', '')}) = {prov.get('fugu_proof_sha256', '')}",
            PROVENANCE.markdown_badge(),
        ]
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 4. Tamper-Evident Store Audit
    # ------------------------------------------------------------------

    def verify_jsonl_file(self, path: Optional[Path] = None) -> Tuple[bool, List[VerificationResult]]:
        """Verify provenance and tamper-evidence for every line in a JSONL store."""
        target = path or self.jsonl_path
        results: List[VerificationResult] = []
        if not target.exists():
            return True, results
        for row in self._read_jsonl(target):
            results.append(verify_provenance(row))
        all_ok = all(r.valid for r in results)
        return all_ok, results
