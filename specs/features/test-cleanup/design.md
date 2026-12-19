# Design: Robust temp folder cleanup in the test suite (TEST-CLEANUP)

## Host plan

None.

## Approach

- `git_env()` adds three more `GIT_CONFIG_KEY_n` pairs (`gc.auto=0`, `maintenance.auto=false`, `core.fsmonitor=false`) and raises `GIT_CONFIG_COUNT` to 5.
- `rmtree_force()` catches `OSError` with `errno.ENOTEMPTY` from the first removal, sleeps 0.1 s, removes once more, and on a second failure raises `OSError` naming the folder and the files left in it.
- `test_dist.py` temp folders holding git repositories use a `TemporaryDirectory(delete=False)`-free pattern: `tempfile.mkdtemp()` plus `addCleanup(rmtree_force, path)`.
- The direct `subprocess.run(["git", ...])` calls in `test_approve_no_id.py`, `test_hardening.py` and `test_windows.py` pass `env=git_env()`.

## Files to change

| File | Change | ACs |
|---|---|---|
| plugin/cli/tests/git_support.py | three more git config keys | AC01 |
| plugin/cli/tests/support.py | ENOTEMPTY retry and diagnostic | AC01 |
| plugin/cli/tests/test_dist.py | temp git repos removed by rmtree_force | AC01 |
| plugin/cli/tests/test_approve_no_id.py | git calls use git_env() | AC01 |
| plugin/cli/tests/test_hardening.py | git calls use git_env() | AC01 |
| plugin/cli/tests/test_windows.py | git calls use git_env() | AC01 |

## Stack check

| Library or API | Version in use | How it was verified |
|---|---|---|
| python (`shutil`, `errno`, `tempfile`) | >=3.11 | stack.md |

## New dependencies

None.

## Tasks

- [x] 1.1 Write failing tests for git_env keys and the rmtree_force retry and diagnostic, in plugin/cli/tests/test_test_cleanup.py (covers: TEST-CLEANUP-AC01)
- [x] 2.1 Extend git_env and rmtree_force; move test_dist temp repos and the direct git calls to the helpers (covers: TEST-CLEANUP-AC01; reuse: git_env (plugin/cli/tests/git_support.py:23), rmtree_force (plugin/cli/tests/support.py:59))
