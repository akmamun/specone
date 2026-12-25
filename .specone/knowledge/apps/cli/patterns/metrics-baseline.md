# Patterns (cli): METRICS-BASELINE

## How we read a JSON record file safely

- Use: `plugin/cli/src/specone/state.py:435` (`load_state`; also `plugin/cli/src/specone/metrics.py:81` `load_metrics` and `plugin/cli/src/specone/findings.py:423`)
- Helper: `read_text_bounded` in `plugin/cli/src/specone/secrets.py` (refuses a symlink, FIFO or secret name and a file over `MAX_TEXT_BYTES` = 1 MB by raising OSError). Return the default on `FileNotFoundError`. Catch `(OSError, UnicodeDecodeError)` as `cannot read it` and `(ValueError, RecursionError)` around `json.loads` as `not valid JSON`. Each case raises a `SpeconeError` that names the file by its project-relative path. Never use `path.read_text` for these files.
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/metrics.py`, `plugin/cli/src/specone/findings.py`, `plugin/cli/src/specone/secrets.py`

<!-- source: plugin/cli/src/specone/secrets.py:365, updated: 2026-12-12 -->

## How a command over many specs keeps one bad spec from failing the rest

- Use: `plugin/cli/src/specone/metrics.py:394` (`project_summary`)
- Helper: wrap each spec's `load_state` / `load_metrics` and its value checks in `try ... except SpeconeError`. Append `{"id", "message"}` to `unreadable`, skip that spec and go on. Return `unreadable` sorted by ID and exit 1 when it is not empty. A `spec.md` that cannot be loaded (the `_failures` of `load_specs`) is left out, as `specone status` does.
- Paths: `plugin/cli/src/specone/metrics.py`

<!-- source: plugin/cli/src/specone/metrics.py:363, updated: 2026-12-12 -->

## How we count failed verify rounds

- Use: `plugin/cli/src/specone/metrics.py:323` (lifetime `verify_rounds_total`; also `plugin/cli/src/specone/state.py:1133` `verify_rounds` for the rounds not yet answered)
- Helper: `failed_verify_stays` in `plugin/cli/src/specone/state.py`: one entry per stay in `verifying` that holds a failed or timed-out `verify` run (not a `proven_by` copy) or ended with a move to `implementing` noted `verify failed:`; a stay counts once. Never count verify rounds inline.
- Paths: `plugin/cli/src/specone/state.py`, `plugin/cli/src/specone/metrics.py`

<!-- source: plugin/cli/src/specone/state.py:1082, updated: 2026-12-25 -->
