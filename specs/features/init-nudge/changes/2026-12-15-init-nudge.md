# Change note: specone init adds a rule that points feature work to specone (INIT-NUDGE)

- Type: feature
- Date: 2026-12-15
- Spec: `specs/features/init-nudge/spec.md`
- Commit range: efe0d17..HEAD

## What changed

- In a project set up for Claude Code, `specone init` writes a short marked rule block into `CLAUDE.md` (or `.claude/CLAUDE.md` when only that exists): start a feature with `/specone:spec <idea>` and a bug with `/specone:fix <bug>` (`/specone-spec` and `/specone-fix` when specone's skill copies are in use and the plugin is not). A new `CLAUDE.md` starts with `@AGENTS.md`, so Claude Code still reads the project's AGENTS.md. A re-run replaces only the text between the markers.
- Both AGENTS.md templates now say that small edits (typos, renames, docs) need no spec.
- `[init] rule = false` in `.specone/config.toml` turns the rule off; `specone init --json` reports `rule` as `on` or `off`.
- An unsafe `CLAUDE.md` (symlink, not a regular file, unreadable, not UTF-8, too large, outside the project, bad markers, or one that appears, is read-only or cannot be written when init writes it) is left as it is with the warning `claude_md_skipped`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| INIT-NUDGE-AC01 | changed | `plugin/cli/tests/test_init_nudge.py`, `plugin/cli/tests/test_init.py` |
| INIT-NUDGE-AC02 | changed | `plugin/cli/tests/test_init_nudge.py` |
| INIT-NUDGE-AC03 | changed | `plugin/cli/tests/test_init_nudge.py` |
| INIT-NUDGE-AC04 | changed | `plugin/cli/tests/test_init_nudge.py` |

## Decisions made during the work

- Owner (akmamun), 2026-12-14: amended after the consistency review against v0.24.0 and re-approved.
- Owner, 2026-12-15: model choice for the build: implementation on Opus, planning on Fable.
- Review fixes: the regular-file check reuses `is_regular_file`; warning reasons are checked per case and hold no local path (an unreadable file leaked its absolute path through the `OSError` text); an over-limit file says it is too large; marker lines split only on `\n`; a written file ends with exactly one newline; the `CLAUDE.md` write is re-checked at write time (create with `O_EXCL|O_NOFOLLOW`, update through a temp file and `os.replace`, read-only files left alone).
- Owner, 2026-12-15, spec sync "change the spec": AC04 also covers the write-time cases; re-approved. The `claude_md_skipped` doc entry was updated to match.
- Open: F9 (minor; the write-time cases are now in AC04, but the finding stays open because its code file did not change again) and F10 (nit; design.md already names `write_claude_md`).
- No waivers and no forced moves. CLI-INIT has a History line for the CLI-INIT-AC03 amendment.

## Follow-ups

- None.
