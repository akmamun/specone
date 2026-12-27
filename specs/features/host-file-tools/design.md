# Design: Host hooks also check file tools, and say when they are off (HOST-FILE-TOOLS)

## Host plan

None.

## Approach

Docs re-read 2026-12-27 (CLAUDE.md rule 8):
- Codex hooks (learn.chatgpt.com/docs/hooks): `PreToolUse` fires for
  `apply_patch` ("Match as `apply_patch`, `Edit`, or `Write`"), `tool_name`
  `apply_patch`, patch in `tool_input.command`; matcher is a regex.
- Gemini CLI (geminicli.com/docs/hooks/reference, /docs/tools/file-system,
  /docs/reference/tools): `write_file`, `replace`, `read_file` take
  `file_path`; `glob` and `grep_search` take `pattern` and `path` (the tools
  table says `dir_path`: both are read); `read_many_files` has no path field
  (`include`/`exclude`); matchers are regular expressions.
- Copilot CLI (docs.github.com hooks-configuration, use-hooks): tool names
  `edit`, `create`, `view` are listed, but no page documents their
  arguments, so none is hooked (AC03, recorded in the spec History). The
  PascalCase `PreToolUse` form reports Claude names (`view`->`Read`,
  `create`->`Write`, `edit`->`Edit`) with `tool_input`; the guard maps
  those. A non-zero hook exit other than 2 denies the call (fail closed),
  timeouts fail open.

guard.py: `host_payload` becomes `host_payloads`, a list of Claude Code
payloads; `hook_main` runs the existing checks on each (first refusal
wins). Gemini file tools map 1:1 to Write/Edit/Read/Glob/Grep. Codex
`apply_patch` is parsed: Add File -> Write (added lines), Delete File ->
Write with empty content, Update File -> MultiEdit with one edit per hunk
(context+removed as `old_string`, context+added as `new_string`), Move to ->
Write of the new path plus the delete of the old. So proof-file, secret,
`[secrets]` and (after the merge) GUARD-SELF checks apply unchanged. A
patch-only check refuses a `.specone/config.toml` hunk whose changed line
is in `[secrets]` or whose table the hunk does not show.

init.py: matchers `Bash|apply_patch` (Codex) and
`^(run_shell_command|write_file|replace|read_file|glob|grep_search)$`
(Gemini); Copilot stays `bash`. The hook command ends with
`|| { printf ... >&2; }` (AC04) instead of `|| true`. An existing specone
entry that differs from the current one is replaced in place, so re-running
init upgrades the matcher. A `guard_hook_local` warning when the launcher
is `absolute` or `plugin` and a hook is written or kept.

Rejected: exit 2 on a missing launcher (spec: fail open on purpose);
hooking Copilot `edit`/`create`/`view` on guessed fields.
Risk: merge with GUARD-SELF in guard.py; changes stay in the host code
paths and `hook_main`'s loop. GUARD-SELF refusal tests for patches run
once GUARD-SELF is in the branch (skip until `hook_file_write` exists).

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/src/specone/guard.py | host file-tool mapping, apply_patch parser, loop in hook_main | AC01, AC02, AC03 |
| plugin/cli/src/specone/init.py | matchers, fail-open command, entry upgrade, guard_hook_local | AC01, AC02, AC04, AC05 |
| docs/install.md | per-host checked / not guarded tools, fail open | AC06 |
| docs/security.md | same, unreadable patch, fail open | AC01, AC06 |
| docs/cli-json.md | guard row per host, guard_hook_local warning | AC05, AC06 |
| docs/schemas/init-1.schema.json | `guard_hook_local` warning code | AC05 |
| specs/features/owner-input/spec.md | Amended by HOST-FILE-TOOLS History line | AC01, AC04, AC06 |
| specs/features/host-file-tools/spec.md | History: Copilot docs result | AC03 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (json, re, shlex) | 3.11+ | already used in guard.py and init.py |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for HOST-FILE-TOOLS-AC01 to AC06 in plugin/cli/tests/test_host_file_tools.py (covers: HOST-FILE-TOOLS-AC01, HOST-FILE-TOOLS-AC02, HOST-FILE-TOOLS-AC03, HOST-FILE-TOOLS-AC04, HOST-FILE-TOOLS-AC05, HOST-FILE-TOOLS-AC06; reuse: _run_hook test helper (plugin/cli/tests/test_owner_input_guard.py:1))
- [x] 1.2 Map Gemini file tools and Copilot PascalCase file tools in guard.py (covers: HOST-FILE-TOOLS-AC02, HOST-FILE-TOOLS-AC03; reuse: host_payload (plugin/cli/src/specone/guard.py:3055))
- [x] 1.3 Parse Codex apply_patch into Write/MultiEdit payloads plus the patch `[secrets]` check (covers: HOST-FILE-TOOLS-AC01; reuse: setting_write (plugin/cli/src/specone/guard.py:2653))
- [x] 1.4 Matchers, fail-open hook command and entry upgrade in init.py (covers: HOST-FILE-TOOLS-AC01, HOST-FILE-TOOLS-AC02, HOST-FILE-TOOLS-AC04; reuse: guard_hook_entry (plugin/cli/src/specone/init.py:1127))
- [x] 1.5 guard_hook_local warning (covers: HOST-FILE-TOOLS-AC05; reuse: launcher_absolute warning (plugin/cli/src/specone/init.py:1736))
- [x] 1.6 Docs and amended-spec History lines (covers: HOST-FILE-TOOLS-AC06; new pattern: docs only)
