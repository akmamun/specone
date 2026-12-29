---
id: AUDIT-FIXES
title: Fix the small-fix check, raised waived findings, unmasked code and the launcher
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/findings.py, plugin/cli/src/specone/secrets.py, review/src/specone_review/secrets.py, plugin/cli/src/specone/init.py, plugin/cli/src/specone/templates/launcher.tmpl, docs/cli-json.md, docs/schemas/findings-fixcheck-1.schema.json, plugin/skills/implement/when-stuck.md, plugin/cli/src/specone/templates/skills/specone-implement/when-stuck.md, docs/security.md, CHANGELOG.md]
tests: [plugin/cli/tests/]
depends_on: [REVIEW-COST, RUN-SCOPE, PROOF-INPUTS, CLI-FINDINGS, FINDINGS-CLOSE, FINDING-SAME-AS, SECRET-MASK, GUARD-SELF]
last_reviewed: 2026-12-29
---

# Fix the small-fix check, raised waived findings, unmasked code and the launcher

## Purpose

The v0.34.0 release audit found four defects in code this release ships.
The owner approved a fix for each on 2026-12-29.

First, REVIEW-COST lets one agent fix a small review finding, and
`specone findings fixcheck` checks its proof. In normal projects the check
always fails, for two reasons. `specone testrun` runs only the spec's own
tests, but the check accepts only the app's whole `test` command. And the
review has just written `review.sarif`, which the check counts as part of the
fix. So good work is undone and done again by more agents.

Second, when a review reports a waived finding again with a higher severity,
the new problem disappears inside the old waiver. A new blocker can then
reach `done` unseen.

Third, the mask that hides secret values misses common code, such as
`password: str = "<v>"`. The review Action uses the same mask before it sends
a diff to an AI model, so such a value would be sent.

Fourth, Python looks for modules next to the script it runs. An empty `re.py`
in `.specone/bin/` breaks the launcher, and then the guard hook does not run
in Codex, Copilot CLI and Gemini CLI.

## Users and scenarios

- An app's `test` is `python3 -m unittest`. An agent writes one failing test,
  runs `specone testrun <ID> --phase red --json`, and fixes one line. The
  check passes, and the build goes on with no extra agent.
- The owner waived a minor finding. A later review reports the same problem
  as a blocker. The owner sees a new open blocker, and the old waiver is as
  the owner left it.
- A pull request adds `const apiKey: string = "<v>"`. The review Action sends
  `const apiKey: string = "***"` to the model.

## Requirements

- When `findings fixcheck` checks the red run, the system shall accept the
  app's `test_spec` or narrowed `test` that `specone testrun` runs for it.
- When `findings fixcheck` measures the fix, the system shall leave out the
  uncommitted `review.sarif` of the spec's own folder.
- When a review reports a waived finding with a higher severity, the system
  shall record a new open finding and leave the waived one unchanged.
- When specone masks text, the system shall also mask the code assignments
  listed in AC04, in the CLI and in the review Action alike.
- When the project launcher runs, the system shall not load a module from the
  launcher's own folder.

## Acceptance criteria

### AUDIT-FIXES-AC01: fixcheck accepts the spec's own test run

- **Given** a spec in `implementing` and a small fix that meets every other
  rule of REVIEW-COST-AC04
- **When** `specone findings fixcheck <ID> --since <since> --json` runs
- **Then** the red run's command counts when it is the app's `test`, as
  today, or when the run has scope `spec` and its command equals, by
  `command_sha256`, the one the CLI finds now for the spec: the app's
  `test_spec` with `{id}` replaced, or the app's `test` narrowed to the
  spec's test files
- **And** a test records the red run with a real `specone testrun <ID>
  --phase red` (no `--cmd`, no hand-written run record), then makes a
  one-line fix, and gets `proof_ok` and `fix_ok` true: once with a narrowed
  `python3 -m unittest` and once with `test_spec`
- **And** a run gives `run_command` and `proof_ok` false when only one of the
  two holds: scope `spec` with another command, or the right command with no
  scope; so does a front matter `test` that differs from the app's `test`,
  as today
- **And** when `.specone/config.toml` or the spec's own `spec.md` has an
  uncommitted change, the check gives `run_command` for every run, because
  the fix could change which command counts; a file that is untracked,
  git-ignored, or changed while marked skip-worktree or assume-unchanged
  counts as changed, and so does a failed `git` call

### AUDIT-FIXES-AC02: The size check leaves out the spec's own review.sarif

- **Given** a small fix with `proof_ok` true, after `specone findings add`
  wrote `review.sarif` in the spec's folder and nobody committed it
- **When** `specone findings fixcheck <ID> --since <since> --json` runs
- **Then** the file with exactly that path, `review.sarif` in this spec's
  folder, tracked or untracked, counts for none of
  `fix_files`, `fix_lines`, `fix_binary` and `fix_test_file`, as `state.json`
  and `metrics.json` do today; a one-line fix next to a new 77-line
  `review.sarif` gets `fix_ok` true
- **And** a `review.sarif` in any other folder still counts, and any inside
  the test commit still gives `other_files_in_commit`

### AUDIT-FIXES-AC03: A raised severity opens a new finding

- **Given** a waived finding F1 (severity `minor`) and a `specone findings
  add` run of the same lens that reports the same slug and file, with the same
  or another AC
- **When** the reported severity is higher than F1's (the order is `blocker`,
  `major`, `minor`, `nit`), and no other finding takes the report (below)
- **Then** the report becomes a new open finding F2 with the next free ID,
  listed as added, and the move guards count it (an open blocker or major
  refuses `done`, CLI-FINDINGS-AC03)
- **And** with the same or a lower severity no finding is added and F1 stays
  waived, as today; once the owner has waived F2 too, a report at F2's
  severity or lower, with any AC, adds nothing
- **And** no report changes a stored field of a waived finding, whatever its
  severity; so F1 keeps the severity it had when it was waived, and a lower
  report followed by one at F1's severity adds nothing
- **And** a report is matched in this order:
  1. an open or fixed finding with the same lens, slug, file and AC, as today;
  2. when waived findings have the same lens, slug and file, F1 is the one of
     them with the highest severity, whatever its AC, and a report at F1's
     severity or lower goes to F1 and changes nothing;
  3. a report with a higher severity goes to the open finding with the same
     lens, slug, file and task (none for an end review) and the lowest ID,
     whose severity is not higher than the report's, that no report of this
     run names by its AC or has taken, and that no fixed claim of this run
     names; that finding takes the report's AC and fields;
  4. else the report becomes the new finding F2
- **And** so a second round that reports F2's problem with another AC updates
  F2 and adds nothing, and a report that F1's waiver covers never changes an
  open finding with another AC
- **And** `same_as` naming F2 is accepted when F2's lens, slug and file stay
  the same, with the same or another AC, though a waived finding has the new
  key; the new key of an open or fixed finding is still refused

### AUDIT-FIXES-AC04: More code assignments are masked

- **Given** `mask_secret_values` in the CLI and its copy in the review
  Action, and a quoted value of 8 or more characters given to a name that
  looks secret (the words of CLI-FINDINGS-AC04: `key`, `secret`, `token` or
  `password`, any case), with the name, the type, the sign and the value all
  on one line
- **When** the text holds one of these forms, with single or double quotes
  and with or without spaces around the sign:
  - a type between the name and `=`: `password: str = "<v>"`,
    `const apiKey: string = "<v>"`, `token: Final[str] = "<v>"`,
    `token: str | None = "<v>"`, `token: str|None = "<v>"`;
  - Go: `password := "<v>"`, `var password string = "<v>"` and
    `const password string = "<v>"`;
  - a quoted name in square brackets: `os.environ["API_KEY"] = "<v>"`;
  - a quoted name and a default: `os.environ.setdefault("API_KEY", "<v>")`,
    `os.getenv("API_KEY", "<v>")`, `os.environ.get("API_KEY", "<v>")`; only
    the second argument is the value;
  - a quoted name with `=>`: `'password' => '<v>'`;
  - JSON with its quotes escaped once: `{\"password\": \"<v>\"}`
- **And** the value may hold the other kind of quote or, outside the escaped
  JSON form, an escaped quote, as for the quoted names of SECRET-MASK-AC01:
  `password: str = "it's-a-long-one"` becomes `password: str = "***"`
- **Then** the value becomes `***` and the name stays readable, in both
  copies with the same result
- **And** these stay exactly as they are:
  - `password := os.Getenv("DB_PASSWORD")`, `password: str = None`,
    `password: str = get_password()` and `password: str = "short"`;
  - `os.getenv("REGION", "northwest12")` and
    `os.environ.get("REGION", "northwest12")`;
  - `os.environ.get("API_KEY")`, `os.environ.get("API_KEY", "short")` and
    `config.get("API_KEY", "northwest12")`;
  - `const port string = "northwest12"` and
    `region: str|None = "northwest12"`;
  - `def login(password: str, name: str = "northwest12")`;
  - `port: int = "northwest12"`, `'title' => 'northwest12'` and
    `{\"name\": \"northwest12\"}`;
  - `token => "northwest12"` (an arrow function);
  - `os.environ["API_KEY"] == "northwest12"` (a comparison);
  - `The password: see docs = "northwest12"` and
    `Keep const and password rules apart = "northwest12"` (prose);
  - `if token:` with `label = "northwest12"` on the next line
- **And** SECRET-MASK-AC01's own tests pass unchanged

### AUDIT-FIXES-AC05: The launcher loads no module from its own folder

- **Given** a project launcher `.specone/bin/specone` that `specone init`
  wrote, in each mode, with an empty `re.py`, `json.py` and `glob.py` next
  to it
- **When** it runs as a program, or as `python3 .specone/bin/specone` (also
  through `specone.cmd`)
- **Then** it works as without these files: `specone --version` exits 0, and
  `guard` still refuses a call it refuses today
- **And** its Python part takes its own folder out of `sys.path` before it
  imports any module other than `sys`; and the launcher adds `-P` when it
  starts a Python 3.11 or newer (itself or the CLI), never `-I`, so a specone
  installed with `pip install --user` is still found; a Python older than
  3.11 still gets today's version message
- **And** `specone init` rewrites a launcher of the version before this
  change, and the new launcher's hash and test copy are in the list of
  GUARD-SELF-AC07

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by AUDIT-FIXES` History line
  written now, with no AC text change (D0034):
  - REVIEW-COST-AC04: "that run used the app's configured test command (no
    other `--cmd`)" now also covers the spec's own `test_spec` or narrowed run
    (AC01); and "besides the spec folder's `state.json` and `metrics.json`"
    now also covers the spec folder's `review.sarif`, in the size check only
    (AC02).
  - CLI-FINDINGS-AC03: "each named finding records the name, reason type,
    reason and date and no longer blocks": a waiver covers its finding up to
    the severity it was waived at (AC03). No AC says today how a report
    matches a waived finding; only `docs/cli-json.md` does.
  - FINDING-SAME-AS-AC02: "or would give `F8` the key of another stored
    finding": no reason to refuse when the other finding is waived and has
    the same lens, slug and file as `F8` (AC03).
  - SECRET-MASK-AC01: its list of forms grows by AC04's forms.
  - GUARD-SELF-AC07: its list of shipped launchers grows by the new one (AC05).
- **Owner decision 2026-12-29, next to D0034.** D0034 says a waived finding is
  never raised again for unchanged code. A report with a higher severity than
  the waived one is now the exception: it opens a new finding (AC03). At the
  same or a lower severity D0034 holds as before.
- A front matter `test` that differs from the app's `test` does not count, as
  the REVIEW-COST History note of 2026-12-28 says. `testrun` gives such a run
  no scope. That spec uses the longer route. This stays the safe side: an
  agent can edit the field.
- All other fail-closed rules of REVIEW-COST-AC04 stay: one commit, its
  parent, its subject, one test file, the newest red run at that commit, not
  dirty, a real failing exit code, 2 files and 40 lines.
- AC01 finds the command with the code `testrun` uses (`spec_scoped_test`,
  `narrowed_test`), never with a second copy of the rules.
- `review.sarif` may now be uncommitted when a fix is undone. So the undo line
  in **Fix mode** of `plugin/skills/implement/when-stuck.md` also names the
  spec folder's `review.sarif` as kept, next to `state.json` and
  `metrics.json`. This is skill text only, with no test of its own. `make
  skills` updates the copy.
- AC03 keeps `test_CLI_FINDINGS_AC03_waiver_kept_when_reported_with_another_ac`
  passing, and the same rules apply with and without `--task`. A finding waived by an
  older specone has the severity its last report gave it; that one is used.
- Once F2 exists, a report with F2's lens, slug, file and AC goes to F2, also
  at a severity F1's waiver covers. The owner has F2 fixed or waives it.
- AC04, a type: at most one `&`; one word of letters, digits, `_` and `.`;
  then at most one `[...]` or `<...>` part of up to 64 characters with no quote
  or line break; then at most one `?`; then at most one `|` with `None`, `null`
  or `undefined`, with or without one space on each side of the `|`. Anything
  else is not a type, so text of several words before
  a `=` is not masked. One word cannot be told from a type, so
  `if token: label = "<v>"` on one line, and text such as
  `Cache key: region = "eu-central-1"`, are masked too. This is accepted as
  the safe side.
- AC04, as today: the pass for unquoted values masks any 8 or more characters
  without a space after the `:`. So a type of 8 or more characters becomes
  `***`. With
  no space around the `=`, the type, the sign and the quotes may go with the
  value: `password: str="<v>"` becomes `password: ***`, and `password:="<v>");`
  becomes `password:***`. `password: str|None = "<v>"` becomes
  `password: *** = "***"`. The name stays and the value is never left readable.
- AC04, a default: the name looked at is the quoted one, or the plain name on
  the same line that the call is assigned to, so `password = os.getenv("PW",
  "<v>")` is masked too. As today, the pass for unquoted values may
  mask the call's first part with it.
- AC04, Go: `var` or `const`, the name, one type and `=` on one line. Text
  such as `const token text = "northwest12"` looks the same and is masked too,
  as with `var` today.
- `docs/security.md` drops the three forms added on 2026-12-29
  (`os.environ.get`, a Go `const` with a type, `str|None`) from its known gaps.
- AC04 not in scope: a Go `const ( ... )` or `var ( ... )` group, a type with
  two or more `|`, other calls (`config.set(...)`), a plain name with `=>`,
  Go's `password, err := ...`, JSON escaped more than once, backtick and
  triple-quoted strings, joined strings, values over several lines, and names
  such as `DB_PASS`, which SECRET-MASK left out by design.
- AC05 replaces a longer list of commands that can create a file next to the
  launcher (release audit SEC-06, FA-07): with it such a file has no effect.
  GUARD-PROSE-AC07 refuses `touch` there as well. In `specone.cmd`
  the launcher's Python part protects that path too; CLI-INIT-AC05 starts
  Python there by its full path (see its History, 2026-12-29).
- Masking stays one bounded pass per form: bounded names and types, no nested
  repeats. A test feeds 1 MB of near matches of the new forms, and masking
  ends within 5 seconds of CPU time.
- Tests are safe on Linux, macOS and Windows: outside AC05 no `sh` and no
  executable bit, the running Python by its full path for `test_spec`, and
  paths compared in `/` form. AC05 runs the launcher with the running Python,
  and as a program only where `sh` exists. The narrowed case needs `python3`
  or `python` on `PATH` and uses the one that is there.
- Tests: 1 to 2 per Then or And clause; no repeated cases.
- `docs/cli-json.md` and the text of the `specone.findings-fixcheck/1` schema
  describe AC01 to AC03. No JSON field, reason code, command, flag or
  dependency is added.
- One new spec, not an amend of each old one: every old AC keeps its text, its
  approval and its proof, and the owner approves only this spec.
- Another v0.34 build (track `v034-audit-cli`) also changes `findings.py`
  (`--no-renames` in the review scopes). It touches other functions; this
  build starts after it is merged.

## Glossary

- **Small fix:** one review finding that one agent fixes: first a failing
  test in its own commit, then the fix (REVIEW-COST).
- **Red run:** a recorded test run that must fail before the code is fixed.
- **Front matter `test`:** the optional test command at the top of a
  `spec.md`.
- **Narrowed:** the app's `test` with only the spec's own test files added
  (RUN-SCOPE).
- **`command_sha256`:** the fingerprint of the exact command, stored with
  each run (RUN-HASH).
- **Waived finding:** a review finding the owner closed with a reason.
- **Key:** the lens, slug, file and AC that identify a finding.
- **Lens:** the kind of review that reported a finding, such as security.
- **Masking:** replacing a secret value with `***` before text is stored or
  sent.
- **Fail closed:** when a check is not sure, it takes the safe, longer path.

## Open questions

## History

- 2026-12-29: Created from the v0.34.0 release audit (DS-01, PL-02, PL-03,
  CC-01, CC-07, SEC-06, SEC-08, FA-07); the owner approved the fixes in
  principle on 2026-12-29. The guard's false refusals and `touch` are in
  GUARD-PROSE.
- 2026-12-29: Done (full lane); change note changes/2026-12-29-audit-fixes.md.
- 2026-12-29: AUDIT-FIXES-AC04 amended: v0.34: also mask the default in os.environ.get, a Go const with a type and a type such as str|None (known gaps in docs/security.md)
