# Change note: The guard protects its own launcher and hook files (GUARD-SELF)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/guard-self/spec.md`
- Commit range: a156a05a..HEAD
- Review: 34 findings; by severity: blocker 0, major 18, minor 13, nit 3; by lens: security 20, spec-compliance 14; open 1, fixed 31, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## What changed

The guard now protects the files that make up the guard itself. An agent can
no longer write, delete, move or `chmod` the project launcher
(`.specone/bin/specone`, `specone.cmd`, anything below `.specone/bin/`) or
`.github/hooks/specone.json`, nor remove or move a folder that holds one. Only
`specone init` writes them. A shell command over 64,000 characters that names
one of these files or a proof file is refused whatever it does.

In `.codex/hooks.json` and `.gemini/settings.json`, which also hold the
user's settings, an agent may change other keys and remove the user's own
hook entries, but an edit that removes or changes the specone hook, adds an entry
to its event, hides the hook text or pushes the file past 8 MiB is refused.
Shell writes to these files, and removing or moving their folders, are
refused while they hold the hook.

`git checkout <rev> -- <file>`, `git restore --source <rev>` and readable
patches (`git apply`, `git am`, `patch`) that touch a guarded file are
refused. Plain `git checkout -- <file>` and `git restore <file>` still work.

`specone owner approve` and `owner waive` run the project launcher only when
its text equals what `specone init` would write for this project now. They
run that exact text with `python -I` and `PYTHONSAFEPATH=1`; any other
launcher is skipped with one warning line, and the step runs in the plugin's
own CLI.

`specone init` rewrites a launcher an older specone shipped for the same MODE
and TARGET, and keeps any other differing launcher with a `launcher_kept`
warning. When init cannot merge a hook file, its message says the owner adds
the hook. `docs/security.md`, `docs/cli-json.md` and the guard help list the
protected files and the gaps still open.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-SELF-AC01 | new | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC02 | new | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC03 | new | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC04 | new | `plugin/cli/tests/test_guard_self.py`, `plugin/cli/tests/test_owner_commands_cli.py`, `plugin/cli/tests/test_flow_trim.py` |
| GUARD-SELF-AC05 | new | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC06 | new | `plugin/cli/tests/test_guard_self.py` |
| GUARD-SELF-AC07 | new | `plugin/cli/tests/test_guard_self.py` |

## Decisions made during the work

- Waived by akmamun (accepted-risk, 2026-12-28): F27 (piped patch text is
  not read) and F28 (`chmod` on a shared hook file or its folder). Both are
  Known gaps in the spec Constraints and `docs/security.md`.
- F16 (minor, a planted `.gitmodules` with a `relative` launcher) stays open
  as an accepted gap; `relative`-mode CLI code in the project is listed as
  open in `docs/security.md`.
- Owner decisions 2026-12-27 and 2026-12-28 amended AC01, AC02, AC04 and AC07
  during review (F14, F18, F21, the launcher upgrade bug, the fail-closed
  rules) and added AC07.
- Verify spec sync (owner decision 2026-12-28): two more gaps already in
  `docs/security.md` were added to Constraints, with no AC change: `chmod` on
  a folder that holds an AC01 file, and the two-step `git reset` then
  `git checkout --` rollback. A second sync flagged one `docs/security.md`
  sentence ("remove its own hook entries"); the build changed it to "your
  own hook entries" to match AC02, without asking the owner, since it only
  makes the docs say what the approved AC says.
- Verify round 1 failed on lint: two over-long comment lines from the dist
  budget commit were wrapped, with no text change.
- Amended by History lines only (D0034): HUMAN-ONLY-AC06 and its git-restore
  constraint, SECURITY-HARDEN-AC02, SECURITY-HARDEN-AC05, OWNER-COMMANDS-AC02,
  CLI-INIT-AC03 and CLI-INIT-AC05.
- The owner raised the dist size budget to 2400 KB (DIST-SIZE-AC01,
  QUESTIONS-ONCE-AC03 amended, `docs/proposals/2026-12-28-dist-budget.md`).
- No forced moves.

## Follow-ups

- The spec's front matter `tests:` stays as approved; test files that
  `map --fill` leaves out can be added only with a new approval.
- New knowledge entries for `SELF_FILES` and `launcher_kept` wait until the
  app's `patterns.md` has room (curator question).
