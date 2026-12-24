# Changelog

All notable changes to **The Antibody Method™ / FUGU.OS** are documented in this file.

## [0.1.0] - 2026-12-25
### Added
- **Closed-Loop Antibody Engine (`engine.py`):** Full `Detect -> Isolate -> Mutate -> Validate -> Encode` pipeline with zero external runtime dependencies (Python 3.10+ stdlib only).
- **Structural Provenance (`provenance.py`):** Frozen `ProvenanceRecord` attributing Roland Joseph Camacho Barcinas (prior art `2025-07-23`), canonical `fugu_proof_sha256`, `stamp_artifact()`, and tamper-evident `verify_provenance()`.
- **Anti-Drift Formula (`drift.py`):** Exact `drift = 1 - cosine_sim(original_intent, output)` formula with `ALLOW (<0.15)`, `NUDGE (<0.25)`, `RESTORE (<0.45)`, and `HARD_RESET (>=0.45)` tiers, plus sequence drift and deterministic `hash-ngram:256` + optional local Ollama embeddings.
- **Resilience DNA (7D) & Adaptive Memory (`resilience.py`):** Exact 7-dimensional weighting `[20/20/25/15/10/5/5]`, canonical Obsidian stamp format (`0.74 ANTIFRAGILE [20/20/25/15/10/5/5]`), and exponential-decay `compute_signal_score()`.
- **Antibody L1-L4 Firewall (`layers.py`):** Secret/PII redaction (L1), semantic drift + idempotency cache + circuit breaker (L2), domain guardrails + root-cause isolation (L3), and proof hashing (L4).
- **Immune Memory & "Fixed Twice = Rule" Ledger (`memory.py`):** Append-only JSONL + Obsidian Markdown logs, `fixes.md` / `rules.md` / `undo.md` ledger with replay validation before promotion, clean rollback, and Sunday Upgrade Digest.
- **Local Ollama Client (`ollama_client.py`):** Zero-dependency stdlib client for local Ollama (`127.0.0.1:11434`) with deterministic `$0` offline fallback.
- **CLI (`cli.py`):** `provenance`, `run`, `diagnose`, `score-drift`, `score-dna`, `verify`, `rollback`, and `digest` subcommands.
- **Full Test Suite & Release Tooling:** `unittest` coverage, `CITATION.cff`, `NOTICE`, `PROVENANCE.md`, `RELEASE_CHECKLIST.md`, and `SHA256SUMS.txt`.
