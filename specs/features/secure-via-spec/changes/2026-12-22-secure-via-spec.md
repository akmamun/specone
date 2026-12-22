# Change note: Security audit fixes go through the spec flow (SECURE-VIA-SPEC)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/secure-via-spec/spec.md`
- Commit range: ed168da3..HEAD

## What changed

`/specone:security` no longer fixes picked code findings straight on an
uncommitted `fix/secure-<date>` branch. Before the first fix the tree must
be clean (it asks to commit or stash) and the start branch is recorded.
Each picked code finding that a local test can reproduce, or that changes
behavior, now goes through the `/specone:fix` flow: its own AC, the owner's
approval, red, fix, green, review, verify and done, on that spec's own
branch. Findings with the same owning spec share one fix-flow run, one AC
each. After each finding the audit shows `F<n>: <status>` and the picked
IDs left; a "stop" ends only that finding.

A finding no local test can reproduce and that changes no behavior (deploy,
CI, server config, docs) is fixed directly on `fix/secure-<YYYYMMDD>` and
marked `Untested: <reason>`, followed by the picked dependency upgrades and
the full test suite. That branch is made only when such an item was picked.
The audit never picks a choice that is the owner's: an unanswered one stays
`Not fixed: waiting for your choice`.

The report names the proof: `Fixed by <SPEC-ID>-ACnn`, `Not fixed:
<reason>` (with its spec ID when it has one) or `Untested: <reason>`, also
when the run stops early. The summary and the Finish name each spec branch
and the `fix/secure-<YYYYMMDD>` branch. Skill text only: no CLI change, no
new dependency, SARIF format unchanged.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURE-VIA-SPEC-AC01 | new | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_review16.py`, `plugin/cli/tests/test_skill_secure.py` |
| SECURE-VIA-SPEC-AC02 | new | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_secure.py` |
| SECURE-VIA-SPEC-AC03 | new | `plugin/cli/tests/test_secure_via_spec.py`, `plugin/cli/tests/test_skill_secure.py` |

## Decisions made during the work

- Amends SKILL-SECURE-AC01 (the audit may now create or reopen a spec
  through the fix flow) and SKILL-SECURE-AC05 (no direct test-and-fix for
  code findings); SKILL-SECURE got a History line.
- Owner, spec review 2026-12-21/22: untestable findings are fixed directly
  and marked untested; a "stop" ends only that finding; the audit never
  picks an owner's choice; no saved state across sessions.
- Owner, 2026-12-22 (verify spec sync): SECURE-VIA-SPEC-AC02 was amended
  to name the behavior the code already had (the audit branch is made only
  when an untested fix or upgrade was picked) and approved again; no
  behavior change.
- No review findings were waived and no move was forced.

## Follow-ups

- None.
