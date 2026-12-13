---
id: ACTION-HARDENING
title: Review Action hardening from the v0.21.0 audit
status: active
owner: akmamun
app: action
code: [review/src/specone_review/inputs.py, review/src/specone_review/mapping.py]
tests: []
depends_on: [MINORS-CLEANUP]
last_reviewed: 2026-12-13
---

# Review Action hardening from the v0.21.0 audit

## Purpose

The final audit found two gaps in the review Action. It reads the project's
`.specone/config.toml` from the pull request checkout through a symlinked
`.specone` folder, and a spec or config file that is not UTF-8 stops the
Action with a Python traceback instead of a one-line error. This spec fixes
both, using the existing `head_file` helper.

## Users and scenarios

- A pull request in a repository that uses the review Action.

## Requirements

- When the Action reads `.specone/config.toml`, it shall read only a regular
  file inside the checkout.
- When a spec or config file is not UTF-8, the Action shall fail with a
  one-line error naming the file.

## Acceptance criteria

### ACTION-HARDENING-AC01: The config is read only from inside the checkout

- **Given** a checkout whose `.specone` folder, or `.specone/config.toml`, is
  a symlink leading outside the checkout
- **When** the Action reads the configured specs folder
- **Then** it ignores that file and uses the default, as when the file is
  missing; a regular file inside the checkout is read as before
- **And** a `config.toml` that is itself a symlink, or is larger than
  `MAX_CONFIG_BYTES`, is still ignored as today; a symlinked `.specone`
  folder is ignored even when it resolves inside the checkout

### ACTION-HARDENING-AC02: A non-UTF-8 file gives a one-line error

- **Given** a pull request where a `spec.md` (in the head or base tree), any
  other file the spec map reads as text, or `.specone/config.toml` holds
  bytes that are not UTF-8
- **When** the Action builds its spec map or reads the config
- **Then** it stops with the `ReviewError` exit code (1) and one
  `specone-review: error:` line naming the file's repo-relative path, and
  prints no Python traceback

## Constraints and non-goals

- No new dependency; reuse `head_file` (`review/src/specone_review/workspace.py`).
- Windows `..\` paths in `specs-path` are fixed by ACTION-IO (PR #88), not
  here.

## Glossary

- **Checkout:** the pull request's files as the Action's runner checked them
  out (`GITHUB_WORKSPACE`).
- **Spec map:** the Action's list of specs and the files each one names.
- **`head_file`:** the Action helper that returns a regular file inside the
  head tree, or None.

## Open questions

## History

- 2026-12-13: Created from the v0.21.0 final audit (owner: two fix specs in
  v0.21).
- 2026-12-13: Spec review applied (symlinked folder ignored; base tree and other mapped files covered).
- 2026-12-13: Done (full lane); change note changes/2026-12-13-action-hardening.md.
