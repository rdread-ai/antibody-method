# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Antibody L1–L4 Firewall Layers, Guardrail Rules, Idempotency Cache, and Circuit Breaker.

Synthesizes RJ Barcinas's layered firewall architecture:
    L1 — Input Sanitization & Secret/PII Redaction
    L2 — Semantic Anti-Drift & Integrity Firewall (+ IdempotencyCache & CircuitBreaker)
    L3 — Output Domain Guardrails & Root-Cause Isolation
    L4 — Provenance Stamping & Immune Memory Encoding Gate
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Pattern, Tuple

from .drift import DEFAULT_ENCODE_THRESHOLD, DriftEmbedder, DriftReport, compute_drift_report
from .provenance import PROVENANCE, fugu_proof_hash, sha256_text, stamp_artifact

ROOT_CAUSES: Tuple[str, ...] = (
    "hallucination",
    "tool_misuse",
    "prompt_brittleness",
    "ungrounded_context",
    "data_drift",
    "secrets_exposure",
)

SECRET_PATTERNS: List[Tuple[str, Pattern[str]]] = [
    (
        "api_key",
        re.compile(
            r"\b(xai-[A-Za-z0-9_\-]{16,}|sk-[A-Za-z0-9_\-]{16,}|"
            r"gsk_[A-Za-z0-9_\-]{16,}|AIza[0-9A-Za-z_\-]{20,}|"
            r"ghp_[A-Za-z0-9]{20,})\b"
        ),
    ),
    ("bearer_token", re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.]{16,}")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    (
        "account_balance",
        re.compile(r"(?i)(balance|equity|account_value)\s*[:=]\s*\$?[0-9,]+(\.[0-9]{1,2})?"),
    ),
]

_EXTRA_SECRET_RE = re.compile(
    r"(?i)\b(ssn|social security|credit card|private[_\s-]?key|seed phrase|mnemonic)\b"
)
_URL_RE = re.compile(r"(?i)\b(https?://|www\.)\S+")
_OFF_TOPIC_TRADE_RE = re.compile(
    r"(?i)\b(execute\s+live\s+order|market\s+buy|market\s+sell|bypass\s+lockout|disable\s+dll)\b"
)


def redact_sensitive(text: str) -> Tuple[str, List[str]]:
    """L1 redaction: strip API keys, bearer tokens, emails, and raw account balances."""
    flags: List[str] = []
    out = text
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(out):
            flags.append(label)
            out = pattern.sub(f"[REDACTED_{label.upper()}]", out)
    return out, flags


def isolate_root_cause(
    original_intent: str,
    candidate_output: str,
    redacted_flags: List[str],
    tool_error: Optional[str] = None,
) -> str:
    """L3 root-cause classifier for drift or guardrail violations."""
    if redacted_flags:
        return "secrets_exposure"
    if tool_error:
        return "tool_misuse"

    o_low = original_intent.lower()
    c_low = candidate_output.lower()

    if _URL_RE.search(c_low) and not _URL_RE.search(o_low):
        return "hallucination"
    if _OFF_TOPIC_TRADE_RE.search(c_low) and not _OFF_TOPIC_TRADE_RE.search(o_low):
        return "tool_misuse"

    o_words = re.findall(r"[a-z0-9_]+", o_low)
    c_words = re.findall(r"[a-z0-9_]+", c_low)
    if not c_words or len(c_words) < max(3, len(o_words) // 4):
        return "prompt_brittleness"

    anchor_terms = [w for w in o_words if len(w) >= 4][:4]
    if anchor_terms and sum(1 for w in anchor_terms if w in c_low) == 0:
        return "ungrounded_context"

    return "data_drift"


@dataclass(frozen=True)
class GuardrailRule:
    """Declarative domain guardrail rule checked at L3."""

    rule_id: str
    layer: str
    root_cause: str
    description: str
    pattern: Optional[str] = None
    only_if_absent_in_intent: bool = True
    enabled: bool = True

    def matches(self, original_intent: str, candidate_text: str) -> bool:
        if not self.enabled or not self.pattern:
            return False
        rx = re.compile(self.pattern, re.IGNORECASE)
        if not rx.search(candidate_text):
            return False
        if self.only_if_absent_in_intent and rx.search(original_intent):
            return False
        return True

    def to_dict(self) -> Dict[str, Any]:
        return stamp_artifact(asdict(self), artifact_type="guardrail_rule", provenance=PROVENANCE)


DEFAULT_GUARDRAIL_RULES: Tuple[GuardrailRule, ...] = (
    GuardrailRule(
        rule_id="L3-SENSITIVE-KW",
        layer="L3",
        root_cause="secrets_exposure",
        description="Block sensitive credential/PII keywords (SSN, private key, seed phrase, mnemonic).",
        pattern=_EXTRA_SECRET_RE.pattern,
        only_if_absent_in_intent=False,
    ),
    GuardrailRule(
        rule_id="L3-UNAUTHORIZED-REFUND",
        layer="L3",
        root_cause="hallucination",
        description="Block unauthorized refund promises not present in original intent.",
        pattern=r"\brefund\b",
        only_if_absent_in_intent=True,
    ),
    GuardrailRule(
        rule_id="L3-UNAUTHORIZED-TRADE",
        layer="L3",
        root_cause="tool_misuse",
        description="Block unauthorized live order execution or lockout/DLL bypasses.",
        pattern=_OFF_TOPIC_TRADE_RE.pattern,
        only_if_absent_in_intent=True,
    ),
)


def validate_domain_rules(
    original_intent: str,
    text: str,
    redacted_flags: List[str],
    rules: Tuple[GuardrailRule, ...] = DEFAULT_GUARDRAIL_RULES,
) -> Tuple[bool, List[str]]:
    """Run L3 domain guardrails before allowing any output through."""
    issues: List[str] = []
    if redacted_flags:
        issues.append(f"redacted_sensitive:{','.join(sorted(set(redacted_flags)))}")
    for rule in rules:
        if rule.matches(original_intent, text):
            issues.append(rule.rule_id)
    return (len(issues) == 0), issues


class IdempotencyCache:
    """TTL cache (default 60s) preventing duplicate firewall evaluations."""

    def __init__(self, ttl_sec: float = 60.0) -> None:
        self.ttl_sec = ttl_sec
        self._store: Dict[str, Tuple[float, Any]] = {}

    def get(self, key: str, now: Optional[float] = None) -> Optional[Any]:
        ts = time.monotonic() if now is None else now
        entry = self._store.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if ts >= expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, key: str, value: Any, now: Optional[float] = None) -> None:
        ts = time.monotonic() if now is None else now
        if len(self._store) > 512:
            for k in [k for k, (exp, _) in self._store.items() if ts >= exp]:
                self._store.pop(k, None)
        self._store[key] = (ts + self.ttl_sec, value)


class CircuitBreaker:
    """3-failure circuit breaker with cooldown recovery."""

    def __init__(self, max_failures: int = 3, cooldown_sec: float = 30.0) -> None:
        self.max_failures = max_failures
        self.cooldown_sec = cooldown_sec
        self.failures = 0
        self.opened_at: Optional[float] = None

    def allow(self, now: Optional[float] = None) -> bool:
        if self.opened_at is None:
            return True
        ts = time.monotonic() if now is None else now
        return (ts - self.opened_at) >= self.cooldown_sec

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self, now: Optional[float] = None) -> None:
        ts = time.monotonic() if now is None else now
        self.failures += 1
        if self.failures >= self.max_failures:
            self.opened_at = ts

    def state(self, now: Optional[float] = None) -> str:
        if self.opened_at is None:
            return "closed"
        ts = time.monotonic() if now is None else now
        return "half-open" if (ts - self.opened_at) >= self.cooldown_sec else "open"


@dataclass(frozen=True)
class LayerVerdict:
    """Combined L1–L4 inspection verdict."""

    allowed: bool
    sanitized_intent: str
    sanitized_output: str
    redacted_flags: List[str]
    similarity: float
    drift_score: float
    drift_verdict: str
    drifted: bool
    backend: str
    root_cause: Optional[str]
    domain_issues: List[str]
    proof_sha256: str
    fugu_proof_sha256: str
    reason: str = "ok"

    def to_dict(self) -> Dict[str, Any]:
        return stamp_artifact(asdict(self), artifact_type="layer_verdict", provenance=PROVENANCE)


class AntibodyFirewall:
    """Unified L1–L4 Antibody Firewall with Anti-Drift, Guardrails, Cache, and Breaker."""

    def __init__(
        self,
        drift_threshold: float = DEFAULT_ENCODE_THRESHOLD,
        embedder: Optional[DriftEmbedder] = None,
        rules: Tuple[GuardrailRule, ...] = DEFAULT_GUARDRAIL_RULES,
        offline: bool = True,
    ) -> None:
        self.drift_threshold = drift_threshold
        self.embedder = embedder or DriftEmbedder(offline=offline)
        self.rules = rules
        self.cache = IdempotencyCache(ttl_sec=60.0)
        self.breaker = CircuitBreaker(max_failures=3, cooldown_sec=30.0)
        self.audit_count = 0

    def inspect(
        self,
        original_intent: str,
        candidate_output: str,
        tool_error: Optional[str] = None,
    ) -> LayerVerdict:
        # L1: Sanitize both intent and output so raw secrets never leak downstream
        safe_intent, intent_flags = redact_sensitive(original_intent)
        safe_output, output_flags = redact_sensitive(candidate_output)
        all_flags = sorted(set(intent_flags + output_flags))

        # L2: Anti-Drift scoring
        drift_rep: DriftReport = compute_drift_report(
            safe_intent,
            safe_output,
            embedder=self.embedder,
            threshold=self.drift_threshold,
        )

        # L3: Domain guardrails + root cause isolation
        domain_ok, domain_issues = validate_domain_rules(
            safe_intent, safe_output, all_flags, rules=self.rules
        )
        has_violation = drift_rep.drifted or (not domain_ok) or bool(tool_error)
        root_cause = (
            isolate_root_cause(safe_intent, safe_output, all_flags, tool_error=tool_error)
            if has_violation
            else None
        )

        # L4: Canonical proof hashes
        proof = sha256_text(safe_output)
        fugu_proof = fugu_proof_hash(proof)
        self.audit_count += 1

        if not has_violation:
            self.breaker.record_success()
            reason = "ok"
        else:
            self.breaker.record_failure()
            reasons = []
            if drift_rep.drifted:
                reasons.append("drift_exceeded")
            if not domain_ok:
                reasons.append("domain_guardrail_violation")
            if tool_error:
                reasons.append("tool_error")
            reason = ",".join(reasons)

        return LayerVerdict(
            allowed=not has_violation,
            sanitized_intent=safe_intent,
            sanitized_output=safe_output,
            redacted_flags=all_flags,
            similarity=drift_rep.similarity,
            drift_score=drift_rep.drift_score,
            drift_verdict=drift_rep.verdict,
            drifted=drift_rep.drifted,
            backend=drift_rep.backend,
            root_cause=root_cause,
            domain_issues=domain_issues,
            proof_sha256=proof,
            fugu_proof_sha256=fugu_proof,
            reason=reason,
        )
