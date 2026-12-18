feat(CODEX-SIMPLE): start a feature in Codex with plain language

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

| AC | Title | Tests |
|---|---|---|
| CODEX-SIMPLE-AC01 | Start from a plain request | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC02 | Ask only for missing decisions | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC03 | Show a concise approval summary | `plugin/cli/tests/test_codex_simple.py` |
| CODEX-SIMPLE-AC04 | Continue without routine prompts | `plugin/cli/tests/test_codex_simple.py` |

## Red and green

- red `make -C ../.. test` exited 2 at 2026-12-16T16:59:12Z (157.759s).
- green `make -C ../.. test` exited 0 at 2026-12-16T17:25:24Z (240.343s).

Verify: `make -C ../.. check` passed at e8339e96 (2026-12-18, recorded in `state.json`); spec sync has no mismatches.

## Review

One finding: 1 nit (spec-compliance), 0 blocker, 0 major, 0 minor; security
none. Open 1, fixed 0, waived 0.

- F1 (nit, open): the AC01 test's `specone-fix` check also matches older
  `AGENTS.md` text.

## Waivers

Waivers: none

## Change note

[Start a feature in Codex with plain language](changes/2026-12-18-codex-simple.md)
