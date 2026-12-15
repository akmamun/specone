# Pilot notes

What we learned running specone on the owner's real projects, read-only
(schedule and rules: [D0018](decisions/0018-early-pilot.md)).

## Python backend pilot (2026-11-30)

- Dependencies can be pinned in one `requirements.txt` only, with no
  `pyproject.toml` and no lockfile.
- The Python version can live only in the `Dockerfile` (`FROM python:<v>`).

These shape the Python side of stack detection. The final pilot test is a
simple real feature built with `/specone:spec` (D0018; `/specone:build` was
folded into `/specone:spec` by D0040).

## Next.js website pilot (2026-12-01)

Gaps found and fixed in the specs (re-approved by the owner 2026-12-01):

1. The Node version can live only in the Dockerfile (`FROM node:<v>`) →
   CLI-STACK-AC03.
2. The file walker must not scan nested worktrees or build output → in a
   git repo, CLI-PROJECT uses git's file list (respects `.gitignore`, skips
   nested worktrees), else skips hidden and build folders
   (CLI-PROJECT-AC04).
3. A project can have no test command → `no_test_command` warning
   (CLI-INIT-AC02) and a dependency-free suggestion such as `node --test`
   (SKILL-INIT-AC01).
4. One repo can hold several app kinds (website, backend, docs site)
   (D0026) → CLI-STACK-AC06.
5. A docs site in a subfolder is detected as a second app.

## Fixture build (2026-12-01)

Building the 14 D0022 fixtures (`evals/mass/fixtures/`) surfaced 12
ambiguities in CLI-STACK and CLI-INIT. All are resolved as Clarifications in
those specs' Constraints. Pipfile support was a real gap (D0022 lists it).

## Detection run (2026-12-01)

`specone stack detect` and `specone init --dry-run` detected the app kind,
runtime, framework, test and lint commands correctly for both pilots and
the docs site. Running real `specone init` writes files, so it needs the
owner's approval (D0018).

## First pilot build (2026-12-01, quick lane)

A two-AC quick-lane feature on the backend pilot, run inline by an agent
that also answered as the owner. Every step passed in the end; CLI calls
took about 0.15 s each. 6 questions, 0 findings, 0 rework, AC coverage
2/2. Lessons:

1. **No way forward when the configured suite cannot run locally**
   (high). CLI-WORKFLOW-AC05 counts only a red run of the configured test
   command, and the skills say never use `--cmd` for red. The only way out
   was to change the app's test command, record red, then restore it.
2. **A collection-error red run counts as red in the CLI** (medium). A
   `pytest` run that could not collect was recorded `matched: true`; only
   the skill text says it does not count. A deterministic check belongs in
   the CLI.
3. **Init files on the feature branch count as feature files** (medium).
   When init was not committed, `AGENTS.md` lands on the branch and counts
   toward `quick.max_files`, `findings scope` and `map --fill`.
4. **`lane --check` shows `quick.max_acs` actual 0** (low). It counts ACs
   changed since approval, not the spec's ACs.
5. **Stale init is not reported** (low). An init from an older CLI missed
   files and used an old config table; `init --dry-run` lists them, but
   `next` and `status` say nothing.
6. **A generated `stack.md` can be over the knowledge budget** (low). Many
   pinned packages make every `specone context` warn `file_over_budget`.
7. **Spec-step questions have no step** (low). `metrics add --question` in
   the spec skill has no `--step`.
8. **The test tool may be on PATH only with the venv active** (UX).
   `testrun` runs the bare command.
