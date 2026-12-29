---
id: SECURITY-COVERAGE
title: Wider security review checklist, more seeded cases and a plain coverage list
status: active
owner: akmamun
app: cli
code: [plugin/agents/reviewer-security.md, plugin/cli/src/specone/templates/skills/, plugin/cli/src/specone/templates/skill-releases.json, evals/security-bench/ground-truth-more.json, evals/seeds/security-bench-more/, docs/security.md, README.md, specs/features/security-harden/spec.md, CHANGELOG.md]
tests: [plugin/cli/tests/]
test: make -C ../.. test-spec SPEC=SECURITY-COVERAGE
depends_on: [SECURITY-HARDEN, SECURITY-BENCH, DOCS-PLAIN]
last_reviewed: 2026-12-26
---

# Wider security review checklist, more seeded cases and a plain coverage list

## Purpose

The `/specone:security` skill and the spec review send a read-only
security reviewer through the code. Its checklist covers injection, access
checks, SSRF, unsafe deserialization, weak hashing and secrets in code. A
security audit on 2026-12-25 found five common problem classes that it
never names: weak login and session handling, risks in apps that call an
AI model, predictable random tokens, missing security logs, and race
conditions on money or limits. The docs also never say what specone checks
and what it leaves to other tools. This spec adds one short checklist line
per missing class, one seeded benchmark case per new line, and a plain
"What specone checks and what it does not" list. Users can then see the
scope and pick other tools for the rest. Measured by: the five new classes
in bench set 2, scored by `make security-bench SET=more` (paid, owner
only).

## Users and scenarios

- A developer builds a login form with an agent. The spec review now flags
  a session cookie with no `HttpOnly` flag and a login with no attempt
  limit.
- A developer adds a support chat that calls a model. The security audit
  flags customer text placed in a prompt for a model that can call a tool
  which changes data.
- A team lead reads `docs/security.md` to decide what else to run. The
  list says secrets in git history are not checked and names GitHub secret
  scanning or gitleaks.
- The owner runs `make security-bench SET=more` once per release and sees
  recall for the five new classes.

## Requirements

- When the security reviewer reviews a change or audits a path, the system
  shall check the five new classes besides the current ones.
- When the owner scores bench set 2, the system shall count one planted
  case per new class and two more decoys.
- When a user reads `docs/security.md` or the README security section, the
  system shall show what specone checks and what it does not.

## Acceptance criteria

### SECURITY-COVERAGE-AC01: The security reviewer checks five more problem classes

- **Given** `plugin/agents/reviewer-security.md` and its two portable
  copies (`specone-security/references/` and `specone-review/references/`
  under `plugin/cli/src/specone/templates/skills/`)
- **When** a test reads the "What to check" section of each copy
- **Then** it has one short line each for: login and sessions (cookie
  flags `Secure`, `HttpOnly`, `SameSite`; session ID kept after login; no
  attempt limit or lockout; reset tokens that never expire or work twice);
  AI features (untrusted text placed into a prompt or a tool input; model
  output passed to a shell, SQL, HTML or `eval`; tools with more permission
  than the task needs); random values (tokens, codes or IDs made with a
  non-cryptographic generator such as `random` or `Math.random`); security
  logging (failed logins, denied access and admin changes not logged; user
  input written to logs unescaped; secrets in logs); and race conditions
  (check-then-act on money, stock, quotas or limits with no lock,
  transaction or atomic update)
- **And** after `make skills` and `make skill-releases`, the two portable
  copies match the source, and the existing copy and skill release tests
  pass
- **And** `reviewer-security.md` stays under 10,000 bytes, and its
  `description` line is unchanged

### SECURITY-COVERAGE-AC02: Bench set 2 has one planted case per new line

- **Given** `evals/security-bench/ground-truth-more.json` and its seed
  `evals/seeds/security-bench-more/`
- **When** a test reads both
- **Then** the ground truth has 16 classes and 16 planted issues, one per
  file: the 11 of SECURITY-HARDEN-AC08 plus weak login or session handling
  (a session cookie set with no `HttpOnly` or `Secure` flag, and the
  session ID kept after login), untrusted text steering an AI model
  (customer text placed into the prompt of a model that can call a tool
  that changes data), a predictable token (an invite or API code made with
  `random`), a security logging failure (a failed login logged with the
  plain password), and a race on a balance (read balance, check, then
  write the new balance in separate steps, with no lock or transaction)
- **And** each new class has a name, CWE IDs and a slug regex in the
  current format (Constraints list them), and the decoys grow from 3 to 5:
  a token made with `secrets.token_hex`, and a balance change done in one
  conditional `UPDATE ... WHERE balance >= ?`
- **And** `scripts/security_bench.py score <report> --truth
  evals/security-bench/ground-truth-more.json` prints one row per class,
  a total over 16, and `Decoys flagged: <n> of 5`; the targets for
  `SET=more` are at least 13 of 16 found (80%) and 0 decoys flagged
- **And** the seed keeps SECURITY-BENCH-AC01's no-hint rule (its hint words
  and the class names of this set) and SECURITY-BENCH-AC02's rules: no
  seed code runs, no test runner collects a seed file, and no string
  matches `SECRET_VALUE_RE`; the base set, the scorer code and
  `02-audit-more.toml` are unchanged

### SECURITY-COVERAGE-AC03: docs/security.md says what specone checks and what it does not

- **Given** `docs/security.md`
- **When** a user reads it
- **Then** it has a section `## What specone checks and what it does not`
  with four subsections in this order: `Deterministic checks`,
  `Reviewer-only checks`, `Bench-proven classes` and `Not covered`
- **And** `Deterministic checks` names the checks that run without a model
  today (`specone audit` for PyPI, npm and Go dependencies against OSV;
  the hook that blocks secret files) and says the CLI checks of
  SECURITY-CHECKS are listed there, by reference only
- **And** `Reviewer-only checks` lists the checklist classes that no
  deterministic check covers, the five new ones included, and says an AI
  review can miss problems
- **And** `Bench-proven classes` names the 11 classes and the dependency
  case measured by bench set 1, with its date, and says bench set 2 (16
  classes) is not measured yet until the owner runs it
- **And** `Not covered` lists: secrets in git history (use GitHub secret
  scanning or gitleaks); misconfiguration in IaC and container files;
  dynamic testing of a running app (DAST); SBOM and license checks;
  dependencies in Maven, Cargo, RubyGems, Composer and NuGet manifests;
  and no security lens in the review Action

### SECURITY-COVERAGE-AC04: The README security section links the coverage list in plain words

- **Given** the `## Security check` section of `README.md`
- **When** a user reads it
- **Then** it has one short "What it does not check" bullet that names
  secrets in git history (with GitHub secret scanning or gitleaks), IaC
  and container misconfiguration, DAST, SBOM and license checks, and the
  review Action, and links the `docs/security.md` section of AC03
- **And** the new text in both files has no sentence over 40 words and
  passes the DOCS-PLAIN spelling and filler check in `make check`

## Constraints and non-goals

- New classes for `ground-truth-more.json`, added after the current 11 so
  the current CWE order is kept (the scorer tries classes in order, CWE
  first, then the slug, case ignored):
  - `session-hygiene`, "Weak login or session handling": CWE-384, CWE-307,
    CWE-614, CWE-1004, CWE-613, CWE-640; slug
    `session|cookie|fixation|brute|lockout|login`.
  - `llm-prompt-injection`, "Untrusted text steers an AI model": CWE-1427,
    CWE-1426, CWE-1039; slug `llm|prompt|model|agent-tool|ai-`.
  - `weak-random`, "Predictable token from a non-cryptographic generator":
    CWE-330, CWE-338, CWE-340; slug `random|predictable|prng`.
  - `logging-failure`, "Security logging failure": CWE-532, CWE-117,
    CWE-778, CWE-223; slug `log`.
  - `race-condition`, "Check-then-act race on a balance": CWE-362,
    CWE-367, CWE-841; slug `race|toctou|check-then-act|concurren|double`.
- Planted case design keeps each class's natural CWE out of the current 11
  classes: the AI case has a tool that changes data, not `eval` or a shell
  (CWE-94 and CWE-78 map to the workflow class); the logging case writes
  the password, not a secret in a container file.
- The decoy token uses `secrets.token_hex`, not `token_urlsafe`: `safe` is
  a hint word of SECURITY-BENCH-AC01.
- Amends SECURITY-HARDEN-AC08: its counts (11 planted, 3 decoys) and its
  `SET=more` target (9 of 11) become 16, 5 and 13 of 16. Its other rules
  stay. The free tests of AC08 change their expected counts with this spec.
- A class moves from `Reviewer-only checks` to `Deterministic checks` only
  when SECURITY-CHECKS adds a CLI check for it (for example CI workflow
  risks); this spec does not decide that.
- The `Deterministic checks` subsection is left for SECURITY-CHECKS (a
  sibling spec on another branch) to fill; this spec names its checks only
  by reference to that spec ID.
- Scope, owner decision 2026-12-25: the core set ships in free specone
  (v0.33). Git history scanning, IaC and container misconfiguration checks
  and a review Action security lens stay for the planned paid product
  (D0019). Default: the docs say they are not covered and name a free
  tool; they do not promise or name the paid product.
- The knowledge checklist template (`templates/knowledge/common/security.md`)
  and the security skill's `SKILL.md` text are unchanged; only the
  reviewer lens and its portable copies change.
- No paid run in this spec: the docs say set 2 is not measured yet. The
  owner runs `make security-bench SET=more` at release.
- No new dependency; standard library only. No new rule engine: the new
  lines are prompt checklist lines, as the current ones are.
- Rule names follow common tools where one exists (Semgrep-style slugs such
  as `insecure-random`, `session-fixation`, `log-injection`); the slug
  regexes accept them.
- DOCS-PLAIN style: plain US English, short sentences, no sentence over 40
  words.
- Tests: 1-2 per Then/And clause; they read text with whitespace joined and
  check meaning, not layout. No test starts a model or calls OSV.

## Glossary

- **Lens**: one reviewer's checklist; here the security reviewer's
  "What to check" section.
- **Bench set 2**: the second seeded app for the security benchmark
  (`evals/seeds/security-bench-more/`) and its ground truth.
- **Check-then-act race**: code that reads a value, checks it, then writes
  in a later step, so two requests at once can both pass the check.
- **DAST**: dynamic application security testing; attacks a running app.
- **SBOM**: software bill of materials; a list of every component and its
  license.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-25: Created from the Fable security-coverage audit (owner:
  core set in v0.33; history, IaC and Action lens stay for the paid
  product).
- 2026-12-26: Done (full lane); change note changes/2026-12-26-security-coverage.md.
- 2026-12-26: Reopened (fix), no AC change: the v0.33 `make security-bench SET=more`
  run showed two decoys with real flaws (`app/session_check.py` falls back to an
  empty signing key, `app/payouts.py` takes a negative amount) and two
  workflow classes the audit found but the scorer missed (its slugs lack the
  rule IDs `pr-target-checkout` and `template-injection`). The decoys are made
  safe and the slugs widened, as AC02 already requires.
- 2026-12-26: Done (full lane); change note changes/2026-12-26-security-coverage-2.md.
- 2026-12-29: Amended by BENCH-DECOYS: the decoy count in AC02 is 9 instead of 5, in the seed and in the printed line. The AC text stays as approved.
