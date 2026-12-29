---
id: SECRET-MASK
title: More secret values are masked and more secret files are known
status: active
owner: akmamun
app: cli
code: [docs/cli-json.md, docs/install.md, docs/schemas/init-1.schema.json, plugin/agents/architect.md, plugin/agents/implementer.md, plugin/agents/knowledge-curator.md, plugin/agents/reviewer-security.md, plugin/agents/reviewer-spec-compliance.md, plugin/agents/spec-reviewer.md, plugin/agents/test-writer.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/init.py, plugin/cli/src/specone/secrets.py, plugin/cli/src/specone/templates/skills/specone-done/SKILL.md, plugin/cli/src/specone/templates/skills/specone-done/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-help/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/SKILL.md, plugin/cli/src/specone/templates/skills/specone-implement/references/implementer.md, plugin/cli/src/specone/templates/skills/specone-implement/references/test-writer.md, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/cli/src/specone/templates/skills/specone-init/references/knowledge-curator.md, plugin/cli/src/specone/templates/skills/specone-plan/SKILL.md, plugin/cli/src/specone/templates/skills/specone-plan/references/architect.md, plugin/cli/src/specone/templates/skills/specone-review/SKILL.md, plugin/cli/src/specone/templates/skills/specone-review/findings.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-spec-compliance.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/references/reviewer-security.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/build-exceptions.md, plugin/cli/src/specone/templates/skills/specone-spec/references/spec-reviewer.md, plugin/cli/src/specone/templates/skills/specone-status/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/SKILL.md, plugin/cli/src/specone/templates/skills/specone-verify/references/reviewer-spec-compliance.md, plugin/cli/src/specone/workflow.py, plugin/skills/done/SKILL.md, plugin/skills/fix/SKILL.md, plugin/skills/help/SKILL.md, plugin/skills/implement/SKILL.md, plugin/skills/init/SKILL.md, plugin/skills/plan/SKILL.md, plugin/skills/review/SKILL.md, plugin/skills/review/findings.md, plugin/skills/security/SKILL.md, plugin/skills/spec/SKILL.md, plugin/skills/spec/build-exceptions.md, plugin/skills/status/SKILL.md, plugin/skills/verify/SKILL.md, review/src/specone_review/secrets.py]
tests: []
depends_on: [CLI-FINDINGS, CLI-WORKFLOW, SECRET-LIST, SECRET-LIST-MORE, SECURITY-HARDEN, REVIEW-HARDEN, OWNER-INPUT]
last_reviewed: 2026-12-27
---

# More secret values are masked and more secret files are known

## Purpose

specone writes command output, finding evidence and notes into files that
are committed (`state.json`, `review.sarif`), and the review Action sends
diffs to an AI model. Before that, it replaces secret values with `***`.
The v0.34 security audit (SC-01, SC-02, SC-03, SC-06) found four gaps. The
masker misses common forms: a JSON `"password": "..."` key, an
`Authorization: Bearer` header, a password in a database URL and a
private key block whose end line is missing. A
test run's output is cut to its last 4,000 characters before masking, so a
key whose first line falls before the cut is stored unmasked. The built-in
secret file list misses common names such as `prod.env`, a cloud
login file and a tool's `auth.json`. And `specone init` follows a `.specone` link
and writes outside the project. This spec closes all four.

## Users and scenarios

- A failing test prints a database URL with a password; the stored run
  shows `postgres://app:***@db/app`.
- A test prints a private key, starting before the last 4,000 characters;
  the stored tail holds no part of the key.
- An agent tries to read `config/prod.env`; the guard refuses it, and
  `specone context` leaves it out.
- A person clones a repository whose `.specone` is a link to another
  folder and runs `specone init`; init refuses and writes nothing.

## Requirements

- When specone stores or sends text, the system shall mask the secret
  value forms listed in AC01, in the CLI and in the review Action alike.
- When a test run is recorded, the system shall mask the whole output
  before it keeps the last 4,000 characters.
- When a file has one of the new secret names, the system shall treat it
  as a secret file everywhere the built-in list applies.
- When `.specone` is a link or not a real folder, the system shall refuse
  to run init and write nothing.

## Acceptance criteria

### SECRET-MASK-AC01: More secret value forms are masked

- **Given** `mask_secret_values` in `plugin/cli/src/specone/secrets.py` and
  its copy in `review/src/specone_review/secrets.py`
- **When** text holds one of these, with a value of 8 or more characters
  unless stated:
  - a quoted key whose name looks secret (CLI-FINDINGS-AC04's words):
    `{"password": "<v>"}`, `{'api_key': '<v>'}`;
  - an XML element with such a name: `<password><v></password>`;
  - `Authorization: Bearer <v>` or `Authorization: Basic <v>`, any case,
    also with the name quoted (`"Authorization": "Bearer <v>"`) or written
    `authorization=Bearer <v>`;
  - a URL with a password: `postgres://user:<v>@host/db` (any length);
  - a `-----BEGIN ... PRIVATE KEY-----` line with no end line;
  - the exact value of an environment variable of the current process
    whose name looks secret (the words above), except `PWD` and `OLDPWD`
- **Then** each value becomes `***` and the name, the user and the host
  stay readable; a private key with no end line keeps its `-----BEGIN
  <type> PRIVATE KEY-----` line, and everything after it to the end of the
  text becomes `***`
- **And** `port: 54321234`, `"name": "northwest12"` and values under 8
  characters (other than URL passwords) stay unchanged, as today
- **And** the review Action's copy gives the same result for every case,
  and the test that keeps both copies equal passes

### SECRET-MASK-AC02: A test run masks all output before cutting the tail

- **Given** `specone testrun` and a command whose output is longer than
  4,000 characters
- **When** the run is recorded
- **Then** secret values are masked in the whole output first, and
  `output_tail` is the last 4,000 characters of that masked text
- **And** a test whose output holds a full private key block that starts
  before the last 4,000 characters and ends inside them stores no line of
  the key body

### SECRET-MASK-AC03: The built-in list knows more secret files

- **Given** `DENYLIST` in `plugin/cli/src/specone/secrets.py` and the
  review Action's copy
- **When** the unit tests read the list and call the matcher
- **Then** after SECURITY-HARDEN-AC03's 45 patterns, in this order, come
  `*.env`, `.dev.vars`, `local.settings.json`,
  `application_default_credentials.json`, `.credentials.json`,
  `.codex/auth.json`, `composer/auth.json` and `.composer/auth.json`
  (53 patterns)
- **And** the matcher says secret for `prod.env`, `config/app.env`,
  `~/.codex/auth.json`, `~/.claude/.credentials.json` and
  `~/.config/composer/auth.json`, also in other letter case
- **And** `specone init` writes `Read(...)` and `Edit(...)` deny rules for
  all 8 new patterns by SECRET-LIST-AC08's rules (104 built-in rules); a
  re-run on a project with the 88 rules adds only the 16 missing rules at
  the end
- **And** it says not secret for `env.py`, `environment.ts`,
  `.env.example`, `secrets.py`, `secrets.yml`, `service-account.json`,
  `kubeconfig`, `.htpasswd`, `locales/en/auth.json` and `auth.json` at the
  project root (left out: template-like names with many non-secret uses,
  and the owner decisions in SECRET-LIST's Constraints)
- **And** every SECRET-LIST mechanism (guard, walker, readers, review
  diffs, init deny rules, the skills block, agent lines and the
  `docs/install.md` list) uses the longer list with no other change, and
  their sync tests pass

### SECRET-MASK-AC04: init refuses a linked `.specone` folder

- **Given** a project where `.specone`, `.specone/bin`,
  `.specone/knowledge`, `.specone/state` or `.specone/reports` exists and is
  a symlink, or exists and is not a folder (such as a regular file)
- **When** `specone init` runs, with or without `--dry-run`
- **Then** it exits 2 with `specone.error/1` naming the folder and saying
  it must be a real folder inside the project, and writes nothing,
  including no `.gitignore` line
- **And** in a project with no `.specone`, or with only some of these
  folders, init creates the missing ones as today and exits 0
- **And** any other planned file whose real parent folder is outside the
  project, or which is itself a symlink to a target outside the project,
  is skipped with an `init_path_outside` warning naming it, as the
  skill and hook folders already are (OWNER-INPUT-AC06)

## Constraints and non-goals

- Amends these approved ACs, each by an `Amended by SECRET-MASK` History
  line written by the build, with no AC text change (D0034):
  - CLI-FINDINGS-AC04: "a shorter value, or a name without those words, is
    left unchanged": quoted keys, XML elements and AC01's other forms are
    now masked too.
  - CLI-WORKFLOW-AC04: "the last 4,000 characters of output ... with secret
    values in the command and the output masked": the mask now runs on the
    whole output before the cut (AC02).
  - SECURITY-HARDEN-AC03 ("45 patterns"; "88 built-in rules") and
    SECURITY-HARDEN-AC04 ("each names the 45 patterns"): now 53 patterns,
    and init writes the deny rules for the 8 new ones by
    SECRET-LIST-AC08's rules (104 built-in rules).
  - SECRET-LIST-AC01, SECRET-LIST-AC07, SECRET-LIST-AC09,
    SECRET-LIST-MORE-AC01 and CLI-PROJECT-AC03: their pattern counts
    (34, already 45 by SECURITY-HARDEN) become 53; the deny rules become
    104.
  - GUARD-WINDOWS-AC01: with `*.env` on the built-in list, `C:.env` is
    reported as the whole name and a single-quoted ``x`.env`` is secret, so
    its pinned backtick case is checked on `.npmrc`.
- `*.env` may hide harmless files such as `test.env`; a project allows one
  with a `!<path>` entry in `[secrets] files` (SECRET-LIST-AC04), and
  `docs/install.md` says so. None of the new patterns is a key type, so
  each can be allowed this way.
- A root `auth.json` (Composer) is left out on purpose, because many apps
  use `auth.json` for translations; `docs/install.md` shows
  `[secrets] files = ["/auth.json"]` for Composer projects.
- Masking stays pattern based and linear on long text (bounded names, no
  nested repeats); a test feeds 1 MB of near-matches within 1 second.
- More text becomes `***`; the stored record shapes do not change.
- The longer skill block must keep the five route skills within the
  SKILL-TRIM-AC01 limit; if it does not, the build stops and asks.
- No new dependency.

## Glossary

- **Masking:** replacing a secret value with `***` before text is stored
  or sent, keeping the name so the text still reads.
- **Built-in list:** the secret file name patterns in `DENYLIST`.

## Open questions

## Spec review

- 2026-12-27: Findings applied: AC04 refuses only an existing link or non-folder, creates missing folders, and skips a planned file that is itself an outside link; SECRET-LIST-AC01/AC07/AC09, SECRET-LIST-MORE-AC01 and CLI-PROJECT-AC03 added to the amend list; AC03 states 104 deny rules; AC01 keeps the BEGIN line. Open for the owner at approval (no change made): treat `example.env`, `sample.env`, `template.env` as not secret? Recommended: no, allow with `!<path>`. Minor left: Glossary terms.

## History

- 2026-12-27: Created, from the v0.34 security audit report 3 (SC-01,
  SC-02, SC-03, SC-06); owner choice "address all valid issues in v0.34".
- 2026-12-27: Independent re-verification: dropped `--password`/`-p`/`*pass` name masking (by design: names without key/secret/token/password) and the names `.htpasswd` (owner decision in SECRET-LIST), `service-account*.json`, `secrets.yml|yaml|json` and `kubeconfig` (frequent non-secret files); 8 new patterns, 53 in total, 104 deny rules.
- 2026-12-27: Amended by SECRET-MASK: SECRET-MASK-AC01 amended: Spec sync, owner answer 2026-12-27 "change the spec", code unchanged: AC01 drops the dangling "or the name rule below" and names the quoted ("Authorization": "Bearer <v>") and authorization=Bearer <v> header forms; Constraints count 59 -> 53 and add GUARD-WINDOWS-AC01 to the amend list; Spec review line 116 -> 104 deny rules; Purpose drops the removed --password/DB_PASS/.htpasswd examples.
- 2026-12-27: Done (full lane); change note changes/2026-12-27-secret-mask.md.
- 2026-12-28: Amended by GUARD-SHELL: SECRET-MASK-AC03: in the word check of a Bash or PowerShell call, a word matched only by `*.env` is not a secret file when its last space-separated part (also after `=`) is the code name `process.env`, `import.meta.env`, `Deno.env` or `Bun.env` and no file of that name exists, unless the command changes folder (GUARD-SHELL-AC06). AC text unchanged.
- 2026-12-28: Amended by MINOR-CLEANUP: SECRET-MASK-AC04: a planned init file that is a symlink to a target inside the project is also skipped, with an `init_path_link` warning, and a file that becomes a link before the write is not followed (MINOR-CLEANUP-AC06). AC text unchanged.
- 2026-12-28: Amended by GUARD-GAPS-THREE: SECRET-MASK-AC03: `service-account*.json` and `*-service-account*.json` follow the 53 patterns (55 patterns, 108 built-in deny rules), so `service-account.json` is now secret (owner approval 2026-12-28, security audit SC-03). AC text unchanged.
- 2026-12-29: Amended by AUDIT-FIXES-AC04: SECRET-MASK-AC01: typed and `:=` assignments, a quoted name in square brackets, a quoted name with a default (`os.getenv`, `os.environ.setdefault`), a quoted name with `=>` and JSON escaped once are masked too. AC text unchanged.
- 2026-12-29: Constraints: "within 1 second" is now tested as growth, not as a fixed time: `plugin/cli/tests/speed.py` compares a text with one 4 times as long, because a fixed limit measured the CI machine. Constraints and AC text unchanged.
- 2026-12-29: Amended by AUDIT-FIXES: SECRET-MASK-AC01: the default in `os.environ.get(...)`, a Go `const` with a type and a type such as `str|None` are masked too (AUDIT-FIXES-AC04). AC text unchanged.
