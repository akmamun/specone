# specone progress

A new session must be able to continue from this file alone. Read
`CLAUDE.md` (working rules), then `docs/PROJECT_BRIEF.md`,
`docs/ROADMAP.md`, [`docs/USE_CASES.md`](USE_CASES.md) and
`docs/decisions/` as needed. The full history of this file up to
2026-12-11 (112 KB: every phase, step, owner decision and release note) is
in [archive/PROGRESS-history-2026-12.md](archive/PROGRESS-history-2026-12.md);
read it only when you need the reason behind an old choice.

## Current state (2026-12-13)

- **Release:** v0.21.0 (branch `batch/v021` -> `release/v0.21.0`; tag the
  merge commit on `main` after it merges, RELEASE-GUARD checks it). Latest
  tagged stable release before it: v0.20.0 (2026-12-12). Releases are 0.x
  stable releases (D0053, D0054); no PyPI (D0049); installs come from the
  self-hosted GitHub marketplace only.
- **Phase:** the stable 0.x line. New work is fixes and owner-requested
  improvements only.
- **v0.21.0 contents:** RUN-HASH, CI-HYGIENE, METRICS-BASELINE,
  IMPLEMENTER-WORDING, SKILL-WORDING, MINORS-CLEANUP, REPLAN-GUARD, Go
  support (GO-STACK, GO-AUDIT), and the final-audit fixes CLI-HARDENING and
  ACTION-HARDENING; docs and skills name Go; prompt suggestions are
  best-effort.
- **v0.20.0 contents:** TEST-FAST, NEXT-ONE-STEP, PATTERN-PATHS, SKILL-TRIM,
  INIT-SUGGEST, APPROVE-NO-ID, plus CI checking this repo's own specs (#84) and
  leaner context data (#85).
- **In flight:** merging PRs #88 (ACTION-IO), #89 (docs state), #90 (v0.21
  specs) and the `batch/v021` branch; then `make release VERSION=0.21.0`.
- **Feature freeze (owner, 2026-12-10):** fixes and evidence from real use
  only. Accepted decisions and approved ACs are frozen (D0034).

## v0.21.0 decisions (2026-12-12/13)

- Older specs amended by this batch keep their AC text and get a History
  line (owner): CLI-WORKFLOW, VERIFY-CHECK, CLI-WINDOWS, CLI-METRICS,
  SKILL-IMPLEMENT, SKILL-DONE, SKILL-SPEC-REVIEW, CLI-TRACE (`**/*_test.go`,
  `Test` boundary), CI-HYGIENE (fail closed), IMPLEMENTER-WORDING (replan
  guard).
- Replan guard: sensitive files (`.specone/`, `.github/`, `.claude/`,
  `.agents/`, the spec's own folder, Makefile, AGENTS.md, CLAUDE.md,
  package and lock files, test files), once per file, cap of three,
  recorded in `design.md` `## Auto-replans`.
- Go: go.mod read as text, Go never run; OSV queried with versions as
  written (checked live: with or without `v`, `+incompatible`).
- CI fails closed (os-tests run unless `changes` says docs only).
- Stored run output masks the project root and home folder; the owner
  scrubs the existing committed `state.json` files once.

## v0.21.0 follow-ups

- Owner: scrub `/Users/...` paths from committed `state.json` (as PR #87).
- ACTION-IO AC03 Windows-path wording after PR #88 merges.
- Minor open findings: GO-STACK F8 (Go signatures match any output, by
  design), F10 (CLI-TRACE History, done but not seen by the CLI).
- D0030 names a results file that never existed (frozen decision; note only).
- `make setup` fails in a worktree whose `.venv` is a symlink (venv cannot be
  re-created); install with `.venv/bin/pip install --require-hashes -r
  requirements-dev.txt`.

## Open follow-ups

- **Waiting on the owner:**
  - 41 specs written before the state machine (v0.2) still show state
    `draft` in `specone status` although they are built and tested;
    reconciling their state files is a follow-up (owner to decide).
  - Repo settings: a tag rule for `v*` tags, branch protection for `dist`,
    the variable `SPECONE_REVIEW_SMOKE=true` so the review Action runs on a
    real pull request.
  - Trademark search (name research done: specone.io uses "SpecOne(TM)").
  - Proposals waiting for a checkpoint (all in `docs/proposals/`): a moving
    `v0` tag for the review Action (`2026-12-08-moving-major-tag.md`),
    native plugin packages for other AI tools
    (`2026-12-08-native-plugins.md`), CI merge queue notes
    (`2026-12-08-ci-merge-queue.md`), `2026-12-09-follow-ups.md`,
    `2026-12-09-spec-pr-sync-follow-ups.md`, plus the older 2026-12-06
    ones (`self-build-friction`, `run-matching-by-hash`,
    `ticket-markup-guard`, `simpler-specone`, `v07-review-followups`,
    `grounded-agent-outputs`). Lean-flow items of D0050 (risk-based
    reviews only after an A/B gate: 3 runs per side per task).
- **Open minors:** FAST-STATUS F1 (no direct unit test of the
  `spec_folder(spec=)` fallback) and F7; GUARD-COVERAGE F2 (docstring nit);
  SKILL-UPGRADE F9/F13 nits; the findings re-ID follow-up. Findings are in
  each spec's `state.json`.
- **Spec front matter:** 16 skill specs still say `app: plugin`, which is
  not an app in `.specone/config.toml` (`specone context` warns
  `app_unknown`; no knowledge is loaded for them). SKILL-SPEC was changed
  to `app: cli`; decide whether to do the same for the rest or add a
  `plugin` app.
- **Other AI tools (D0055):** verified (full run recorded: Claude Code),
  integration files verified (Codex, Copilot) and compatible (the rest).
  macOS and Windows run in CI. Matrix:
  `docs/research/compat-matrix-v0.17.0.md`.

## How we work (reminders that save time)

- One release per batch, never per spec. Never push, merge or install
  packages without approval. The merge queue is on for `main`; enqueue a
  PR when its checks are green.
- Tests first, each naming its AC ID. `make check` is what CI runs.
- Pattern entries (`.specone/knowledge/apps/cli/patterns*.md`) name the
  files they are about in `Paths`; keep them narrow so `specone context`
  stays small.
- New work starts under `## [Unreleased]` in `CHANGELOG.md`.

## How to resume

1. `git status` and `git log --oneline -5`; check open PRs with `gh pr list`.
2. `specone status` for the spec table and `specone validate
   --require-tests` for problems.
3. If the release PR is merged, tag the merge commit on `main`
   (`vX.Y.Z`) and let the release workflow publish; otherwise finish the
   release PR first.
4. Pick work only from fixes and real-use evidence (feature freeze).
   Update this file after every step: phase, done, next, open questions.

## Links

- [PROJECT_BRIEF](PROJECT_BRIEF.md), [ROADMAP](ROADMAP.md),
  [USE_CASES](USE_CASES.md), [decisions](decisions/),
  [proposals](proposals/), [research](research/),
  [CHANGELOG](../CHANGELOG.md), [CONTRIBUTING](../CONTRIBUTING.md)
- [Full history up to 2026-12-11](archive/PROGRESS-history-2026-12.md),
  [development log before 0.1.0](history/changelog-before-0.1.0.md)
