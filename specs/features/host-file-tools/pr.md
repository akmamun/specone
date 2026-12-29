feat(HOST-FILE-TOOLS): Host hooks also check file tools, and say when they are off

## What changed

- Codex `apply_patch` and Gemini CLI `write_file`, `replace`, `read_file`, `glob` and `grep_search` now go through the guard, with the same checks and reasons as in Claude Code. Patches to `.specone/config.toml` that touch `[secrets]` or any table line are refused, and each patch is also read with padded headers trimmed.
- Copilot CLI `edit`, `create` and `view` stay unhooked because GitHub's docs name no path field for them; the VS Code `PreToolUse` form gets the Claude Code checks.
- A hook that cannot run warns on stderr and exits 0, and never blocks the call. Re-running `init` updates an older hook entry in place.
- `init` warns `guard_hook_local` when the launcher is not in git.
- The docs list per host what is checked, what is not guarded, and that the hook fails open.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| HOST-FILE-TOOLS-AC01 | Codex `apply_patch` is checked | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC02 | Gemini CLI file tools are checked | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC03 | Copilot CLI file tools are checked where the docs confirm them | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC04 | A hook that cannot run warns and never blocks | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC05 | init says when the hook needs a launcher that is not in git | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC06 | The docs say what each host checks | `plugin/cli/tests/test_host_file_tools.py` |

## Red and green

- Red: `make -C ../.. test-spec SPEC=HOST-FILE-TOOLS`, exit 2, 3.3 s (2026-12-27T15:55:49Z)
- Green: `make -C ../.. test-spec SPEC=HOST-FILE-TOOLS`, exit 0, 4.3 s (2026-12-27T15:59:20Z)

## Review

Review: 17 findings; by severity: blocker 0, major 6, minor 7, nit 4; by lens: security 6, spec-compliance 11; open 3, fixed 14, waived 0.

## Waivers

Waivers: none

## Change note

[changes/2026-12-27-host-file-tools.md](changes/2026-12-27-host-file-tools.md)
