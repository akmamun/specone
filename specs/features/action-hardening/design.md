# Design: Review Action hardening from the v0.21.0 audit (ACTION-HARDENING)

## Host plan

None.

## Approach

AC01: in `inputs.config_specs_dir`, also refuse when `root/.specone` is a symlink, and require the resolved config path to be inside `root.resolve()` (the `head_file` containment rule); the existing symlink, regular-file and size checks stay. AC02: `mapping._read` and the `spec.md` read at mapping.py:289, and `config_specs_dir`, catch `UnicodeDecodeError` and raise `ReviewError` naming the repo-relative path, so `cli.py` prints its one `specone-review: error:` line.

Rejected: reading with `errors="replace"` (a garbled spec would silently map wrong); calling `head_file` for the config (it allows an inside symlink, which AC01 refuses).

## Files to change

| File | Change | ACs |
|---|---|---|
| review/src/specone_review/inputs.py | refuse a symlinked `.specone` folder and an outside path; UnicodeDecodeError to ReviewError | ACTION-HARDENING-AC01, ACTION-HARDENING-AC02 |
| review/src/specone_review/mapping.py | UnicodeDecodeError to ReviewError in `_read` and the spec.md read | ACTION-HARDENING-AC02 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| Python stdlib `pathlib`, `tomllib` | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests in review/tests/test_action_hardening.py: a `.specone` folder symlink (outside and inside the checkout) and an outside `config.toml` symlink are ignored; a regular config is read; non-UTF-8 `spec.md` (head and base), another mapped text file and `config.toml` give one `specone-review: error:` line naming the path, exit 1, no traceback (covers: ACTION-HARDENING-AC01, ACTION-HARDENING-AC02; reuse: test_action_io.py and test_review_map.py helpers (review/tests/test_review_map.py))
- [x] 2.1 inputs.py: folder symlink and containment checks; decode error (covers: ACTION-HARDENING-AC01, ACTION-HARDENING-AC02; reuse: config_specs_dir (review/src/specone_review/inputs.py:84))
- [x] 2.2 mapping.py: decode errors to ReviewError (covers: ACTION-HARDENING-AC02; reuse: ReviewError (review/src/specone_review/errors.py:29))
