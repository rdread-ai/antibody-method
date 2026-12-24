# Authorship Lineage & Cryptographic Provenance

## 1. Original Creation & Prior Art
- **Creator:** Roland Joseph Camacho Barcinas (RJ Barcinas / RJDread / @RjDr3ad)
- **Origin:** Guam (Pacific/Guam, UTC+10)
- **Prior Art Date:** **July 23, 2025**
- **Permanent CERN/Zenodo DOI:** [10.5281/zenodo.25616913](https://doi.org/10.5281/zenodo.25616913)
- **Canonical Repository:** https://github.com/rdread-ai/antibody-method
- **Prior Art Reference:** *Official Intellectual Property Manifest — Roland Joseph Barcinas (July 23, 2025)* covering:
  1. **The Antibody Method™** — Adaptive Failure Immunology Framework
  2. **FUGU.OS™** — Recursive Operating Framework for Human-AI Systems
  3. **FUGU.AI™** — AI Assistant / Recursive Engineering Agent ("Antibody to Drift")
  4. **The Omniscient Engine Protocol™** — Edge-Processing Recursive Reasoning Stack

## 2. Structural Provenance Inside the Codebase
Authorship is embedded structurally at five independent layers:

1. **Legal Attribution (`LICENSE` + `NOTICE`):** Licensed under Apache-2.0 with a mandatory `NOTICE` file that downstream redistributions must preserve under Section 4(d).
2. **SPDX & Copyright Headers:** Every Python source and test file carries an explicit SPDX license identifier and copyright notice for Roland Joseph Camacho Barcinas.
3. **Immutable Runtime Record (`antibody_method.provenance.PROVENANCE`):** A frozen dataclass holding creator metadata, prior-art date (`2025-07-23`), and a deterministic SHA-256 `attribution_sha256` fingerprint.
4. **Tamper-Evident Artifact Stamping (`stamp_artifact` / `verify_provenance`):** Every Drift report, Resilience DNA report, Layer verdict, Antibody record, JSONL immune-memory entry, promoted rule, rollback report, and Sunday digest is stamped with:
   - `content_sha256 = SHA256(canonical_json(payload))`
   - `fugu_proof_sha256 = SHA256("RJ|FUGU.OS|2026|" + content_sha256)`
   - `attribution_sha256` bound to the creator record
5. **Release Integrity Manifest (`SHA256SUMS.txt`):** Cryptographic SHA-256 checksums for every file in the `v0.1.0` release.

## 3. Verifying Provenance & Integrity
Run directly from the release root:

```bash
# Print the signed creator provenance card
PYTHONPATH=src python -m antibody_method provenance

# Verify every file in the release against SHA256SUMS.txt
PYTHONPATH=src python -m antibody_method verify SHA256SUMS.txt

# Verify any stamped JSON artifact or JSONL immune-memory file
PYTHONPATH=src python -m antibody_method verify path/to/artifact.json
```
