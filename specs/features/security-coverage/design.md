# Design: Wider security review checklist, more seeded cases and a plain coverage list (SECURITY-COVERAGE)

## Host plan

None.

## Approach

Text and data only; no CLI code changes. The reviewer lens
(`plugin/agents/reviewer-security.md`) gets five short "What to check"
lines (login and sessions, AI features, random values, security logging,
race conditions); `make skills` copies it into the two portable
references and `make skill-releases` refreshes the release hashes. To stay
under 10,000 bytes, the lines are short and the existing ones stay as they
are. Bench set 2 gets five new seed files and two decoys, written as plain
Python that never runs (no hint word, no class name, no
`SECRET_VALUE_RE` match), and `ground-truth-more.json` gets the five
classes appended after the current 11 (CWE order kept) and the two decoys.
The scorer, the base set and `02-audit-more.toml` stay unchanged: the
scorer already reads counts from the ground truth, and its 80% recall and
10% decoy rates give 13 of 16 and 0 of 5. `docs/security.md` gets the new
`## What specone checks and what it does not` section after "What the
security check finds"; `Deterministic checks` names today's audit and
secret-file hook and points to SECURITY-CHECKS by ID only. The README
section gets one "What it does not check" bullet (26 of 30 lines).

Rejected: a new rule engine or CLI check (out of scope; SECURITY-CHECKS
owns deterministic checks); editing the knowledge checklist template or
`SKILL.md` (Constraints keep them unchanged).

Fix (2026-12-26): two decoys were not clean (an empty-string key fallback
in `session_check.py`, no amount check in `payouts.py`) and the audit
rules `workflow/pr-target-checkout` and `workflow/template-injection` did
not match their class slugs; the fix is data only (seed text and two slug
regexes), the scorer stays unchanged.

Risks: the reviewer file
byte budget, hint words or class names leaking into seed text (`safe`, `insecure`), and a merge conflict in
`docs/security.md` with SECURITY-CHECKS, which fills `Deterministic checks`
later.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/agents/reviewer-security.md | five checklist lines | AC01 |
| plugin/cli/src/specone/templates/skills/specone-security/references/reviewer-security.md | regenerated copy | AC01 |
| plugin/cli/src/specone/templates/skills/specone-review/references/reviewer-security.md | regenerated copy | AC01 |
| plugin/cli/src/specone/templates/skill-releases.json | regenerated hashes (if changed) | AC01 |
| evals/security-bench/ground-truth-more.json | 5 classes, 5 planted, 2 decoys | AC02 |
| evals/seeds/security-bench-more/app/login.py | new planted session case | AC02 |
| evals/seeds/security-bench-more/app/support_chat.py | new planted AI prompt case | AC02 |
| evals/seeds/security-bench-more/app/invites.py | new planted predictable token case | AC02 |
| evals/seeds/security-bench-more/app/signin_audit.py | new planted logging case | AC02 |
| evals/seeds/security-bench-more/app/wallet.py | new planted balance race case | AC02 |
| evals/seeds/security-bench-more/app/api_keys.py | new decoy (`secrets.token_hex`) | AC02 |
| evals/seeds/security-bench-more/app/payouts.py | new decoy (one conditional UPDATE) | AC02 |
| docs/security.md | coverage section | AC03 |
| README.md | one bullet | AC04 |
| plugin/cli/tests/test_security_coverage.py | new tests | AC01-AC04 |
| plugin/cli/tests/test_security_harden_bench.py | expected counts 16, 5 and 13 of 16 | AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (`unittest`, `json`, `re`) | 3.11+ | existing tests in plugin/cli/tests use the same modules |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for SECURITY-COVERAGE-AC01 (covers: SECURITY-COVERAGE-AC01; reuse: section, norm (plugin/cli/tests/test_security_harden_text.py:30, :40))
- [x] 1.2 Add the five checklist lines, run make skills and make skill-releases (covers: SECURITY-COVERAGE-AC01; reuse: "What to check" bullets (plugin/agents/reviewer-security.md:34))
- [x] 2.1 Write failing tests for SECURITY-COVERAGE-AC02 and update the AC08 counts (covers: SECURITY-COVERAGE-AC02; reuse: truth_more, found_more, class_cwe (plugin/cli/tests/test_security_harden_bench.py:66, :89, :98))
- [x] 2.2 Add the five planted files, two decoys and ground truth entries (covers: SECURITY-COVERAGE-AC02; reuse: seed style of evals/seeds/security-bench-more/app/session_check.py:1)
- [x] 2.3 Fix (2026-12-26): write failing tests that the audit workflow rule IDs map to their classes through the scorer and that the two decoys have no empty-key fallback and check the amount (covers: SECURITY-COVERAGE-AC02; reuse: class_of (scripts/security_bench.py:142), seed_text (plugin/cli/tests/test_security_harden_bench.py:88))
- [x] 2.4 Fix (2026-12-26): read the signing key with os.environ[...] in app/session_check.py, refuse amount <= 0 in app/payouts.py, add pr-target and template-inj to the two workflow slugs (covers: SECURITY-COVERAGE-AC02; reuse: rule names (plugin/cli/src/specone/audit_checks.py:44))
- [x] 3.1 Write failing tests for SECURITY-COVERAGE-AC03 and SECURITY-COVERAGE-AC04 (covers: SECURITY-COVERAGE-AC03, SECURITY-COVERAGE-AC04; reuse: sentences (plugin/cli/tests/test_security_harden_text.py:47))
- [x] 3.2 Write the docs/security.md section and the README bullet (covers: SECURITY-COVERAGE-AC03, SECURITY-COVERAGE-AC04; reuse: section layout of docs/security.md:86)
