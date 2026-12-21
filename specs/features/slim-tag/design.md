# Design: Slim pinned install tag (SLIM-TAG)

## Host plan

None.

## Approach

- AC01: the tag logic lives in a new script `scripts/slim_tag.sh <tag> <sha>` so a test can run it against a real local git remote. It checks the remote with `git ls-remote --exit-code --tags origin refs/tags/dist-<tag>` (0 found, 2 absent, anything else fails). Absent: `git tag -a dist-<tag> dist` with the message lines `Source-Tag: <tag>` and `Source-Commit: <sha>`, tagger `github-actions[bot]` (GIT_COMMITTER_NAME/EMAIL set in the script), then `git push --atomic origin refs/heads/dist:refs/heads/dist refs/tags/dist-<tag>:refs/tags/dist-<tag>` (no `--force`, no `+`). Found: fetch it and compare its `Source-Commit:` line; same sha exits 0 without a push, another sha exits 1 with an `::error::` line naming the tag. The release workflow's "Push the dist branch" step calls it with the auth header passed by `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_0`/`GIT_CONFIG_VALUE_0` env (never written to .git/config) and `SHA: ${{ github.sha }}`; the separate `git push origin dist` goes.
- AC02: pinned plugin refs in README.md, docs/install.md, docs/contract.md, docs/troubleshooting.md become `#dist-v0.30.0`; contract.md says the tag holds what `dist` holds.
- AC03: `scripts/release.py:119` already replaces `v<old>` inside `dist-v<old>`; only a test.
- AC04: CONTRIBUTING.md release section: the workflow pushes `dist-vX.Y.Z`, docs pin it, the ruleset can cover `dist-v*`; the "name a release tag" line mentions `#dist-vX.Y.Z`.

Rejected: putting the logic in `scripts/dist.py` (spec constraint: no change); moving `vX.Y.Z` onto the dist commit (RELEASE-GUARD needs tags on main); moving `plugin/cli/tests` out of `plugin/` (130+ spec paths change).

## Files to change

| File | Change | ACs |
|---|---|---|
| scripts/slim_tag.sh | New: tag the dist commit, atomic push, idempotent re-run | SLIM-TAG-AC01 |
| .github/workflows/release.yml | Push step calls slim_tag.sh | SLIM-TAG-AC01 |
| README.md | pinned plugin refs | SLIM-TAG-AC02 |
| docs/install.md | pinned plugin refs | SLIM-TAG-AC02 |
| docs/contract.md | pinned ref and what the slim tag holds | SLIM-TAG-AC02 |
| docs/troubleshooting.md | pinned ref | SLIM-TAG-AC02 |
| CONTRIBUTING.md | release section names the slim tag | SLIM-TAG-AC04 |
| plugin/cli/tests/test_dist.py | INSTALL-ANY-TOOL-AC04 and RELEASE-GUARD-AC02 tests read the dist push in slim_tag.sh | SLIM-TAG-AC01 |
| specs/features/install-any-tool/spec.md | History line | SLIM-TAG-AC01 |
| specs/features/release-guard/spec.md | History line | SLIM-TAG-AC01 |
| plugin/cli/tests/test_slim_tag.py | New: AC tests | SLIM-TAG-AC01, SLIM-TAG-AC02, SLIM-TAG-AC03, SLIM-TAG-AC04 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| git `push --atomic`, `ls-remote --exit-code`, `tag -a` | git >= 2.4 | git docs; CI runners ship git 2.4x |
| bash | runner default | ubuntu-latest publish job |

## New dependencies

None.

## Tasks

### 1. Failing tests (plugin/cli/tests/test_slim_tag.py)

- [x] 1.1 Write failing tests for AC01: run scripts/slim_tag.sh in a temp clone with a bare `origin`: fresh run pushes `dist` and an annotated `dist-<tag>` (tagger github-actions[bot], message names tag and sha); re-run with the same sha exits 0 and changes nothing; an existing tag for another sha exits 1, names the tag, and leaves remote `dist` unchanged; release.yml calls the script with `github.sha`, has no `--force` push, and `v*` does not match `dist-v0.30.0` (covers: SLIM-TAG-AC01; new pattern: real bare-remote fixture)
- [x] 1.2 Write failing tests for AC02, AC03, AC04: doc plugin refs are `dist` or `dist-v<__version__>` and no `#v<version>`; contract.md names the slim tag's content; release.py moves `#dist-v<old>` to `#dist-v<new>`; CONTRIBUTING.md names `dist-vX.Y.Z`, the docs pin and `dist-v*` ruleset (covers: SLIM-TAG-AC02, SLIM-TAG-AC03, SLIM-TAG-AC04; reuse: MakeReleaseTest fixture (plugin/cli/tests/test_make_release.py:59))

### 2. Code

- [x] 2.1 Add scripts/slim_tag.sh and call it from release.yml (covers: SLIM-TAG-AC01; new pattern: release shell script)
- [x] 2.2 Docs pins and CONTRIBUTING.md (covers: SLIM-TAG-AC02, SLIM-TAG-AC04; reuse: release tag docs (CONTRIBUTING.md:126))
