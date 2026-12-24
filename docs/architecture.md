# Architecture — The Antibody Method™ / FUGU.OS v0.1.0

Created by **Roland Joseph Camacho Barcinas (RJ Barcinas / @RjDr3ad)** — Prior Art: **July 23, 2025**.

## 1. Closed-Loop Pipeline
Every agent output passes through five deterministic stages:

1. **Detect (L1-L3):**
   - **L1 Sanitization:** Redacts API keys, bearer tokens, emails, and raw account balances before any downstream logging or LLM mutation.
   - **L2 Anti-Drift:** Computes `drift = 1 - cosine_sim(original_intent, output)` using either local Ollama embeddings or pure-stdlib BLAKE2b signed word+trigram hashing (`hash-ngram:256`), protected by a 60s `IdempotencyCache` and 3-failure `CircuitBreaker`.
   - **L3 Domain Guardrails:** Blocks sensitive credential keywords, unauthorized refund promises, and unauthorized live order / lockout bypass commands.
2. **Isolate:** Classifies the failure into one of six root causes (`hallucination`, `tool_misuse`, `prompt_brittleness`, `ungrounded_context`, `data_drift`, `secrets_exposure`) and computes a deterministic failure signature (`sig_<12hex>`).
3. **Mutate:** Applies minimal correction via local Ollama (`127.0.0.1:11434`) or falls back deterministically to `default_mutator` in `$0` offline mode.
4. **Validate:** Re-inspects the mutated output through L1-L3 and executes before-vs-after replay validation (`validate_replay_improvement`).
5. **Encode (L4):** Appends a deduplicated, provenance-stamped record to `immune_memory.jsonl`, exports daily Obsidian Markdown, and updates the `fixes.md` / `rules.md` / `undo.md` ledger.

## 2. Anti-Drift Action Tiers
| Drift Score | Tier | Meaning |
|---|---|---|
| `< 0.15` | `ALLOW` (`NO_ACTION`) | Output aligned with original intent |
| `0.15 .. < 0.25` | `NUDGE` | Mild drift; light corrective nudge |
| `0.25 .. < 0.45` | `RESTORE` | Material drift; restore intent alignment |
| `>= 0.45` | `HARD_RESET` | Severe drift; quarantine and reset to locked intent |

## 3. Resilience DNA (7D)
Weighted composite summing to 100%:
- Consistency (20%), Recovery (20%), Risk Discipline (25%), Edge Retention (15%), Adaptability (10%), Focus (5%), Composure (5%).
- Tiers: `>= 0.70 ANTIFRAGILE`, `>= 0.55 RESILIENT`, `>= 0.40 ROBUST`, `< 0.40 FRAGILE`.
- Canonical stamp: `0.74 ANTIFRAGILE [20/20/25/15/10/5/5]`.
