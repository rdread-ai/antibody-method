# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Closed-Loop Antibody Engine (Detect -> Isolate -> Mutate -> Validate -> Encode).

Unifies RJ Barcinas's complete The Antibody Method™ / FUGU.OS stack:
  - L1-L4 AntibodyFirewall (redaction, Anti-Drift, domain guardrails, proof hashes)
  - 7D Resilience DNA & Adaptive Memory signal_score
  - Local Ollama ($0) or deterministic offline fallback mutator
  - Append-only JSONL + Obsidian Markdown immune memory
  - "Fixed Twice = Rule" self-upgrading ledger (fixes.md / rules.md / undo.md)
  - Deep structural ProvenanceRecord stamping on every output
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from .drift import DEFAULT_ENCODE_THRESHOLD, DriftEmbedder
from .layers import AntibodyFirewall, LayerVerdict, isolate_root_cause, redact_sensitive
from .memory import ImmuneMemoryStore, compute_failure_signature
from .ollama_client import (
    DEFAULT_OLLAMA_CHAT_URL,
    DEFAULT_OLLAMA_MODEL,
    MutatorFn,
    default_mutator,
    make_ollama_mutator,
)
from .provenance import GUAM_TZ, PROVENANCE, stamp_artifact
from .resilience import compute_resilience_dna, compute_signal_score


@dataclass(frozen=True)
class AntibodyRecord:
    """Complete closed-loop execution record for one Antibody cycle."""

    timestamp: str
    agent_id: str
    action: str
    status: str
    root_cause: str
    failure_signature: str
    drift_before: float
    drift_after: float
    similarity_before: float
    similarity_after: float
    signal_score: float
    resilience_dna_stamp: str
    backend: str
    proof_sha256: str
    redacted_flags: List[str]
    domain_issues: List[str]
    encoded: bool
    log_path: Optional[str]
    safe_intent: str
    safe_bad_output: str
    final_output: str
    fix_occurrence: int = 0
    rule_promoted: bool = False
    promoted_rule_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return stamp_artifact(asdict(self), artifact_type="antibody_record", provenance=PROVENANCE)


class AntibodyEngine:
    """
    Production closed-loop Antibody Method™ engine:
        1. Detect   : L1 redaction + L2 Anti-Drift + L3 domain guardrails
        2. Isolate  : Root-cause classification & deterministic failure signature
        3. Mutate   : Local Ollama ($0) or deterministic offline intent-lock fallback
        4. Validate : Re-run L1-L3 firewall on mutated output + replay check
        5. Encode   : Append-only JSONL + Obsidian Markdown + Fixed-Twice-Rule ledger
    """

    def __init__(
        self,
        memory_dir: Optional[Path | str] = None,
        obsidian_vault: Optional[Path | str] = None,
        encode_threshold: float = DEFAULT_ENCODE_THRESHOLD,
        offline: bool = True,
        ollama_model: str = DEFAULT_OLLAMA_MODEL,
        ollama_url: str = DEFAULT_OLLAMA_CHAT_URL,
        mutator: Optional[MutatorFn] = None,
        firewall: Optional[AntibodyFirewall] = None,
        promotion_threshold: int = 2,
        tz: dt.timezone = GUAM_TZ,
    ) -> None:
        self.encode_threshold = encode_threshold
        self.offline = offline
        self.tz = tz
        self.firewall = firewall or AntibodyFirewall(
            drift_threshold=encode_threshold,
            embedder=DriftEmbedder(offline=offline),
            offline=offline,
        )
        self.mutator = mutator or make_ollama_mutator(
            model=ollama_model,
            ollama_url=ollama_url,
            offline=offline,
            fallback=default_mutator,
        )
        self.memory: Optional[ImmuneMemoryStore] = (
            ImmuneMemoryStore(
                memory_dir=memory_dir,
                obsidian_vault=obsidian_vault,
                promotion_threshold=promotion_threshold,
                tz=tz,
            )
            if memory_dir is not None
            else None
        )

    def diagnose(
        self,
        original_intent: str,
        candidate_output: str,
        tool_error: Optional[str] = None,
    ) -> LayerVerdict:
        """Read-only L1-L4 inspection without mutating or writing to disk."""
        return self.firewall.inspect(original_intent, candidate_output, tool_error=tool_error)

    def run(
        self,
        original_intent: str,
        candidate_output: str,
        agent_id: str = "fugu_agent",
        tool_error: Optional[str] = None,
        explicit_value: float = 1.0,
        usage: float = 0.8,
        recency: float = 0.9,
        time_delta_days: float = 0.0,
        now: Optional[dt.datetime] = None,
    ) -> AntibodyRecord:
        ts = now or dt.datetime.now(self.tz)
        dna = compute_resilience_dna()

        # 1. DETECT
        before = self.firewall.inspect(original_intent, candidate_output, tool_error=tool_error)
        safe_intent = before.sanitized_intent
        safe_bad = before.sanitized_output

        # Fast path: output is clean and aligned
        if before.allowed:
            sig_score = compute_signal_score(
                recency=recency,
                usage=usage,
                explicit_value=explicit_value,
                semantic_relevance=max(0.0, before.similarity),
                time_delta_days=time_delta_days,
            )
            return AntibodyRecord(
                timestamp=ts.isoformat(timespec="seconds"),
                agent_id=agent_id,
                action=before.drift_verdict,
                status="ALLOWED",
                root_cause="none",
                failure_signature="none",
                drift_before=before.drift_score,
                drift_after=before.drift_score,
                similarity_before=before.similarity,
                similarity_after=before.similarity,
                signal_score=sig_score,
                resilience_dna_stamp=dna.stamp,
                backend=before.backend,
                proof_sha256=before.proof_sha256,
                redacted_flags=before.redacted_flags,
                domain_issues=before.domain_issues,
                encoded=False,
                log_path=None,
                safe_intent=safe_intent,
                safe_bad_output=safe_bad,
                final_output=safe_bad,
            )

        # 2. ISOLATE
        root_cause = before.root_cause or isolate_root_cause(
            safe_intent, safe_bad, before.redacted_flags, tool_error=tool_error
        )
        sig = compute_failure_signature(root_cause, before.domain_issues, action=before.drift_verdict)

        # 3. MUTATE
        mutated_raw = self.mutator(safe_intent, safe_bad, root_cause)
        safe_mutated, _ = redact_sensitive(mutated_raw)

        # 4. VALIDATE
        after = self.firewall.inspect(safe_intent, safe_mutated)
        if not after.allowed and after.domain_issues:
            # Hard fallback to deterministic intent lock if custom/LLM mutator violated guardrails
            fallback_text = default_mutator(safe_intent, safe_bad, root_cause)
            after = self.firewall.inspect(safe_intent, fallback_text)

        final_output = after.sanitized_output
        status = "HEALED" if (after.drift_score < before.drift_score and not after.domain_issues) else "QUARANTINED"

        sig_score = compute_signal_score(
            recency=recency,
            usage=usage,
            explicit_value=explicit_value,
            semantic_relevance=max(0.0, after.similarity),
            time_delta_days=time_delta_days,
        )

        # 5. ENCODE (immune memory + Obsidian + "Fixed Twice = Rule" ledger)
        encoded = False
        log_path: Optional[str] = None
        fix_occurrence = 0
        rule_promoted = False
        promoted_rule_id: Optional[str] = None

        record_dict_core = {
            "timestamp": ts.isoformat(timespec="seconds"),
            "agent_id": agent_id,
            "action": before.drift_verdict,
            "status": status,
            "root_cause": root_cause,
            "failure_signature": sig,
            "drift_before": before.drift_score,
            "drift_after": after.drift_score,
            "similarity_before": before.similarity,
            "similarity_after": after.similarity,
            "signal_score": sig_score,
            "resilience_dna_stamp": dna.stamp,
            "backend": after.backend,
            "proof_sha256": before.proof_sha256,
            "redacted_flags": before.redacted_flags,
            "domain_issues": before.domain_issues,
            "safe_intent": safe_intent,
            "safe_bad_output": safe_bad,
            "final_output": final_output,
        }

        if self.memory is not None:
            wrote, md_path, _ = self.memory.append_record(record_dict_core, now=ts)
            encoded = wrote
            if md_path is not None:
                log_path = str(md_path)

            ledger_res = self.memory.record_fix_and_maybe_promote(
                agent_id=agent_id,
                root_cause=root_cause,
                action=before.drift_verdict,
                drift_before=before.drift_score,
                drift_after=after.drift_score,
                domain_issues_before=before.domain_issues,
                domain_issues_after=after.domain_issues,
                safe_intent=safe_intent,
                validated_output=final_output,
                proof_sha256=before.proof_sha256,
                now=ts,
            )
            fix_occurrence = int(ledger_res["occurrence_count"])
            rule_promoted = bool(ledger_res["promoted"])
            if ledger_res.get("promoted_rule"):
                promoted_rule_id = str(ledger_res["promoted_rule"].get("rule_id"))

        return AntibodyRecord(
            timestamp=ts.isoformat(timespec="seconds"),
            agent_id=agent_id,
            action=before.drift_verdict,
            status=status,
            root_cause=root_cause,
            failure_signature=sig,
            drift_before=before.drift_score,
            drift_after=after.drift_score,
            similarity_before=before.similarity,
            similarity_after=after.similarity,
            signal_score=sig_score,
            resilience_dna_stamp=dna.stamp,
            backend=after.backend,
            proof_sha256=before.proof_sha256,
            redacted_flags=before.redacted_flags,
            domain_issues=before.domain_issues,
            encoded=encoded,
            log_path=log_path,
            safe_intent=safe_intent,
            safe_bad_output=safe_bad,
            final_output=final_output,
            fix_occurrence=fix_occurrence,
            rule_promoted=rule_promoted,
            promoted_rule_id=promoted_rule_id,
        )

    def run_trace_file(self, trace_path: Path | str) -> List[AntibodyRecord]:
        """Run the closed loop over a JSON trace file (single event or events list)."""
        raw = json.loads(Path(trace_path).read_text(encoding="utf-8"))
        events = raw.get("events") if isinstance(raw, dict) and isinstance(raw.get("events"), list) else [raw]
        records: List[AntibodyRecord] = []
        for ev in events:
            records.append(
                self.run(
                    original_intent=str(ev.get("original_intent", "")),
                    candidate_output=str(ev.get("candidate_output", "")),
                    agent_id=str(ev.get("agent_id", "trace_agent")),
                    tool_error=ev.get("tool_error"),
                )
            )
        return records
