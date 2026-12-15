## How init writes into a user-owned file safely

- Use: `plugin/cli/src/specone/init.py:993` (plan-time check in `claude_md_file`, then a write-time re-check: create with `O_CREAT|O_EXCL|O_NOFOLLOW`; update through `tempfile.mkstemp` in the same folder, keep the file mode, then `os.replace`; on failure return the reason, list the file as skipped and warn)
- Helper: `write_claude_md` (with `_claude_md_unsafe`) in `plugin/cli/src/specone/init.py`
- Warning text from an `OSError` uses `error.strerror or 'an OS error'`, never the whole exception: an `OSError` with a filename carries the absolute path
- Paths: `plugin/cli/src/specone/init.py`
<!-- source: plugin/cli/src/specone/init.py:993, updated: 2026-12-15 -->
