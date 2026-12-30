# specone progress

A new session must be able to continue from this file alone. Read
`CLAUDE.md` (working rules), then `docs/PROJECT_BRIEF.md`,
`docs/ROADMAP.md`, [`docs/USE_CASES.md`](USE_CASES.md) and
[`docs/decisions/README.md`](decisions/README.md) as needed. Batch rules
(integration branch, worktrees, one push per batch, lean tests) and the
paid evals are in [CONTRIBUTING.md](../CONTRIBUTING.md#maintainer-workflow-batches).
Older detail: [v0.24 to v0.32](archive/PROGRESS-v024-v032.md) and the
[history up to 2026-12-11](archive/PROGRESS-history-2026-12.md).

## Current state (2026-12-30)

- **Batch v0.35: released.** PR #168 merged as `9675ceee`, tag v0.35.0 on
  2026-12-30. One spec, FIX-BATCH-SEVEN: findings 1 to 4 of an external review
  of v0.34.0. `make release-check` 10 of 10, `make release-eval` 5 of 5 (Go
  skipped). Lessons: push the tag only after the CI run on `main` passed,
  because the publish job needs its macOS tests, which run only there or on
  a manual run (`gh workflow run ci --ref <branch>`); one timing test of
  MORE-LOCKFILES-AC04 failed twice there and now compares equal amounts of text. Next: the
  owner picks the next batch.
- **Batch v0.34: released.** PR #163 merged as `17e61fee` (with PR #165 and
  PR #166), tag v0.34.0 on 2026-12-30. `make release-check` passed on the
  release commit (10 of 10 parts), `make release-eval` 5 of 5 (Go skipped).
  The benchmark found 12 of 12 with 100% precision and 0 of 9 decoys flagged;
  0 false alarms on the clean app. Lesson: push the batch branch once in the
  middle too; the first CI run at the end found many Windows-only failures.
- **Release:** v0.35.0 (2026-12-30, PR #168, tag on `9675ceee`; `dist` and
  `dist-v0.35.0` pushed by the release workflow; `make install-check` 8 of 8).
  Earlier releases: the [CHANGELOG](../CHANGELOG.md). Exceptions to "tags are
  never moved": the two v0.28.0 re-tags ([archive](archive/PROGRESS-v024-v032.md#current-state-as-of-2026-12-22-re-tags)).
- **Phase:** the stable 0.x line (ROADMAP "Now"). One release per batch;
  no PyPI (D0049); installs only from the self-hosted marketplace. From
  v0.33.0 on, from one source, `visieai/specone#dist` (INSTALL-DIST).
- **Installs:** the user plugin scope runs v0.35.0 (from `#dist`), as
  do the project installs and the terminal CLI. Pilot update PRs to 0.35.0 are
  merged and deployed.
- **Batch:** v0.33.0 released. Late fixes from the release checks:
  GUARD-GAPS-TWO-AC05, SECURITY-COVERAGE (bench data), DONE-LEAN-AC03, the
  DOCS-PLAIN AC05 test, WINDOWS-TESTS (three test modules on Windows, first
  seen on the release PR) and GO-FIXTURE-AC03 (a test only the merge queue's
  `make mass` runs). Release checks: `make check` and `make mass` both
  before the release push. Next: the owner picks the next batch.
- **Batch:** v0.34 (see the next section).

## v0.34 batch (built, 2026-12-27 to 2026-12-29)

Phase: the stable 0.x line, one release (v0.34.0) for the whole batch.
Theme: owner steps in every tool, Codex roles, guard and secret hardening
from the v0.34 security audit, docs tidy and a faster agent loop. The
CHANGELOG `[0.34.0]` section lists each user-visible change.

### Specs

| Spec | State | Branch / worktree |
|---|---|---|
| OWNER-INPUT | done | merged (`track/owner-input`) |
| QUESTIONS-ONCE | done | merged (`track/questions-once`) |
| BENCH-DECOYS | done | merged (`track/bench-decoys`) |
| CODEX-AGENTS | done | merged (`feat/codex-agents`) |
| BANG-SPACE, SHARED-TREE, SYNC-AMEND | done | merged (`track/v034-fixes`) |
| SECURITY-CLAIMS | done | merged (`track/v034-claims`) |
| HOST-FILE-TOOLS | done | merged (`track/v034-hosts`) |
| SECRET-MASK | done | merged (`track/v034-secmask`) |
| GUARD-SELF | done | merged (`track/v034-security`) |
| GUARD-SHELL | done | merged (`track/v034-gshell`) |
| DOCS-SITE-TIDY | done | merged (`track/v034-docs`) |
| LOOP-SPEED | done | merged (`track/v034-speed`) |
| FIX-BATCH-SIX | done | PR #165, merged (`track/v034-pr165`) |
| SECRETS-HARDEN-TWO | done | PR #165, merged (`track/v034-pr165`) |
| DEV-PORTABLE | done | PR #165, merged (`track/v034-pr165`) |
| EVAL-REPLAY | done | merged (`track/v034-evalnext`) |
| GUARD-GAPS-THREE | done | merged (`track/v035-guard-gaps`) |
| SECRET-RULE-ONE | done | merged (`track/v035-secret-one`) |
| MINOR-CLEANUP | done | merged (`track/v035-cleanup`) |
| CODEX-ROLE-UPGRADE | done | merged (`track/v035-role-upgrade`) |
| TEST-SPEC-EVALS | done | merged (`track/v035-test-spec-evals`) |
| REVIEW-COST | done | merged (`track/v034-review-cost`) |
| GUARD-HINT | done | merged (`track/v034-guard-hint`) |
| AUDIT-FIXES | done | merged (`track/v034-audit-fixes`) |
| GUARD-PROSE | done | merged (`track/v034-guard-prose`) |
| GUARD-CLOSE | done | merged (`track/v034-guard-close`) |
| UPGRADE-CMD, UPDATE-NOTICE | done | merged (`track/v034-extras`) |
| DIST-SIZE, RELEASE-CHECK | done | merged (`track/v034-closing`) |
| CI-CACHE | done | merged (`track/v034-relcheck`) |
| DOCS-PLAIN | done | merged (`track/v034-docsreview`) |

Integration: branch `track/integrate`, worktree `~/specone-wt/integrate`.
After PR #163 is merged, remove the merged `v034-*` and `v035-*` worktrees and
their branches (`git worktree remove`, `git branch -d`); keep
`~/specone-wt/npx-skills`, which belongs to another session.

### Repository audit (2026-12-28 to 2026-12-29)

- Five auditors read the whole repository: 48 findings, 7 more from the
  re-audit, no false positives. Fixed in AUDIT-FIXES, GUARD-PROSE and small
  fix commits. The final audit on the merged version checked each finding
  again: no blocker or major open.
- Nothing was left open on purpose. Known limits are in `docs/security.md`
  ("Known gaps").

### Security audit (2026-12-27)

- No P0 or P1 findings. 6 P2 findings, all fixed in this batch: AT-01
  (GUARD-SELF), AT-02 (GUARD-SHELL), AT-03 (HOST-FILE-TOOLS), SC-01 to
  SC-03 (SECRET-MASK). GUARD-SELF and GUARD-SHELL also close AT-08 to
  AT-10, AT-12 and SC-12.
- Skills-directory scanner grades: Pending Rescan. A draft rescan request
  is in [2026-12-27-skills-directory-rescan.md](proposals/2026-12-27-skills-directory-rescan.md)
  ("DRAFT, not sent"; only the owner sends it, after the tag).
- Known gaps are documented in `docs/security.md` ("Known gaps"),
  including the guard's own-file gaps left after GUARD-SELF and Copilot
  CLI `edit`, `create` and `view` (no documented path field, not hooked).

### Open findings of v0.34 (closing pass, 2026-12-29)

- Branch `track/v034-closing`. The fixed findings of the done specs are
  closed by a fresh review of both lenses recorded with `specone findings
  add`; `specone findings list <ID>` shows what is left.
- Fixed there: SECRETS-HARDEN-TWO F22, SECRET-RULE-ONE F2,
  SHARED-TREE F5 and F9 (the `specs_dir = "."` rule is in its History),
  QUESTIONS-ONCE F1, audit PL-07, N-8 and N-11, the slow response headers of
  the review Action and the unmasked command of `specone pr`.
- Built there after the owner's approval of 2026-12-29: RELEASE-CHECK-AC05
  (`make release-check` fails on an open finding) and DEV-PORTABLE-AC01 and
  AC03 (review F12 and F11).
- Waived by the owner on 2026-12-29: SECRET-MASK F3, MINOR-CLEANUP F4 and
  REVIEW-COST F16.
- Closed by GUARD-CLOSE and AUDIT-FIXES-AC04: GUARD-PROSE F20,
  GUARD-GAPS-THREE F7, MINOR-CLEANUP F5, AUDIT-FIXES F4 and F12, audit N-5,
  N-6, N-9 and N-10.
- Waived later the same day: GUARD-SELF F71 to F73, OWNER-INPUT F4,
  AUDIT-FIXES F16 and F17, DEV-PORTABLE F16.
- A relative `PATH` entry in the Windows launcher stays: `cmd` gives only the
  first match, so skipping it would hide a real Python later on `PATH`. It
  needs an unsafe `PATH`, set by the user.

### Outcome of the points left from PR #165 (2026-12-29)

- Fixed, AC texts unchanged: the review Action leaves the Python of the
  user's job alone (ACTION-IO-AC01); OpenAI's own API gets the output cap as
  `max_completion_tokens` (COST-NOISE-AC04); bare URLs, `#12` and `GH-12` in
  model text are no longer links (REVIEW-PUBLISH-AC02).
- Fixed: a path with a broken Unicode character no longer makes the guard
  skip its secret check (SECRET-GUARD-AC03).
- Recommended, waits for the owner: no change to these three. The guard
  stays open when one of its checks crashes (SECRET-GUARD-AC03), because one
  bug could block a whole session. The security skill keeps its counting
  and ordering, because no wrong result is known. The Action keeps its copy
  of the secret rules (REVIEW-HARDEN-AC08, D0011), because tests fail when
  the copies differ.

### Decisions made 2026-12-29 (PR #165)

- Merged with a merge commit. Our private key rule stays (SECRET-MASK-AC01);
  double-quoted globs in the Node seeds (D0062); specone's git reads start no
  program that a repository's own git config names; submodule configs,
  partial clones and checkouts stay known gaps (SECRETS-HARDEN-TWO-AC05).
- Both specs are done: approved, reviewed and verified. The owner accepted
  the approvals and waivers that came with the pull request (FIX-BATCH-SIX,
  DEV-PORTABLE F4). The double-quoted globs fixed F8.
- The project launcher ignores files next to it, and the guard refuses
  `touch` on it (owner: both).
- After the tag, the backend and website pilots may be updated, one pull
  request per repository; the owner merges them.

### Decisions made 2026-12-27

- Owner steps in Codex: `!` owner lines, one triage plan with one scoped
  yes, guard hooks for Codex, Copilot CLI and Gemini CLI
  ([codex-owner-steps](proposals/2026-12-27-codex-owner-steps.md)).
- Spec sync "change the spec" path without `--force` (SYNC-AMEND,
  [sync-amend-path](proposals/2026-12-27-sync-amend-path.md)).
- Launcher guard gap: documented only in OWNER-INPUT/CODEX-AGENTS, then
  fixed by GUARD-SELF; no per-agent Codex sandbox.
- HOST-FILE-TOOLS-AC05: an `absolute`-mode launcher stays out of git, init
  warns instead. Spec-sync answers "change the spec" for HOST-FILE-TOOLS
  and SECRET-MASK (re-approved, no forced move).
- SECRET-MASK: route skills move step-status, retry-limit and lens text to
  part files; too-broad names (`.htpasswd`, `kubeconfig` and others)
  dropped after re-verification.
- Rescan request stays a draft until the owner sends it
  ([skills-directory-rescan](proposals/2026-12-27-skills-directory-rescan.md)).

### Decisions made 2026-12-28

- Dist size budget raised from 2,250 to 2,400 KB for the two guard specs
  ([dist-budget](proposals/2026-12-28-dist-budget.md)).
- Built in this batch, first proposed for v0.35: SECRET-RULE-ONE and
  GUARD-GAPS-THREE ([env-regex-and-pathspec](proposals/2026-12-28-env-regex-and-pathspec.md)).
- The package ships without comments and docstrings (DIST-SIZE-AC06): about
  1,900 KB of 2,400 KB. `make dist-test` runs the CLI tests on that form.

### Release steps (owner steps marked)

1. Done: all specs of the batch, PR #165 and PR #166 merged into `track/integrate`;
   final audit.
2. Done: release commit (`make release VERSION=0.34.0`).
3. **Owner:** `make release-eval` (paid); then commit the table and run
   `make release-check`.
4. Push to PR #163 (approved) and wait for CI and the merge queue checks.
5. **Owner live checks:** Codex `!` approve works; the Codex hook blocks an
   agent's `approve`; `/specone:fix` alone reads the shared `questions.md`;
   Codex lists the 7 specone roles; the approve marker in Claude Code.
6. **Owner:** merge PR #163, then tag `v0.34.0` on the merge commit.
7. `make install-check`; pilot pull requests; remove the merged worktrees.
8. **Owner, optional:** send the skills-directory rescan request.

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

0. `git worktree list`, then `git rev-list --count
   track/integrate..<branch>` for each `track/v034-*` branch to see
   unmerged work. Remove a worktree and its branch once it is merged and not needed.
1. `git status`, `git log --oneline -5`, and `gh pr list` for open PRs.
2. `specone status` for the spec table and `specone validate
   --require-tests` for problems (on `track/integrate`).
3. Continue with the first open item of the v0.34 "Release steps" above.
4. Update this file after every step: phase, done, next, open questions.

## Links

- [PROJECT_BRIEF](PROJECT_BRIEF.md), [ROADMAP](ROADMAP.md),
  [USE_CASES](USE_CASES.md), [decisions](decisions/README.md),
  [proposals](proposals/README.md), [research](research/),
  [CHANGELOG](../CHANGELOG.md), [CONTRIBUTING](../CONTRIBUTING.md)
- [v0.24 to v0.32 detail](archive/PROGRESS-v024-v032.md),
  [full history up to 2026-12-11](archive/PROGRESS-history-2026-12.md),
  [development log before 0.1.0](history/changelog-before-0.1.0.md)
