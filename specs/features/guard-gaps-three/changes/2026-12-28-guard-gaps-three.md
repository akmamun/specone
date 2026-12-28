# Change note: Close the code-name regex, git pathspec, HTTP body file and service account key gaps (GUARD-GAPS-THREE)

- Type: feature
- Date: 2026-12-28
- Spec: `specs/features/guard-gaps-three/spec.md`
- Commit range: 9e2f1b7d..HEAD (full lane)
- Review: 12 findings; by severity: blocker 0, major 5, minor 5, nit 2; by lens: security 5, spec-compliance 5, task 2; open 2, fixed 10, waived 0.

## What changed

The PreToolUse guard has four gaps closed:

- A Bash code search such as `grep -rn 'process.env\.' src` or `rg 'import.meta.env\.' src` is allowed again. It stays refused when a file of that name exists, a `[secrets] files` entry names it, the letter case differs, the call changes folder, or the name is not a code name. PowerShell is unchanged.
- A rollback from a revision is refused with the proof-file reason when a path starts with `:` (git pathspec magic, such as `':/'` or `':(top)specs'`), or when `--icase-pathspecs` or `GIT_ICASE_PATHSPECS` is set before `git`, also after `env` or `sudo`. Dropping local changes with no revision stays allowed.
- A pull request approval that curl or wget sends from a body file (`curl -d @review.json`, `wget --post-file review.json`) is refused. The guard reads a body file inside the project, at most 1 MB in total per hook call, also across `bash -c` strings. When the call's own text holds the approval, it is refused too. A call over 64,000 characters with a body file is refused unread.
- `service-account*.json` and `*-service-account*.json` are secret files (55 patterns, 108 init deny rules), in every copy of the list.

`docs/security.md` no longer lists pathspec magic or curl body files as gaps.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| GUARD-GAPS-THREE-AC01: A code name with an escaped dot is not a secret file | new | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC02: A rollback path with pathspec magic is refused | new | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC03: The docs no longer list pathspec magic as a gap | new | plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC04: An approval body read from a file is checked | new | plugin/cli/tests/test_docs_plain.py, plugin/cli/tests/test_guard_gaps_three.py |
| GUARD-GAPS-THREE-AC05: Service account key files are secret files | new | plugin/cli/tests/test_guard_gaps_three.py, plugin/cli/tests/test_secret_mask.py, plugin/cli/tests/test_security_harden_secrets.py |

## Decisions made during the work

- The two new secret patterns pushed the five route skills 195 bytes over the SKILL-TRIM-AC01 limit. The build stopped and asked. The owner chose option (a) on 2026-12-28: move route-skill text into the on-demand part files, with its meaning kept and a pointer left. The review skill's "Unneeded code" and "Second pass" text moved to `findings.md`. The done skill's map-fill rule moved to `change-note-rules.md`. The route is now 53,380 bytes against a 53,531-byte limit.
- AC04's pinned doc sentence is 82 words. It is added to DOCS-PLAIN-AC04's `PINNED` list with its AC ID, as DOCS-PLAIN allows for text an approved AC pins.
- Spec sync found that the AC01 exemption also applied to PowerShell. The spec's Constraints say PowerShell stays refused, so the code was changed to match (Bash only).
- To make AC01's fail-closed `[secrets] files` rule work at the project root, a `[secrets] files` entry is now detected with an exact `!` match (`_entry_names`).
- One bounded file reader (`_read_project_file`) now serves both the patch-file check (GUARD-SELF-AC03) and the body-file check. It opens without blocking, checks for a regular file on the open handle and uses binary mode on Windows.
- Review fixes: F1 (`GIT_ICASE_PATHSPECS` after `env`/`sudo`), F2 (each body file scanned once per call), F3 (one 1 MB budget across nested shells), F4 (shared reader), F5 (test for a word-named file), F6 (long calls with a body file fail closed), F8, F9, F11 and F12 (reader robustness).
- Open, minor: F7 (an earlier `export GIT_ICASE_PATHSPECS=1` in the same call is not seen; AC02 names only the assignment before `git`), F10 (the long-call refusal is not described by AC04's text).
- Amended ACs (History lines, no AC text change): GUARD-SHELL-AC04, GUARD-SHELL-AC06, GUARD-SELF-AC03, SECRET-MASK-AC03, SECURITY-HARDEN-AC03, SECURITY-HARDEN-AC04, SECRET-LIST-AC01, SECRET-LIST-AC07, SECRET-LIST-AC09, SECRET-LIST-MORE-AC01 and CLI-PROJECT-AC03.
- No waivers, no forced moves, no new dependency.

## Follow-ups

- F7 and F10 (minor): a spec change could name `export GIT_ICASE_PATHSPECS` and the long-call refusal; owner's choice.
- SECRET-RULE-ONE (built in parallel) generates the secret block; merge it with this branch's hand-edited copies.
