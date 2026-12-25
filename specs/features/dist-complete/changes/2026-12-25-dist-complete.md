# Change note: Both install units carry the license, and dist READMEs keep their links (DIST-COMPLETE)

- Type: feature
- Date: 2026-12-25
- Spec: `specs/features/dist-complete/spec.md`
- Commit range: 3eca73295cf4..HEAD
- Review: 1 finding; by severity: blocker 0, major 0, minor 1, nit 0; by lens: spec-compliance 1; open 0, fixed 1, waived 0.

## What changed

- `plugin/LICENSE` and `plugin/cli/LICENSE` hold the same MIT text as the root `LICENSE`, so the Claude Code plugin cache (which copies `plugin/`) and the uv/pipx package (built from `plugin/cli/`) both carry the license. `plugin/cli/pyproject.toml` lists it in `license-files` (PEP 639), so the wheel includes it.
- `make dist` no longer strips README links to files that do not ship. In the root `README.md` and `plugin/cli/README.md`, such links become `https://github.com/visieai/specone/blob/main/<path>` links, with the anchor kept. Links to shipped files stay relative; a path outside the repository still keeps only its label.
- `plugin/cli/README.md` links `docs/contract.md` by its GitHub URL in the repository too, because uv and pipx build the package README from the source tag, not from `dist`.
- Measured with `scripts/dist.py size`: `dist` goes from 167 files / 2,100 KB to 169 files / 2,106 KB (budget 185 files / 2,250 KB). The root README on `dist` keeps all 49 relative links (46 now GitHub links, 0 stripped); `plugin/cli/README.md` has 0 dead links.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| DIST-COMPLETE-AC01 | new | plugin/cli/tests/test_dist_complete.py |
| DIST-COMPLETE-AC02 | new | plugin/cli/tests/test_dist_complete.py, plugin/cli/tests/test_dist.py, plugin/cli/tests/test_dist_size.py |

## Decisions made during the work

- Owner (2026-12-25): links point at `blob/main`, not the release tag; the `plugin/cli/README.md` link is fixed in the repository.
- Amended by DIST-COMPLETE-AC02 (History lines, no AC rewrite): DIST-SIZE-AC03 and the INSTALL-ANY-TOOL-AC04 README test.
- Review finding F1 (minor, test only) fixed: the package README link check resolves paths from `plugin/cli/`. Left implementing with `--no-behavior-change`.

## Follow-ups

- `specone map --fill` refused (`no branch feat/dist-complete`; the build ran on `build/v033-distfix`), so `code:` does not list `plugin/cli/README.md`.
