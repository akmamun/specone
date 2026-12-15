feat(INIT-NUDGE): specone init adds a rule that points feature work to specone

## What changed

- In a project set up for Claude Code, `specone init` writes a short marked rule block into `CLAUDE.md` (or `.claude/CLAUDE.md`): start a feature with `/specone:spec <idea>`, a bug with `/specone:fix <bug>` (`/specone-spec`, `/specone-fix` with skill copies). A new `CLAUDE.md` starts with `@AGENTS.md`. A re-run replaces only the text between the markers.
- Both AGENTS.md templates say small edits (typos, renames, docs) need no spec.
- `[init] rule = false` turns the rule off; `specone init --json` reports `rule` (`on`/`off`).
- An unsafe `CLAUDE.md` (symlink, not a regular file, unreadable, not UTF-8, too large, outside the project, bad markers, or one that appears, is read-only or cannot be written at write time) is left as it is with the warning `claude_md_skipped`; the write is re-checked at write time.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| INIT-NUDGE-AC01 | CLAUDE.md gets the rule | `plugin/cli/tests/test_init_nudge.py`, `plugin/cli/tests/test_init.py` |
| INIT-NUDGE-AC02 | AGENTS.md says small edits need no spec | `plugin/cli/tests/test_init_nudge.py` |
| INIT-NUDGE-AC03 | The rule can be turned off | `plugin/cli/tests/test_init_nudge.py` |
| INIT-NUDGE-AC04 | An unsafe CLAUDE.md is left as it is | `plugin/cli/tests/test_init_nudge.py` |

## Red and green

| Phase | Command | Exit code | Time |
|---|---|---|---|
| red | `make -C ../.. test` | 2 | 2026-12-15T00:59:19Z |
| green | `make -C ../.. test` | 0 | 2026-12-15T06:35:25Z |

## Review

Findings: major 3, minor 4, nit 3 (task 6, spec-compliance 3, security 1). Fixed 8, open 2 (F9 minor: the write-time skip cases, now in AC04; F10 nit: design wording, already updated). Accepted 0, waived 0.

## Waivers

Waivers: none

## Change note

[specs/features/init-nudge/changes/2026-12-15-init-nudge.md](changes/2026-12-15-init-nudge.md)
