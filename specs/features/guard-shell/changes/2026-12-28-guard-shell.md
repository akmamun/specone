# Change note: The guard reads commands run through a shell string (GUARD-SHELL)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/guard-shell/spec.md`
- Commit range: a156a05a..track/v034-gshell (the branch also holds track/integrate work merged in and the cherry-picked dist budget change)
- Review: 43 findings; by severity: blocker 0, major 20, minor 21, nit 2; by lens: security 23, spec-compliance 20; open 3, fixed 40, waived 0.

## What changed

- The guard now reads a command run through a shell string: `bash -lc "specone approve X"`, `sh -c`, also after `env`, `sudo`, `nohup` or `exec`, also when the wrapper has its own option (`env -i bash -c ...`). It reads nested strings up to three levels, and refuses as too complex past that or past 32 inner strings.
- `eval` words, `echo` or `printf` text piped into a shell (also `/bin/echo`), shell here-strings and heredocs fed to a shell are checked the same way.
- PowerShell: code in strings run by `iex`, `Invoke-Expression`, `&` or `powershell -Command` is joined and checked. Here-strings, comments, backtick escapes, `$(...)` and curly quotes are read as PowerShell reads them. .NET file writes such as `[IO.File]::WriteAllText` to proof files are refused.
- A pull request approval sent through raw HTTP (`curl`, `gh api` with a review event of APPROVE, or the GraphQL mutation) is refused. Text tools (`grep`, `rg`, `echo`, `printf`) and `git commit`/`git tag` messages stay allowed.
- The owner's approve and waive skills end the owner's words with a random marker that pasted text cannot match.
- A `\|` in a search pattern is no longer read as a Windows path, and code names like `process.env` are not refused as `*.env` secret files when no such file exists.
- `docs/security.md` and `docs/cli-json.md` list what is now refused and what is still not caught.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-SHELL-AC01 | new | `plugin/cli/tests/test_guard_shell.py`, `plugin/cli/tests/test_guard_gaps.py` |
| GUARD-SHELL-AC02 | new | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC03 | new | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC04 | new | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC05 | new | `plugin/cli/tests/test_guard_shell.py`, `plugin/cli/tests/test_owner_commands_skills.py`, `plugin/cli/tests/test_flow_trim.py`, `plugin/cli/tests/test_waiver_human.py` |
| GUARD-SHELL-AC06 | new | `plugin/cli/tests/test_guard_shell.py` |
| GUARD-SHELL-AC07 | new | `plugin/cli/tests/test_guard_shell.py` |

## Decisions made during the work

- Owner, 2026-12-27: spec sync's fail-closed rules were named in AC01 to AC04, and F21 (a shell reading stdin anywhere on a heredoc's command line) was fixed.
- Owner, 2026-12-28: AC06 amended so `*.env` code names (`process.env`, `import.meta.env`, `Deno.env`, `Bun.env`) are not secret files when no file exists; the shell `-c` reader also runs on PowerShell calls (code fix).
- Owner, 2026-12-28: after the review round limit, two extra fix rounds were allowed (F36 to F40, then the AC01 wrapper-option gap with F41 and F42); the owner ran the forced moves to implementing. Spec sync mismatches (path-prefixed echo, git options before commit, wrapper options) were fixed in code with the owner's agreement.
- Owner, 2026-12-28: dist size budget raised to 2400 KB (cherry-picked from track/v034-security).
- The first verify run timed out under heavy machine load with no output; the re-run failed only on lint in the cherry-picked dist change, fixed by its follow-up commit; the third run passed.
- Waivers: none.

## Follow-ups

- Open minors: F33 (the code-name check also refuses when a file named by the whole word exists), F41 (`=#` that starts its own argument-mode word is read as a comment), F43 (`_shell_after_option` does not reset after the wrapped program's word, so it refuses more than AC01 names).
