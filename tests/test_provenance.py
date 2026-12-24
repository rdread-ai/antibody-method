# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2025-2026 Roland Joseph Camacho Barcinas (RJ Barcinas) — The Antibody Method™ / FUGU.OS
"""Unit tests for deep structural authorship provenance and tamper detection."""
from __future__ import annotations

import copy
import unittest

import antibody_method as am
from antibody_method.provenance import (
    CREATOR_ALIAS,
    CREATOR_FULL_NAME,
    CREATOR_HANDLE,
    PRIOR_ART_DATE,
    PROVENANCE,
    ProvenanceRecord,
    stamp_artifact,
    verify_provenance,
)


class TestProvenance(unittest.TestCase):
    def test_package_metadata_attributes_rj(self) -> None:
        self.assertEqual(am.__author__, CREATOR_FULL_NAME)
        self.assertIn(CREATOR_ALIAS, am.__creator__)
        self.assertIn(CREATOR_HANDLE, am.__creator__)
        self.assertEqual(am.__prior_art_date__, "2025-07-23")
        self.assertEqual(am.__license__, "Apache-2.0")

    def test_provenance_record_is_immutable_and_deterministic(self) -> None:
        rec1 = ProvenanceRecord()
        rec2 = ProvenanceRecord()
        self.assertEqual(rec1.attribution_sha256, rec2.attribution_sha256)
        self.assertEqual(len(rec1.attribution_sha256), 64)
        self.assertEqual(rec1.prior_art_date, PRIOR_ART_DATE)
        with self.assertRaises(Exception):
            rec1.creator = "Someone Else"  # type: ignore[misc]

    def test_stamp_and_verify_roundtrip(self) -> None:
        payload = {"rule_id": "R-001", "drift": 0.42, "status": "HEALED"}
        stamped = stamp_artifact(payload, artifact_type="test_artifact")
        self.assertIn("provenance", stamped)
        self.assertEqual(stamped["provenance"]["creator"], CREATOR_FULL_NAME)
        self.assertEqual(stamped["provenance"]["prior_art_date"], "2025-07-23")
        self.assertEqual(stamped["provenance"]["attribution_sha256"], PROVENANCE.attribution_sha256)

        res = verify_provenance(stamped)
        self.assertTrue(res.valid)
        self.assertEqual(res.reason, "ok")

    def test_tamper_detection_catches_payload_and_creator_edits(self) -> None:
        stamped = stamp_artifact({"status": "HEALED", "score": 0.91}, artifact_type="test")

        # Tamper payload
        tampered_body = copy.deepcopy(stamped)
        tampered_body["score"] = 0.01
        res_body = verify_provenance(tampered_body)
        self.assertFalse(res_body.valid)
        self.assertIn("content_tampered", res_body.reason)

        # Tamper creator
        tampered_creator = copy.deepcopy(stamped)
        tampered_creator["provenance"]["creator"] = "Impostor"
        res_creator = verify_provenance(tampered_creator)
        self.assertFalse(res_creator.valid)
        self.assertIn("creator_mismatch", res_creator.reason)

        # Tamper prior-art date
        tampered_date = copy.deepcopy(stamped)
        tampered_date["provenance"]["prior_art_date"] = "2026-08-01"
        res_date = verify_provenance(tampered_date)
        self.assertFalse(res_date.valid)
        self.assertIn("prior_art_date_mismatch", res_date.reason)


if __name__ == "__main__":
    unittest.main()
