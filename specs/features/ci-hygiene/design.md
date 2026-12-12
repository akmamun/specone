# Design: CI hygiene: docs-only PRs, evals lint, one version everywhere (CI-HYGIENE)

## Host plan

None.

## Approach

`scripts/ci_changes.py` (standard library only) holds `code_changed(paths)`
(the AC01 rule) and `paths_from_name_status(text)` (keeps both paths of a
rename or copy, and deleted paths). Its `main` reads EVENT, BASE and HEAD
from the environment, runs `git diff --name-status BASE...HEAD` and writes
`code=...` to `$GITHUB_OUTPUT`. Any event other than pull_request, or any
git error, gives `code=true` (AC03). In ci.yml a new `changes` job (ubuntu,
timeout-minutes, fetch-depth 0) runs the script. `os-tests` gets
`needs: changes` and a step-level `if:` on every step after checkout. The
job always runs, so its required check names still report. `check` and
`mass` do not change. Makefile: lint and format also run on evals/ through
a RUFF_EVALS variable, as RUFF_SCRIPTS does for scripts/:
`--config plugin/cli/pyproject.toml --select E,F --extend-exclude evals/seeds,evals/mass/fixtures evals`.
The two example workflows replace `TODO(owner)` with a plain comment that
says to replace RELEASE_SHA.

Rejected: dorny/paths-filter or the `paths-ignore` trigger (a new Action;
skipping the trigger also stops the required check from reporting). A
job-level `if:` (a skipped matrix job does not report its check names).
Applying the full CLI rule set to evals/ (the spec puts it out of scope).

Amended spec: CLI-WINDOWS gets a History line only (AC text unchanged), as
the project did for earlier amendments (PROOF-INPUTS, HARDENING).

Risk: the current evals/ code may fail E/F rules or format; task 2.3 fixes
those. DOC_FILES may hold old tags; task 3.2 fixes them.

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/ci_changes.py | New: path rule, name-status parse, main | CI-HYGIENE-AC01, CI-HYGIENE-AC03 |
| .github/workflows/ci.yml | New `changes` job; os-tests needs plus step `if:` | CI-HYGIENE-AC02, CI-HYGIENE-AC03 |
| Makefile | RUFF_EVALS in lint and format | CI-HYGIENE-AC04 |
| evals/**/*.py (not seeds, not mass/fixtures) | Lint and format fixes only | CI-HYGIENE-AC04 |
| review/examples/specone-review.yml | TODO(owner) becomes a replace-RELEASE_SHA comment | CI-HYGIENE-AC06 |
| review/examples/specone-review-publish.yml | TODO(owner) becomes a replace-RELEASE_SHA comment | CI-HYGIENE-AC06 |
| specs/features/fork-security/design.md | Drop the TODO(owner) note | CI-HYGIENE-AC06 |
| README.md, CONTRIBUTING.md, docs/install.md, docs/contract.md, docs/troubleshooting.md, plugin/cli/README.md, review/README.md | Fix stale tags only if the test finds any | CI-HYGIENE-AC05 |
| specs/features/cli-windows/spec.md | History line naming the CI-HYGIENE change to AC03 | CI-HYGIENE-AC02 |
| plugin/cli/tests/test_ci_hygiene.py | New: tests for every AC | CI-HYGIENE-AC01, CI-HYGIENE-AC02, CI-HYGIENE-AC03, CI-HYGIENE-AC04, CI-HYGIENE-AC05, CI-HYGIENE-AC06 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib (subprocess, re, os, importlib.util) | >=3.11 | stack.md |
| ruff check/format: --config, --select, --extend-exclude | 0.17.6 | requirements-dev.txt:10; --config used at Makefile:26; task 2.3 confirms the other two flags |
| GitHub Actions: needs.<job>.outputs, step if:, $GITHUB_OUTPUT | n/a (hosted) | code in .github/workflows/ci.yml |

## New dependencies

None.

## Tasks

Phase 1: docs-only detection (AC01-AC03)
- [x] 1.1 Write failing tests for the path rule, name-status parsing (rename, copy, delete), main with a non-PR event, and main with unreadable SHAs (covers: CI-HYGIENE-AC01, CI-HYGIENE-AC03)
- [x] 1.2 Add scripts/ci_changes.py (covers: CI-HYGIENE-AC01, CI-HYGIENE-AC03; new pattern: no CI path filter exists yet; stdlib only, argv-list subprocess, fails to code=true)
- [x] 1.3 Write failing ci.yml tests: changes job (ubuntu, timeout-minutes, outputs code, runs the script with fetch-depth 0); os-tests has needs and no job-level if, every step after checkout has the if, matrix and name unchanged; check and mass do not read needs.changes (covers: CI-HYGIENE-AC02, CI-HYGIENE-AC03; reuse: job_block and steps (plugin/cli/tests/test_ci_tool_check.py:17, :37))
- [ ] 1.4 Edit ci.yml; add a History line to CLI-WINDOWS naming the AC03 change (covers: CI-HYGIENE-AC02, CI-HYGIENE-AC03; reuse: existing pinned checkout and setup-python steps in ci.yml)

Phase 2: evals lint (AC04)
- [x] 2.1 Write failing tests: Makefile lint and format each run RUFF_EVALS with --select E,F, the CLI config and both exclusions (covers: CI-HYGIENE-AC04)
- [ ] 2.2 Add RUFF_EVALS to Makefile lint and format (covers: CI-HYGIENE-AC04; reuse: RUFF_SCRIPTS (Makefile:26))
- [ ] 2.3 Run make format and make lint; fix the remaining E/F errors in evals/ until both exit 0 (covers: CI-HYGIENE-AC04; new pattern: lint-only fixes, no behavior change in evals/)

Phase 3: versions and examples (AC05, AC06)
- [x] 3.1 Write failing tests: load scripts/release.py; every VERSION_PLACES file exists and its pattern matches the CLI __version__; every [@#]?vX.Y.Z in DOC_FILES equals v<CLI version>; no TODO(owner) in review/examples, and each RELEASE_SHA line follows a replace comment (covers: CI-HYGIENE-AC05, CI-HYGIENE-AC06; reuse: load (plugin/cli/tests/test_test_fast.py:57))
- [ ] 3.2 Rewrite the example comments, drop the fork-security design TODO note, fix any stale doc tag (covers: CI-HYGIENE-AC05, CI-HYGIENE-AC06; new pattern: text edits only)
