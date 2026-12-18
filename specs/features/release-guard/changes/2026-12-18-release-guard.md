# Change note: Parallel release checks (RELEASE-GUARD)

- Type: feature
- Date: 2026-12-18
- Spec: `specs/features/release-guard/spec.md`
- Commit range: 58b327a9..68f9d4ff

## What changed

After checking the tag against main and the package version, the release
workflow runs `make check` and `make mass PY=python` independently on the
same commit. Only the publish job has write access. Both checks must pass
before it builds and pushes dist and creates the GitHub Release.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| RELEASE-GUARD-AC02 | changed | `plugin/cli/tests/test_dist.py` |

## Decisions made during the work

Use GitHub Actions job dependencies and the event SHA. No new dependencies or waivers.

## Follow-ups

Compare elapsed time on the next release with the sequential v0.26.1 run.
