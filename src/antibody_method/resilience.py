# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Resilience DNA (7D) & Adaptive Memory Signal Scoring (FUGU.OS / RESILIENCE.OS).

Original RJ Barcinas 7D Resilience DNA Weights (sum = 100):
    1. Consistency     : 20%
    2. Recovery        : 20%
    3. Risk Discipline : 25%
    4. Edge Retention  : 15%
    5. Adaptability    : 10%
    6. Focus           :  5%
    7. Composure       :  5%

Canonical Obsidian Stamp Format:
    0.74 ANTIFRAGILE [20/20/25/15/10/5/5]

Adaptive Memory Prioritization Formula:
    signal_score = ((recency * 0.3 + usage * 0.3 + explicit_value * 0.4)
                    * clamp(semantic_relevance, 0, 1))
                    * exp(-decay_lambda * max(0, time_delta_days))
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Dict, Tuple

from .provenance import PROVENANCE, stamp_artifact

RESILIENCE_DNA_WEIGHTS: Tuple[Tuple[str, int], ...] = (
    ("consistency", 20),
    ("recovery", 20),
    ("risk_discipline", 25),
    ("edge_retention", 15),
    ("adaptability", 10),
    ("focus", 5),
    ("composure", 5),
)

WEIGHT_VECTOR_STR = "/".join(str(w) for _, w in RESILIENCE_DNA_WEIGHTS)


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def classify_resilience(score: float) -> str:
    """Classify a 0..1 Resilience DNA score into FUGU.OS resilience tiers."""
    if score >= 0.70:
        return "ANTIFRAGILE"
    if score >= 0.55:
        return "RESILIENT"
    if score >= 0.40:
        return "ROBUST"
    return "FRAGILE"


@dataclass(frozen=True)
class ResilienceDNAReport:
    """7-Dimensional Resilience DNA score and canonical Obsidian stamp."""

    consistency: float
    recovery: float
    risk_discipline: float
    edge_retention: float
    adaptability: float
    focus: float
    composure: float
    score: float
    classification: str
    stamp: str

    def to_dict(self) -> Dict[str, Any]:
        payload = asdict(self)
        payload["weights"] = {name: weight for name, weight in RESILIENCE_DNA_WEIGHTS}
        return stamp_artifact(payload, artifact_type="resilience_dna_report", provenance=PROVENANCE)


def compute_resilience_dna(
    consistency: float = 0.75,
    recovery: float = 0.75,
    risk_discipline: float = 0.75,
    edge_retention: float = 0.70,
    adaptability: float = 0.75,
    focus: float = 0.70,
    composure: float = 0.75,
) -> ResilienceDNAReport:
    """
    Compute RJ Barcinas's 7D Resilience DNA weighted score and canonical stamp.
    Each input dimension is clamped to [0.0, 1.0].
    """
    dims = {
        "consistency": _clamp01(consistency),
        "recovery": _clamp01(recovery),
        "risk_discipline": _clamp01(risk_discipline),
        "edge_retention": _clamp01(edge_retention),
        "adaptability": _clamp01(adaptability),
        "focus": _clamp01(focus),
        "composure": _clamp01(composure),
    }

    total_weight = sum(w for _, w in RESILIENCE_DNA_WEIGHTS)
    weighted = sum(dims[name] * weight for name, weight in RESILIENCE_DNA_WEIGHTS) / float(total_weight)
    score = round(weighted, 4)
    classification = classify_resilience(score)
    stamp = f"{score:.2f} {classification} [{WEIGHT_VECTOR_STR}]"

    return ResilienceDNAReport(
        consistency=round(dims["consistency"], 4),
        recovery=round(dims["recovery"], 4),
        risk_discipline=round(dims["risk_discipline"], 4),
        edge_retention=round(dims["edge_retention"], 4),
        adaptability=round(dims["adaptability"], 4),
        focus=round(dims["focus"], 4),
        composure=round(dims["composure"], 4),
        score=score,
        classification=classification,
        stamp=stamp,
    )


def compute_signal_score(
    recency: float = 0.9,
    usage: float = 0.8,
    explicit_value: float = 1.0,
    semantic_relevance: float = 0.5,
    time_delta_days: float = 0.1,
    decay_lambda: float = 0.05,
) -> float:
    """
    RJ Barcinas's Adaptive Memory prioritization score:
        base = (recency * 0.3 + usage * 0.3 + explicit_value * 0.4) * clamp(semantic_relevance, 0, 1)
        signal_score = round(base * exp(-decay_lambda * max(0.0, time_delta_days)), 4)
    """
    r = _clamp01(recency)
    u = _clamp01(usage)
    e = _clamp01(explicit_value)
    rel = _clamp01(semantic_relevance)
    base = (r * 0.3 + u * 0.3 + e * 0.4) * rel
    return round(base * math.exp(-max(0.0, float(decay_lambda)) * max(0.0, float(time_delta_days))), 4)
