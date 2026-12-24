# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""
Structural Authorship & Tamper-Evident Provenance for The Antibody Method™ / FUGU.OS.

Establishes immutable creator attribution for Roland Joseph Camacho Barcinas (RJ Barcinas),
originating from the Official Intellectual Property Manifest dated July 23, 2025 (Guam).
"""
from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Dict, Mapping, Optional

# Guam local timezone (UTC+10, no DST)
GUAM_TZ = dt.timezone(dt.timedelta(hours=10), name="ChST")

CREATOR_FULL_NAME = "Roland Joseph Camacho Barcinas"
CREATOR_ALIAS = "RJ Barcinas"
CREATOR_HANDLE = "@RjDr3ad"
CREATOR_ORIGIN = "Guam (Pacific/Guam)"
FRAMEWORK_NAME = "The Antibody Method™ (FUGU.OS / RESILIENCE.OS)"
PRIOR_ART_DATE = "2025-07-23"
PRIOR_ART_REFERENCE = "Official Intellectual Property Manifest — Roland Joseph Barcinas (July 23, 2025)"
PACKAGE_LICENSE = "Apache-2.0"
PACKAGE_VERSION = "0.1.0"
FUGU_PROOF_PREFIX = "RJ|FUGU.OS|2026"


def canonical_json(obj: Any) -> str:
    """Deterministic JSON serialization for cryptographic hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(text: str) -> str:
    """Return hex SHA-256 digest of UTF-8 text."""
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def fugu_proof_hash(content_sha256: str) -> str:
    """
    RJ Barcinas's canonical FUGU.OS proof stamp format:
        SHA256(RJ|FUGU.OS|2026|<content_sha256>)
    """
    return sha256_text(f"{FUGU_PROOF_PREFIX}|{content_sha256}")


@dataclass(frozen=True)
class ProvenanceRecord:
    """Immutable authorship & prior-art record embedded into every artifact."""

    creator: str = CREATOR_FULL_NAME
    alias: str = CREATOR_ALIAS
    handle: str = CREATOR_HANDLE
    origin: str = CREATOR_ORIGIN
    framework: str = FRAMEWORK_NAME
    prior_art_date: str = PRIOR_ART_DATE
    prior_art_reference: str = PRIOR_ART_REFERENCE
    license: str = PACKAGE_LICENSE
    version: str = PACKAGE_VERSION

    @property
    def attribution_sha256(self) -> str:
        """Deterministic SHA-256 fingerprint of the canonical creator record."""
        return sha256_text(canonical_json(asdict(self)))

    def to_dict(self) -> Dict[str, str]:
        data = asdict(self)
        data["attribution_sha256"] = self.attribution_sha256
        return data

    def markdown_badge(self) -> str:
        """Concise Markdown attribution footer for Obsidian notes and reports."""
        return (
            f"<!-- Provenance: {self.creator} ({self.alias} / {self.handle}) | "
            f"{self.framework} | Prior Art: {self.prior_art_date} | "
            f"Attribution SHA-256: {self.attribution_sha256} -->"
        )

    def format_card(self) -> str:
        """Human-readable signed provenance card for CLI output."""
        lines = [
            "========================================================================",
            f"  {self.framework} — v{self.version}",
            "========================================================================",
            f"  Creator          : {self.creator} ({self.alias})",
            f"  Handle           : {self.handle}",
            f"  Origin           : {self.origin}",
            f"  Prior Art Date   : {self.prior_art_date}",
            f"  Prior Art Source : {self.prior_art_reference}",
            f"  License          : {self.license} (NOTICE preservation required)",
            f"  Attribution Hash : {self.attribution_sha256}",
            "========================================================================",
        ]
        return "\n".join(lines)


# Singleton immutable provenance record for the package
PROVENANCE = ProvenanceRecord()


@dataclass(frozen=True)
class VerificationResult:
    """Result of verifying a provenance-stamped artifact."""

    valid: bool
    reason: str
    artifact_type: str
    creator: str
    prior_art_date: str
    expected_content_sha256: str
    actual_content_sha256: str
    expected_fugu_proof: str
    actual_fugu_proof: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def stamp_artifact(
    payload: Mapping[str, Any],
    artifact_type: str = "antibody_artifact",
    provenance: ProvenanceRecord = PROVENANCE,
    timestamp: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Return a deep copy of payload stamped with an immutable provenance block,
    canonical content_sha256, and RJ's fugu_proof_sha256.
    """
    body = copy.deepcopy(dict(payload))
    body.pop("provenance", None)

    content_hash = sha256_text(canonical_json(body))
    proof_hash = fugu_proof_hash(content_hash)
    ts = timestamp or dt.datetime.now(GUAM_TZ).isoformat(timespec="seconds")

    prov_block = provenance.to_dict()
    prov_block.update(
        {
            "artifact_type": artifact_type,
            "stamped_at": ts,
            "content_sha256": content_hash,
            "fugu_proof_sha256": proof_hash,
            "proof_formula": f"SHA256({FUGU_PROOF_PREFIX}|<content_sha256>)",
        }
    )

    stamped = dict(body)
    stamped["provenance"] = prov_block
    return stamped


def verify_provenance(
    stamped_payload: Mapping[str, Any],
    expected_provenance: ProvenanceRecord = PROVENANCE,
) -> VerificationResult:
    """
    Verify both creator attribution and tamper-evident payload integrity.
    Detects any modification to the payload, creator metadata, prior-art date,
    attribution hash, content hash, or FUGU.OS proof hash.
    """
    prov = stamped_payload.get("provenance")
    if not isinstance(prov, Mapping):
        return VerificationResult(
            valid=False,
            reason="missing_provenance_block",
            artifact_type="unknown",
            creator="",
            prior_art_date="",
            expected_content_sha256="",
            actual_content_sha256="",
            expected_fugu_proof="",
            actual_fugu_proof="",
        )

    body = {k: v for k, v in stamped_payload.items() if k != "provenance"}
    actual_content_hash = sha256_text(canonical_json(body))
    actual_fugu_proof = fugu_proof_hash(actual_content_hash)

    expected_content_hash = str(prov.get("content_sha256", ""))
    expected_fugu_proof = str(prov.get("fugu_proof_sha256", ""))
    artifact_type = str(prov.get("artifact_type", "unknown"))
    creator = str(prov.get("creator", ""))
    prior_art_date = str(prov.get("prior_art_date", ""))
    attr_hash = str(prov.get("attribution_sha256", ""))

    reasons = []
    if creator != expected_provenance.creator:
        reasons.append("creator_mismatch")
    if prior_art_date != expected_provenance.prior_art_date:
        reasons.append("prior_art_date_mismatch")
    if attr_hash != expected_provenance.attribution_sha256:
        reasons.append("attribution_hash_mismatch")
    if actual_content_hash != expected_content_hash:
        reasons.append("content_tampered")
    if actual_fugu_proof != expected_fugu_proof:
        reasons.append("fugu_proof_mismatch")

    return VerificationResult(
        valid=len(reasons) == 0,
        reason="ok" if not reasons else ",".join(reasons),
        artifact_type=artifact_type,
        creator=creator,
        prior_art_date=prior_art_date,
        expected_content_sha256=expected_content_hash,
        actual_content_sha256=actual_content_hash,
        expected_fugu_proof=expected_fugu_proof,
        actual_fugu_proof=actual_fugu_proof,
    )
