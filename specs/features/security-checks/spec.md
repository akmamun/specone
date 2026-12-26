---
id: SECURITY-CHECKS
title: Deterministic security checks in specone audit
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/audit.py, plugin/cli/src/specone/owner.py, plugin/skills/security/, plugin/cli/src/specone/templates/skills/specone-security/, docs/schemas/audit-1.schema.json, docs/cli-json.md, docs/security.md, plugin/cli/ARCHITECTURE.md, plugin/cli/src/specone/audit_checks.py, plugin/cli/src/specone/secrets.py, plugin/skills/waive/SKILL.md, specs/features/audit-safe-install/spec.md, specs/features/cli-audit/spec.md, specs/features/more-lockfiles/spec.md, specs/features/secret-list/spec.md, specs/features/waiver-human/spec.md, specs/features/waiver-store/spec.md, CHANGELOG.md, plugin/cli/src/specone/templates/skills/specone-done/questions.md, plugin/cli/src/specone/templates/skills/specone-fix/questions.md, plugin/cli/src/specone/templates/skills/specone-implement/questions.md, plugin/cli/src/specone/templates/skills/specone-init/questions.md, plugin/cli/src/specone/templates/skills/specone-plan/questions.md, plugin/cli/src/specone/templates/skills/specone-review/questions.md, plugin/cli/src/specone/templates/skills/specone-spec/questions.md, plugin/cli/src/specone/templates/skills/specone-verify/questions.md, plugin/skills/done/questions.md, plugin/skills/fix/questions.md, plugin/skills/implement/questions.md, plugin/skills/init/questions.md, plugin/skills/plan/questions.md, plugin/skills/review/questions.md, plugin/skills/spec/questions.md, plugin/skills/verify/questions.md]
test: make -C ../.. test-spec SPEC=SECURITY-CHECKS
tests: []
depends_on: [CLI-AUDIT, WAIVER-STORE, WAIVER-HUMAN, SECRET-LIST]
last_reviewed: 2026-12-26
---

# Deterministic security checks in specone audit

## Purpose

`specone audit` checks dependency versions against OSV. Everything else in `/specone:security` is an AI review, which can miss things. A security-coverage audit (2026-12-25) found four gaps that plain code can close. Audit mode has no list of committed secret-named files; the known secret-value patterns (`SECRET_VALUE_RE`) are used only to mask text, never to find a committed token; GitHub workflow risks are checked only by the reviewer prompt; and a Maven, Cargo, Ruby, PHP or .NET manifest is skipped without a word. This spec adds four deterministic checks to `specone audit`, written with the standard library only. Each finding has a stable rule ID and a severity, names a file and line, never shows a secret value and can be waived by the owner like an advisory. The audit also states that it reports OSV `MAL-` (malicious package) advisories, and lists them as critical.

Expected outcome: a committed token, a committed `.env` file, an unpinned or injectable workflow step and an unchecked ecosystem each show up in every `specone audit` run, with no AI involved. Measure: the AC01 to AC04 tests plant each case in a temporary repository and find it, with the value absent from all output; the AC05 read cap bounds the value scan on any repository size.

## Users and scenarios

- A developer runs `/specone:security`. A teammate committed `config/settings.py` with a GitHub token. The audit lists `secret-value/github-token` at `config/settings.py:12`, value hidden, severity high.
- A repository tracks `deploy/.env.production`. The audit lists `secret-file` for that path, read by name only.
- `.github/workflows/ci.yml` has `uses: actions/checkout@v4`. The audit lists `workflow/unpinned-uses` at that line, severity medium.
- A workflow runs on `pull_request_target` and checks out `github.event.pull_request.head.sha`. The audit lists `workflow/pr-target-checkout`, severity high.
- A step has `run: echo "${{ github.event.issue.title }}"`. The audit lists `workflow/template-injection`, severity high.
- A monorepo has `services/billing/pom.xml`. The audit warns `ecosystem_unchecked`: Maven dependencies there were not checked.
- A test fixture holds a fake Stripe key on purpose. The owner types `/specone:waive secret-value/stripe-key:tests/fixtures/pay.py:3 fake test key`; the next audits show it as waived for 30 days.

## Requirements

- When `specone audit` runs, the system shall list each tracked or not git-ignored file whose path matches the secret file list, by path only.
- When `specone audit` runs, the system shall list each line of a listed text file that matches a known secret-value pattern, with the value hidden.
- When `specone audit` runs, the system shall list unpinned `uses:` lines, `pull_request_target` workflows that check out the pull request head, and untrusted event fields inside `run:` blocks in `.github/workflows/`.
- When the project holds a manifest of an ecosystem the audit does not check, the system shall warn and name it.
- When the owner waives a check finding by its check ID, the system shall show it as waived until the waiver's date.
- When OSV lists a `MAL-` advisory for a checked package, the system shall report it as critical.

## Acceptance criteria

### SECURITY-CHECKS-AC01: Secret-named files are listed by path only

- **Given** a git repository with files whose paths match the secret file list (see Glossary), some tracked and some untracked but not git-ignored, and some git-ignored
- **When** `specone audit --json` runs
- **Then** `checks` holds one finding per tracked or not git-ignored match, with rule `secret-file`, `line` null, `tracked` true or false, and severity `high` when tracked, `medium` when not; git-ignored files are not listed
- **And** no matched file is ever opened, read or hashed (a test makes such a file unreadable and the run still lists it), and a file a `[secrets] files` `!` entry allows is not listed
- **And** outside a git repository the folder is walked as the shared walker walks it (hidden and ignored folders skipped, but secret names kept), each finding with `tracked` null and severity `medium`

### SECURITY-CHECKS-AC02: Secret values in text files are found and hidden

- **Given** listed files (as in AC01, but not matching the secret file list) that hold strings matching `SECRET_VALUE_RE`, plus a binary file, a file over 1,000,000 bytes and a file that is not UTF-8, each holding such a string
- **When** `specone audit --json` runs
- **Then** `checks` holds one finding per matching line, with rule `secret-value/<kind>` (kinds in Glossary), the root-relative `file`, the 1-based `line` and severity `high` (`medium` for `jwt`); a private key block is one finding at its first line
- **And** the binary, oversized and non-UTF-8 files are skipped without a finding or a warning; files matching the secret file list are never opened
- **And** no output (JSON, text, `--issue`, `--sarif` report) holds a matched value or any part of it; a finding names only its kind; a test plants a fake value and checks every output for the whole value and for a middle part of it

### SECURITY-CHECKS-AC03: GitHub workflow risks are found by text rules

- **Given** `.yml` and `.yaml` files in `.github/workflows/`, read as text with no YAML library
- **When** `specone audit --json` runs
- **Then** each `uses:` value not pinned to a 40-hex commit SHA gives `workflow/unpinned-uses` (severity `medium`), except a local `./` action and a `docker://` image pinned with `@sha256:` and 64 hex characters; a `#` comment after the value is ignored
- **And** a workflow with a non-comment line naming `pull_request_target` before its `jobs:` line gives `workflow/pr-target-checkout` (severity `high`) at each line that checks out the pull request head: a checkout `ref:` or a `run:` line naming `github.event.pull_request.head.`, `github.head_ref` or `refs/pull/`, or a `run:` line with `gh pr checkout`
- **And** each `${{ ... }}` expression naming an untrusted event field (see Glossary) inside a `run:` value, one line or a block scalar (`|` or `>`), gives `workflow/template-injection` (severity `high`); the same field in `env:` or `with:` gives nothing
- **And** full-line comments give nothing, and each finding has the workflow's root-relative `file` and the 1-based `line`

### SECURITY-CHECKS-AC04: Unchecked ecosystems are named

- **Given** listed files named `pom.xml`, `build.gradle`, `build.gradle.kts`, `Cargo.toml`, `Cargo.lock`, `Gemfile`, `Gemfile.lock`, `composer.json`, `composer.lock`, `packages.lock.json` or ending in `.csproj`
- **When** `specone audit --json` runs
- **Then** `warnings` holds one `ecosystem_unchecked` warning per ecosystem (Maven or Gradle, Cargo, RubyGems, Composer, NuGet), with `app` null, `files` the matching paths sorted, and the message `<files>: <ecosystem> dependencies are not checked by specone audit`
- **And** these files are found by name only and never opened, and a project with none of them gets no such warning

### SECURITY-CHECKS-AC05: Check findings are reported, waived and capped

- **Given** a project with check findings from AC01 to AC03
- **When** `specone audit` runs, with or without `--json` or `--sarif`
- **Then** each finding in `checks` is `{id, rule, severity, file, line, tracked, message, waiver}`, sorted by severity (critical first), file, line and rule; `id` is the check ID `<rule>:<file>` or `<rule>:<file>:<line>`; `tracked` is null except for `secret-file`; `waiver` is null or as an advisory's
- **And** `specone audit waive <check ID> --reason <reason>` and `/specone:waive <check ID> <reason>` store a waiver as for an advisory (WAIVER-HUMAN-AC01, AC03); a finding whose check ID has an active stored waiver has that `waiver`, and an input waiver of `--sarif --input` may name a check ID
- **And** the text output prints one line per finding after the advisories (`<severity> <rule> <file>[:<line>]`, ending `waived until <until>` when waived); the exit code stays as CLI-AUDIT says; with `--sarif` the report holds one result per finding, rule ID `checks/<rule>`, severity mapped as for advisories
- **And** the value scan stops after 50,000,000 bytes read, with one `secret_scan_capped` warning naming how many files were not scanned; the other checks still run in full

### SECURITY-CHECKS-AC06: Malicious package advisories are critical

- **Given** OSV returns, for a checked package version, an advisory whose ID or one of whose aliases starts with `MAL-`
- **When** `specone audit --json` runs
- **Then** the advisory is listed, never dropped, with `severity` `{"level": "critical", "source": "malicious"}` (its vectors kept), whatever the record's own severity says
- **And** `docs/schemas/audit-1.schema.json` allows the source `malicious`

### SECURITY-CHECKS-AC07: Docs and the security skill show the checks

- **Given** `docs/cli-json.md`, the "Deterministic checks" subsection of `docs/security.md`, and `plugin/skills/security/SKILL.md` with its portable copy `specone-security`
- **When** this spec is done
- **Then** `docs/cli-json.md` describes `checks`, the check ID, each rule ID with its severity, `ecosystem_unchecked` and `secret_scan_capped`, and `docs/schemas/audit-1.schema.json` describes `checks`
- **And** the "Deterministic checks" subsection lists the four checks and the `MAL-` handling, and says that git history scanning, IaC and container checks and a security lens in the review Action are not part of free specone (D0019); no other part of `docs/security.md` changes
- **And** the security skill shows the open check findings in its summary, one line each, and never opens a file a `secret-file` finding names; both copies say the same (`make skills`), and the existing skill size tests still pass

## Constraints and non-goals

- Standard library only; no new dependency. Rule names follow known tools where they fit: zizmor (`unpinned-uses`, `template-injection`), gitleaks-style secret kinds, Semgrep-style `<group>/<name>` IDs.
- Speed: one pass over the file list `specone audit` already builds; workflows and manifests are matched by path; each text file is read once, bounded at 1,000,000 bytes, and checked as binary by a NUL byte in its first 8,192 bytes.
- Secret values are never printed, logged, hashed into an ID or stored. The check ID holds only the rule, the path and the line.
- Rule IDs: `secret-file`, `secret-value/<kind>`, `workflow/unpinned-uses`, `workflow/pr-target-checkout`, `workflow/template-injection`.
- Each new finding is in `checks`, not in `advisories` or `packages`; `checked` still counts OSV queries; `next` counts only advisories, as before.
- With `--sarif`, the JSON `report` object also counts the check results (`checks`), so `advisories` there is the results minus the code findings and the checks, and the text report line adds `<n> check finding(s)`, as `docs/cli-json.md` says. This is part of the report format; AC05 text unchanged.
- The security skill drops a code finding (its own scan) at a `file` and `line` that a `checks[]` item already reports, so the same problem is not listed or put in the SARIF report twice.
- `--issue` (the weekly issue) lists advisories only, as before; check findings stay out of it in this spec.
- When OSV cannot be reached, the run still exits 1 with `specone.error/1`, as CLI-AUDIT says; the checks are not shown then.
- Waivers use the existing file and rules (WAIVER-STORE): 30 days, owner only, the guard refuses an agent's `audit waive`. A moved line changes the check ID, so its waiver no longer applies; this matches gitleaks fingerprints.
- `MAL-` advisories: they were already reported (`lookup` drops only `withdrawn` records), but usually with level `unknown`. AC06 lists them as critical.
- Workflow rules are text rules: they read `.github/workflows/*.yml` and `*.yaml` only, line by line; YAML anchors, flow mappings and composite actions (`action.yml`) are not followed. Outside git, workflows are read from `.github/workflows/` directly.
- Out of scope (planned paid product, D0019): git history scanning, IaC and container misconfiguration checks, a security lens in the review Action. Not built here.
- Amends, each with a History line there; AC text unchanged (D0034):
  - WAIVER-HUMAN-AC01 and AC03: `audit waive` and `/specone:waive` also take a check ID.
  - WAIVER-STORE-AC02: a stored waiver also matches a check finding by its check ID.
  - CLI-AUDIT-AC01: the payload gains `checks` and new warnings; a `MAL-` advisory is critical.
- Corner cases:
  - Empty: no git, no workflows, no matches: `checks` is `[]` and no new warning.
  - A symlink is never followed (the shared walker lists regular files only).
  - A secret-named file that is also a manifest name is only a `secret-file` finding.
  - The same value twice on one line is one finding; two kinds on one line are two findings.
  - A broken waiver file behaves as WAIVER-STORE-AC04 says.
  - Windows: paths in output use `/`.
  - A path with a space: `/specone:waive` splits words, so the owner runs `specone audit waive '<check ID>' --reason <reason>` in a terminal.
  - Fake tokens in a project's own tests (specone's included) are found like real ones; the owner waives them.
  - When SECURITY-COVERAGE has not yet added the "Deterministic checks" subsection, this spec adds it under "What the audit checks".
- Tests: tests first, temporary git repositories, 1-2 per Then/And clause; planted values are obviously fake markers built at run time, so no real-looking token is committed.

## Glossary

- **Secret file list**: the `DENYLIST` in `secrets.py` plus the project's `[secrets] files` entries, as `is_secret` applies them.
- **Listed file**: a file `git ls-files --cached --others --exclude-standard` lists (tracked, or untracked and not git-ignored).
- **Secret kinds**: one per `SECRET_VALUE_RE` pattern: `private-key`, `aws-access-key`, `github-token`, `gitlab-token`, `slack-token`, `google-api-key`, `stripe-key`, `ai-api-key` (Anthropic or OpenAI), `npm-token`, `jwt`.
- **Untrusted event field**: `github.head_ref`, or a `github.event.` path whose last part is `title`, `body`, `message`, `ref` (under `head`), `label`, `page_name`, `email`, `name` (under `author` or `committer`), `head_branch` or `default_branch`, as GitHub's security hardening guide lists them.
- **Check finding**: one result of AC01 to AC03.
- **Check ID**: `<rule>:<file>` (for `secret-file`) or `<rule>:<file>:<line>`, `<rule>` one of the rule IDs above and `<file>` the root-relative path; the waiver key of a check finding.
- **MAL- advisory**: an OSV record for a known malicious package version.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-25: Created.
- 2026-12-26: Done (full lane); change note changes/2026-12-26-security-checks.md.
- 2026-12-26: Constraints: the `--sarif` `report` object and text line count check results (spec sync); the security skill drops a code finding that `checks[]` already reports. AC text unchanged.
- 2026-12-26: Done again (full lane) after the spec-sync and final-check fixes; change note changes/2026-12-26-security-checks.md.
