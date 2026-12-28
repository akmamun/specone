# specone progress

A new session must be able to continue from this file alone. Read
`CLAUDE.md` (working rules), then `docs/PROJECT_BRIEF.md`,
`docs/ROADMAP.md`, [`docs/USE_CASES.md`](USE_CASES.md) and
[`docs/decisions/README.md`](decisions/README.md) as needed. Batch rules
(integration branch, worktrees, one push per batch, lean tests) and the
paid evals are in [CONTRIBUTING.md](../CONTRIBUTING.md#maintainer-workflow-batches).
Older detail: [v0.24 to v0.32](archive/PROGRESS-v024-v032.md) and the
[history up to 2026-12-11](archive/PROGRESS-history-2026-12.md).

## Current state (2026-12-27)

- **Release:** v0.33.0 (2026-12-27, PR #161, tag on `754c66cf`; `dist` and
  `dist-v0.33.0` pushed by the release workflow; `make install-check` 8 of 8).
  Earlier releases: the [CHANGELOG](../CHANGELOG.md). Exceptions to "tags are
  never moved": the two v0.28.0 re-tags ([archive](archive/PROGRESS-v024-v032.md#current-state-as-of-2026-12-22-re-tags)).
- **Phase:** the stable 0.x line (ROADMAP "Now"). One release per batch;
  no PyPI (D0049); installs only from the self-hosted marketplace. From
  v0.33.0 on, from one source, `visieai/specone#dist` (INSTALL-DIST).
- **Installs:** the user plugin scope runs v0.33.0 (from `#dist`). Pilot
  update PRs are open: backend #427, website #264 (they supersede #426 and
  #263).
- **Batch:** v0.33.0 released. Late fixes from the release checks:
  GUARD-GAPS-TWO-AC05, SECURITY-COVERAGE (bench data), DONE-LEAN-AC03, the
  DOCS-PLAIN AC05 test, WINDOWS-TESTS (three test modules on Windows, first
  seen on the release PR) and GO-FIXTURE-AC03 (a test only the merge queue's
  `make mass` runs). Release checks: `make check` and `make mass` both
  before the release push. Next batch: v0.34.0 (below), in review.

## v0.34.0 batch (started 2026-12-28)

- **Source:** the 2026-12-28 full code review (four reviewers, top claims
  reproduced). The owner said "fix it" for the proposed first batch.
- **Branch:** `v034` (from `main` at `a156a05a`), local only.
- **Specs** (approved 2026-12-28, built test first on `feat/<id>`
  branches, merged into `v034`):
  - SECRETS-HARDEN-TWO, `verifying`: JSON, Bearer and cut-off key masking
    (8 key characters or more) in the CLI and the Action; Windows
    `::$DATA` and trailing-dot paths as a second check; git
    `core.fsmonitor` off. Round 3 review clean, no open findings.
  - FIX-BATCH-SIX, `verifying`: quoted `spec`/`fix` skill descriptions;
    `specone new` cleanup; `audit waive` lock (now in `.specone/state/`);
    umask read once. Round 2 clean.
  - DEV-PORTABLE, `reviewing`: AC02 amended twice by the owner, now two
    quoted globs `node --test 'src/todos/**/*.test.js'
    'src/todos/**/*_test.js'` (D0062); AC03 gate is `publish`'s first step
    with `checks: read`, and counts only a GitHub Actions run whose suite
    is on `main`. Round 3 review: all fixed except two nits. **Owner:** F4 (`test-spec` has no space check,
    left out on purpose) and F8 (single-quoted globs do not work under
    Windows `cmd.exe`; evals run on Linux; changing it needs a proposal)
    need `specone findings waive DEV-PORTABLE F4|F8 --type ... --reason ...`.
- **Checks:** `make check` from a clean clone of `v034` (path without a
  space): 6080 tests, only `test_next_suggest_mod` AC06 fails (local
  Claude Code version, below).
- **Verify (2026-12-28):** `make check` passed in a clean clone
  (`459ff1d6`, with the VS Code extension's Claude Code 2.1.358 first on
  PATH). Spec sync found one behavior per spec that no AC described (the
  waive refusal, JSON-escaped key separators, the GitHub Actions app
  filter). The owner chose "change the spec": each AC03 is amended and all
  three specs are `spec_review`. **Next:** the owner runs `specone approve`
  for the three; then verify again (no code change) and `done`, then the
  owner's push and PR.
  This checkout's path has a space, so `make test` refuses it; run checks
  from a clone (`git clone --local --branch v034 . <path without space>`).
- **Local machine:** the `claude` on PATH (`~/.local/bin/claude`, 2.1.191;
  the VS Code extension is 2.1.358) is older than NEXT-SUGGEST needs
  (2.1.287), so `test_next_suggest_mod` AC06 fails locally only.
- **Left for later (proposals needed, frozen ACs):** the guard failing
  open when a check crashes (SECRET-GUARD-AC03); the security skill's
  deterministic work moving into `specone audit --json`; dropping the
  Action's copy of the secret rules (REVIEW-HARDEN-AC01). Also open from
  the review, not in this batch: the Action's `setup-python`
  `update-environment`, OpenAI `max_completion_tokens`, bare URLs in
  `inert`, the stale "Release steps" below, README "What's new in v0.32".

## v0.33.0 batch (released 2026-12-27)

Specs: CI-QUEUE-LINUX, CI-WINDOWS-PR, CHECK-SPEED-BACK, RELEASE-EVAL-DEBUG,
EVAL-FLAKY, INSTALL-DIST, DOCS-SITE-MORE, REMOVE-UNUSED, DIST-COMPLETE,
DIST-SIZE, SECURITY-HARDEN, AGENT-LOOP, ARCH-DOCS, NEXT-SUGGEST, E2E-FIXES,
DOCS-PLAIN, KNOWLEDGE-FRESH, SECURITY-CHECKS, SECURITY-COVERAGE, the P1 fix (SKILL-INIT-AC06), and the gap
fixes from the 2026-12-25 audit: REVIEW-SMOKE-MAC, SUBMODULE-SLIM,
SKILLS-STALE, CLI-WORKFLOW-AC10 (testrun timeout), CLI-MAP-AC06/AC07 with
MAP-FILL-BRANCH, CLEAN-RUN-AC04, AGENT-LOOP-AC04, RELEASE-EVAL-DEBUG-AC02
and REMOVE-UNUSED-AC06. The CHANGELOG `[Unreleased]` section lists each
user-visible change.

### Release prep (2026-12-26)

- On branch `close/rel` (from `v033`): `make release VERSION=0.33.0` bumped
  every version file and the docs that name the latest release;
  CHANGELOG `## [Unreleased]` became `## [0.33.0] - 2026-12-26` with a fresh
  empty Unreleased, and the compare links for 0.32.0 and 0.33.0 were added.
  The `### Evals` table is still empty.
- Still to do: merge the remaining `close/*` lanes and `close/rel` into
  `v033` (re-run `make release VERSION=0.33.0` if a merge brings back an
  old version; move any new `[Unreleased]` entries into `[0.33.0]`); the
  owner's paid `make release-eval` (fills the Evals table) and paid
  `make security-bench SET=more`; `make release-check`; the live checks
  below; the PR; the tag; the pilot updates.

### Done (2026-12-25)

- On `v033`: CI-QUEUE-LINUX, CI-WINDOWS-PR, CHECK-SPEED-BACK, EVAL-FLAKY,
  INSTALL-DIST, DOCS-SITE-MORE, REMOVE-UNUSED, DIST-COMPLETE, DIST-SIZE,
  SECURITY-HARDEN, AGENT-LOOP and ARCH-DOCS are `done`; the amended v0.32
  specs (CI-DOCS-FAST, CI-FAST, CI-SPEED, CLI-WINDOWS, RELEASE-EVAL,
  UPGRADE-TEST and others) were end-reviewed and verified again.
- Built on worktree branches `build/v033-*` (one builder per worktree
  under `.claude/worktrees/`), each to be merged into `v033`:
  `e2e` (E2E-FIXES), `next` (NEXT-SUGGEST), `plain` (DOCS-PLAIN), `kf`
  (KNOWLEDGE-FRESH), `p1` (SKILL-INIT-AC06), `fix-map` (CLI-MAP,
  MAP-FILL-BRANCH), `fix-timeout` (CLI-WORKFLOW-AC10), `fix-minors`
  (AGENT-LOOP, RELEASE-EVAL-DEBUG, REMOVE-UNUSED minors), `small`
  (SKILLS-STALE, CLEAN-RUN-AC04, UPDATE-NOTICE), `ideas` (REVIEW-SMOKE-MAC,
  SUBMODULE-SLIM, SMOKE-DOCS, DIST-SIZE), `close` (closing the amended CI
  specs and CLI-WINDOWS), `iat` (INSTALL-ANY-TOOL), `release` (this file,
  the CHANGELOG and the release-eval help text).
- Security alerts for v0.33: 164 Dependabot and 10 CodeQL alerts dismissed
  as test-only (planted bugs and old packages in `evals/seeds/`,
  `evals/mass/fixtures/` and tests), 0 open.

### Release steps

1. Merge every `build/v033-*` branch into `v033`. Known conflicts: keep both
   History lines in `specs/features/cli-workflow/spec.md` (e2e and
   fix-timeout); `cli-windows`, `release-eval-debug` and CONTRIBUTING
   (fix-minors and plain). Every spec `done`; the owner re-approves the
   amended specs (E2E-FIXES, CI-FAST and the others the merges name).
2. After all merges: run the KNOWLEDGE-FRESH-AC03 pattern merge once more
   over every branch's per-spec pattern files; in `state.py`
   `refusal_step` use `owner_command` only when it starts with `/`, else
   `cli_command` (after the next and e2e merges); fix the
   `amend_line_no_ac` lines in `cli-windows` (lines 130 and 136); re-run
   `specone map --fill` for DIST-COMPLETE and AGENT-LOOP (their `code:`
   lists miss `plugin/cli/README.md` and `project.py`).
3. README "What's new in v0.33" (after DOCS-PLAIN, which owns the README,
   is merged).
4. Final free end-to-end sweep, `make install-check`, Fable audit of the
   skills and agents, Fable batch audit; fix what they find in the batch.
5. Security alert pages (standing rule below), then `make release-check`
   (includes `dist-size`, the changelog and the eval table).
6. Release commit (done on `close/rel`, 2026-12-26): rename `## [Unreleased]` to `## [0.33.0] - <date>`, bump
   `__version__`; the owner runs `make release-eval` (paid), which fills the
   CHANGELOG `### Evals` table.
7. Owner approves the push; PR `v033` into `main` through the merge queue;
   wait for the push run on `main` to pass `os-tests (macos-latest)`; tag
   the merge commit (`git tag v0.33.0 <merge-sha> && git push origin
   v0.33.0`).
8. Owner's live checks after the tag (follow-ups below); refresh the
   installs and the pilot projects' skill copies.

### Standing rule: security alerts before every tag

Before every tag, check the repository's Dependabot and code-scanning
pages. Fix each alert in shipped code (`plugin/`, `review/`, `scripts/`
used by users). Dismiss alerts in test-only code (`evals/seeds/`,
`evals/mass/fixtures/`, tests) with a reason. No open alert at the tag.

## Open follow-ups (owner)

- **Paid `make release-eval`** after the release commit: fills the
  CHANGELOG table; `init/01-confirm-stack` must pass (P1). The Go scenario
  `build/13-go-quick-lane` stays skipped without `go`.
- **P1 one-scenario run:** a paid run of `init/01-confirm-stack` alone to
  confirm the SKILL-INIT-AC06 fix before the full release eval, if wanted.
- **Paid `make security-bench SET=more`** (SECURITY-HARDEN): record the
  score. CodeQL may flag the planted bugs in
  `evals/seeds/security-bench-more/`; they are on purpose.
- **Live prompt-suggestion check (NEXT-SUGGEST-AC06):** five replies in
  Claude Code, each ending in a `Next:` command that shows as the grey
  suggestion; note the Claude Code version (the mod needs 2.1.287 or later;
  check what an older version does). Recheck the troubleshooting bullet for
  `allowManagedModsOnly` and `disableAllHooks`.
- **Docs site network check (ARCH-DOCS):** on the built site, confirm the
  browser loads no file from `unpkg.com` (mermaid is vendored).
- **Folder-trust prompt** for a committed `.claude/settings.json`
  (INSTALL-DIST): interactive; check once by hand.
- **4 vs 8 test workers (CHECK-SPEED-BACK):** run `gh workflow run ci --ref
  <branch>` once with `SPECONE_TEST_JOBS` 4 and once with 8; keep 8 only if
  neither `check (3.11)` nor `check (3.15)` is slower, else set the line in
  `ci.yml` back to 4 and amend AC03. Then compare `check (3.15)` with the
  slowest Windows shard on the next 3 queue runs (baseline 456 to 472 s;
  target 300 s or less).
- **Pilots:** merge backend #427 and website #264, then close #426 and #263.
- **Windows shard times on pull requests** (CI-WINDOWS-PR): check the next
  10 PR runs (`gh run view <id> --json jobs`).
- **Owner setting:** restrict updates of `dist` to the release workflow.
- **Comparison page facts** (DOCS-SITE-MORE) were read 2026-12-25; recheck
  when a tool changes.
- **Live rows** for Copilot (second account), Gemini CLI, OpenCode and
  Antigravity: `make tool-live` when installed.
- **INSTALL-ANY-TOOL** stays draft; its `tests:` line named the deleted
  `evals/install-any-tool/` (`build/v033-iat` updates it; needs approval).
- **Open review nits (left open by choice):** REMOVE-UNUSED F7; CI-QUEUE-LINUX's
  open minor (closed by the end review at HEAD, confirm).
- Trademark search (name research done: specone.io uses "SpecOne(TM)").
- Other AI tools (D0055): verified (Claude Code), integration files
  verified (Codex, Copilot), compatible (the rest); the
  [Live checks](install.md#live-checks) table holds the live rows.
- Frozen ideas (owner, 2026-12-20), revisited only when the owner asks:
  native plugins for other AI tools, `testrun --check/--test`,
  `out_of_diff` findings, `scope check`, finding IDs on resume and
  risk-based reviews.
- `specone map --fill` and `findings scope --full` compare with the local
  `main`: fetch and move it to `origin/main` first.

## Repo settings

Rulesets: `release-tags` (`v*` and `dist-v*` tags cannot be deleted, moved
or force-pushed), `dist-branch` (`dist` cannot be deleted or force-pushed)
and `merge-queue-main` (`main` merges through the queue); admins can
bypass. Variable `SPECONE_REVIEW_SMOKE=false`: the review Action smoke job
is off (its macOS job got no runner). REVIEW-SMOKE-MAC makes it Linux-only;
turn the variable on again after v0.33.0 ships.

## How to resume

0. `git worktree list` and `git branch --list 'build/v033-*'`, then
   `git rev-list --count v033..<branch>` for each branch to see unmerged
   work. Remove a worktree and its branch once it is merged and not needed.
1. `git status`, `git log --oneline -5`, and `gh pr list` for open PRs.
2. `specone status` for the spec table and `specone validate
   --require-tests` for problems (on `v033`).
3. Continue with the first open item of "Release steps" above.
4. Update this file after every step: phase, done, next, open questions.

## Links

- [PROJECT_BRIEF](PROJECT_BRIEF.md), [ROADMAP](ROADMAP.md),
  [USE_CASES](USE_CASES.md), [decisions](decisions/README.md),
  [proposals](proposals/README.md), [research](research/),
  [CHANGELOG](../CHANGELOG.md), [CONTRIBUTING](../CONTRIBUTING.md)
- [v0.24 to v0.32 detail](archive/PROGRESS-v024-v032.md),
  [full history up to 2026-12-11](archive/PROGRESS-history-2026-12.md),
  [development log before 0.1.0](history/changelog-before-0.1.0.md)
