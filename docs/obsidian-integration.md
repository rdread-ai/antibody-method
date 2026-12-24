# Obsidian Vault & "Fixed Twice = Rule" Integration

When `--obsidian-vault <path>` is provided, `ImmuneMemoryStore` writes strictly **append-only** Markdown files inside your vault without ever modifying existing notes:

- `04_Logs/antibodies/YYYY-MM-DD.md` — Daily deduplicated antibody log in Guam time (`ChST / UTC+10`), complete with YAML frontmatter, Resilience DNA stamp, and `SHA256(RJ|FUGU.OS|2026|...)` proof footer.
- `04_Logs/antibodies/ledger/fixes.md` — Append-only record of every isolated and mutated failure signature.
- `04_Logs/antibodies/ledger/rules.md` — Permanent guardrails promoted automatically when a failure signature occurs **2 times** ("Fixed Twice = Rule") and passes before-vs-after replay validation.
- `04_Logs/antibodies/ledger/undo.md` — Pre-promotion state snapshots and rollback audit trail so any promoted rule can be reversed cleanly via:

```bash
PYTHONPATH=src python -m antibody_method rollback --memory-dir <dir> --obsidian-vault <vault>
```

Generate your weekly **Sunday Upgrade Digest** in Obsidian Markdown with:
```bash
PYTHONPATH=src python -m antibody_method digest --memory-dir <dir> --days 7
```
