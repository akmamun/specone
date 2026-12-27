# Design: The owner-step hint says no space before the ! (BANG-SPACE)

## Host plan

None.

## Approach

Add the sentence "Put no space before the `!`." to the OWNER-INPUT-AC01 hint
line in the two plugin skill files and regenerate their portable copies with
`make skills`. Add one sentence to the troubleshooting section "My approve
command went to the chat". The OWNER-INPUT-AC01 test's expected line changes
with it; a BANG-SPACE test checks each file and the docs sentence by meaning.
No route `SKILL.md` changes, so SKILL-TRIM stays within its limit.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/skills/spec/questions.md | Hint line gains the sentence | AC01 |
| plugin/skills/status/SKILL.md | Hint line gains the sentence | AC01 |
| plugin/cli/src/specone/templates/skills/ | Regenerated portable copies | AC01 |
| docs/troubleshooting.md | Name the leading space | AC02 |
| specs/features/owner-input/spec.md | `Amended by BANG-SPACE` History line | AC01 AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (unittest, re) | 3.11+ | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for the hint line in every copy and the troubleshooting sentence (covers: BANG-SPACE-AC01, BANG-SPACE-AC02)
- [x] 1.2 Add the sentence to both skill files and regenerate the copies (covers: BANG-SPACE-AC01; reuse: OWNER-INPUT-AC01 hint line (plugin/skills/spec/questions.md:35))
- [x] 1.3 Name the leading space in troubleshooting (covers: BANG-SPACE-AC02; reuse: section (docs/troubleshooting.md:90))
