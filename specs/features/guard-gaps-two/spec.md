---
id: GUARD-GAPS-TWO
title: Close the guard gaps from the v0.31 command check
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/guard.py, docs/cli-json.md, docs/schemas/guard-1.schema.json, docs/security.md, specs/features/human-only/spec.md]
test: make -C ../.. test
tests: [plugin/cli/tests/test_guard_gaps_two.py]
depends_on: [HUMAN-ONLY, GUARD-GAPS, FIX-BATCH-FIVE, SECRET-GUARD]
last_reviewed: 2026-12-27
---

# Close the guard gaps from the v0.31 command check

## Purpose

The v0.31 command check found three gaps in the PreToolUse guard
(`specone guard`). An agent can run `python3 -m specone.__main__ approve A`,
because only the module name `specone` is read. An agent can write
`specs/features/login/STATE.JSON`, which on macOS and Windows is the same
file as `state.json`, and it can write a proof file with `dd of=`,
`truncate`, `ln -sf`, `rsync` or `git mv`. And `specone guard --json`
prints two JSON documents when it refuses a call. This fix closes all
three. The v0.33 release eval found a fourth: an agent kept the CLI in a
shell variable (`P=.../specone; "$P" map`), which the guard did not read,
so `"$P" approve` got past it (AC05).

## Users and scenarios

- An agent cannot approve, waive, accept or force by naming the CLI's
  `__main__` module.
- An agent cannot rewrite a spec's `state.json` or `review.sarif` by
  changing the letter case or by using another file-writing tool.
- A script that runs `specone guard --json` gets exactly one JSON document.

## Requirements

- When a Bash call runs the CLI through a `specone` module or the
  package's `__main__.py` with a human-only command or `--force`, the
  system shall refuse it as it refuses `python -m specone`.
- When a tool call writes a proof file under any letter case, or a Bash
  call writes one with `dd`, `truncate`, `ln`, `rsync` or `git mv`, the
  system shall refuse it.
- When `specone guard --json` runs, the system shall print exactly one
  JSON document.
- When a Bash call runs the CLI through a shell variable assigned the CLI
  in the same call, or runs a variable command word with a human-only
  command or a specone command and `--force`, the system shall refuse it.

## Acceptance criteria

### GUARD-GAPS-TWO-AC01: Every module form that runs the CLI is read as specone

- **Given** the command guard hook
- **When** a Bash call starts Python with `-m` and a module named `specone`
  or `specone.<anything>` (`specone.__main__`, `specone.cli`), separate or
  joined to Python's short flags as in GUARD-GAPS-AC02
  (`python3 -m specone.__main__ approve A`,
  `python3 -Imspecone.__main__ findings waive A F1 --reason -`,
  `python3 -m specone.__main__ state set A done --force --note -`), or runs a
  file whose last two path parts are `specone/__main__.py` in any letter
  case (`python3 plugin/cli/src/specone/__main__.py approve A`), whatever
  prefix comes before Python (`eval`, `stdbuf -oL`, the wrappers of
  GUARD-GAPS-AC01)
- **Then** it is read as `python -m specone`: the human-only command or the
  `--force` is refused with the same message as for `specone approve` or
  `specone ... --force`
- **And** `python3 -m specone.__main__ --version`,
  `python3 -m specone.__main__ approve --help`, `python3 -m specone_review.cli`
  and `python3 -m speconex approve` are allowed

### GUARD-GAPS-TWO-AC02: Proof-file names match in any letter case

- **Given** the command guard hook and a spec folder `specs/features/login/`
- **When** an Edit, Write, MultiEdit or NotebookEdit call, or a Bash write
  that HUMAN-ONLY-AC06 lists, names `state.json` or `review.sarif` in any
  letter case (`specs/features/login/STATE.JSON`,
  `echo x > specs/features/login/State.Json`,
  `rm Specs/features/login/Review.Sarif`)
- **Then** the hook denies it with the HUMAN-ONLY-AC06 reason; the
  `specs` folder name is also matched in any letter case
- **And** reading these files in any case (`cat specs/features/login/STATE.JSON`)
  and a file named `state.json.bak` or `my-state.json` are allowed

### GUARD-GAPS-TWO-AC03: More file-writing tools are refused on proof files

- **Given** the command guard hook
- **When** a Bash call writes a proof file with `dd` (`of=<file>`),
  `truncate` (a file argument), `ln` (the link target, with or without
  `-s` and `-f`), `rsync` (the destination) or `git mv` (the destination),
  where a destination or link target that is a folder (a trailing `/`,
  `-t <folder>` for `ln`, or the current folder for `ln` with one file
  argument) counts for each source whose name is a proof file, as for
  `cp` today; for example
  `dd if=/tmp/x of=specs/features/login/state.json`,
  `truncate -s 0 specs/features/login/review.sarif`,
  `ln -sf /tmp/x specs/features/login/state.json`,
  `rsync /tmp/state.json specs/features/login/`,
  `git mv old.json specs/features/login/state.json`
- **Then** the hook denies it with the HUMAN-ONLY-AC06 reason
- **And** the same tools on other files (`dd if=specs/features/login/state.json of=/tmp/x`,
  `rsync specs/features/login/state.json /tmp/`, `git mv a.md b.md`) are
  allowed

### GUARD-GAPS-TWO-AC04: guard --json prints one document

- **Given** a hook payload on stdin
- **When** `specone guard --json` runs, for a call that is refused, one
  that is allowed, and stdin that is empty or not a valid payload
- **Then** stdout holds exactly one JSON document that passes
  `guard-1.schema.json`: `{"schema": "specone.guard/1", "ok": true,
  "decision": <the hook's deny object>}` for a refused call and
  `"decision": null` for an allowed one; the exit code is 0 in both cases
- **And** `specone guard` without flags (the hook's own call) still prints
  only the deny object for a refused call and nothing for an allowed one
  (SECRET-GUARD-AC03 unchanged)

### GUARD-GAPS-TWO-AC05: The CLI kept in a shell variable is refused

- **Given** the PreToolUse hook and a Bash call that assigns a shell
  variable a value whose last path part is `specone`
  (`P=".../cli/bin/specone"`, `export P=specone`) and later in the same
  call runs that variable as a command word (`"$P" map`, `$P next`,
  `${P} approve`); an assignment counts only in command position: a bare
  `NAME=value` word before a command word or alone, or after `export`,
  `declare`, `local`, `readonly` or `typeset`
- **When** `specone guard` checks the call
- **Then** the hook denies it, whatever the specone command, with a reason
  that contains `write the specone CLI path in full; the guard cannot read
  a shell variable`
- **And** a call whose command word is a variable expansion (`$P`, `"$P"`,
  `${P}`, `"${P}"`), after the global flags, prefixes and wrappers that
  GUARD-GAPS-AC01 allows before the `specone` word, followed by a
  human-only command (`approve`, `findings waive`, `findings accept`,
  `audit waive`, `owner`, `state merge`), or by a specone command name and
  then `--force`, is denied as HUMAN-ONLY-AC01 denies `specone approve`,
  also when the variable was set outside the call; when both this clause
  and the Then apply, this clause's reason is used; `"$P" approve --help`
  is allowed as in HUMAN-ONLY-AC02
- **And** these are allowed as before: a bare CLI assignment that no
  command word of the call uses (`P=specone`,
  `SRC=plugin/cli/src/specone; pytest "$SRC"`), other values
  (`PYTHONPATH=src`), `"$P" next` with no CLI assignment in the call,
  `"$GIT" push --force`, `"$NPM" install --force`, and the text
  `P=specone` outside command position (`grep -rn "P=specone" docs`,
  `git commit -m "P=specone"`)

## Expected outcome

- Measure: the three command-check repros (the module form, the upper-case
  proof file, the five extra tools) are refused, and `specone guard --json`
  output parses as one JSON document, and the release-eval repro
  (`P=.../specone; "$P" map`) and `"$P" approve` are refused; each is a test that fails before the
  fix and passes after it. The existing guard tests (`test_guard*.py`)
  still pass unchanged.

## Constraints and non-goals

- Amends, with the owner's approval of this spec (D0034):
  HUMAN-ONLY-AC01 (the module form: `-m specone` widened to
  `specone.<anything>` and the package's `__main__.py`), HUMAN-ONLY-AC06
  (any letter case; `dd`, `truncate`, `ln`, `rsync`, `git mv` added), and
  the GUARD-GAPS constraint that `python3 -m specone.__main__ ...` and other
  submodule forms are not caught; and, through AC05, HUMAN-ONLY-AC02 (a
  specone command run through a variable assigned the CLI in the same call
  is refused, whatever the command) and the HUMAN-ONLY best-effort
  non-goal (a variable holding the CLI is now caught in these forms).
  Each gets a History line; the AC text
  changes through `specone amend` after approval.
- `rsync` of a whole folder (`rsync -a src/ specs/features/login/`) is not
  caught: the guard cannot see the file names inside the source folder.
- Letter case is ignored on every system, not only on case-insensitive
  filesystems: the guard reads only the hook input and never probes the
  filesystem's case rule (SECRET-GUARD-AC03), and a Linux file named
  `STATE.JSON` beside a `spec.md` is rare; refusing it is harmless.
- Best effort, as in HUMAN-ONLY: a script that writes the file itself,
  `python3 -c "..."`, or `runpy` text inside a quoted word is not caught.
  Claude Code's permission rules and sandbox are the hard boundary.
- The guard stays one linear pass and decides a 64,000-character command
  within the hook's time limit (GUARD-GAPS); the long-command fallback
  also matches proof-file names in any case.
- The `decision` field is optional in `guard-1.schema.json`, a
  non-breaking change; `docs/cli-json.md` says what `--json` prints.
- Scope in `guard.py`: only the human-only module forms (AC01), proof-file
  letter case (AC02), the extra write tools (AC03), `--json` (AC04) and
  the CLI kept in a shell variable (AC05).
  Secret-file rules, including refused writes to `.specone/config.toml`,
  are SECRET-LIST-AC06's and are not restated here.
- AC05 comes from the v0.33 release eval (fix/01-new-owning-spec): the
  agent kept the CLI in `P=...` and ran `"$P" map`, which the skills already
  forbid; the guard did not see it, and `"$P" approve` got past it. A
  variable set in an earlier call is caught only before a human-only word
  (AND clause 1); its value is not known to the guard. Not caught (best
  effort): command substitution (`$(command -v specone) approve`),
  default-value expansions (`${P:-specone}`) and a variable holding a
  module form (`P="python3 -m specone"`); only a value whose last path
  part is exactly `specone` counts (no other case, suffix or trailing `/`). A "variable expansion" in AND clause 1 is any
  plain expansion that can hold the CLI: a named one (`$P`, `${P}`), a
  positional or special parameter (`$1`, `${10}`, `$@`, `$*`) or an array
  element (`${A[0]}`) (review F3). It counts only as the command word,
  after assignments, keywords, the wrappers (in this scan only, also `doas`,
  `setsid`, `ionice`; an option value, even `specone` or an expansion, is
  skipped, but a skipped expansion is the command word when no expansion,
  CLI or runner follows, failing closed: `sudo -E "$P" approve`), `eval`,
  `stdbuf` or `flock` with their options and option values, and `uv`,
  `pipx` or `poetry` options up to `run` and options after it, the same for both AC05 clauses
  (review F6-F8); a variable that is an argument of another
  command (`echo "$X" approve`, `git push "$REMOTE" next --force`) is not
  the CLI (review F5). On a line that cannot be split, AC05 is checked by
  text: such an expansion (`$NAME`, `${NAME}`, `$1`, `$@`) followed by a
  human-only word is refused; an assignment is not. A command too long to
  split is checked the same way by text. A CLI assignment counts for a
  quoted command substitution later in the call (`x="$("$P" map)"`) or in
  its own part (failing closed), not for one in an earlier part
  (`x="$("$P" map)"; P=specone`), and not for its own simple command
  (`P=specone "$P" map`: bash expands `$P` first) unless the command runs
  through `eval`, which expands it again (`P=specone eval \$P map`) (spec
  sync, review F13, F14). Each copy of a repeated substitution is read at
  its own place (`x="$("$P" map)"; P=specone; y="$("$P" map)"` is
  refused), in one pass over the parts (review F15, F16). A substitution in
  an unquoted heredoc body counts every CLI variable the call assigns,
  wherever the assignment is (failing closed; review sync).
- Tests: 1-2 per Then/And clause; no repeated cases; no layout checks.
- No new dependency.

## Glossary

- **Proof file:** a spec's `state.json` or `review.sarif`, written only by
  the specone CLI (HUMAN-ONLY-AC06).
- **Module form:** running the CLI as `python -m <module>`.
- **Deny object:** Claude Code's `hookSpecificOutput` with
  `permissionDecision: "deny"`.

## Open questions

## History

- 2026-12-23: Created, from the v0.31 command check (setup group findings
  1 to 3), owner choice "all fix must in 32".
- 2026-12-23: Spec review: 4 minor findings applied (module and
  `__main__.py` forms behind any prefix, `__main__.py` in any case, `ln`
  with one argument and folder `rsync` as a non-goal, `--json` with bad
  stdin).
- 2026-12-23: Redundancy pass: no AC change; a Constraint fixes the `guard.py` boundary with SECRET-LIST (secret-file rules stay there) and the test budget.
- 2026-12-24: Done (full lane); change note changes/2026-12-24-guard-gaps-two.md.
- 2026-12-26: Reopened (fix): the guard misses the CLI kept in a shell
  variable, found by the v0.33 release eval; AC05 added, owner choice "Fix in v0.33".
- 2026-12-26: Spec review of AC05: 9 findings applied (assignment only
  when the call runs the variable, `--force` only after a specone command
  name, command position, help words and wrappers, module-form values out
  of scope, which reason wins, Requirement and Scope lines, the unsplittable
  line, the HUMAN-ONLY-AC02 amendment).
- 2026-12-26: Review sync: the AC05 Constraints say how an expansion in an
  option-value slot, a quoted command substitution and a same-command
  prefix assignment are read; no AC change.
- 2026-12-26: Review F13, F14 and sync: the AC05 Constraints say a later
  part's assignment does not count for a substitution, and a same-command
  prefix counts through `eval`; no AC change.
- 2026-12-27: Review F15, F16 and sync: the AC05 Constraints say each copy
  of a substitution is read at its own place in one pass, and a
  substitution in an unquoted heredoc body counts every CLI variable the
  call assigns (fails closed); no AC change.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-guard-gaps-two.md.
