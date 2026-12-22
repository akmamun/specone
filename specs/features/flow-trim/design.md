# Design: FLOW-TRIM

## Host plan

None.

## Approach

CLI first (D0013 item 7: deterministic logic in the CLI). `specone owner --exit-zero` wraps the result after any hand-over. `specone init --json` gains `commit`, the same string its text prints. `testrun --skip-proven` drops its `check`-only rule and keeps the DONE-LEAN proof rules. The skills then change: the owner skills pass `--exit-zero`; init shows `commit`; spec and fix ask no extra "Approve?"; verify passes `--skip-proven` and skips the sync on a current end review; done commits before the move and amends after.

## Files to change

- plugin/cli/src/specone/owner.py (FLOW-TRIM-AC01)
- plugin/cli/src/specone/init.py (FLOW-TRIM-AC02)
- plugin/cli/src/specone/workflow.py (FLOW-TRIM-AC04)
- plugin/skills/approve/SKILL.md, plugin/skills/waive/SKILL.md, plugin/skills/accept/SKILL.md (FLOW-TRIM-AC01)
- plugin/skills/init/SKILL.md (FLOW-TRIM-AC02)
- plugin/skills/spec/review-and-approval.md, plugin/skills/fix/SKILL.md (FLOW-TRIM-AC03)
- plugin/skills/verify/SKILL.md (FLOW-TRIM-AC04, FLOW-TRIM-AC05)
- plugin/skills/done/SKILL.md (FLOW-TRIM-AC06)
- docs/cli-json.md, docs/schemas/owner-1.schema.json, docs/schemas/init-1.schema.json (FLOW-TRIM-AC01, FLOW-TRIM-AC02)
- specs/features/owner-commands/spec.md, skill-spec-review/spec.md, done-lean/spec.md, skill-verify/spec.md, skill-done/spec.md: History lines only (FLOW-TRIM-AC01, FLOW-TRIM-AC03, FLOW-TRIM-AC04, FLOW-TRIM-AC05, FLOW-TRIM-AC06)

## Tasks

- [x] 1. Failing tests for all six ACs (FLOW-TRIM-AC01, FLOW-TRIM-AC02, FLOW-TRIM-AC03, FLOW-TRIM-AC04, FLOW-TRIM-AC05, FLOW-TRIM-AC06). new pattern: one test file per spec for CLI and skill text
- [ ] 2. `owner --exit-zero` (FLOW-TRIM-AC01). reuse: plugin/cli/src/specone/owner.py:141 (run)
- [ ] 3. init `commit` field (FLOW-TRIM-AC02). reuse: plugin/cli/src/specone/init.py:1426 (_next_lines)
- [ ] 4. `--skip-proven` without `check` (FLOW-TRIM-AC04). reuse: plugin/cli/src/specone/workflow.py:2096 (skip_proven)
- [ ] 5. Skill text for all six ACs and History lines (FLOW-TRIM-AC01, FLOW-TRIM-AC02, FLOW-TRIM-AC03, FLOW-TRIM-AC04, FLOW-TRIM-AC05, FLOW-TRIM-AC06). new pattern: skill wording only
