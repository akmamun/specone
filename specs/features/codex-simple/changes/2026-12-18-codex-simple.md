# Change note: Start a feature in Codex with plain language (CODEX-SIMPLE)

- Type: feature
- Date: 2026-12-18
- Spec: `specs/features/codex-simple/spec.md`
- Commit range: 2508312a..58b327a9

## What changed

In a project set up for Codex, a developer can ask for a feature in plain
words, such as "Add CSV export for the current report", with no command. The
generated `AGENTS.md` and the README's Codex setup route such requests to
`specone-spec`; questions and reviews are answered without starting a
feature, and bug reports go to `specone-fix`.

While drafting, Codex asks one batch of blocking questions only, and states
safe defaults without asking for confirmation. Before the build it shows one
approval summary (goal, each AC ID and title, exclusions, defaults, lane
details and a link to the full spec) and waits for an explicit yes. After
recorded approval it follows the lane through planning, test-first
implementation, review and verification without routine prompts, reports
check results and blockers, and asks for fresh approval when criteria change.

Shipped in v0.26.0.

## Acceptance criteria

| AC | Status | Tests |
|---|---|---|
| CODEX-SIMPLE-AC01 | new | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC02 | new | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC03 | new | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC04 | new | `plugin/cli/tests/test_codex_simple.py` |

## Decisions made during the work

No waivers, no forced moves and no new dependencies. The Codex guidance is
conditional text in the existing spec skill files, so other tools are
unchanged. Review finding F1 (nit) stays open.

## Follow-ups

- F1 (nit): the AC01 test's `specone-fix` check also matches older
  `AGENTS.md` text; assert the Codex routing sentence instead.
- Routing relies on Codex following project instructions; live Codex
  behavior is not measured by these template checks.
