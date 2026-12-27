# Change note: Host hooks also check file tools, and say when they are off (HOST-FILE-TOOLS)

- Type: security
- Date: 2026-12-27
- Spec: `specs/features/host-file-tools/spec.md`
- Commit range: a156a05a82930084cfcc41f75c040c322209ba11..HEAD
- Review: 17 findings; by severity: blocker 0, major 6, minor 7, nit 4; by lens: security 6, spec-compliance 11; open 3, fixed 14, waived 0.

## What changed

- The guard hook now also checks file tools, not only shell commands. In Codex it checks `apply_patch`: each file the patch adds, updates, deletes or moves gets the same check as a Claude Code Write or Edit. In Gemini CLI it checks `write_file`, `replace`, `read_file`, `glob` and `grep_search`. An agent there can no longer write `state.json` or read `.env` through a file tool.
- A patch to `.specone/config.toml` is refused when it touches the `[secrets]` table, adds or removes any table line, or does not show which table it changes. Each patch is also read a second time with padded `***` headers trimmed, so spacing cannot hide a file.
- Copilot CLI: its docs name no path field for `edit`, `create` or `view`, so those tools stay unhooked and the docs list them as not guarded. The VS Code `PreToolUse` form (`Read`, `Write`, `Edit`) gets the Claude Code checks.
- A hook that cannot run now warns on stderr and lets the call go on. It used to exit 127, or exit 2, which Codex and Gemini read as "block". Running `specone init` again updates an older specone hook entry in place.
- `init` warns `guard_hook_local` when the launcher is not in git, so the hook works only on this machine.
- `docs/install.md`, `docs/security.md` and `docs/cli-json.md` list, per host, what is checked and what is not guarded, and say the hook fails open.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| HOST-FILE-TOOLS-AC01 Codex `apply_patch` is checked | new | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC02 Gemini CLI file tools are checked | new | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC03 Copilot CLI file tools are checked where the docs confirm them | new | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC04 A hook that cannot run warns and never blocks | new | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC05 init says when the hook needs a launcher that is not in git | new | `plugin/cli/tests/test_host_file_tools.py` |
| HOST-FILE-TOOLS-AC06 The docs say what each host checks | new | `plugin/cli/tests/test_host_file_tools.py` |

## Decisions made during the work

- Owner (2026-12-27): AC05 keeps the `absolute`-mode launcher out of git and warns instead.
- Owner (2026-12-27): spec sync found 6 tested behaviors that no AC named, all of which only refuse more. Owner answer: change the spec. AC01, AC02 and Constraints were amended through `specone amend --source` and re-approved; no forced move.
- Amends OWNER-INPUT-AC06 and AC07 (History line in OWNER-INPUT, AC text unchanged).
- Re-review after the amend and the track/integrate merge: security clean; spec-compliance added F16 (minor: Constraints do not list the E2E-FIXES-AC03 amendment, whose History line and test limit the build wrote) and F17 (nit: the OWNER-INPUT History line does not name the in-place hook update).
- No waived findings. Open: F15 (nit, `_has_guard_hook` unused), F16, F17.

## Follow-ups

- Hook Copilot `edit`, `create` and `view` once GitHub documents their path field.
