---
id: STACK-DRIFT
title: specone notices a new app or language the stack file does not cover
status: active
owner: akmamun
app: cli
code: [plugin/cli/src/specone/stack/, plugin/cli/src/specone/context.py, plugin/cli/src/specone/validate.py, docs/cli-json.md, docs/guide.md, docs/schemas/stack-1.schema.json, plugin/cli/src/specone/templates/skills/specone-init/SKILL.md, plugin/skills/init/SKILL.md, plugin/cli/src/specone/init.py, plugin/cli/src/specone/knowledge.py, specs/features/cli-stack/spec.md]
test: make -C ../.. test
tests: [plugin/cli/tests/]
depends_on: [CLI-STACK, CLI-INIT, NEXT-ONE-STEP, GO-STACK]
last_reviewed: 2026-12-15
---

# specone notices a new app or language the stack file does not cover

## Purpose

`specone init` writes each app's stack (language, versions, test and lint
commands) once. If a repository later gains an app in another language, for
example a Go service added to a Python repository, or changes a version in a
manifest, nothing tells the owner: the new app has no test command and no
dependency audit until someone re-runs `specone stack detect` by hand. Tools
such as Dependabot and Renovate find new manifest files on their own; specone
should too, and say so as the next step, without changing files by itself.

## Requirements

- When `specone validate` runs with no spec IDs and a folder that `find_apps`
  returns is not covered by the config, the system shall warn
  `stack_new_app` and name the one command that adds it.
- When `specone validate` runs with no spec IDs and an app's detected runtime
  version or package manager differs from its confirmed stack.md, the system
  shall warn `stack_changed`.
- When `specone next` runs for the project and no other step applies, the
  system shall name the step that adds the new apps.
- When `specone stack detect --write` runs without `--app`, the system shall
  add every new app to the config and write its stack files unconfirmed.
- When the owner lists a folder in `ignore_apps`, the system shall treat it as
  covered.
- When `specone validate` or `specone next` runs, the system shall not change
  any file under `.specone/`.

## Acceptance criteria

### STACK-DRIFT-AC01: validate warns about a new app

- **Given** a project whose `.specone/config.toml` has at least one
  `[[apps]]` entry, and a folder that `find_apps` returns (a `go.mod`,
  `package.json`, Python manifest or stdlib package, at the same depth and
  skip rules as `specone init`) is not covered
- **When** `specone validate` runs with no spec IDs
- **Then** it reports one issue per such folder, in path order: severity
  `warning`, code `stack_new_app`, `spec_id` null, `file` the folder's first
  manifest in `detect_app` order (`pyproject.toml`, `setup.py`, `Pipfile`,
  `requirements*.txt` by name, then `package.json`, then `go.mod`; its
  `__init__.py` for a stdlib package), `line` null, a message naming the
  folder and every language found, in `detect_app` order (Python, Node,
  Go), hint `specone stack detect --write, or add the folder to ignore_apps
  in .specone/config.toml`; the exit code is the same as without the issue;
  with spec IDs, or with no `[[apps]]` entry, no `stack_new_app` is reported

### STACK-DRIFT-AC02: validate warns about a changed stack

- **Given** an `[[apps]]` app whose stack.md is readable and ends with
  `status: confirmed <date>`, and whose runtime version or package manager
  differs from what `specone stack detect` now finds for it
- **When** `specone validate` runs with no spec IDs
- **Then** it reports one issue per such app: severity `warning`, code
  `stack_changed`, `spec_id` null, `file` the app's stack.md, `line` null, a
  message naming the app and each differing value as it is in stack.md and
  as detected (a runtime or package manager on only one side differs and
  shows `-` on the other), hint `specone stack detect --app <app> --write`;
  the exit code is the same as without the issue; a difference only in
  dependencies or in the test command is not reported; an app with no
  stack.md, an unreadable one or one with `status: unconfirmed` gets no
  `stack_changed`

### STACK-DRIFT-AC03: Nothing changes by itself

- **Given** a project where `stack_new_app` or `stack_changed` applies
- **When** `specone validate` or `specone next` runs
- **Then** every file under `.specone/` stays byte-identical

### STACK-DRIFT-AC04: next names the step that adds new apps

- **Given** a project with at least one `[[apps]]` entry and a folder as in
  AC01, where no upgrade `init` step, spec step, adopt or prove step, or
  unconfirmed-stack step applies
- **When** `specone next` runs with no spec ID
- **Then** it returns `spec_id` null, action `init`, a reason naming the new
  folders in path order, `command` the init skill (as the other `init`
  steps), and `cli_command` `specone stack detect --write`; when any of those
  other steps applies, that step is returned instead

### STACK-DRIFT-AC05: detect --write adds the new apps

- **Given** a project with at least one `[[apps]]` entry and a folder as in
  AC01
- **When** `specone stack detect --write` runs without `--app`, with or
  without `--confirmed`
- **Then** one `[[apps]]` block per new folder, in path order, is appended at
  the end of `.specone/config.toml`, written as `specone init` writes one
  (name, path, kind and detected commands); no other config line changes;
  `.specone/config.toml` is listed in `updated`; the name is the first of
  these not already in `[[apps]]` nor given to another new app in this run:
  the `find_apps` name, the path with `/` replaced by `-` (the root folder's
  own name for `.`), then that name with `-2`, `-3`, ... appended, where a
  candidate counts only when it matches `^[A-Za-z0-9][A-Za-z0-9._-]*$` (an
  unsafe path name is slugged first); each new
  app's stack.md and stack-deps.md are written `status: unconfirmed`, also
  with `--confirmed` (a new app is never confirmed in the run that adds it);
  apps already in `[[apps]]` are written as CLI-STACK-AC04 says (with
  `--confirmed`) or as AC06 says (without it); when the new config text does
  not parse as TOML or does not list every old and new app exactly once, or
  the folder of `.specone/config.toml` resolves outside the project, nothing
  is written and the exit code is 1

### STACK-DRIFT-AC06: confirmed apps stay confirmed

- **Given** an `[[apps]]` app whose stack.md ends with
  `status: confirmed <date>`
- **When** `specone stack detect --write` runs without `--app` and without
  `--confirmed`
- **Then** its stack.md and stack-deps.md are rewritten with the detected
  values, their `updated:` and `Detected:` lines showing the run's date; when
  its `changed` list (CLI-STACK-AC04) has no runtime and no `package-manager`
  entry, both keep `status: confirmed <date>` with the old date; otherwise
  both are written `status: unconfirmed`

### STACK-DRIFT-AC07: The owner declines a folder

- **Given** `.specone/config.toml` has the top-level key
  `ignore_apps = ["examples/demo"]`, and `examples/demo` is a folder as in
  AC01
- **When** `specone validate`, `specone next` or `specone stack detect
  --write` runs
- **Then** `examples/demo` counts as covered: no `stack_new_app`, no AC04
  step, and no `[[apps]]` block is added for it; when `ignore_apps` is not a
  list of strings, it is ignored and `specone validate` with no spec IDs
  reports a warning
  `ignore_apps_invalid` (`spec_id` null, `file` `.specone/config.toml`,
  `line` null) naming the key, and `specone stack detect` adds the same code
  to its `warnings`

## Constraints and non-goals

- "Covered" means the folder equals the `path` of an `[[apps]]` entry as
  `apps_from_config` reads it, or an `ignore_apps` entry (same path form).
  The candidates are exactly what `find_apps` returns; this spec adds no
  skip rules of its own.
- AC05 and AC06 amend CLI-STACK-AC04 (`--write` without `--app` until now
  wrote only the configured apps, all `unconfirmed` without `--confirmed`);
  CLI-STACK gets a History line saying so when this spec is built. With
  `--app`, `--write` behaves as CLI-STACK-AC04 says. Without `--write`,
  nothing is added. The JSON `apps` list does not list the new folders (the
  stack-1 schema allows no extra field to mark them); their stack files are
  listed in `written`.
- `stack_changed` compares only the runtime version and the package manager.
  Dependencies are refreshed by the done step (CLI-STACK); the test command in
  the config wins over the detected one, so it is not compared.
- An `[[apps]]` entry that `apps_from_config` rejects: `specone validate`
  reports neither warning and `specone next` skips the AC04 step; both
  otherwise behave as today.
- `specone next` places the AC04 step after the unconfirmed-stack step
  (NEXT-ONE-STEP) and before `spec`; it reuses action `init`, so
  `docs/schemas/next-1.schema.json` does not change. docs/cli-json.md gets the
  new rule and the warning codes, docs/guide.md the `ignore_apps` setting and
  `docs/schemas/stack-1.schema.json` the `ignore_apps_invalid` code
  (DOCS-MATCH-CLI).
- The init skill, when `specone next` gives this step, runs its
  `cli_command`, then confirms each new app's stack as for a first detection.
- Speed (FAST-STATUS): `specone validate` uses the file list it already holds
  (one walk per command) and detects each configured app at most once per
  command from that list; `specone next` runs the check only when no other
  step applies, and compares `find_apps` folders with covered paths, reading
  no manifest beyond what `find_apps` reads.
- `specone status` reports neither warning.
- No new dependency.

## History

- 2026-12-12: Created (owner: "make sure future auto sync ... if same repo add
  other language"; "do what is better, make sure standard").
- 2026-12-12: Requirements reworded to the standard form "When <trigger>, the system shall <response>" (owner).
- 2026-12-14: Amended after the consistency review against v0.24.0 (owner: "amend, re-approve, build"); needs re-approval.
- 2026-12-15: Review sync: AC05 names an app only with a safe name (unsafe
  path names are slugged) and refuses a config folder outside the project;
  AC07's `ignore_apps_invalid` is reported by `specone validate` with no spec
  IDs. Needs re-approval.
- 2026-12-15: Done (full lane); change note changes/2026-12-15-stack-drift.md.
