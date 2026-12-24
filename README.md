# The Antibody Method™ (FUGU.OS / RESILIENCE.OS)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25616913.svg)](https://doi.org/10.5281/zenodo.25616913)

**Adaptive Failure Immunology, Anti-Drift Firewall, Resilience DNA (7D), and "Fixed Twice = Rule" Self-Upgrading Immune Memory**

Created by **Roland Joseph Camacho Barcinas (RJ Barcinas / @RjDr3ad)** — Guam (Pacific/Guam)  
**Prior Art:** Official Intellectual Property Manifest dated **July 23, 2025**  
**License:** Apache-2.0 (with mandatory `NOTICE` attribution preservation)  
**Runtime Dependencies:** **Zero** (100% pure Python 3.10+ stdlib; optional local Ollama `127.0.0.1:11434`)

---

## Architecture Overview

```text
                   +---------------------------------------------+
  Original Intent -|  L1: Input Sanitization & Secret Redaction  |
  Candidate Output |  L2: Anti-Drift (1 - cosine_sim) + Breaker  |
                   |  L3: Domain Guardrails & Root-Cause Isolate |
                   +----------------------+----------------------+
                                          | Violation / Drift
                                          v
                   +---------------------------------------------+
                   |  MUTATE: Local Ollama ($0) or Offline Lock  |
                   +----------------------+----------------------+
                                          |
                                          v
                   +---------------------------------------------+
                   |  VALIDATE: Re-inspect L1-L3 + Replay Check  |
                   +----------------------+----------------------+
                                          |
                                          v
                   +---------------------------------------------+
                   |  ENCODE (L4 + Provenance Stamp):            |
                   |   * immune_memory.jsonl (tamper-evident)    |
                   |   * Obsidian 04_Logs/antibodies/YYYY-MM-DD  |
                   |   * Fixed Twice = Rule (fixes/rules/undo)   |
                   +---------------------------------------------+
```

## Core Original Formulas Preserved
- **Anti-Drift Formula:** `drift = 1 - cosine_sim(original_intent, output)`
  - `< 0.15` -> `ALLOW` | `< 0.25` -> `NUDGE` | `< 0.45` -> `RESTORE` | `>= 0.45` -> `HARD_RESET`
- **Resilience DNA (7D):** `20% Consistency / 20% Recovery / 25% Risk Discipline / 15% Edge Retention / 10% Adaptability / 5% Focus / 5% Composure` -> stamped as `0.74 ANTIFRAGILE [20/20/25/15/10/5/5]`
- **Adaptive Memory Signal Score:** `((recency*0.3 + usage*0.3 + explicit*0.4) * relevance) * exp(-lambda * time_delta_days)`
- **"Fixed Twice = Rule" Ledger:** Tracks repeated failure signatures in `fixes.md`; on the 2nd verified occurrence, runs before-vs-after replay validation, snapshots prior state in `undo.md`, and promotes a permanent guardrail to `rules.md`.

---

## Quickstart ($0 Offline Mode)

```bash
# 1. Print RJ Barcinas's signed creator provenance card
PYTHONPATH=src python -m antibody_method provenance

# 2. Run the closed-loop engine on the included synthetic failure trace
PYTHONPATH=src python -m antibody_method run --trace examples/demo_failure_trace.json --memory-dir ./demo_memory --offline

# 3. Generate a Sunday Upgrade Digest from the ledger
PYTHONPATH=src python -m antibody_method digest --memory-dir ./demo_memory

# 4. Roll back a promoted rule cleanly via undo.md
PYTHONPATH=src python -m antibody_method rollback --memory-dir ./demo_memory

# 5. Verify release integrity against SHA256SUMS.txt
PYTHONPATH=src python -m antibody_method verify SHA256SUMS.txt
```

Run the full zero-dependency Python demo:
```bash
python examples/quickstart_demo.py
```

### Using Local Ollama ($0)
Omit `--offline` and pass your local model (defaults to `llama3.2:3b` on `http://127.0.0.1:11434/api/chat`). If Ollama is unreachable or times out, the engine falls back safely to the deterministic intent-lock mutator.

---

## Documentation & Provenance
- [Architecture Specification](docs/architecture.md)
- [Obsidian Vault & Fixed-Twice-Rule Integration](docs/obsidian-integration.md)
- [Authorship Lineage & Cryptographic Provenance](PROVENANCE.md)
- [Release & Zenodo DOI Checklist](RELEASE_CHECKLIST.md)
- [Citation Metadata](CITATION.cff)
