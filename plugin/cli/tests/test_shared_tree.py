"""Tests for specs closed in one worktree (spec: SHARED-TREE).

Another spec's uncommitted record files (`review.sarif`, `pr.md`,
`changes/<name>.md`, and `spec.md` with unchanged AC and test-field hashes)
no longer make a spec dirty (AC01); every other uncommitted file still does
(AC02); `map --fill` never adds a path under `specs_dir` (AC03).
"""

from __future__ import annotations

import contextlib
import json
from pathlib import Path
from typing import Any
from unittest import mock

from tests.flow_support import spec_md, spec_rel, write_state
from tests.git_support import commit_all, git
from tests.support import PY, make_project, run_cli
from tests.test_done_shared_files import OTHER, PROGRESS, ReviewSide, commit_files
from tests.test_verify_once import SharedProofCase, clean_run
from tests.test_workflow import SPEC

SARIF = spec_rel(OTHER, "review.sarif")
RECORD_FILES: dict[str, str | None] = {
    SARIF: '{"runs": []}\n',
    spec_rel(OTHER, "pr.md"): "# OTHER\n\nSummary.\n",
    spec_rel(OTHER, "changes/2026-12-27-other.md"): "# Change\n",
    spec_rel(OTHER, "changes/a.md"): "# Change a, edited\n",
    spec_rel(OTHER): spec_md(OTHER) + "\n- 2026-12-27: Amended by DEMO: one more note.\n",
}
OTHER_AC = spec_md(OTHER).replace("- **Then**", "- **Then** now", 1)
STILL_DIRTY: dict[str, tuple[str, str]] = {
    "code": ("src/x.py", "x = 2\n"),
    "test": ("tests/test_new.py", "# covers nothing\n"),
    "docs": (PROGRESS, "# Progress\n\nmore\n"),
    "other design": (spec_rel(OTHER, "design.md"), "# Design\n\nmore\n"),
    "other AC changed": (spec_rel(OTHER), OTHER_AC),
    "new spec folder": (spec_rel("NEWSPEC"), spec_md("NEWSPEC")),
    "nested change": (spec_rel(OTHER, "changes/a/b.md"), "# Nested\n"),
    "non-md change": (spec_rel(OTHER, "changes/b.txt"), "text\n"),
    "config": (".specone/config.toml", "# changed\n"),
    "unparsable spec": (spec_rel(OTHER), "---\nid: [OTHER\n---\n# broken\n"),
}


def dirty_list(root: Path) -> list[str] | None:
    """The dirty list of DEMO (`dirty_feature_files`)."""
    from specone.project import load_project
    from specone.state import find_spec
    from specone.workflow import dirty_feature_files

    project = load_project(str(root))
    return dirty_feature_files(project, find_spec(project, SPEC))


def write(root: Path, files: dict[str, str | None]) -> None:
    """Writes (or, for None, deletes) files without committing them."""
    for rel, text in files.items():
        path = root / rel
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


class DirtyListCase(ReviewSide):
    """DEMO reviewed in git, with OTHER's files and the notes committed."""

    def base(self) -> Path:
        """Commits OTHER's base files plus a committed `review.sarif` and returns the root."""
        root = self.reviewed_c()
        commit_files(root, {SARIF: '{"old": true}\n', spec_rel(SPEC, "review.sarif"): None})
        self.add(root, [], lens="spec-compliance")
        self.add(root, [], lens="security")
        commit_files(root, {}, "review")
        return root

    def lenses_dirty(self, root: Path) -> list[str]:
        """Records both lenses and returns `last_review.dirty_lenses`."""
        self.add(root, [], lens="spec-compliance")
        self.add(root, [], lens="security")
        sarif = json.loads((root / spec_rel(SPEC, "review.sarif")).read_text("utf-8"))
        return sorted(sarif["runs"][0]["properties"]["last_review"].get("dirty_lenses") or [])

    def run_dirty(self, root: Path) -> bool:
        """Records a verify run of a passing command and returns its `dirty` field."""
        write_state(root, SPEC, state="verifying")
        code, payload = self.cli(
            root, "testrun", SPEC, "--phase", "verify", "--cmd", f'{PY} -c "pass"'
        )
        self.assertEqual(code, 0, payload)
        return bool(payload["run"]["dirty"])


class RecordFilesAC01Test(DirtyListCase):
    """SHARED-TREE-AC01: other specs' record files are not dirty."""

    def test_SHARED_TREE_AC01_record_files_leave_the_dirty_list(self) -> None:
        # SHARED-TREE-AC01: each record file, uncommitted or untracked, and all at once.
        for name, text in [*RECORD_FILES.items(), ("all", None)]:
            with self.subTest(file=name):
                root = self.base()
                write(root, RECORD_FILES if text is None else {name: text})
                self.assertEqual(dirty_list(root), [])

    def test_SHARED_TREE_AC01_deletes_renames_and_hidden_record_files(self) -> None:
        # SHARED-TREE-AC01 (Constraints): a deleted record file, a rename between two
        # record paths and an index-hidden one that differs from HEAD leave the list.
        root = self.base()
        (root / spec_rel(OTHER, "pr.md")).unlink()
        git(root, "mv", spec_rel(OTHER, "changes/a.md"), spec_rel(OTHER, "changes/b.md"))
        git(root, "update-index", "--skip-worktree", SARIF)
        write(root, {SARIF: '{"new": true}\n'})
        self.assertEqual(dirty_list(root), [])

    def test_SHARED_TREE_AC01_review_lens_not_dirty(self) -> None:
        # SHARED-TREE-AC01: `findings add` with A's uncommitted review.sarif.
        root = self.base()
        write(root, {SARIF: '{"new": true}\n'})
        self.assertEqual(self.lenses_dirty(root), [])

    def test_SHARED_TREE_AC01_testrun_not_dirty(self) -> None:
        # SHARED-TREE-AC01: a `testrun` record with A's uncommitted review.sarif.
        root = self.base()
        write(root, {SARIF: '{"new": true}\n'})
        self.assertFalse(self.run_dirty(root))

    def test_SHARED_TREE_AC01_done_guard_not_refused(self) -> None:
        # SHARED-TREE-AC01: the done guard with A's uncommitted review.sarif.
        root = self.base()
        write(root, {SARIF: '{"new": true}\n'})
        self.assertNotIn("done_uncommitted", self.done_refusals(root))


class SkipProvenAC01Test(SharedProofCase):
    """SHARED-TREE-AC01: `--skip-proven` reuse is not refused for record files."""

    def test_SHARED_TREE_AC01_skip_proven_reuses(self) -> None:
        # SHARED-TREE-AC01: VERIFY-ONCE-AC02 reuse with A's uncommitted review.sarif.
        root = self.committed()
        self.other(root, [clean_run(self.cmd, self.head(root))])
        self.verifying(root)
        commit_all(root, "states")
        self.other(root, [clean_run(self.cmd, self.head(root))])
        write(root, {SARIF: '{"new": true}\n'})
        code, payload = self.skip(root)
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload.get("proven_by"), OTHER, payload)
        self.assertFalse(self.marker.exists(), "the command ran")


class StillDirtyAC02Test(DirtyListCase):
    """SHARED-TREE-AC02: every other uncommitted file still counts."""

    def test_SHARED_TREE_AC02_other_files_stay_in_the_list(self) -> None:
        # SHARED-TREE-AC02: with A's record files also uncommitted, each other file counts.
        for name, (rel, text) in STILL_DIRTY.items():
            with self.subTest(case=name):
                root = self.base()
                write(root, {**RECORD_FILES, rel: text})
                self.assertIn(rel, dirty_list(root) or [])

    def test_SHARED_TREE_AC02_rename_across_the_line_and_own_entries(self) -> None:
        # SHARED-TREE-AC02: a rename from a code file to a record path counts, and a
        # record path that one of DEMO's own `code` entries matches counts.
        root = self.base()
        git(root, "mv", "src/x.py", spec_rel(OTHER, "changes/x.md"))
        self.assertIn("src/x.py", dirty_list(root) or [])
        git(root, "reset", "-q", "--hard")
        text = (root / spec_rel(SPEC)).read_text("utf-8")
        own = text.replace("owner: tester\n", f"owner: tester\ncode: [{SARIF}]\n", 1)
        commit_files(root, {spec_rel(SPEC): own})
        write(root, {SARIF: '{"new": true}\n'})
        self.assertEqual(dirty_list(root), [SARIF])

    def test_SHARED_TREE_AC02_each_use_behaves_as_today(self) -> None:
        # SHARED-TREE-AC02: A's uncommitted design.md keeps the lens and run dirty and
        # done refused.
        root = self.base()
        write(root, {SARIF: '{"new": true}\n', spec_rel(OTHER, "design.md"): "# more\n"})
        self.assertEqual(self.lenses_dirty(root), ["security", "spec-compliance"])
        self.assertTrue(self.run_dirty(root))
        self.assertIn("done_uncommitted", self.done_refusals(root))

    def test_SHARED_TREE_AC02_unknown_git_state_stays_dirty(self) -> None:
        # SHARED-TREE-AC02: DIRTY_UNKNOWN and DIRTY_OTHER_TREE pass through.
        from specone.workflow import DIRTY_OTHER_TREE, DIRTY_UNKNOWN

        root = self.base()
        for sentinel in (DIRTY_UNKNOWN, DIRTY_OTHER_TREE):
            with self.subTest(sentinel=sentinel):
                target = "specone.context.uncommitted_files"
                with mock.patch(target, return_value=[sentinel]):
                    self.assertEqual(dirty_list(root), [sentinel])


class ReviewFixesAC02Test(DirtyListCase):
    """SHARED-TREE-AC02 review fixes: worktree renames, `specs_dir` `.`, scope unchanged."""

    def test_SHARED_TREE_AC02_worktree_rename_to_record_path_counts(self) -> None:
        # SHARED-TREE-AC02 (review F7): a worktree rename (`git add -N` on the new path)
        # from a code file to a record path keeps the code file in the list.
        root = self.base()
        new = spec_rel(OTHER, "changes/x.md")
        (root / "src/x.py").rename(root / new)
        git(root, "add", "-N", new)
        self.assertIn("src/x.py", dirty_list(root) or [])

    def test_SHARED_TREE_AC02_worktree_rename_keeps_the_next_entry(self) -> None:
        # SHARED-TREE-AC02 (review F10): a work-tree rename whose old path starts with
        # R or C never hides the next status entry, a real code change.
        root = self.base()
        commit_files(root, {"README.md": "# Readme\n", "src/y.py": "y = 1\n"})
        new = spec_rel(OTHER, "changes/readme.md")
        (root / "README.md").rename(root / new)
        git(root, "add", "-N", new)
        write(root, {"src/y.py": "y = 2\n"})
        self.assertIn("src/y.py", dirty_list(root) or [])

    def test_SHARED_TREE_AC02_rename_leaves_review_scope_unchanged(self) -> None:
        # SHARED-TREE-AC02 (review F3): only the dirty list gains a rename's old path;
        # `changed_files` (review scope, quick-lane count) stays as before.
        from specone.context import changed_files
        from specone.project import load_project

        root = self.base()
        git(root, "mv", "src/x.py", spec_rel(OTHER, "changes/x.md"))
        self.assertNotIn("src/x.py", changed_files(load_project(str(root)), None) or [])

    def test_SHARED_TREE_AC02_specs_dir_root_docs_stay_dirty(self) -> None:
        # SHARED-TREE-AC02 (review F8): with `specs_dir = "."`, a folder whose spec.md
        # HEAD does not hold is no spec folder, so its pr.md still counts.
        root = make_project(
            self.tmp(),
            {
                ".specone/config.toml": 'specs_dir = "."\n',
                "demo/spec.md": spec_md(SPEC),
                "other/spec.md": spec_md(OTHER),
                "other/pr.md": "# OTHER\n",
                "docs/pr.md": "# docs\n",
            },
        )
        git(root, "init", "-q", "-b", "main")
        commit_all(root, "base")
        write(root, {"other/pr.md": "# OTHER, edited\n", "docs/pr.md": "# docs, edited\n"})
        self.assertEqual(dirty_list(root), ["docs/pr.md"])


class SkipProvenAC02Test(SharedProofCase):
    """SHARED-TREE-AC02 (review F4): `--skip-proven` still refuses for other files."""

    def test_SHARED_TREE_AC02_skip_proven_refused_for_other_design(self) -> None:
        # SHARED-TREE-AC02: A's uncommitted design.md refuses the reuse; the command runs.
        root = self.committed()
        self.verifying(root)
        commit_all(root, "states")
        self.other(root, [clean_run(self.cmd, self.head(root))])
        write(root, {SARIF: '{"new": true}\n', spec_rel(OTHER, "design.md"): "# more\n"})
        code, payload = self.skip(root)
        self.assertEqual(code, 0, payload)
        self.assertNotIn("proven_by", payload)
        self.assertTrue(self.marker.exists(), payload)


class MapFillAC03Test(DirtyListCase):
    """SHARED-TREE-AC03: `map --fill` leaves out the specs folder."""

    def fill(self, root: Path) -> dict[str, Any]:
        """Runs `specone map --fill DEMO --json` and returns its `fill`."""
        with contextlib.chdir(root):
            code, out, _err = run_cli(["map", "--fill", SPEC, "--json"])
        payload: dict[str, Any] = json.loads(out)
        self.assertEqual(code, 0, payload)
        return dict(payload["fill"])

    def test_SHARED_TREE_AC03_no_specs_dir_path_from_commits_or_changes(self) -> None:
        # SHARED-TREE-AC03: own commits and uncommitted changes under specs_dir add
        # nothing; other files are added.
        root = self.base()
        commit_files(
            root,
            {
                spec_rel(OTHER): RECORD_FILES[spec_rel(OTHER)],
                spec_rel(OTHER, "pr.md"): "# OTHER\n\nnew\n",
                "src/new.py": "n = 1\n",
            },
            f"feat({SPEC}): work",
        )
        write(root, {SARIF: '{"new": true}\n', spec_rel(OTHER, "changes/a.md"): "# x\n"})
        fill = self.fill(root)
        self.assertIn("src/new.py", fill["added"])
        under = [p for p in fill["code"] + fill["tests_left_out"] if p.startswith("specs/")]
        self.assertEqual(under, [], fill)

    def test_SHARED_TREE_AC03_existing_entries_kept(self) -> None:
        # SHARED-TREE-AC03: an entry already in the front matter stays.
        root = self.base()
        text = (root / spec_rel(SPEC)).read_text("utf-8")
        own = text.replace("owner: tester\n", f"owner: tester\ncode: [{SARIF}]\n", 1)
        commit_files(root, {spec_rel(SPEC): own, "src/new.py": "n = 1\n"}, f"feat({SPEC}): w")
        self.fill(root)
        self.assertIn(f"code: [{SARIF}, src/new.py]", (root / spec_rel(SPEC)).read_text("utf-8"))
