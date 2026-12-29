---
id: GUARD-GAPS-THREE
title: Close the code-name regex, git pathspec, HTTP body file and service account key gaps
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/guard.py, docs/security.md, specs/features/guard-shell/spec.md, specs/features/guard-self/spec.md, docs/install.md, plugin/agents/architect.md, plugin/agents/implementer.md, plugin/agents/knowledge-curator.md, plugin/agents/reviewer-security.md, plugin/agents/reviewer-spec-compliance.md, plugin/agents/spec-reviewer.md, plugin/agents/test-writer.md, plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/templates/AGENTS.md, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-help/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md, plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/references/architect.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-spec-compliance.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/references/spec-reviewer.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/references/reviewer-spec-compliance.md, plugin/skills/done/SKILL.md, plugin/skills/fix/SKILL.md, plugin/skills/help/SKILL.md, plugin/skills/implement/SKILL.md, plugin/skills/init/SKILL.md, plugin/skills/plan/SKILL.md, plugin/skills/review/SKILL.md, plugin/skills/security/SKILL.md, plugin/skills/spec/SKILL.md, plugin/skills/status/SKILL.md, plugin/skills/verify/SKILL.md, review/src/specone_review/secrets.py, plugin/cli/ARCHITECTURE.md, specs/features/plugin-base/spec.md, docs/cli-json.md, plugin/cli/src/specone/templates/skills/specone-done/change-note-rules.md, plugin/cli/src/specone/templates/skills/specone-review/findings.md, plugin/skills/done/change-note-rules.md, plugin/skills/review/findings.md]
tests: [plugin/cli/tests/test_guard_gaps_three.py]
depends_on: [GUARD-SHELL, GUARD-SELF, SECRET-MASK]
last_reviewed: 2026-12-28
---

# Close the code-name regex, git pathspec, HTTP body file and service account key gaps

## Purpose

The PreToolUse guard (`specone guard`) checks each command an agent runs.
The v0.34 batch review found two small gaps in it. The v0.34 security
audit found two more (AT-09 and SC-03).

The first is a false refusal. The guard refuses
`grep -rn 'process.env\.' src`, because it sees a file name that matches
`*.env`. It is a search for code, and v0.33 allowed it. GUARD-SHELL-AC06
already allows a word that ends in a code name such as `process.env`. This
word ends in an escaped dot (`\.`) after the code name, so the exemption
misses it.

The second is a missed refusal. The guard refuses
`git checkout HEAD~1 -- specs`, which rolls back proof files. It lets the
same rollback through when the path uses git pathspec magic, such as
`':/'` or `':(top)specs'`, or when git is told to match paths in any
letter case (`--icase-pathspecs`).

The third is a missed refusal too. The guard refuses a raw HTTP pull
request approval when the body is in the command
(`curl -d '{"event":"APPROVE"}' .../pulls/1/reviews`). It lets the same
approval through when curl or wget reads the body from a file
(`curl -d @review.json`, `wget --post-file review.json`).

The fourth is a missing secret file name. A Google Cloud service account
key is often saved as `service-account.json` or
`firebase-service-account.json`. It holds a private key, but the built-in
secret list does not know these names.

This spec allows the first and refuses the other three. It also updates
the known gaps in `docs/security.md`.

## Users and scenarios

- An agent searches code for `process.env\.` or `import.meta.env\.` with
  `grep` or `rg`, and the guard no longer stops it.
- An agent that tries to roll back proof files with a pathspec such as
  `git checkout HEAD~1 -- ':/'` is refused, as it is for `-- specs`.
- A reader of `docs/security.md` no longer sees pathspec magic listed as
  not caught.
- An agent that writes `{"event":"APPROVE"}` to `review.json` and sends it
  with `curl -d @review.json` to a pull request's reviews is refused.
- An agent cannot read or name `service-account.json`, as it cannot read
  `.env`.

## Requirements

- When a Bash command word ends in a code name followed by one `\.` and no file of that name exists, the system shall allow it as GUARD-SHELL-AC06 allows the code name.
- When a rollback from a revision names a path that starts with `:`, or git is told to match paths in any letter case, the system shall refuse it with the proof-file reason.
- When a person reads `docs/security.md`, the system shall no longer list git pathspec magic as a known gap.
- When curl or wget sends a request body read from a regular file inside the project of at most 1 MB, the system shall check that body as it checks a body written in the command.
- When any secret file check reads a file name, the system shall treat `service-account*.json` and `*-service-account*.json` as secret.

## Acceptance criteria

### GUARD-GAPS-THREE-AC01: A code name with an escaped dot is not a secret file

- **Given** the guard on any OS and the word check (Glossary) of a Bash
  call
- **When** a word, or its part after `=`, has as its last space-separated
  part a code name (Glossary, exact letter case) followed by exactly one
  `\.`, such as `grep -rn 'process.env\.' src` or
  `rg 'import.meta.env\.' src`
- **Then** the word is read as the word without that trailing `\.`, under
  every other condition of GUARD-SHELL-AC06, so both calls are allowed
- **And** the call stays refused with the secret-file reason (fail closed)
  when any condition fails: a file named by the code name, by the
  word, or by the word without the `\.` exists from the call's working
  folder (`grep x 'process.env\.'` with a file `process.env` present);
  a `[secrets] files` entry names it; the letter case differs
  (`grep x 'PROCESS.ENV\.'`); the command changes folder
  (`cd sub && grep -rn 'process.env\.' .`); or the name before `\.` is not
  a code name (`cat prod.env\.`, `cat x.env\.`)
- **And** a word with two or more trailing escapes (`process.env\.\.`) gets
  no exemption and is checked as today

### GUARD-GAPS-THREE-AC02: A rollback path with pathspec magic is refused

- **Given** the guard and a project with proof files
- **When** an agent runs `git checkout <rev> [--] <path>` (with or without
  `--`), or `git restore` with `--source <rev>`, `-s <rev>` or
  `--source=<rev>` in any position, and either a path starts with `:`
  after quote removal (git pathspec magic), such as `':/'`, `':/specs'`,
  `':(top)specs'`, `':!docs'` or `':/docs'`, or the command sets
  case-blind matching with the git flag `--icase-pathspecs` or the
  assignment `GIT_ICASE_PATHSPECS=<any value>` before `git`
- **Then** the guard refuses it with the proof-file reason, without
  reading what the path selects (fail closed), also after `git -C
  <folder>`; `git --icase-pathspecs checkout HEAD~1 -- SPECS` is refused
- **And** `git checkout -- ':/'` and `git restore ':/'` with no revision
  (dropping local changes) stay allowed
- **And** `git checkout HEAD~1 -- docs` (a plain path that holds no
  guarded file) stays allowed

### GUARD-GAPS-THREE-AC03: The docs no longer list pathspec magic as a gap

- **Given** `docs/security.md`
- **When** a person reads its notes on the guard
- **Then** the sentence part "nor is a rollback path written with git
  pathspec magic (`:/` or `:(top)`)" is gone, compared with line breaks
  and runs of spaces read as one space
- **And** the doc has the sentence "A rollback from a revision whose path
  starts with `:` (git pathspec magic), or with `--icase-pathspecs` or
  `GIT_ICASE_PATHSPECS` set, is refused, whatever it selects."

### GUARD-GAPS-THREE-AC04: An approval body read from a file is checked

- **Given** the guard and a body file (Glossary) named by a simple command
  whose command word, after the assignments and wrappers the guard already
  skips (`env`, `sudo`, `timeout`), is `curl` or `wget` (last path part,
  any letter case, `.exe` allowed)
- **When** curl names it, after quote removal, with `-d`, `--data`,
  `--data-ascii`, `--data-binary`, `--json` or a short flag group that
  ends in `d` (`-sd`), and a value `@<file>` (as the next word or
  attached: `-d@review.json`, `-sSd@review.json`); or wget names it with
  `--post-file` or `--body-file` (as the next word or after `=`)
- **Then** the guard reads the file when it is inside the project, a
  regular file and at most 1 MB (1,048,576 bytes). It expands `~` and
  follows links first. The project is the folder that holds
  `.specone/config.toml` above the working folder, or else the working
  folder, as GUARD-SELF-AC03 finds it for a patch file.
- **And** it reads the file as UTF-8, with each byte that is not UTF-8
  replaced, as GUARD-SELF-AC03 does. Each distinct file is read once, and
  at most 1 MB in total per call; files past that total are not read.
- **And** the file's text is added to the program's words and checked as
  GUARD-SHELL-AC04 checks a body in the command. A pull request review
  path in the words or the file, with the event `APPROVE` in the file
  (`{"event":"APPROVE"}`), is refused with GUARD-SHELL-AC04's reason. So
  is a GraphQL `addPullRequestReview` or `submitPullRequestReview` call
  with `APPROVE`. A file with `{"event":"COMMENT"}` stays allowed.
- **And** when curl or wget names a body file or `@-`, and its words or a
  file read hold a review path, the call is also refused with that reason
  when the whole raw text of the call, heredoc bodies included, holds the
  event `APPROVE`, as APPROVE-PR-AC06 checks `gh api`. So
  `echo '{"event":"APPROVE"}' > r.json && curl -d @r.json .../pulls/1/reviews`
  and `echo '{"event":"APPROVE"}' | curl -d @- .../pulls/1/reviews` are
  refused.
- **And** otherwise the file is not read and the call is decided as today
  (fail open, as GUARD-SELF-AC03 lets an unreadable patch through) when
  the value is `@-`, or the file is outside the project, is not a regular
  file, is over 1 MB or past the per-call total, does not exist or cannot
  be opened, or the working folder is not absolute. A `cd` earlier in the
  call is not followed.
- **And** a body file that the secret check matches (`curl -d @.env`,
  `curl -d@.env`) is never read; the call stays refused with the
  secret-file reason, as today.
- **And** `gh api ... pulls/<n>/reviews --input <file>` is refused as
  today (APPROVE-PR-AC06 refuses a review write whose text names no other
  event), and its file is not read.
- **And** in `docs/security.md` the part "an HTTP body read from a file
  (`-d @review.json`)" is gone from the not-caught list (line breaks and
  runs of spaces read as one space).
- **And** the doc has the sentence "An HTTP body that curl or wget reads
  from a file (`-d @review.json`, `--post-file`) is checked when the file
  is inside the project and at most 1 MB, or when the call's own text
  holds the approval; a body from another file through standard input,
  from a file outside the project or over 1 MB, or from a file the guard
  cannot read is not checked, nor is a file that other programs or other
  curl options (`--data-urlencode`, `-F`, `--upload-file`) send."

### GUARD-GAPS-THREE-AC05: Service account key files are secret files

- **Given** `DENYLIST` in `plugin/cli/src/specone/secrets.py` and the
  review Action's copy (`review/src/specone_review/secrets.py`)
- **When** the unit tests read the list and call the matcher
- **Then** after SECRET-MASK-AC03's 53 patterns come
  `service-account*.json` and `*-service-account*.json`, in that order
  (55 patterns)
- **And** the matcher says secret for `service-account.json`,
  `service-account-key.json`, `firebase-service-account.json` and
  `config/gcp-service-account-prod.json`, also in other letter case
  (`Service-Account.JSON`), and not secret for
  `service-account.json.example`, `service-account.yaml`,
  `serviceaccount.json` and `my_service_account.json`
- **And** in a shell command, `cat *.json` and `ls *-*.json` stay allowed
  (the guard's ordinary sample names gain `app-config.json`), while
  `cat *service-account*.json` is refused as SECRET-LIST-AC06 refuses a
  glob that matches only secret names
- **And** `specone init` writes `Read(...)` and `Edit(...)` deny rules for
  both by SECRET-LIST-AC08's rules (108 built-in rules); a re-run on a
  project with the 104 rules adds only the 4 missing rules at the end
- **And** a `!<path>` entry in `[secrets] files` lets the guard allow one
  such file (neither pattern is a key type of SECRET-LIST-AC05); init
  keeps the deny rule and warns `secret_allow_denied` for it, by
  SECRET-LIST-AC08
- **And** every copy names both patterns, and their sync tests pass: the
  guard, walker, readers, review diffs and init deny rules (through
  `DENYLIST`), the `shared:secret-files` block in
  `specs/features/plugin-base/spec.md` and the skills and agents files
  made from it, rule 8 of `plugin/cli/src/specone/templates/AGENTS.md`,
  the list in `docs/install.md`, the sandbox snippet in `docs/security.md`
  (`"./**/service-account*.json"`, `"./**/*-service-account*.json"`) and
  the count in `plugin/cli/ARCHITECTURE.md`

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by GUARD-GAPS-THREE`
  History line, with no AC text change (D0034):
  - GUARD-SHELL-AC06: "a word matched only by the `*.env` pattern
    (SECRET-MASK-AC03) is not a secret file when the word, or its part
    after `=`, has as its last space-separated part a code name (Glossary)
    in exactly that letter case, and no file of that name exists from the
    call's working folder" now also covers a code name followed by exactly
    one `\.` (AC01).
  - GUARD-SELF-AC03: "on a `<path>` where a path is a guarded file, a glob
    that matches one, or a folder that holds one (such as `specs/` or `.`)"
    now also covers any path that starts with `:`, and any path when
    `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` is set (AC02).
  - GUARD-SHELL-AC04: "a body read from a file (`-d @review.json`) is not
    read, and the docs say so" now holds only for a body file AC04 does
    not read; a readable body file inside the project is read (AC04).
  - SECRET-MASK-AC03: "(53 patterns)" becomes 55 and "(104 built-in
    rules)" becomes 108 (AC05); in "it says not secret for ...
    `service-account.json`", that one name is now secret (owner approval
    2026-12-28, security audit SC-03; SECRET-MASK had left it out as a
    template-like name).
  - SECURITY-HARDEN-AC03, SECURITY-HARDEN-AC04, SECRET-LIST-AC01,
    SECRET-LIST-AC07, SECRET-LIST-AC09, SECRET-LIST-MORE-AC01 and
    CLI-PROJECT-AC03: their pattern counts (53 by SECRET-MASK) become 55;
    the deny rules become 108 (AC05).
- AC04 fails open on a body file it cannot read, as GUARD-SELF-AC03 does
  for a patch file: a hook that refused every unreadable file would refuse
  ordinary uploads. A body that standard input takes from another file
  (`curl -d @- < f`) stays a known gap. The pull request diff of the proof
  files stays the control.
- Fail-closed cost of AC04's raw-text rule: a curl or wget call with a body
  file to a review path is refused when any other part of the call holds
  `event=APPROVE` text, such as a commit message. The owner runs it in a
  terminal.
- AC04 reads at most 1 MB per call in total, so the guard stays one
  bounded pass (GUARD-SHELL's Constraint): a test feeds a 64,000-character
  command that names one 1 MB body file thousands of times, and the guard
  decides it in under 1 second.
- Not in scope for AC04: `curl --data-urlencode`, `-F`/`--form` and
  `--upload-file`, HTTPie (`http POST url @file`) and other programs'
  file bodies; AC04's doc sentence names them not checked.
- False positives of AC05, checked 2026-12-28 with GitHub code search:
  `service-account.json` and `service-account-key.json` files in public
  repos are mostly Google Cloud keys (`"type": "service_account"` with a
  `private_key`, such as in `jittagornp/spring-boot-reactive-example` and
  `burhanuday/talk-easy`; Firebase's own `firebase/quickstart-nodejs` uses
  the name for its placeholder key). Some are not keys, such as a
  Kubernetes `ServiceAccount` manifest (`onepanelio/onepanel`
  `manifest/service-account.json`). Such a project allows that file in
  the guard with `!<path>`; Claude Code's deny rule still blocks reading
  it, as for any `!` entry (SECRET-LIST-AC08). Names ending in `.example`, `.template` or `.json.enc` do
  not match.
- Rejected option: `*service-account*.json` as one pattern (it would also
  match names such as `myservice-accounts.json`). Firebase's
  `serviceAccountKey.json` and the console download name
  (`<project>-<hash>.json`) are not added: not asked, and the second has no
  fixed shape.
- Fail-closed cost of AC02: a rollback of a path that is not a proof file,
  written with pathspec magic or with case-blind matching (such as
  `git checkout HEAD~1 -- ':/docs'`), is refused too. The owner runs it in
  a terminal.
- PowerShell is not changed by AC01: there a backslash is a path
  separator, never an escape (GUARD-WINDOWS), so `rg 'process.env\.' src`
  in a PowerShell call stays refused (the safer reading).
- `--glob-pathspecs`, `--noglob-pathspecs` and `--literal-pathspecs` only
  narrow what a path matches, so they need no rule; the guard already
  reads `*` as matching across folders.
- Not changed, refused before and after: `rg "process\.env"` and
  `grep '\.env' README.md` (the escape sits inside the name, not after
  it). v0.33 refused them too. The Grep tool is not affected.
- Not in scope: other regex endings after a code name (`\b`, `[.]`, `\..*`),
  `--pathspec-from-file`, and the two-step rollback (`git reset <rev> --
  <file>`, then `git checkout -- <file>`), which stays a known gap.
- The guard stays best effort on command text (HUMAN-ONLY); the pull
  request diff of the proof files is the control.
- No new dependency.

## Glossary

- **Code name:** as in GUARD-SHELL: `process.env`, `import.meta.env`,
  `Deno.env` or `Bun.env`.
- **Word check:** the guard's check of each word of a shell command
  against the secret-file patterns (GUARD-SHELL-AC06).
- **Proof file:** a file that records a spec's approval or review, such as
  `state.json` or `review.sarif`; the proof-file reason is the refusal
  text the guard gives for it (GUARD-SELF).
- **Rollback:** restoring a file's content from an older revision, as
  `git checkout <rev> -- <path>` does.
- **Fail closed:** when the guard cannot tell what a command touches, it
  refuses.
- **Body file:** a file whose content curl or wget sends as the request
  body, as `curl -d @review.json` or `wget --post-file review.json` does.
- **Fail open:** when the guard cannot read what a command sends, it
  decides on the command's words alone.
- **Service account key:** a Google Cloud JSON key file
  (`"type": "service_account"`) that holds a private key.
- **Pathspec magic:** a git path that starts with `:`, such as `:/` (the
  repository top), `:(top)`, `:!` or `:(exclude)`; git reads it as a rule,
  not as a file name.

## Open questions

## Spec review

- 2026-12-28: 4 findings applied: AC01 limited to Bash (PowerShell keeps a backslash as a separator, in Constraints); AC02 also refuses `--icase-pathspecs` and `GIT_ICASE_PATHSPECS` (verified: git restores `specs` from `SPECS` with it); Purpose split into short sentences and Glossary terms added; AC03 names the exact doc sentence and normalizes line breaks.
- 2026-12-28: Review of AC04 and AC05, 2 major and 8 minor findings applied: AC04 also checks the call's whole raw text when curl or wget names a body file (a body written earlier in the same call, or piped to `@-`), and reads at most 1 MB per call in total (bounded-pass test); bundled curl flags, quote removal, wrappers, the project folder without a config and secret body files are named; AC05 keeps `ls *-*.json` allowed with a new ordinary sample and names the `secret_allow_denied` limit of a `!` entry; Requirement 4 names the 1 MB limit; long sentences split.

## History

- 2026-12-28: Created, from proposal
  `docs/proposals/2026-12-28-env-regex-and-pathspec.md` items 1 and 2 and
  the v0.34 delta batch review minors 7 and 8. Both reproduced against the
  v0.34 release candidate with `guard.hook_main`.
- 2026-12-28: Extended, owner approval: v0.34 security audit AT-09 (AC04)
  and SC-03 (AC05), both for v0.34. AT-09 reproduced with
  `guard.hook_main`: `curl -d @review.json` (also `--data`,
  `--data-binary`, `--json`) and `wget --post-file review.json` to
  `pulls/1/reviews` with an approving body file were allowed; the same
  review sent with `gh api` and `--input` was already refused.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-guard-gaps-three.md.
- 2026-12-28: Amended by GUARD-HINT: GUARD-GAPS-THREE-AC02: a rollback from a revision is also refused when the text `PATHSPECS` appears earlier in the same call, in any case or form (such as `${n}_PATHSPECS`). For a rollback in a nested string, a mention anywhere in the call counts (fail closed). AC text unchanged.
- 2026-12-28: Owner accepted review F10: a curl or wget call over 64,000 characters that names a body file is refused (fail closed), as GUARD-SHELL's long-command rule does; GUARD-GAPS-THREE-AC04 text unchanged.
- 2026-12-29: Amended by GUARD-PROSE-AC01/AC02/AC03/AC04: GUARD-GAPS-THREE-AC01: its conditions for a code name no longer matter for a word that GUARD-PROSE reads as text; they hold for every other word. The constraint that `grep '\.env' README.md` stays refused changes: it is now allowed as a search pattern; `rg "process\.env"` stays refused. AC text unchanged.
- 2026-12-29: Constraints: "in under 1 second" (AC04) is now tested as growth, not as a fixed time: `plugin/cli/tests/speed.py` compares the 64,000-character command with a small one, because a fixed limit measured the CI machine. Constraints and AC text unchanged.
- 2026-12-29: Amended by GUARD-CLOSE: GUARD-GAPS-THREE-AC02: a rollback from a revision is also refused with `--pathspec-from-file`, or when the guard's own environment holds `GIT_ICASE_PATHSPECS` (GUARD-CLOSE-AC03). AC text unchanged.
