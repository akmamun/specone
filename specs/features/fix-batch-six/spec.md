---
id: FIX-BATCH-SIX
title: Fix the small CLI and skill bugs from the 2026-12-28 review
status: active
owner: TanmoyShome
app: cli
code: [plugin/skills/spec/SKILL.md, plugin/skills/fix/SKILL.md, plugin/cli/src/specone/templates/skills/specone-spec/SKILL.md, plugin/cli/src/specone/templates/skills/specone-fix/SKILL.md, plugin/cli/src/specone/workflow.py, plugin/cli/src/specone/audit.py, plugin/cli/src/specone/state.py]
tests: [plugin/cli/tests/test_fix_batch_six.py]
depends_on: [SKILL-SPEC, SKILL-FIX, CLI-WORKFLOW, WAIVER-STORE]
last_reviewed: 2026-12-28
---

# Fix the small CLI and skill bugs from the 2026-12-28 review

## Purpose

The 2026-12-28 code review found four small bugs. The `spec` and `fix`
skills have front matter that is not valid YAML, so Claude Code loads them
with no description and cannot pick them on its own. `specone new` can
leave an empty spec folder after a failed write, and then refuses that ID
for good. `specone audit waive` can lose a waiver when two run at once.
And writing a state file briefly sets the process umask to 0, so another
thread can create a file anyone can write.

## Users and scenarios

- A user who types a feature idea gets the `spec` skill picked for them.
- A user whose `specone new` failed can run it again.
- Two people waiving audit findings at the same time keep both waivers.

## Requirements

- When a skill or agent file is read, the system shall give it front
  matter that is valid YAML.
- When `specone new` fails, the system shall remove the folder it made.
- When `specone audit waive` runs, the system shall hold the waiver lock
  from the read to the write.
- When a file is written, the system shall not change the process umask.

## Acceptance criteria

### FIX-BATCH-SIX-AC01: Skill and agent front matter is valid YAML

- **Given** every `SKILL.md` and agent file under `plugin/` and
  `plugin/cli/src/specone/templates/`
- **When** its front matter is read
- **Then** no plain (unquoted) value holds `: ` or ` #`, so YAML reads it
  as one string
- **And** the `spec` and `fix` descriptions read the same as before

### FIX-BATCH-SIX-AC02: A failed `specone new` leaves no folder

- **Given** a project and a new spec ID
- **When** `specone new` fails while writing `spec.md` or `state.json`
- **Then** the spec folder it made is removed, even when `spec.md` was
  never written
- **And** a second `specone new` with the same ID works

### FIX-BATCH-SIX-AC03: Two waives at once keep both waivers

- **Given** a project with two audit findings
- **When** two `specone audit waive` runs for different findings overlap
- **Then** the waiver file has both waivers
- **And** the read and the write happen under the waiver file's lock
- **And** when `.specone` or `.specone/state` is a symlink to a folder
  outside the project, the waive stops with an error and writes no file

### FIX-BATCH-SIX-AC04: Writing a file never sets the umask to 0

- **Given** `write_text_atomic`
- **When** it writes a file
- **Then** it does not call `os.umask`, and the file has the same mode as
  before (`0o666` without the umask bits)

## Constraints and non-goals

- No new dependency. No YAML library: the AC01 test checks the rule
  above on the raw text.
- AC04 reads the umask once, when the module loads, before any thread
  starts.

## Open questions

## History

- 2026-12-28: Created from the 2026-12-28 code review.
- 2026-12-28: FIX-BATCH-SIX-AC03 amended: AC03: the waive refuses and writes nothing when the lock would land outside the project (review finding waiver-lock-outside-root; spec sync). Owner's choice, 2026-12-28.
- 2026-12-28: Done (full lane); change note changes/2026-12-28-fix-batch-six.md.
