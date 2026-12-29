---
id: SECURITY-HARDEN
title: Close the guard's shell gaps, widen the secret list and make the security check stronger
status: active
owner: akmamun
app: cli
code: [plugin/hooks/hooks.json, plugin/cli/src/specone/guard.py, plugin/cli/src/specone/secrets.py, review/src/specone_review/secrets.py, plugin/skills/, plugin/agents/, plugin/cli/src/specone/templates/skills/, docs/security.md, SECURITY.md, docs/install.md, .github/dependabot.yml, .github/workflows/release.yml, scripts/security_bench.py, evals/security-bench/, evals/seeds/security-bench-more/, Makefile]
tests: [plugin/cli/tests/, review/tests/]
test: make -C ../.. test-spec SPEC=SECURITY-HARDEN
depends_on: [SECRET-GUARD, SECRET-LIST, SECRET-LIST-MORE, HUMAN-ONLY, SECURITY-CLARITY, SECURITY-BENCH, DEPENDABOT-PIP, SLIM-TAG]
last_reviewed: 2026-12-25
---

# Close the guard's shell gaps, widen the secret list and make the security check stronger

## Purpose

**Guard gap.** The guard hook checks the file tools and Bash. Claude Code
has two more tools that run commands: PowerShell, which the guard never
checks, and Monitor, which it checks only from Claude Code 2.1.314, while
specone supports Claude Code from 2.1.275. On those tools an agent can print
a secret file or run `specone approve`.

**Secret list.** The 34 built-in patterns miss common key and token files:
`id_ecdsa`, PuTTY keys, direnv and Vault tokens, the Azure and GitHub CLI
logins and the Windows `_netrc`.

**Docs.** Three lines promise more than is true. They call the owner's git
identity the real control and Claude Code's sandbox a hard boundary, but
Claude Code's own docs say the sandbox "isn't a security boundary".

**Security check.** `/specone:security` shows its counts first but no fix
until the end. Its reviewer has no checks for SSRF, XXE, CSRF, mass
assignment, open CORS, JWT misuse or CI risks.

This change closes these gaps with the mechanisms specone already has. It
adds no new kind of check.

## Expected outcome

| Measure | Before (v0.32.0) | After |
|---|---|---|
| Shell tools whose commands the guard checks (Bash, Monitor, PowerShell) | 1 on Claude Code 2.1.275-2.1.313, 2 from 2.1.314 | 3 on every supported version |
| Built-in secret patterns | 34 | 45 |
| Deny rules `specone init` writes for the built-in list | 68 | 88 |
| Key-type patterns a `!` entry can never open | 8, plus `.ssh/` | 12, plus `.ssh/` and `.gnupg/` |
| Lines in the docs that call git identity the real control, or the sandbox a hard boundary | 3 | 0 |
| pip manifests Dependabot watches | 2 of 3 | 3 of 3 |
| Releases with a build-provenance attestation that `gh attestation verify` accepts | 0 | 1 per release |
| Checks the security reviewer is missing (AC07: SSRF, XXE, CSRF, mass assignment, open CORS, JWT misuse and four CI risks) | 0 of 10 named | 10 of 10 named |
| Recall on the new seeded app (11 planted issues, 3 decoys) | not measured | at least 9 of 11 found, 0 decoys flagged |
| Lines a user reads before the first fix command in `/specone:security` | the whole list | 1 (the summary line) |
| Guard time per call (median over the guard test payloads; recorded, not tested) | measured at the start of the build | at most 5% more than before |
| Route skills size (SKILL-TRIM-AC01 limit 53,531 bytes) | 53,063 bytes | at most 53,531 bytes, with at least 400 bytes moved to on-demand parts |

How measured: this spec's tests; the guard timing with the same payloads
before and after, on one machine; `gh attestation verify` on the first
release after the change; the paid seeded run (AC08), started only by the
owner.

Already done by the owner on 2026-12-25 in the GitHub settings, so these are
not ACs: secret scanning, push protection, Dependabot alerts and Dependabot
security updates, and CodeQL default setup.

## Users and scenarios

- An agent in Claude Code on Windows uses the PowerShell tool to run
  `Get-Content .env`, or `specone approve`. The guard refuses it, the same
  way it refuses the Bash command.
- An agent on Claude Code 2.1.300 starts a Monitor that runs `tail -f` on a
  secret file. The guard refuses it.
- A developer keeps `~/.ssh/id_ecdsa`, `deploy.ppk`, `AuthKey_ABC.p8`, an
  `.envrc` with exported tokens and `~/.config/gh/hosts.yml`. No agent opens
  them, and the review diff leaves them out.
- A team that commits a harmless `.envrc` (for example `use flake`) allows it
  with `!.envrc` in `[secrets] files`.
- A user reads `docs/security.md` and learns that the pull request diff is
  the control, and that a container or VM is needed for a hard boundary.
- A user runs `/specone:security` and sees on the first line how many issues
  there are by severity and the one fix to run first.
- A maintainer checks that a release came from the release workflow with
  `gh attestation verify`.

## Requirements

- When an agent calls the Monitor or PowerShell tool with a command, the
  system shall run the secret, proof-file, config and human-only checks on
  that command, as it does for a Bash command.
- When any specone command, the hook, init or the review Action checks a
  file, the system shall treat a file that one of the 11 new patterns
  matches as a secret file.
- Where the docs describe the guard or the sandbox, the system shall say
  that neither is a hard boundary and that the pull request diff is the
  control.
- When `/specone:security` shows its result, the system shall show the
  counts by severity and the top fix command on the first line.

## Acceptance criteria

### SECURITY-HARDEN-AC01: The guard checks Monitor and PowerShell commands

- **Given** `plugin/hooks/hooks.json` and `specone guard`
- **When** Claude Code sends a PreToolUse payload with `tool_name`
  `Monitor` or `PowerShell` and a string `tool_input.command` (the input key
  the Claude Code hooks docs name for both, read 2026-12-25)
- **Then** the guard entry's matcher is
  `Read|Grep|Glob|Edit|Write|MultiEdit|NotebookEdit|Bash|Monitor|PowerShell`,
  still running `"${CLAUDE_PLUGIN_ROOT}/cli/bin/specone" guard`
- **And** the guard runs the same four checks on that command as on a Bash
  command: secret files (SECRET-GUARD-AC02, SECRET-LIST-AC06), proof-file
  writes (HUMAN-ONLY-AC06), writes to `[secrets]` (SECRET-LIST-AC06) and
  human-only commands (HUMAN-ONLY-AC01), with the same deny reasons; for
  example `cat .env` and `specone approve X` are refused under all three
  tool names, and `ls` and `tail -f build.log` are allowed
- **And** a Monitor call with no `command` (a WebSocket watch, input `ws`)
  goes on with no output and exit 0
- **And** a payload with `tool_name` `Bash` that carries a Monitor command
  (Claude Code 2.1.314 or later with a `Bash` matcher) is checked as today

### SECURITY-HARDEN-AC02: PowerShell writes to proof files are refused

- **Given** the guard and a PowerShell tool call
- **When** the command names `state.json` or `review.sarif` under the specs
  folder, `.specone/audit-waivers.toml` or `.specone/config.toml`, together
  with a word that writes in PowerShell: `Set-Content`, `Add-Content`, `Out-File`, `Tee-Object`,
  `Copy-Item`, `Move-Item`, `Rename-Item`, `New-Item`, `Remove-Item`, `>` or
  `>>`, or the aliases `sc`, `ac`, `cpi`, `copy`, `cp`, `mi`, `move`, `mv`,
  `ni`, `ri`, `del`, `rm`, in any letter case
- **Then** the guard refuses it with the proof-file deny reason, or with
  the `[secrets]` deny reason (SECRET-LIST-AC06) for `.specone/config.toml`;
  for example `Set-Content .specone/config.toml 'x'` is refused
- **And** for `Copy-Item`, `Move-Item`, `cpi`, `copy`, `cp`, `mi`, `move`
  and `mv`, only the `-Destination` value, else the last argument, counts
  as written, as Bash counts only the `cp` target; so
  `Copy-Item specs/features/x/state.json backup.json` is allowed
- **And** a PowerShell command that only reads a proof file
  (`Get-Content specs/features/x/state.json`) is allowed

### SECURITY-HARDEN-AC03: The secret list adds 11 key and token patterns

- **Given** `plugin/cli/src/specone/secrets.py`
- **When** the unit tests read `DENYLIST` and call the matcher
- **Then** `DENYLIST` holds today's 34 patterns in their order, then
  `id_ecdsa*`, `id_dsa*`, `*.ppk`, `*.p8`, `_netrc`, `.envrc`,
  `.vault-token`, `gh/hosts.yml`, `github cli/hosts.yml`, `.gnupg/` and
  `.azure/`, in that order (45 patterns); patterns are stored in lower case
  because paths are compared in lower case, and a test checks that
  `DENYLIST` holds no capital letter
- **And** the matcher says secret for `id_ecdsa`, `id_ecdsa.pub`, `id_dsa`,
  `deploy.ppk`, `AuthKey_ABC123.p8`, `_netrc`, `.envrc`, `.vault-token`,
  `~/.config/gh/hosts.yml`,
  `C:\Users\u\AppData\Roaming\GitHub CLI\hosts.yml`,
  `~/.gnupg/private-keys-v1.d/a.key` and `~/.azure/msal_token_cache.json`,
  also in other letter case
- **And** it says not secret for `hosts.yml`, `config/hosts.yml`,
  `envrc.md`, `p8.txt`, `vault-token.md` and `azure.py`
- **And** `review/src/specone_review/secrets.py` holds the same 45 patterns
  in the same order, and the test that keeps both lists equal passes
- **And** `specone init` writes `Read(...)` and `Edit(...)` deny rules for
  10 of the new patterns by SECRET-LIST-AC08's rules (88 built-in rules; a
  re-run adds only the 20 missing rules at the end); it writes none for
  `github cli/hosts.yml`, which the guard covers
- **And** a `!` entry can never allow `id_ecdsa*`, `id_dsa*`, `*.ppk`,
  `*.p8` or a file with `.gnupg` as a folder part (key-type files, as
  SECRET-LIST-AC04); `!.envrc` and the other token files can be allowed one
  path at a time

### SECURITY-HARDEN-AC04: Every printed copy of the list stays in sync

- **Given** the `shared:secret-files` block in every skill, the secret-file
  line of every agent in `plugin/agents/`, their portable copies under
  `plugin/cli/src/specone/templates/skills/` (made by `make skills`) and the
  "Secret files" list in `docs/install.md`
- **When** the unit tests read them
- **Then** each names the 45 patterns in list order, the three allowed
  example env files and the `[secrets] files` setting, as SECRET-LIST-AC09
  says, and the block stays one exact copy in every skill (PLUGIN-BASE-AC06)
- **And** the key-type list in the `secrets_config_invalid` message
  (SECRET-LIST-AC05) names the four new key patterns and `.gnupg/`
- **And** the five route skills stay at or under the SKILL-TRIM-AC01 limit

### SECURITY-HARDEN-AC05: The docs say what the guard and the sandbox do not stop

- **Given** `docs/security.md` and `SECURITY.md`
- **When** a person reads them
- **Then** the "What the hook does not stop" paragraph says the real control
  is the pull request diff of `state.json`, `review.sarif` and
  `.specone/audit-waivers.toml`, reviewed by a person, and that the git
  identity on an approval records who ran it but does not prove a human
  did; the phrase "the owner's git identity on each approval" as a control
  is gone
- **And** where `docs/security.md` and `SECURITY.md` name Claude Code's
  sandbox, they say it narrows what a command can reach but is not a hard
  boundary (Claude Code's docs say so), and that a hard boundary needs a
  container or a virtual machine; no line calls the sandbox a hard boundary
- **And** the "Secret files" section of `docs/security.md` names Monitor and
  PowerShell with the tools the hook checks
- **And** `docs/security.md` says that in a cloned repository the owner
  steps (`/specone:approve`, `/specone:waive`) run the project's
  `.specone/bin/specone` launcher when it exists, so in a repository you do
  not trust, read that launcher before you approve, or run the installed
  `specone` yourself

### SECURITY-HARDEN-AC06: Dependabot watches the review build tools

- **Given** `.github/dependabot.yml`
- **When** it is read
- **Then** it has a `pip` entry for `/review` (where
  `review/build-requirements.txt` is) with a weekly schedule and a 14-day
  cooldown, and the existing entries are unchanged

### SECURITY-HARDEN-AC07: The security check leads with the top fix and checks more

- **Given** `plugin/skills/security/SKILL.md`, `plugin/agents/reviewer-security.md`
  and their portable copies
- **When** the skill shows its result and the reviewer audits code
- **Then** the step 5 summary line (SECURITY-CLARITY-AC01) ends with
  `Top fix: <command>`, where `<command>` is the command step 9 would print
  for the most severe item, built from the step 4 result; `Top fix:` comes
  after every other part of the line, SECURITY-CLARITY-AC01's not-checked
  suffix included; on the error path with code findings it comes after the
  CLI's error, separated by `. `; with nothing found, or when the dependency
  check could not run and there is no code finding, it has no `Top fix:` part
- **And** step 9's end summary stays, and the `Next:` line stays the fix
  command of the most severe item still open at step 9; when nothing was
  fixed in step 6, it is the same command as the step 5 `Top fix:`
- **And** the reviewer's "What to check" names: SSRF (server-side request
  forgery: a server request to a URL the user controls); unsafe deserialization, with `pickle` and
  `yaml.load` without a safe loader as examples; XXE (XML external entity: an XML
  parser that resolves external entities); CSRF (cross-site request forgery:
  a state-changing request with no token or same-site check); mass assignment (request fields bound straight to a
  model); open CORS (cross-origin resource sharing open to `*`, or a reflected
  origin with credentials); JWT (JSON Web Token) misuse (no signature check,
  `alg: none`, no expiry check); file uploads (type,
  size and stored name not checked)
- **And** it has a "CI and infrastructure" item: `pull_request_target` that
  checks out or runs pull request code; `${{ }}` expressions with untrusted
  input inside `run:` steps; third-party actions not pinned to a full commit
  SHA; and secrets written in Dockerfiles, Compose files or IaC (Terraform,
  Kubernetes manifests)
- **And** the skill and agent text tests check each of these parts

### SECURITY-HARDEN-AC08: A second seeded app measures the new checks

- **Given** the seed `evals/seeds/security-bench-more/`, its ground truth
  `evals/security-bench/ground-truth-more.json` (outside the seed) and the
  scenario `evals/security-bench/02-audit-more.toml`
- **When** the owner runs `make security-bench SET=more` (paid)
- **Then** the ground truth lists 11 planted issues, one per file, one per
  class: unsafe YAML load, XXE, CSRF, mass assignment, open CORS, JWT
  misuse, unchecked file upload, `pull_request_target` with a checkout of
  pull request code, an untrusted `${{ }}` expression in `run:`, an
  unpinned third-party action, and a secret written in a Dockerfile; and 3
  decoys: XML parsed with `defusedxml`, a SHA-pinned action, and a JWT
  decode with a fixed algorithm list
- **And** each class is named so that its name need not appear in the seed
  (for example "Cross-site request forgery", not "CSRF"; "Privileged
  workflow runs pull request code", not `pull_request_target`)
- **And** `scripts/security_bench.py score <report> --truth
  evals/security-bench/ground-truth-more.json` scores it with the
  SECURITY-BENCH-AC03 rules: one row per class of that ground truth, a
  `Dependency` row only when the ground truth lists a dependency issue, and
  a total row and `Decoys flagged: <n> of <m>` with the ground truth's counts
- **And** the targets for `SET=more` are at least 9 of 11 found and 0 decoys
  flagged; the result goes to `build/security-bench/result-more.json` and to
  its own marked block in `docs/security.md`; the base result and block are
  never overwritten; with no `SET`, or `SET=base`, the run and its output
  are as today
- **And** the seed follows SECURITY-BENCH-AC01's no-hint rule (its hint
  words and this set's class names) and
  SECURITY-BENCH-AC02's rules: it never runs, and holds no real secret (the
  Dockerfile value is a made-up word, not shaped like a real token)
- **And** a free test checks the seed and the ground truth agree (every
  planted and decoy file exists, one per file, no hint words)

### SECURITY-HARDEN-AC09: Each release has a build-provenance attestation

- **Given** `.github/workflows/release.yml`
- **When** the `publish` job runs for a tag
- **Then** after the smoke test it writes `specone-dist-<tag>.tar.gz` with
  `git archive` of the built `dist` tip, attests it with
  `actions/attest-build-provenance` pinned to a full commit SHA (with its
  version in a comment), and attaches the archive to the GitHub Release
- **And** only the `publish` job gets `id-token: write` and
  `attestations: write`, next to its `contents: write`; the workflow's top
  `permissions` stays `contents: read`
- **And** `docs/security.md` shows how to check a release:
  `gh attestation verify specone-dist-<tag>.tar.gz -R visieai/specone`

## Constraints and non-goals

- Changes approved ACs of other specs by an `Amended by SECURITY-HARDEN` History line
  in each spec (docs/spec-format.md; owner decision 2026-12-25), written by
  the build, with no AC rewrite and no re-approval:
  SECRET-GUARD-AC05 (the matcher adds Monitor and PowerShell);
  SECRET-LIST-AC01, SECRET-LIST-AC07, SECRET-LIST-AC09,
  SECRET-LIST-MORE-AC01 and CLI-PROJECT-AC03 (34 patterns become 45);
  SECRET-LIST-AC04 and SECRET-LIST-AC05 (the key-type list adds `id_ecdsa*`,
  `id_dsa*`, `*.ppk`, `*.p8` and `.gnupg/`); SECURITY-CLARITY-AC01 (the
  summary line, its not-checked suffix clause and its error-path clause:
  `Top fix:` comes last, after the not-checked suffix or after the CLI's
  error).
- Not amended: SECRET-GUARD-AC02, SECRET-LIST-AC06, HUMAN-ONLY-AC01 and
  HUMAN-ONLY-AC06 keep their Bash text; AC01 adds two tools to the same
  checks. DEPENDABOT-PIP-AC01 keeps its entries; AC06 adds one. The
  SECURITY-BENCH ACs and its base seed are unchanged; AC08 adds a second set.
  SKILL-TRIM-AC01 is unchanged.
- Claude Code docs checked 2026-12-25: the hooks reference says the
  PowerShell tool's hook input has `command` "with the same fields as the
  Bash tool" and that a hook should match `Bash|PowerShell`; a `Bash` matcher
  also runs for Monitor commands only from Claude Code 2.1.314, and a matcher
  that names `Monitor` gets "the Monitor call's own input". The sandboxing
  page says "Bash sandboxing isn't a security boundary" and points to a
  container or virtual machine.
- The guard decides which tools are command tools from one tuple (`Bash`,
  `Monitor`, `PowerShell`).
- PowerShell syntax is read with the same word rules as Bash. Non-goals, as
  `eval` and renamed scripts are in GUARD-GAPS and HUMAN-ONLY: backtick
  escapes, `Invoke-Expression`, `-EncodedCommand`, variables that hold a
  command or a file name, and a cmdlet given by a variable.
- Skill size: each skill's block grows by about 140 bytes, about 700 bytes
  over the five route skills, and today there are 468 bytes left under the
  SKILL-TRIM-AC01 limit. The build moves at least 400 bytes of route-skill
  text to the parts read on demand, as SECRET-LIST-MORE did, and keeps a
  pointer in each SKILL.md.
- Guard timing: the median of the guard test payloads, before and after, on
  one machine, measured on this spec's commits only (E2E-FIXES also changes
  `guard.py`). It is recorded in the done files, not tested.
- New key patterns are key-type (no `!`), following the SECRET-LIST owner
  decision of 2026-12-23 for `id_rsa*` and `*.pem` (recommended; the owner
  confirms at AC approval). `.envrc` is a token file, not key-type, because
  many projects commit a harmless one; they allow it with `!.envrc`.
- `github cli/hosts.yml` is the Windows twin of `gh/hosts.yml` (GitHub CLI
  keeps its config in `%AppData%\GitHub CLI`), added as `terraform.rc` was
  with `.terraformrc`. Init writes no deny rule for it: Claude Code's Read
  and Edit rules use gitignore syntax (permissions docs, read 2026-12-25),
  which is case-sensitive, so a lower-case rule would not match the real
  `GitHub CLI` folder, and the folder lives outside any project anyway.
- The docs change only the live docs. The constraint lines of HUMAN-ONLY and
  GUARD-GAPS-TWO that call the sandbox the hard boundary are history and are
  not edited.
- The planted workflow and Dockerfile of AC08 sit under `evals/seeds/`.
  GitHub does not run workflow files outside the root `.github/workflows/`.
  CodeQL default setup may report them; the owner dismisses those alerts as
  test files.
- The attestation (AC09) is a new third-party action: it is added only after
  the owner's yes, pinned by SHA and at least 14 days old (D0013).
  `dist-smoke` and SLIM-TAG's push are unchanged.
- No new runtime dependency; the CLI and the review Action stay standard
  library only. No network call in the guard.
- Tests name their AC IDs, build fixtures in temp folders, and commit no real
  secret-named file. 1-2 tests per Then/And clause; no layout checks.
- Not in scope: the heredoc-prose false positive (E2E-FIXES); a container
  setup for Claude Code; other cloud CLI folders (`.config/gcloud/`,
  `.oci/`); scanning file contents for secret values.

## Glossary

- **Guard:** `specone guard`, the PreToolUse hook that refuses secret files,
  proof-file writes and human-only commands (SECRET-GUARD, HUMAN-ONLY).
- **Command tools:** Claude Code tools that run a command: Bash, Monitor and
  PowerShell.
- **Monitor tool:** a Claude Code tool that runs a command in the background
  and reports its output.
- **PowerShell tool:** a Claude Code tool that runs a PowerShell command,
  mainly on Windows.
- **Matcher:** the `matcher` regex of a hook entry in `hooks.json`; the hook
  runs only for tool names it matches.
- **Key-type file:** a private key or keystore that a `!` entry can never
  allow (SECRET-LIST-AC04).
- **Proof files:** `state.json` and `review.sarif` under the specs folder,
  and `.specone/audit-waivers.toml` (HUMAN-ONLY-AC06).
- **Build-provenance attestation:** a signed record, stored by GitHub, that
  a file was built by a named workflow run from a named commit.
- **Route skills:** spec, implement, review, verify and done (SKILL-TRIM).
- **Seeded app:** a small fake project with planted security issues, used to
  measure the security check (SECURITY-BENCH).
- **Decoy:** a seeded file that looks risky but is safe; flagging it counts
  against the check.
- **Recall:** planted issues found divided by planted issues.
- **Top fix:** the one fix command for the most severe issue, shown on the
  summary line.
- **`pull_request_target`:** a GitHub Actions trigger that runs with the
  base repository's secrets, so running pull request code under it is risky.

## Open questions

- [x] AC09 adds the third-party action `actions/attest-build-provenance` (by
  GitHub) to the release workflow, with `id-token: write` and
  `attestations: write` on the publish job only. Plugin installs come from
  the `dist` branch, not from the archive, so the attestation proves where
  a release came from but is not checked on install. Add it?
  Recommended: yes. It is GitHub's standard supply-chain record, costs one
  step, and lets anyone check a release with `gh attestation verify`. If
  no, AC09 is removed before approval.
  **Answer (owner, 2026-12-25):** yes.

## History

- 2026-12-25: Drafted from a security audit; every claim checked in the code
  and in the current Claude Code docs. Monitor is already checked from
  Claude Code 2.1.314 through the Bash matcher, so the gap is PowerShell on
  every version and Monitor on 2.1.275-2.1.313. The reviewer already named
  unsafe deserialization and file uploads; AC07 adds examples for them and
  the missing items. The base seeded app already covers SSRF and
  deserialization, so AC08 plants only the new classes.
  `GitHub CLI/hosts.yml` added as the Windows twin of `gh/hosts.yml`.
  Evidence: hook matcher `plugin/hooks/hooks.json:6`; Bash-only checks
  `guard.py:487`, `1940`, `2069`, `2184`; minimum version
  `docs/install.md:11`.
- 2026-12-25: Spec review applied: PowerShell writes to `.specone/config.toml`
  refused (AC02); copy and move count only the destination (AC02); secret
  patterns stored in lower case, no init rule for `github cli/hosts.yml`
  (88 rules) (AC03); `Top fix:` built from step 4, placed last, and the
  `Next:` line is the top item still open (AC07); YAML decoy replaced by
  `defusedxml`, class names kept out of the seed, scoring, targets and
  output path for `SET=more` defined (AC08); command-tool tuple, guard
  timing and a 400-byte skill move moved to Constraints;
  `plugin/cli/ARCHITECTURE.md` added to `code:`; Purpose split and
  Glossary widened. Not applied: `docs/guide.md` and `README.md` state no
  pattern count or tool list that changes.
- 2026-12-25: Consistency review applied: the specone amend sentence
  replaced by Amended by lines (owner decision); owner said yes to the
  attestation (Open question 1), so AC09 and its outcome row are no longer
  conditional; plugin/cli/ARCHITECTURE.md left to ARCH-DOCS (its DENYLIST
  line follows `len(DENYLIST)`).
- 2026-12-25: Spec sync during the build (owner answer): the PowerShell
  guard keeps two behaviors the AC text does not spell out. A PowerShell
  move of `.specone/config.toml` is refused, as Bash `mv` is (AC01's same
  `[secrets]` check), and PowerShell's short forms of `-Destination`
  (`-Dest`, `-Destination:<path>`) count as the destination (AC02). No AC
  changed.
- 2026-12-25: Spec sync after the end review (owner answer: keep all): the
  PowerShell guard also checks more than AC02 spells out, and every check
  refuses more, never less, as Bash is checked. A backslash reads as `/`.
  A copy into a folder counts `<folder>/<source name>`, and a copy without
  `-Destination` counts every argument after the source. More write words
  count (Clear-Content, clc, tee, ren, rni, erase, rd, rmdir). Folder
  changes (Set-Location, sl, chdir, Push-Location) are followed and turn
  off `!` entries, as Bash `cd` does. Module-qualified cmdlets, `-Name` and
  `-NewName` joined with their folder, `-Flag:value` values and comma lists
  are read. Common value parameters (such as `-ErrorAction`, `-StackName`)
  are skipped. Parameter prefixes and aliases (`-LP`, `-PSPath`,
  `-FilePath`) resolve as PowerShell resolves them. No AC changed.
- 2026-12-25: Done (full lane); change note changes/2026-12-25-security-harden.md.
- 2026-12-25: Amended by SECURITY-COVERAGE: SECURITY-HARDEN-AC08: bench set 2 grows to 16 planted issues and 5 decoys; the `SET=more` target becomes 13 of 16 found. AC text unchanged.
- 2026-12-27: Amended by SECRET-MASK-AC03: SECURITY-HARDEN-AC03, SECURITY-HARDEN-AC04: the list grows from 45 patterns to 53 and init writes 104 built-in deny rules (16 more); the printed copies name the 53. AC text unchanged.
- 2026-12-27: Amended by GUARD-SELF-AC01, GUARD-SELF-AC06: SECURITY-HARDEN-AC02: the files the guard refuses writes to now also cover the launcher and `.github/hooks/specone.json` (GUARD-SELF-AC01). SECURITY-HARDEN-AC05: the owner steps run the project launcher only when it matches the one `specone init` would write, and otherwise run in the plugin's CLI with a warning (GUARD-SELF-AC04, documented by AC06). AC text unchanged.
- 2026-12-27: Amended by GUARD-SHELL-AC03: SECURITY-HARDEN-AC02: the PowerShell write words now also include the .NET file methods `[IO.File]::WriteAllText`, `WriteAllLines`, `WriteAllBytes`, `AppendAllText`, `AppendAllLines`, `Delete` and the target of `Copy` and `Move`. AC text unchanged.
- 2026-12-28: Amended by SECRET-RULE-ONE-AC02, SECRET-RULE-ONE-AC03: SECURITY-HARDEN-AC04: the skill blocks and agent lines are written by `make skills` from `scripts/blocks/secret-files.md` and checked byte for byte. AC text unchanged.
- 2026-12-28: Amended by GUARD-GAPS-THREE: SECURITY-HARDEN-AC03, SECURITY-HARDEN-AC04: the list grows from 53 patterns to 55 (`service-account*.json`, `*-service-account*.json`) and init writes 108 built-in deny rules; the printed copies name the 55. AC text unchanged.
- 2026-12-28: Amended by REVIEW-COST-AC07: SECURITY-HARDEN-AC04: the route skill size is measured with the secret-file list at a fixed 837 bytes per skill (SKILL-TRIM-AC01). AC text unchanged.
- 2026-12-29: Amended by BENCH-DECOYS: the decoy count in AC08 is 9 instead of 5, in the seed and in the printed line. The AC text stays as approved.
