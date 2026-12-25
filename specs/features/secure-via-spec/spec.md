---
id: SECURE-VIA-SPEC
title: Security audit fixes go through the spec flow
status: active
owner: akmamun
app: cli
code: [plugin/skills/security/SKILL.md, plugin/cli/src/specone/templates/skills/specone-security/SKILL.md]
tests: [plugin/cli/tests/test_secure_via_spec.py]
depends_on: [SKILL-SECURE, SKILL-FIX, HUMAN-ONLY]
last_reviewed: 2026-12-22
---

# Security audit fixes go through the spec flow

## Purpose

`/specone:security` fixes the code findings the owner picks straight on a `fix/secure-<date>` branch: a regression test, then the fix, left uncommitted, with no spec, no approved AC, no recorded runs, no review and no verify. A security fix should have at least the proof an ordinary bug fix has. The owner says "fix" once; each picked code finding then goes through the same flow as `/specone:fix`.

## Users and scenarios

- The owner runs `/specone:security`, sees one list and picks F1 and F3. The audit fixes F1 through the fix flow (its AC, the owner's approval, red, fix, green, review, verify, done), then F3 the same way, then the picked dependency upgrades, and writes one report that names the AC behind each fix.

## Requirements

- When the owner picks a code finding that a local test can reproduce or that changes behavior, the system shall fix it through the `specone:fix` flow.
- When the owner picks a finding no local test can reproduce and that changes no behavior, the system shall fix it directly and mark it untested.
- When a choice is the owner's and they did not answer, the system shall leave that item unfixed.
- When the run ends, the system shall write the report and name the AC that proves each fix.

## Acceptance criteria

### SECURE-VIA-SPEC-AC01: Testable code findings go through the fix flow

- **Given** the security skill (plugin and portable copy)
- **When** the owner has picked code findings
- **Then** the skill tells the agent: before the first fix, the tree must be clean (ask to commit or stash; start no fix while it is not) and record the start branch; for each picked code finding that a local test can reproduce or that changes behavior, switch to the start branch and load `specone:fix` (in other tools `specone-fix`; without a Skill tool, read that skill file and follow it) with the finding as the bug: `file:line`, summary, CWE, secrets masked, and the rules "test locally only, never contact a running system; change only what this finding needs; report a related problem as a new finding"; skip the fix flow's Finish; fix findings with the same owning spec in one fix-flow run on that spec, one AC each; after each finding show `F<n>: <status>` and the picked IDs left, and after an approval reply go on with the next one; a "stop" at a finding ends only that finding; a test checks this text in both copies

### SECURE-VIA-SPEC-AC02: Untested fixes and upgrades stay on the audit branch

- **Given** the same skill
- **When** the code findings are done
- **Then** the skill tells the agent to switch to the start branch, make `fix/secure-<YYYYMMDD>` (only when at least one picked item is an untested fix or an upgrade; the Finish names that branch only then) and there fix each picked finding that no local test can reproduce and that changes no behavior (deploy, CI, server config, docs) directly, marked `Untested: <reason>`, then the picked dependency upgrades as before, then run the full test suite on that branch; and never to pick a choice that is the owner's: an unanswered choice leaves that item `Not fixed: waiting for your choice`; a test checks this text in both copies

### SECURE-VIA-SPEC-AC03: The report names the proof

- **Given** the same skill
- **When** the report is built, also when the run stops before every picked item is done
- **Then** a code finding fixed through the fix flow has a `fix` text that starts with `Fixed by <SPEC-ID>-ACnn`, an unfinished one `Not fixed: <reason>` (with its spec ID when it has one), an untested one `Untested: <reason>`; the summary and the Finish name each spec branch and the `fix/secure-<YYYYMMDD>` branch; a test checks this text in both copies

## Constraints and non-goals

- Amends SKILL-SECURE-AC01 (the audit "creates no spec": a picked code finding may now create or reopen a spec through the fix flow; the audit itself still needs no spec ID) and SKILL-SECURE-AC05 (a direct test-and-fix for code findings); SKILL-SECURE gets a History line. Its scan, pick, waiver, dependency and report rules stay.
- Owner decisions 2026-12-22: untestable findings are fixed directly and marked untested; a "stop" ends only that finding; the audit never picks an owner's choice.
- The fix flow commits on its own spec branch (`fix/<id-lower>`); nothing is pushed. Approving stays the owner's act (HUMAN-ONLY), one command per reply (SIMPLE-NEXT-AC02).
- No saved state: the picked list lives in the session; when the run stops, the report says what is not fixed.
- No CLI change and no new dependency; the SARIF format is unchanged (only the `fix` text says more).

## Glossary

- **Code finding**: a problem the security reviewer found in the project's own code (F1, F2, ...).
- **Advisory**: a known vulnerability in a dependency version, from `specone audit` (OSV).
- **Fix flow**: the steps of `/specone:fix`: owning spec, AC, approval, red, fix, green, review, verify, done.
- **Start branch**: the branch checked out when the audit began.
- **Spec branch**: the branch the fix flow makes for a spec, `fix/<id-lower>`.

## Open questions

<!-- "- [ ] question" while open, "- [x] question: answer" once resolved.
     A spec cannot be approved while questions are open. -->

## History

- 2026-12-21: Created.
- 2026-12-22: Spec review: owner chose direct untested fixes for untestable findings, stop ends one finding, never pick an owner's choice.
- 2026-12-22: SECURE-VIA-SPEC-AC02 amended: verify spec sync: the AC now names behavior the code already has (owner, v0.31)
- 2026-12-22: Done (full lane); change note changes/2026-12-22-secure-via-spec.md.
- 2026-12-25: Amended by NEXT-SUGGEST-AC02: SECURE-VIA-SPEC-AC03: the last step after fixes is a commit command; the advice and the spec branches go above it. AC text unchanged.
