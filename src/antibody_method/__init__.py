# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
The Antibody Method™ / FUGU.OS — Standalone Adaptive Failure Immunology Library.

Created by Roland Joseph Camacho Barcinas (RJ Barcinas / @RjDr3ad), Guam.
Prior Art: Official Intellectual Property Manifest (July 23, 2025).
"""
from __future__ import annotations

from .drift import (
    ALLOW_MAX,
    DEFAULT_ENCODE_THRESHOLD,
    NO_ACTION_MAX,
    NUDGE_MAX,
    RESTORE_MAX,
    DriftEmbedder,
    DriftReport,
    classify_drift,
    compute_drift_report,
    compute_sequence_drift,
    cosine_similarity,
)
from .engine import AntibodyEngine, AntibodyRecord
from .layers import (
    DEFAULT_GUARDRAIL_RULES,
    ROOT_CAUSES,
    AntibodyFirewall,
    CircuitBreaker,
    GuardrailRule,
    IdempotencyCache,
    LayerVerdict,
    isolate_root_cause,
    redact_sensitive,
    validate_domain_rules,
)
from .memory import (
    ImmuneMemoryStore,
    ReplayValidationResult,
    compute_failure_signature,
    validate_replay_improvement,
)
from .ollama_client import OllamaClient, default_mutator, make_ollama_mutator
from .provenance import (
    CREATOR_ALIAS,
    CREATOR_FULL_NAME,
    CREATOR_HANDLE,
    CREATOR_ORIGIN,
    FRAMEWORK_NAME,
    GUAM_TZ,
    PACKAGE_VERSION,
    PRIOR_ART_DATE,
    PROVENANCE,
    ProvenanceRecord,
    VerificationResult,
    fugu_proof_hash,
    sha256_text,
    stamp_artifact,
    verify_provenance,
)
from .resilience import (
    RESILIENCE_DNA_WEIGHTS,
    ResilienceDNAReport,
    classify_resilience,
    compute_resilience_dna,
    compute_signal_score,
)

__author__ = CREATOR_FULL_NAME
__creator__ = f"{CREATOR_FULL_NAME} ({CREATOR_ALIAS} / {CREATOR_HANDLE})"
__copyright__ = f"Copyright (c) 2025-2026 {CREATOR_FULL_NAME} ({CREATOR_ALIAS})"
__license__ = "Apache-2.0"
__prior_art_date__ = PRIOR_ART_DATE
__version__ = PACKAGE_VERSION

__all__ = [
    "ALLOW_MAX",
    "AntibodyEngine",
    "AntibodyFirewall",
    "AntibodyRecord",
    "CREATOR_ALIAS",
    "CREATOR_FULL_NAME",
    "CREATOR_HANDLE",
    "CREATOR_ORIGIN",
    "CircuitBreaker",
    "DEFAULT_ENCODE_THRESHOLD",
    "DEFAULT_GUARDRAIL_RULES",
    "DriftEmbedder",
    "DriftReport",
    "FRAMEWORK_NAME",
    "GUAM_TZ",
    "GuardrailRule",
    "IdempotencyCache",
    "ImmuneMemoryStore",
    "LayerVerdict",
    "NO_ACTION_MAX",
    "NUDGE_MAX",
    "OllamaClient",
    "PRIOR_ART_DATE",
    "PROVENANCE",
    "ProvenanceRecord",
    "RESILIENCE_DNA_WEIGHTS",
    "RESTORE_MAX",
    "ROOT_CAUSES",
    "ReplayValidationResult",
    "ResilienceDNAReport",
    "VerificationResult",
    "__author__",
    "__copyright__",
    "__creator__",
    "__license__",
    "__prior_art_date__",
    "__version__",
    "classify_drift",
    "classify_resilience",
    "compute_drift_report",
    "compute_failure_signature",
    "compute_resilience_dna",
    "compute_sequence_drift",
    "compute_signal_score",
    "cosine_similarity",
    "default_mutator",
    "fugu_proof_hash",
    "isolate_root_cause",
    "make_ollama_mutator",
    "redact_sensitive",
    "sha256_text",
    "stamp_artifact",
    "validate_domain_rules",
    "validate_replay_improvement",
    "verify_provenance",
]
