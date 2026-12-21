# D0057: The v0.30.0 leftovers ship in the same batch

- Status: accepted
- Date: 2026-12-20
- Decided by: the product owner
- Changes: FIX-BATCH-FOUR-AC07 (wider `--force` rule, GUARD-GAPS-AC01); the
  DESC-TRIM constraint on the six user-command descriptions (`help` only,
  GUARD-GAPS-AC04).

## Context

The FIX-BATCH-FOUR review left four open minors (F1, F3, F6, F7). The plugin
revalidation left two items: the plugin.json `network` field and a Codex-only
sentence in the help skill's description.

## Decision

1. Everything goes into v0.30.0 (owner: "Everything").
2. F1, F3, F6, F7 and the help description are fixed by GUARD-GAPS.
3. The `network` field is not added. The docs say it "doesn't allow or block
   any host", it needs Claude Code v2.1.328, and an older version may refuse
   the whole manifest. The hosts are documented in the security docs instead
   (DOCS-GAPS-AC01).
4. Pushes: the remaining specs are built on stacked local branches and pushed
   once, as one PR, so CI runs once (owner: "dont push freqenently").
