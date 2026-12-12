# Patterns (action)

## How we run git

- Use: `review/src/specone_review/cli.py:60` (the run builds one `Git(repo)` and passes it on)
- Helper: `Git` in `review/src/specone_review/gitcmd.py` (the one git runner of the Action; never call `subprocess` for git elsewhere)
- Paths: `review/src/specone_review/gitcmd.py`, `review/src/specone_review/cli.py`

<!-- source: review/src/specone_review/gitcmd.py:25, updated: 2026-12-12 -->

## How we print untrusted text to the job log

- Use: `review/src/specone_review/run.py:1216` (each log line goes through `log_line`)
- Helper: `log_line` in `review/src/specone_review/errors.py` (each line break becomes its `repr` escape, so a value from a pull request, an artifact or the model stays on one log line)
- Paths: `review/src/specone_review/errors.py`, `review/src/specone_review/run.py`

<!-- source: review/src/specone_review/errors.py:13, updated: 2026-12-12 -->

## How we call GitHub

- Use: `review/src/specone_review/fork.py:424` (`fetch_artifact` takes a `GitHubClient`)
- Helper: `GitHubClient` in `review/src/specone_review/github.py` (the protocol of every GitHub call; take it as a parameter so tests can pass a fake)
- Paths: `review/src/specone_review/github.py`

<!-- source: review/src/specone_review/github.py:97, updated: 2026-12-12 -->

## How we reject a bad Action input

- Use: `review/src/specone_review/inputs.py:109` (a value outside its choices)
- Helper: `_invalid` in `review/src/specone_review/inputs.py` (builds the one `InputError` text: the input name, the value and what is allowed)
- Paths: `review/src/specone_review/inputs.py`

<!-- source: review/src/specone_review/inputs.py:103, updated: 2026-12-12 -->

## How we find a file in the head tree

- Use: `review/src/specone_review/run.py:706` (`_texts`; also `review/src/specone_review/fork.py:243`, `review/src/specone_review/run.py:1116`, `review/src/specone_review/store.py:269`)
- Helper: `head_file` in `review/src/specone_review/workspace.py` (returns the resolved path of a regular file inside the head tree, or None for an absolute, empty or `..` path, a NUL byte, an outward symlink, a missing file or a folder; it only checks, so each caller keeps its own read)
- Paths: `review/src/specone_review/workspace.py`, `review/src/specone_review/fork.py`, `review/src/specone_review/run.py`, `review/src/specone_review/store.py`

<!-- source: review/src/specone_review/workspace.py:50, updated: 2026-12-12 -->
