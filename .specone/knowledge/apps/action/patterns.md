# Patterns (action)

## How we run git

- Use: `review/src/specone_review/cli.py:60` (the run builds one `Git(repo)` and passes it on)
- Helper: `Git` in `gitcmd.py` is the Action's one git runner; never call `subprocess` for git elsewhere
- Paths: `review/src/specone_review/gitcmd.py`, `review/src/specone_review/cli.py`

## How we print untrusted text to the job log

- Use: `review/src/specone_review/run.py:1282` (each log line goes through `log_line`)
- Helper: `log_line` in `errors.py` escapes line breaks, so a value from a pull request, an artifact or the model stays on one line
- Paths: `review/src/specone_review/errors.py`, `review/src/specone_review/run.py`

## How we call GitHub

- Use: `review/src/specone_review/fork.py:424` (`fetch_artifact` takes a `GitHubClient`)
- Helper: `GitHubClient` in `github.py` is the protocol of every GitHub call; take it as a parameter so tests pass a fake
- Paths: `review/src/specone_review/github.py`, `review/src/specone_review/fork.py`

## How we reject a bad Action input

- Use: `review/src/specone_review/inputs.py:122` (a value outside its choices)
- Helper: `_invalid` builds the one `InputError` text: the input name, the value and what is allowed
- Paths: `review/src/specone_review/inputs.py`

## How we find a file in the head tree

- Use: `review/src/specone_review/run.py:743` (also `review/src/specone_review/store.py:271`)
- Helper: `head_file` in `workspace.py` gives a regular file inside the head tree, or None for an absolute, `..` or NUL path, an outward symlink, a missing file or a folder; callers keep their own read
- Paths: `review/src/specone_review/workspace.py`, `review/src/specone_review/run.py`, `review/src/specone_review/fork.py`, `review/src/specone_review/store.py`

## How we resend a GitHub write that must not land twice

- Use: `review/src/specone_review/run.py:1126` (the SARIF upload goes through `publish.resend`)
- Helper: `resend` waits 2, 4 or 8 seconds after a server error or no reply, re-reads, and sends again only when the write is absent; idempotent calls retry inside `HttpGitHub`
- Paths: `review/src/specone_review/publish.py`, `review/src/specone_review/run.py`

## How we end the GitHub phase on a call that keeps failing

- Use: `review/src/specone_review/run.py:1048` (a failed read before publishing calls `github_stop`)
- Helper: `github_stop` in `publish.py` gives `github_rate_limit` or `github_error` naming the call; both fail closed and stop later writes
- Paths: `review/src/specone_review/publish.py`, `review/src/specone_review/run.py`

## How we keep secrets out of a model request

- Use: `review/src/specone_review/prompts.py:152` (`hunk_ids` drops hunks of secret-named files, also renamed ones; `review/src/specone_review/prompts.py:248` drops secret test files)
- Helper: `is_secret` and `mask_secret_values` in the Action's `secrets.py`, a copy of the CLI rules (the Action never imports the CLI); `test_review_secrets.py` keeps `DENYLIST` equal
- Paths: `review/src/specone_review/secrets.py`, `review/src/specone_review/prompts.py`
