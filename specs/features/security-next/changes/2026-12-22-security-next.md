# Change note: Security results end with how to fix them (SECURITY-NEXT)

- Type: feature
- Date: 2026-12-22
- Spec: `specs/features/security-next/spec.md`
- Commit range: ed168da3c32ddb10376c7846316854f0225dcba8..HEAD

## What changed

- `/specone:security` ends its summary with every open item, most severe
  first, each with one fix command: a code finding as
  `/specone:fix <summary> (<file>:<line>)`, an advisory with a fixed version
  as `/specone:fix upgrade <package> to <version> (<advisory ID>)`, and an
  advisory without one as "no fixed version yet: watch <advisory ID>". The
  last line is one `Next:` with the most severe fix command; with no open
  item the next step stays as before (the push and PR question after fixes,
  else `specone next`).
- `specone audit` (text output) with advisories ends with
  `next: <security command> fixes them with tests, or <fix command> for one`,
  or `next: <security command> reviews them; no fixed version yet` when no
  advisory has a fixed version. Skills are named the way `specone next` names
  them for this project. `--json` gains `next` (that text, or null with no
  advisory).
- `specone audit --issue` adds a "How to fix" section after the table: run
  `/specone:security` (or the skill `specone-security` in other tools), or
  one fix command per advisory with a fixed version.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| SECURITY-NEXT-AC01 | new | `plugin/cli/tests/test_security_next.py` |
| SECURITY-NEXT-AC02 | new | `plugin/cli/tests/test_security_next.py` |
| SECURITY-NEXT-AC03 | new | `plugin/cli/tests/test_security_next.py` |

## Decisions made during the work

- AC02 amended by the owner during implementation: with advisories but no
  fixed version, the `next:` line still names the security command (instead
  of no line).
- AC01 amended at verify by the owner (spec sync, v0.31): the AC now names
  behavior the code already has, including the no-open-item case (the push
  and PR question after fixes) and open items with no fix command.
- No waived review findings, no forced state moves, no new dependency.

## Follow-ups

- None.
