## SKILL-SPEC-REVIEW: Reopening an approved-to-verifying or done spec in /specone

Reopening an approved-to-verifying or done spec in /specone:spec edits the ACs and validates first, then runs `specone amend <ID> --note -` (reason on stdin). The CLI adds the History line, moves the spec to spec_review (done through draft) and clears the approval. The skill never moves the state with `state set` before editing, never shows `specone amend` to the user and never edits state.json; draft and spec_review specs stay where they are.

- Paths: `plugin/skills/spec/reopen.md`
<!-- source: plugin/skills/spec/reopen.md:26, updated: 2026-12-22 -->
