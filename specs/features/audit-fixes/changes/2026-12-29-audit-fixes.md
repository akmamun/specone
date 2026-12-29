# Change note: Fix the small-fix check, raised waived findings, unmasked code and the launcher (AUDIT-FIXES)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/audit-fixes/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 17 findings; by severity: blocker 0, major 6, minor 7, nit 4; by lens: security 8, spec-compliance 8, task 1; open 0, fixed 15, waived 2. Waived: false-positive 0, accepted-risk 2, wont-fix 0.

## What changed

- AUDIT-FIXES-AC01: `specone findings fixcheck` accepts the red run that `specone testrun` makes for the spec itself (`test_spec`, or `test` narrowed to the spec's test files). An uncommitted change to `.specone/config.toml` or `spec.md` still fails the check.
- AUDIT-FIXES-AC02: the size check of a small fix leaves out the uncommitted `review.sarif` in the spec's own folder.
- AUDIT-FIXES-AC03: when a review reports a waived finding again with a higher severity, a new open finding appears and the waived one stays as it was.
- AUDIT-FIXES-AC04: more secret values in code are masked, in the CLI and in the review Action: names with a type, Go `:=`, `os.environ["API_KEY"] = ...`, `os.getenv` defaults, `=>`, escaped JSON, the default in `os.environ.get(...)`, Go `const` with a type and a type such as `str|None`.
- AUDIT-FIXES-AC05: a file such as `re.py` next to the project launcher no longer breaks it. `specone init` updates an older unchanged launcher.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| AUDIT-FIXES-AC01 | new | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC02 | new | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC03 | new | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC04 | new | `plugin/cli/tests/test_audit_fixes.py` |
| AUDIT-FIXES-AC05 | new | `plugin/cli/tests/test_audit_fixes.py`, `plugin/cli/tests/fixtures/launchers/cf73bfd8.tmpl` |

## Decisions made during the work

- The first version of the wider mask could leave the next secret on the line readable (F2 major, F3 minor). The old pattern runs first again and the wide one last; a test covers it.
- AC04 was amended on 2026-12-29 with the owner's approval: a default in `os.environ.get(...)`, Go `const <name> string =` and a type written `str|None` are masked too.
- `docs/security.md` and `docs/cli-json.md` were corrected after review (F5, F6).
- Approvals: akmamun approved the spec on 2026-12-29, and the amended AC04 on the same day (10:24Z).
- The review of the amended AC04 took three rounds (F8 to F17). The masks are now tracked by position, so no value stays partly readable after another mask.
- Test runs: the red and green runs are in `state.json`; the verify of 07:16Z is from before the amendment; verify: see `state.json` (not run when this text was written).
- Waivers: F16 (nit) and F17 (minor), by the owner as accepted risk: rare code forms. Forced moves: none.

## Follow-ups

- F4 (minor) is fixed: in `log("token:", user, password="<value>")` the password is masked.
- F7 (minor) is fixed: `CHANGELOG.md` names this spec.
- Not tested: Windows and a real run of the review Action on GitHub. No such run is recorded for this change.
