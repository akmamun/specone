# specone progress

A new session must be able to continue from this file alone. Read
`CLAUDE.md` (working rules), then `docs/PROJECT_BRIEF.md`,
`docs/ROADMAP.md`, [`docs/USE_CASES.md`](USE_CASES.md) and
`docs/decisions/` as needed. The full history of this file up to
2026-12-11 (112 KB: every phase, step, owner decision and release note) is
in [archive/PROGRESS-history-2026-12.md](archive/PROGRESS-history-2026-12.md);
read it only when you need the reason behind an old choice.

## Current state (2026-12-19)

- **Release:** v0.28.0 (2026-12-19, release PR from `release/v0.28.0`;
  tag on its merge commit). Before it: v0.27.0 (2026-12-19, #116, tag on
  `a6b04d27`), v0.26.2 (2026-12-18, #113, tag `aa2a98f4`), v0.26.1
  (2026-12-17, #112, tag `58b327a9`), v0.26.0 (2026-12-17, #111, tag
  `0e564415`), v0.25.0 (2026-12-15, #109, tag `318e1cc6`), v0.24.0, v0.23.0
  and v0.22.0 (2026-12-14).
  Releases are 0.x stable releases (D0053, D0054); no PyPI (D0049); installs
  come from the self-hosted GitHub marketplace only. `main` uses a merge
  queue: enqueue a PR, a direct merge is refused.
- **Owner decisions 2026-12-18/19:** one release per batch; no v0.26.3 and
  no v0.27.1 (both batches shipped in the next minor). Published tags are
  never deleted (pinned installs and `skill-releases.json` need them).
- **Owner decision 2026-12-20 (one-time exception):** v0.28.0 was deleted
  and re-tagged to include the AUDIT-TRANSITIVE F21 fix (#132, AC07: the
  `go mod graph` output read with a 16 MiB / line limit). The rule above
  still holds for every other release.
- **Owner decision 2026-12-20 (second exception):** v0.28.0 was deleted and
  re-tagged again to include the AUDIT-TRANSITIVE F28/F31/F32/F33 fixes
  (#134, AC08: one 30-second limit for the Go graph run, a killed `go` is
  reaped, lone-`\r` lines counted). Open: nit F34 (the bounded 1-second reap
  wait can add 1 s past the limit). The never-delete rule still holds.
- **Phase:** the stable 0.x line.
- **v0.28.0 contents:** CLI-TRACE-AC06 (#118: cancelled specs get no
  `untested_ac`; open minor F7 is settled by the spec change, the owner may
  `findings accept` it), INIT-TEST-COMMAND (#119: `init` skips leading
  `NAME=value` words before its PATH check), CI-CACHE (#120: `cache-warm.yml`
  fills the pip cache on `main`; confirmed: PR #121's `check` jobs logged
  "Cache hit" and restored it; open minor F3 is fixed in the code but was
  outside the re-review scope), AUDIT-MAJOR (#121: `upgrade_major` in
  `specone audit`, a separate major-upgrade question in `/specone:security`,
  new `docs/security.md` with a hardened CI recipe; #126 skips the SARIF
  upload on Dependabot pull requests), DESC-TRIM (#122: agent and
  internal-step descriptions 3,967 -> 1,923 characters), AUDIT-TRANSITIVE
  (#127, #131: transitive packages from npm v2/v3, pnpm v6+, yarn, uv,
  Poetry and PDM lockfiles with `transitive`/`via`, `Pipfile.lock` flat,
  Go parents from an offline `go mod graph` with a `go_graph_unavailable`
  warning, its output read with a 16 MiB / line limit (#132, F21);
  parent upgrade or override per package manager in `/specone:security`), #130 (docs/security.md names every lockfile),
  TEST-MEANING (#129: test-writer checks facts, not layout; implementer
  blocks instead of reshaping), TEST-CLEANUP (#128: git background work
  off in tests, temp folder removal retries once on `ENOTEMPTY`),
  Dependabot #124 (`actions/setup-node` 7.2.0) and #125 (`coverage`
  7.18.0), and the `architecture.md` knowledge trim (3,006 -> under 1,500
  tokens).
- **v0.27.0 contents:** CI-FAST (macOS/Windows CI runs both suites in
  parallel: Windows ~5-12 min, was 14-16; macOS ~5-6 min, was 7-11; pip
  cache; no duplicate run on push to main), CLI-KNOWLEDGE fixes (dot-folder
  and wider citation paths checked, `../` reported) and terminal masking of
  `knowledge record` summaries. #114 closed the four v0.26.0 spec records.
- **v0.26.2 contents:** NEXT-HINT (Codex continues approved builds
  without resume prompts), Codex guide order, parallel release checks.
- **v0.26.1 contents:** CODEX-COMMAND-DISCOVERY (Codex chat commands with
  one `$` prefix; `$specone-help all` for the full CLI inventory).
- **v0.26.0 contents:** CLI-SHELL-COMPLETION (`completion_guidance`),
  SPEC-CLAIM (shared build activity across worktrees, `handoff --takeover`,
  `[agents] stall_hours`), CODEX-SIMPLE, CLI-PROMPT-SUGGESTIONS
  (`prompt_guidance`), CLI-KNOWLEDGE (`./` citations checked) and the
  LEGACY-SPECS AC04 fix (specs that lost `state.json` are kept).
- **v0.25.0 contents:** REQ-WORDING (#104), INIT-NUDGE (#105), STACK-DRIFT
  (#106), STEP-KNOWLEDGE (#107), CODEX-SPEC-WORKFLOW (docs only), and a docs-standards pass (see the
  CHANGELOG).
- **v0.24.0 contents:** LEGACY-SPECS (#102).
- **Follow-ups (not started, need the owner):** AUDIT-TRANSITIVE open
  nit F34 (the bounded 1-second reap wait after killing `go` can add 1 s
  past the 30-second limit when a kill does not take effect at once).
- **Installs:** update the user and project-scope plugin installs, the
  `specone` on PATH and the pilot projects' skill copies to 0.28.0 after the
  release (owner approval per install).
- **Feature freeze:** lifted by the owner on 2026-12-14 for the approved
  feature specs; after v0.25.0, new features only when the owner asks.

## v0.25.0 decisions (2026-12-14/15)

- Owner: the six approved feature specs were checked against v0.24.0 first;
  four were amended and re-approved, DONE-LESSON was cancelled (the done
  step's knowledge curator already writes lessons), SPEC-CLAIM is deferred
  (its record would live outside the project root; needs a redesign).
- Owner: model per step: implementation agents on Opus, planning on Fable,
  reviews on Fable.
- Owner: build speed: only blockers and real majors start another review
  round; targeted tests between fix steps, the full suite only for recorded
  runs.
- Owner: this repo sets `ignore_apps = ["."]` (the root only holds dev
  tooling).
- Owner: docs pass: pilot notes trimmed to lessons, more config keys in the
  stable contract, the code-of-conduct private route kept on purpose.
- Open, non-blocking findings stay recorded in each spec's review.sarif.

## v0.23.0 / v0.24.0 decisions (2026-12-14)

- Owner: v0.23.0 is FIX-BATCH-TWO only; the six approved feature specs stay
  on hold.
- Owner: legacy specs are not used outside this repo, so LEGACY-SPECS (skip
  and label) replaced recording each old spec as done (LEGACY-DONE dropped).
- "Restore a deleted skill file" dropped before approval: a changed copy is
  a conflict and never overwritten (INSTALL-ANY-TOOL), checked in code.

## Next (owner decides at a checkpoint)

- Frozen backlog: empty. Of the six approved specs, STACK-DRIFT,
  INIT-NUDGE, REQ-WORDING and STEP-KNOWLEDGE shipped in v0.25.0, SPEC-CLAIM
  in v0.26.0; DONE-LESSON is cancelled.
- The lost-`state.json` nit is fixed (LEGACY-SPECS-AC04, v0.26.0).
- Fixed (CLI-TRACE-AC06, unreleased): a plain `specone validate
  --require-tests` no longer reports `untested_ac` for cancelled specs.
- Flaky: `test_dist.py` `SkillReleasesTest` once failed deleting its temp
  git repo (`Directory not empty` in `.git/objects`, likely background
  auto-gc); a re-run passed.
- Proposals: hint-rate eval (docs/proposals/2026-12-14-hint-eval.md);
  security package updates (major-version flag, transitive dependencies, a CI
  audit recipe), not written yet.
- Owner: scrub the `/Users/...` paths in
  `specs/features/action-io/state.json`.

## v0.23.0 decisions (2026-12-14)

- Owner: v0.23.0 is FIX-BATCH-TWO only; the six approved feature specs stay
  on hold.
- "Restore a deleted skill file" dropped before approval: a changed copy is
  a conflict and never overwritten (INSTALL-ANY-TOOL), checked in code.

## Next (owner decides at a checkpoint)

- Frozen backlog (approved, not built): STACK-DRIFT, SPEC-CLAIM,
  DONE-LESSON, INIT-NUDGE, REQ-WORDING, STEP-KNOWLEDGE.
- Open minor: `plugin/cli/ARCHITECTURE.md` lists the schema keywords without
  `oneOf`, `minLength`, `pattern`.
- Proposals: hint-rate eval (docs/proposals/2026-12-14-hint-eval.md);
  security package updates (major-version flag, transitive dependencies, a CI
  audit recipe), not written yet.
- Owner: scrub the `/Users/...` paths in
  `specs/features/action-io/state.json`.

## v0.22.0 decisions (2026-12-13/14)

- FIX-BATCH-AC01: the known lenses are every lens specone records (the end
  review's two, `task`, the review Action's five); AC text amended and
  re-approved at verify.
- FIX-BATCH-AC02 widened at verify: a bare re-run with `claude` recorded
  also skips the copies; `--tools claude` alone touches no other tool.
- DONE-LEAN-AC02 amended at verify: a later failed run (dirty or not) voids
  a proof; the run window; `--skip-proven` with another phase exits 2.
- NEXT-HINT-AC02 (hint-rate eval) dropped: headless Claude Code 2.1.332 sends
  no `prompt_suggestion` message (docs/proposals/2026-12-14-hint-eval.md).
- HINT-ON (a hook writing `promptSuggestionEnabled`) cancelled: Claude Code
  turns prompt suggestions on by default.
- REDACT-PATHS cancelled: covered by CLI-HARDENING.

## v0.23.0 plan

- FIX-BATCH-TWO (draft):
  `--skip-proven` phase rule before the test-command check; no split code
  spans in skills; shared test helpers do not rerun tests; the NEXT-HINT
  Claude Code check reads the right sentence; the schema checker supports
  `oneOf` and testrun-1 requires exactly one shape.
- Frozen backlog (approved, not built; owner decides at a checkpoint):
  STACK-DRIFT, SPEC-CLAIM, DONE-LESSON, INIT-NUDGE, REQ-WORDING,
  STEP-KNOWLEDGE (their `untested_ac` warnings are expected).

## Open follow-ups (owner)

- Scrub the six `/Users/...` paths left in
  `specs/features/action-io/state.json`.
- Update the specone plugin in other projects (old 0.19.0/0.20.0 project
  installs give poor hints).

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
- ACTION-IO AC03 Windows-path wording (PR #88 is merged).
- Minor open findings: GO-STACK F8 (Go signatures match any output, by
  design), F10 (CLI-TRACE History, done but not seen by the CLI).
- D0030 names a results file that never existed (frozen decision; note only).
- `make setup` fails in a worktree whose `.venv` is a symlink (venv cannot be
  re-created); install with `.venv/bin/pip install --require-hashes -r
  requirements-dev.txt`.

## v0.21.0 plan (accepted by the owner 2026-12-12; built, see "v0.21.0 contents")

Every open fix from the proposals and minors goes into v0.21.0, with the
Go support specs; nothing open-fix is left after it. Triage of every item
(done, open fix, open feature) was checked against the code and
CHANGELOG on 2026-12-12. Specs, built one at a time (one builder per repo):

| Spec | What | Changes an approved AC |
|---|---|---|
| ACTION-IO | PR #88: Windows `specs-path` rejected | done, merged |
| A REVIEW-SPECS-PATH | AC03 wording for Windows paths; regression test that a symlink at `specs-path` cannot leave the checkout (action-io follow-ups) | yes (ACTION-IO-AC03) |
| C PROOF-SCOPE | end review covers committed work only (self-build 3); runs matched by `command_sha256` (run-hash part 1) | yes (CLI-WORKFLOW-AC08, WORKFLOW-AC03/04, VERIFY-CHECK-AC03) |
| D SKILL-WORDING | project review B2, B3, B4, B5 (fix skill names a reference the copy never ships), B9, B11; spec reviewer checks Requirements against ACs (self-build 4); implementer returns `blocked` instead of a second way (one-pattern 3); implement step runs `make test-spec` while iterating and the full check only at verify (token plan) | B3 may |
| E MINORS-CLEANUP | FAST-STATUS F1 test, GUARD-COVERAGE F2, SKILL-UPGRADE F9/F13; one git helper in the CLI (v07 1); one containment helper in the review Action and its `patterns.md` (one-pattern 1, 2); MultiEdit only if the current Claude Code docs confirm the tool is gone (v07 5) | no |
| F CI-HYGIENE | skip OS runs when only docs change (ci-merge-queue); lint `evals/`; a test that review and CLI versions and pins match; `RELEASE_SHA` in `review/examples` (project review C5, C9, C10) | no |
| GO-STACK, GO-AUDIT | Go support (approved on `specs/go`) | no (new specs) |
| H METRICS-BASELINE | one measurement per build and `specone metrics summary` (token plan 1); profile the slow CLI tests; the baseline (token plan 2) is collected from the v0.21 builds themselves | yes, if a metrics AC changes |

Dropped after checking the code (2026-12-12): B APPROVE-PR-OPEN (approving
from an already merged spec PR is the normal flow, and the AC hash check
already proves the approved text is the current text; refusing PRs that
are not open would break that flow); G DOCS-SYNC (`specone verify` is
listed in `PROJECT_BRIEF.md` and `ROADMAP.md` as a Phase 2 plan next to
other unbuilt Phase 2 commands, not as a shipped command; the shipped
proposal items were closed in PR #89).

Not in v0.21.0 (features, frozen): `out_of_diff` findings (12-09 item
2), run-hash flags (part 2), `specone pr` and `scope check` (B6, B7), D9,
the moving `v0` tag, `simpler-specone`, `native-plugins`, risk-based
reviews (D0050 gate). Rejected by the owner: v07 item 4 (`next` first match). Needs repo settings from the owner: C3 (review smoke), C6 (CI on
other branches). Eval tiers (C1, C2) are an owner decision.

## Open follow-ups

- **Waiting on the owner:**
  - 41 specs written before the state machine (v0.2) still show state
    `draft` in `specone status` although they are built and tested;
    reconciling their state files is a follow-up (owner to decide).
  - Repo settings: a tag rule for `v*` tags, branch protection for `dist`,
    the variable `SPECONE_REVIEW_SMOKE=true` so the review Action runs on a
    real pull request.
  - Trademark search (name research done: specone.io uses "SpecOne(TM)").
- **Spec front matter:** done 2026-12-12: the 16 skill specs now say
  `app: cli`. `specone validate` does not warn `app_unknown` (only
  `context` does); left as is.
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
3. Check the in-flight PRs above (merged, or still waiting). After a
   release PR merges, tag its merge commit on `main` (`vX.Y.Z`) and let
   the release workflow publish.
4. Pick work only from fixes and real-use evidence (feature freeze).
   Update this file after every step: phase, done, next, open questions.

## Links

- [PROJECT_BRIEF](PROJECT_BRIEF.md), [ROADMAP](ROADMAP.md),
  [USE_CASES](USE_CASES.md), [decisions](decisions/),
  [proposals](proposals/), [research](research/),
  [CHANGELOG](../CHANGELOG.md), [CONTRIBUTING](../CONTRIBUTING.md)
- [Full history up to 2026-12-11](archive/PROGRESS-history-2026-12.md),
  [development log before 0.1.0](history/changelog-before-0.1.0.md)
