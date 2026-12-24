# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Anti-Drift Formula & Semantic Degradation Scoring (FUGU.OS Specification).

Original RJ Barcinas Formula:
    drift = 1 - cosine_sim(original_intent, output)

Action Tiers:
    drift < 0.15            -> ALLOW (NO_ACTION)
    0.15 <= drift < 0.25    -> NUDGE
    0.25 <= drift < 0.45    -> RESTORE
    drift >= 0.45           -> HARD_RESET

Zero external dependencies: uses local Ollama embeddings when enabled and reachable,
falling back deterministically to BLAKE2b signed word+trigram hashing (hash-ngram:256).
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

from .provenance import PROVENANCE, stamp_artifact

# Exact FUGU.OS Anti-Drift thresholds
ALLOW_MAX = 0.15
NO_ACTION_MAX = ALLOW_MAX
NUDGE_MAX = 0.25
RESTORE_MAX = 0.45
DEFAULT_ENCODE_THRESHOLD = 0.35

DEFAULT_OLLAMA_EMBED_URL = "http://127.0.0.1:11434/api/embeddings"
DEFAULT_OLLAMA_EMBED_MODEL = "nomic-embed-text"


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two equal-length float vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (na * nb)))


def classify_drift(drift_score: float, legacy_allow_label: bool = False) -> str:
    """
    Classify a drift score into RJ's four FUGU.OS tiers:
        < 0.15  -> ALLOW (or NO_ACTION if legacy_allow_label=True)
        < 0.25  -> NUDGE
        < 0.45  -> RESTORE
        >= 0.45 -> HARD_RESET
    """
    if drift_score < ALLOW_MAX:
        return "NO_ACTION" if legacy_allow_label else "ALLOW"
    if drift_score < NUDGE_MAX:
        return "NUDGE"
    if drift_score < RESTORE_MAX:
        return "RESTORE"
    return "HARD_RESET"


def compute_sequence_drift(baseline_text: str, current_text: str) -> float:
    """
    Character-sequence drift for file/prompt integrity monitoring
    (preserved from RJ's fugu_antibody.py manifest verifier).
    """
    ratio = SequenceMatcher(None, baseline_text, current_text).ratio()
    return round(max(0.0, min(1.0, 1.0 - ratio)), 4)


class DriftEmbedder:
    """
    Pure-stdlib semantic embedder with optional local Ollama upgrade.

    When offline=True (default for deterministic tests and air-gapped runs),
    uses hash-ngram:256 exclusively with zero network calls.
    """

    def __init__(
        self,
        ollama_url: str = DEFAULT_OLLAMA_EMBED_URL,
        ollama_model: str = DEFAULT_OLLAMA_EMBED_MODEL,
        hash_dim: int = 256,
        timeout_sec: float = 1.5,
        offline: bool = True,
    ) -> None:
        self.ollama_url = ollama_url
        self.ollama_model = ollama_model
        self.hash_dim = hash_dim
        self.timeout_sec = timeout_sec
        self.offline = offline
        self._ollama_ok: Optional[bool] = False if offline else None

    def _try_ollama(self, text: str) -> Optional[List[float]]:
        if self.offline or self._ollama_ok is False:
            return None
        payload = json.dumps({"model": self.ollama_model, "prompt": text}).encode("utf-8")
        req = urllib.request.Request(
            self.ollama_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
                vec = data.get("embedding")
                if isinstance(vec, list) and vec:
                    self._ollama_ok = True
                    return [float(v) for v in vec]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            self._ollama_ok = False
        return None

    def hash_ngram_embed(self, text: str) -> List[float]:
        """Deterministic BLAKE2b signed word + character trigram projection."""
        vec = [0.0] * self.hash_dim
        cleaned = re.sub(r"\s+", " ", text.lower()).strip()
        tokens = re.findall(r"[a-z0-9_]+", cleaned)
        features = list(tokens)
        for tok in tokens:
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    features.append(tok[i : i + 3])
        if not features:
            return vec
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "big") % self.hash_dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        return [v / norm for v in vec] if norm > 0.0 else vec

    def embed(self, text: str) -> Tuple[List[float], str]:
        vec = self._try_ollama(text)
        if vec is not None:
            return vec, f"ollama:{self.ollama_model}"
        return self.hash_ngram_embed(text), f"hash-ngram:{self.hash_dim}"


@dataclass(frozen=True)
class DriftReport:
    """Structured Anti-Drift evaluation report."""

    similarity: float
    drift_score: float
    verdict: str
    drifted: bool
    threshold: float
    backend: str
    sequence_drift: float

    def to_dict(self) -> Dict[str, Any]:
        return stamp_artifact(asdict(self), artifact_type="drift_report", provenance=PROVENANCE)


def compute_drift_report(
    original_intent: str,
    candidate_output: str,
    embedder: Optional[DriftEmbedder] = None,
    threshold: float = DEFAULT_ENCODE_THRESHOLD,
) -> DriftReport:
    """Compute RJ's Anti-Drift score, cosine similarity, sequence drift, and tier verdict."""
    emb = embedder or DriftEmbedder(offline=True)
    v_intent, b_intent = emb.embed(original_intent)
    v_out, b_out = emb.embed(candidate_output)
    if b_intent != b_out or len(v_intent) != len(v_out):
        v_intent = emb.hash_ngram_embed(original_intent)
        v_out = emb.hash_ngram_embed(candidate_output)
        backend = f"hash-ngram:{emb.hash_dim}"
    else:
        backend = b_intent

    sim = cosine_similarity(v_intent, v_out)
    drift = max(0.0, min(1.0, 1.0 - sim))
    verdict = classify_drift(drift)
    seq_drift = compute_sequence_drift(original_intent, candidate_output)

    return DriftReport(
        similarity=round(sim, 4),
        drift_score=round(drift, 4),
        verdict=verdict,
        drifted=drift >= threshold,
        threshold=threshold,
        backend=backend,
        sequence_drift=seq_drift,
    )
