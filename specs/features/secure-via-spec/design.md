# Design: Security audit fixes go through the spec flow (SECURE-VIA-SPEC)

## Host plan

None.

## Approach

Skill text only. Step 6 of `plugin/skills/security/SKILL.md` loses its
direct test-and-fix text for code findings: it now asks for a clean tree,
records the start branch and hands each picked testable code finding to the
`specone:fix` flow (findings with one owning spec share one run, one AC
each). After the code findings it makes `fix/secure-<YYYYMMDD>` from the
start branch for untested direct fixes and the dependency upgrades (as
before). Steps 7-9 and Finish name the proof (`Fixed by <SPEC-ID>-ACnn`,
`Not fixed: <reason>`, `Untested: <reason>`) and every branch. The portable
copy is regenerated with `make skills` (`scripts/dist.py skills`). Old
SKILL-SECURE text tests for the amended AC01/AC05 sentences are updated to
the new wording. Rejected: a CLI change (the spec forbids one).

Risks: skill size. Replaced text is removed so the file does not grow much.

## Files to change

| File | Change | ACs |
|---|---|---|
| `plugin/skills/security/SKILL.md` | Steps 6-9 and Finish | SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03 |
| `plugin/cli/src/specone/templates/skills/specone-security/SKILL.md` | Regenerated copy (`make skills`) | SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03 |
| `plugin/cli/tests/test_secure_via_spec.py` | New tests | SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03 |
| `plugin/cli/tests/test_skill_secure.py` | Needles for the amended sentences | SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03 |
| `plugin/cli/tests/test_skill_review16.py` | Stash needle: no fix while the tree is not clean | SECURE-VIA-SPEC-AC01 |
| `specs/features/skill-secure/spec.md` | History line | SECURE-VIA-SPEC-AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| `unittest`, `re`, `pathlib` | Python 3.11+ stdlib | existing tests |

## New dependencies

None.

## Tasks

- [x] 1 Tests that read the new text in both copies, whitespace normalized (covers: SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03; reuse: `skill_texts` (plugin/cli/tests/test_human_next_step.py:23))
- [x] 2 Security skill steps 6-9 and Finish, portable copy regenerated, SKILL-SECURE History line (covers: SECURE-VIA-SPEC-AC01, SECURE-VIA-SPEC-AC02, SECURE-VIA-SPEC-AC03; reuse: `write_skills` (scripts/dist.py:575))
