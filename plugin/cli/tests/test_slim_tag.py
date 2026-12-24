"""Tests for the slim pinned install tag `dist-vX.Y.Z` (SLIM-TAG).

AC01 runs `scripts/slim_tag.sh` for real in a temporary clone whose `origin`
is a local bare repository; the specone repository is never touched.
"""

from __future__ import annotations

import fnmatch
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any, cast

import tests.test_make_release as make_release
from tests.git_support import REPO, commit_all, git, git_env
from tests.test_ci_hygiene import cli_version

SCRIPT = REPO / "scripts" / "slim_tag.sh"
WORKFLOW = REPO / ".github" / "workflows" / "release.yml"
TAG = "v9.8.7"
SHA = "a" * 40
OTHER_SHA = "b" * 40
BASH = shutil.which("bash")


@unittest.skipIf(BASH is None, "bash not found")
class SlimTagScriptAC01Test(unittest.TestCase):
    """SLIM-TAG-AC01: the dist commit gets an annotated dist-<tag>, pushed atomically."""

    def setUp(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.origin = tmp / "origin.git"
        git(tmp, "init", "-q", "--bare", str(self.origin))
        self.work = tmp / "work"
        self.work.mkdir()
        git(self.work, "init", "-q")
        (self.work / "a.txt").write_text("one\n", encoding="utf-8")
        commit_all(self.work, "first")
        git(self.work, "branch", "-M", "dist")
        git(self.work, "remote", "add", "origin", str(self.origin))
        git(self.work, "push", "-q", "origin", "dist")
        (self.work / "a.txt").write_text("two\n", encoding="utf-8")
        commit_all(self.work, "release build")
        self.built = git(self.work, "rev-parse", "dist")

    def run_script(self, sha: str) -> subprocess.CompletedProcess[str]:
        assert BASH is not None
        return subprocess.run(
            [BASH, str(SCRIPT), TAG, sha],
            cwd=self.work,
            capture_output=True,
            text=True,
            env=git_env(),
            check=False,
        )

    def remote(self, ref: str) -> str:
        return git(self.origin, "rev-parse", "--verify", "--quiet", ref)

    def test_SLIM_TAG_AC01_fresh_run_pushes_branch_and_annotated_tag(self) -> None:
        proc = self.run_script(SHA)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(self.remote("refs/heads/dist"), self.built)
        slim = f"refs/tags/dist-{TAG}"
        self.assertEqual(git(self.origin, "cat-file", "-t", slim), "tag", "not annotated")
        self.assertEqual(self.remote(f"{slim}^{{commit}}"), self.built)
        tagger = git(self.origin, "for-each-ref", "--format=%(taggername)", slim)
        self.assertEqual(tagger, "github-actions[bot]")
        message = git(self.origin, "for-each-ref", "--format=%(contents)", slim)
        self.assertIn(TAG, message)
        self.assertIn(f"Source-Commit: {SHA}", message)

    def test_SLIM_TAG_AC01_rerun_of_same_build_pushes_nothing(self) -> None:
        self.assertEqual(self.run_script(SHA).returncode, 0)
        slim = f"refs/tags/dist-{TAG}"
        before = (self.remote(slim), self.remote("refs/heads/dist"))
        proc = self.run_script(SHA)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual((self.remote(slim), self.remote("refs/heads/dist")), before)

    def test_SLIM_TAG_AC01_existing_tag_of_other_build_fails_and_pushes_nothing(self) -> None:
        self.assertEqual(self.run_script(OTHER_SHA).returncode, 0)
        slim = f"refs/tags/dist-{TAG}"
        tag_before = self.remote(slim)
        (self.work / "a.txt").write_text("three\n", encoding="utf-8")
        commit_all(self.work, "another build")
        git(self.work, "tag", "-d", f"dist-{TAG}")
        proc = self.run_script(SHA)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertIn(f"dist-{TAG}", proc.stdout + proc.stderr)
        self.assertEqual(self.remote(slim), tag_before)
        self.assertEqual(self.remote("refs/heads/dist"), self.built)

    def plant(self, *args: str) -> str:
        """Pushes a `dist-<tag>` made by hand, as someone with write access could."""
        message = f"specone {TAG}\n\nSource-Commit: {SHA}"
        git(self.work, "tag", *args, f"dist-{TAG}", "dist", *(["-m", message] if args else []))
        git(self.work, "push", "-q", "origin", f"refs/tags/dist-{TAG}")
        git(self.work, "tag", "-d", f"dist-{TAG}")
        return self.remote(f"refs/tags/dist-{TAG}")

    def test_SLIM_TAG_AC01_planted_tags_are_not_taken_as_a_rerun(self) -> None:
        # SLIM-TAG-AC01 (review F5): a re-run keeps only an annotated tag by
        # github-actions[bot] on a commit of the published `dist`; anything else fails.
        cases = {
            "lightweight": (),
            "other tagger": ("-a",),
        }
        for name, args in cases.items():
            with self.subTest(case=name):
                self.setUp()
                if name == "lightweight":
                    git(self.work, "commit", "-q", "--amend", "-m", f"Source-Commit: {SHA}")
                planted = self.plant(*args)
                proc = self.run_script(SHA)
                self.assertNotEqual(proc.returncode, 0, proc.stdout)
                self.assertIn(f"dist-{TAG}", proc.stdout + proc.stderr)
                self.assertEqual(self.remote(f"refs/tags/dist-{TAG}"), planted)

    def test_SLIM_TAG_AC01_tag_off_published_dist_is_not_a_rerun(self) -> None:
        # SLIM-TAG-AC01 (review F5): a bot-made tag whose commit is not in the
        # remote `dist` history is refused.
        env = git_env({"GIT_COMMITTER_NAME": "github-actions[bot]"})
        message = f"specone {TAG}\n\nSource-Commit: {SHA}"
        git(self.work, "tag", "-a", f"dist-{TAG}", "dist", "-m", message, env=env)
        git(self.work, "push", "-q", "origin", f"refs/tags/dist-{TAG}")
        git(self.work, "tag", "-d", f"dist-{TAG}")
        proc = self.run_script(SHA)
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(self.remote("refs/heads/dist"), git(self.work, "rev-parse", "dist~1"))


class SlimTagWorkflowAC01Test(unittest.TestCase):
    """SLIM-TAG-AC01: the release workflow pushes through the script, never forced."""

    def test_SLIM_TAG_AC01_workflow_calls_script_without_force(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        self.assertTrue(
            re.search(r'scripts/slim_tag\.sh "\$TAG" "\$SHA"', text), "script call missing"
        )
        self.assertTrue("SHA: ${{ github.sha }}" in text, f"{'SHA: ${{ github.sha }}'!r} missing")
        self.assertFalse("--force" in text, "--force in workflow")
        self.assertFalse(re.search(r"push origin dist\b", text), "plain dist push left")
        script = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("push --atomic", script)
        self.assertNotIn("--force", script)
        pushes = [line for line in script.splitlines() if re.search(r"\bgit push\b", line)]
        self.assertEqual(len(pushes), 1, pushes)
        self.assertNotIn("+", pushes[0].replace("--atomic", ""), "forced refspec")
        self.assertIn('"refs/heads/dist:refs/heads/dist"', pushes[0])

    def test_SLIM_TAG_AC01_tag_trigger_ignores_dist_tags(self) -> None:
        text = WORKFLOW.read_text(encoding="utf-8")
        found = re.search(r"tags:\s*\[([^\]]*)\]", text)
        self.assertIsNotNone(found)
        assert found is not None
        patterns = [p.strip().strip("\"'") for p in found.group(1).split(",")]
        self.assertTrue(any(fnmatch.fnmatchcase("v0.30.0", p) for p in patterns))
        self.assertFalse(any(fnmatch.fnmatchcase("dist-v0.30.0", p) for p in patterns))


PLUGIN_LINE = re.compile(r"/plugin install|/plugin marketplace add|claude plugin")
DOC_FILES = (
    "README.md",
    "docs/install.md",
    "docs/contract.md",
    "docs/troubleshooting.md",
    "CONTRIBUTING.md",
)


class DocsPinAC02Test(unittest.TestCase):
    """SLIM-TAG-AC02 (amended by INSTALL-DIST): plugin installs use `#dist`.

    Only the pin note of docs/install.md shows `#dist-v<__version__>`.
    """

    def test_SLIM_TAG_AC02_plugin_refs_use_dist_outside_pin_note(self) -> None:
        # INSTALL-DIST-AC01: the ref is `#dist`, except `#dist-v<version>` in the pin note.
        version = cli_version()
        for rel in DOC_FILES:
            text = (REPO / rel).read_text(encoding="utf-8")
            outside = re.sub(r"(?ms)^### Pin a version\n.*?(?=^#{1,3} |\Z)", "", text)
            with self.subTest(file=rel):
                plugin_lines = [line for line in outside.splitlines() if PLUGIN_LINE.search(line)]
                for line in plugin_lines:
                    for ref in re.findall(r"visieai/specone#([\w.+-]+)", line):
                        self.assertEqual(ref, "dist", line)
                self.assertFalse(f"#v{version}" in text, f"#v{version} still pinned")
        install = (REPO / "docs/install.md").read_text(encoding="utf-8")
        pin = re.search(r"(?ms)^### Pin a version\n(.*?)(?=^#{1,3} |\Z)", install)
        self.assertIsNotNone(pin, "'### Pin a version' missing in docs/install.md")
        assert pin is not None
        self.assertTrue(
            f"visieai/specone#dist-v{version}" in pin.group(1),
            f"{f'visieai/specone#dist-v{version}'!r} missing in the pin note",
        )

    def test_SLIM_TAG_AC02_contract_says_what_the_slim_tag_holds(self) -> None:
        text = " ".join((REPO / "docs/contract.md").read_text(encoding="utf-8").split())
        self.assertTrue("dist-v" in text, f"{'dist-v'!r} missing")
        self.assertTrue(
            re.search(r"same files as the `dist` branch", text), "content sentence missing"
        )
        self.assertTrue(re.search(r"no tests", text), "no tests missing")

    def test_SLIM_TAG_AC02_uv_and_action_pins_unchanged(self) -> None:
        version = cli_version()
        install = (REPO / "docs/install.md").read_text(encoding="utf-8")
        self.assertTrue(f"@v{version}" in install, f"{f'@v{version}'!r} missing")
        self.assertFalse(f"@dist-v{version}#subdirectory" in install, "uv pin changed")


class MakeReleaseMovesSlimPinAC03Test(unittest.TestCase):
    """SLIM-TAG-AC03: `make release` moves `#dist-v<old>` to `#dist-v<new>`."""

    # The MAKE-RELEASE fixture, without collecting its tests a second time.
    def repo(self) -> Path:
        return make_release.MakeReleaseTest.repo(cast(Any, self))

    def release(self, root: Path, version: str) -> tuple[int, str]:
        return make_release.MakeReleaseTest.release(cast(Any, self), root, version)

    def test_SLIM_TAG_AC03_release_moves_dist_pins(self) -> None:
        root = self.repo()
        readme = root / "README.md"
        readme.write_text(
            readme.read_text(encoding="utf-8")
            + f"/plugin install specone --marketplace visieai/specone#dist-v{make_release.OLD}\n",
            encoding="utf-8",
        )
        commit_all(root, "pin")
        code, out = self.release(root, make_release.NEW)
        self.assertEqual(code, 0, out)
        text = readme.read_text(encoding="utf-8")
        self.assertTrue(
            f"visieai/specone#dist-v{make_release.NEW}" in text,
            f"{f'visieai/specone#dist-v{make_release.NEW}'!r} missing",
        )
        self.assertFalse(f"dist-v{make_release.OLD}" in text, "old pin left")


class ContributingAC04Test(unittest.TestCase):
    """SLIM-TAG-AC04: the release rules name the slim tag."""

    def test_SLIM_TAG_AC04_contributing_names_slim_tag_and_ruleset(self) -> None:
        # SLIM-TAG-AC04 (amended by INSTALL-DIST, INSTALL-DIST-AC01): the docs install
        # from `#dist` and show the `dist-vX.Y.Z` tag in the pin note.
        text = " ".join((REPO / "CONTRIBUTING.md").read_text(encoding="utf-8").split())
        self.assertTrue("dist-vX.Y.Z" in text, f"{'dist-vX.Y.Z'!r} missing")
        self.assertTrue(
            re.search(r"tags the `dist` commit `dist-vX\.Y\.Z`", text), "tag on dist commit"
        )
        self.assertTrue(
            re.search(r"no deleting, moving or force-pushing a `v\*` or `dist-v\*` tag", text),
            "dist-v* ruleset rule missing",
        )
        self.assertFalse(re.search(r"docs pin `#dist-vX\.Y\.Z`", text), "docs still pin the tag")
        self.assertFalse(re.search(r"plugin installs `#dist-v\d", text), "plugin installs pinned")
        self.assertTrue(re.search(r"`#dist`", text), "docs install from `#dist` not said")
        self.assertTrue(
            re.search(r"pin (note|a version)", text, re.I), "pin note of dist-vX.Y.Z not named"
        )
