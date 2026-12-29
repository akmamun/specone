# Change note: One local release check runs the CI checks that can run before the release push (RELEASE-CHECK)

- Type: feature
- Date: 2026-12-29
- Spec: `specs/features/release-check/spec.md`
- Commit range: f825bfab..HEAD (merge base with `origin/main`; the branch also holds the other v0.34 work)
- Review: 3 findings; by severity: blocker 0, major 0, minor 0, nit 3; by lens: security 1, spec-compliance 2; open 0, fixed 3, waived 0.

## What changed

This note covers the change after the earlier note `2026-12-24-release-check.md`.

- RELEASE-CHECK-AC05: `make release-check` has a new part, `findings`. It fails while a spec of the release has an open review finding, nits included, and names the spec, the finding and its severity. Fixed and waived findings do not count.
- The part also fails when a `review.sarif` or `state.json` it needs is missing or broken, and when a waived finding has no name or reason.
- CONTRIBUTING.md says that before a release every finding is fixed, or waived by the owner.
- Amended by DIST-SIZE-AC06, AC text unchanged: the part `dist-test` runs after `dist-size` and before `changelog`.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-CHECK-AC01 | unchanged | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC02 | unchanged | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC03 | unchanged | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC04 | unchanged | `plugin/cli/tests/test_release_check.py` |
| RELEASE-CHECK-AC05 | new | `plugin/cli/tests/test_release_check.py` |

## Decisions made during the work

- Approval: akmamun approved AC05 on 2026-12-29 (10:53Z).
- The part reads the files with the CLI's own loaders, so an old `accepted` finding counts as waived, as in `specone findings`.
- Review round 1 found three nits; all are fixed. Waivers: none. Forced moves: none.
- Test runs: the red and green runs of this round are in `state.json`; verify: see `state.json` (not run when this text was written).

## Follow-ups

- Not tested: a full `make release-check` run with the new part is not recorded here. The tests use stubs for the other parts.
- Not tested: Windows. `make release-check` is a maintainer command for Linux and macOS (spec Constraints).
