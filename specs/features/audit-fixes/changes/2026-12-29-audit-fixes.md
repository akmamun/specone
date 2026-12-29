# Change note: Fix the small-fix check, raised waived findings, unmasked code and the launcher (AUDIT-FIXES)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/audit-fixes/spec.md`
- Commit range: a156a05a..HEAD (merge base with main; the branch also holds other v0.34 work)
- Review: 7 findings; by severity: blocker 0, major 1, minor 4, nit 2; by lens: security 4, spec-compliance 2, task 1; open 2, fixed 5, waived 0.

## What changed

- AUDIT-FIXES-AC01: `specone findings fixcheck` accepts the red run that `specone testrun` makes for the spec itself (`test_spec`, or `test` narrowed to the spec's test files). An uncommitted change to `.specone/config.toml` or `spec.md` still fails the check.
- AUDIT-FIXES-AC02: the size check of a small fix leaves out the uncommitted `review.sarif` in the spec's own folder.
- AUDIT-FIXES-AC03: when a review reports a waived finding again with a higher severity, a new open finding appears and the waived one stays as it was.
- AUDIT-FIXES-AC04: more secret values in code are masked, in the CLI and in the review Action: names with a type, Go `:=`, `os.environ["API_KEY"] = ...`, `os.getenv` defaults, `=>` and escaped JSON.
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
- AC04 stays as the owner approved it. These forms are not masked and are listed under Known gaps in `docs/security.md`: a default in `os.environ.get(...)`, Go `const <name> string =`, and a type written `str|None` with no spaces.
- `docs/security.md` and `docs/cli-json.md` were corrected after review (F5, F6).
- Waivers: none. Forced moves: none.

## Follow-ups

- F4 (minor) stays open: in `log("token:", user, password="<value>")` the older mask pattern takes the closing quote after `token:` as the start of a value, so the password stays readable. It was so before this change. It is listed under Known gaps in `docs/security.md`.
- F7 (minor) is recorded as open: the changelog did not name this spec yet. The commit right after the done commit adds the 0.34.0 lines, because the done commit leaves `CHANGELOG.md` out.
