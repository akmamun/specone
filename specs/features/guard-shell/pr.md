feat(GUARD-SHELL): the guard reads commands run through a shell string

## What changed

- The guard reads commands inside shell strings (`bash -lc "..."`, `sh -c`, also after `env`, `sudo`, `nohup`, `exec` and their options), `eval` words, text piped or fed by here-string or heredoc into a shell, and nested strings up to three levels; deeper or past 32 inner strings it refuses as too complex.
- PowerShell string code run by `iex`, `Invoke-Expression`, `&` or `powershell -Command` is joined and checked, with here-strings, comments, escapes, `$(...)` and curly quotes read as PowerShell reads them; .NET writes to proof files are refused.
- Pull request approvals through raw HTTP or GraphQL are refused; text tools and `git commit`/`git tag` messages stay allowed.
- The approve and waive skills end the owner's words with a random marker.
- A `\|` in a search pattern is not a path; `process.env` and similar code names are not `*.env` secret files when no file exists.
- `docs/security.md` and `docs/cli-json.md` list what is refused and what is still not caught.

## Acceptance criteria

| AC | Title | Tests |
|---|---|---|
| GUARD-SHELL-AC01 | Shell `-c` strings are checked as commands | `plugin/cli/tests/test_guard_shell.py`, `plugin/cli/tests/test_guard_gaps.py` |
| GUARD-SHELL-AC02 | `eval` words, shell pipes and here-strings are checked | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC03 | PowerShell string code and .NET writes are refused | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC04 | Pull request approvals through raw HTTP are refused | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC05 | The owner's words end at a marker pasted text cannot hold | `plugin/cli/tests/test_guard_shell.py`, `plugin/cli/tests/test_owner_commands_skills.py`, `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_waiver_human.py` |
| GUARD-SHELL-AC06 | A `\|` in a search pattern is not a path | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC07 | The docs list what is read and what is not | `plugin/cli/tests/test_guard_shell.py` |

## Red and green

- red: `make -C ../.. test-spec SPEC=GUARD-SHELL`, exit 2, 2026-12-27T16:19:04Z (first); last fix round red at 2026-12-28T01:22:04Z, exit 2.
- green: `make -C ../.. test-spec SPEC=GUARD-SHELL`, exit 0, 2026-12-28T01:24:08Z (commit bf978b2d, 116 tests).
- verify: `make -C ../.. check`, exit 0, 2026-12-28T04:34:49Z (commit cffd82b8).

## Review

43 findings; by severity: blocker 0, major 20, minor 21, nit 2; by lens: security 23, spec-compliance 20; open 3, fixed 40, waived 0.

Open minors: F33, F41, F43 (see the change note).

## Waivers

Waivers: none.

## Change note

[changes/2026-12-28-guard-shell.md](changes/2026-12-28-guard-shell.md)
