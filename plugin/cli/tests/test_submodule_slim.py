"""Tests for the teammates' slim submodule lines in docs/install.md (spec: SUBMODULE-SLIM).

SUBMODULE-SLIM-AC01: after the person-who-adds lines of DIST-SIZE-AC05, the
`## Team: git submodule` section shows teammates a shallow clone of `dist` into
`tools/specone`, then `git submodule update --init --depth 1`, plus the
`file://` lines for a local folder, a note on `git clone --recursive` and the
already-filled case. A round trip with a local specone repository (default
branch `main`, plus `dist` and one more branch) runs the teammate lines read
from the docs: the submodule holds only `dist`.

SUBMODULE-SLIM-AC02: after the team records a newer `dist` commit, the
teammate pulls and runs the update line from the docs; the submodule moves to
the new commit and still holds only `dist`.

URLs come from `Path.as_uri()` and every git call sets
`protocol.file.allow=always`, so it runs on every OS.
"""

from __future__ import annotations

import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specone.init import Launcher, render_launcher
from tests.git_support import git, git_env
from tests.support import rmtree_force
from tests.test_dist_size_submodule import (
    ADD,
    CLONE,
    CONFIG,
    FILE_OK,
    INSTALL,
    LOCAL_CLONE,
    REMOTE,
    SECTION,
    norm,
)

UPDATE = "git submodule update --init --depth 1"
LOCAL_UPDATE = "git -c protocol.file.allow=always submodule update --init --depth 1"


def section_body() -> str:
    """Reads the team submodule section of docs/install.md, unnormalized.

    DIST-SIZE's `section_lines` drops blank lines, which the code-fence and
    paragraph parsing here need.

    Returns:
        The raw section text after its heading; empty when it is missing.
    """
    text = INSTALL.read_text(encoding="utf-8")
    start = text.find(SECTION)
    if start < 0:
        return ""
    rest = text[start + len(SECTION) :]
    end = rest.find("\n## ")
    return rest if end < 0 else rest[:end]


def commands() -> list[str]:
    """Lists the commands of the section in reading order.

    Code-block lines and inline backtick spans both count.

    Returns:
        Whitespace-normalized commands.
    """
    out: list[str] = []
    in_code = False
    for line in section_body().splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            if line.strip():
                out.append(norm(line))
        else:
            out.extend(norm(span) for span in re.findall(r"`([^`]+)`", line))
    return out


def paragraphs() -> list[str]:
    """Splits the section prose into bullets and paragraphs.

    Returns:
        Whitespace-normalized blocks.
    """
    blocks = re.split(r"\n\s*\n|\n- ", section_body())
    return [norm(b) for b in blocks if b.strip()]


def index_after(items: list[str], wanted: str, after: int) -> int:
    """Finds the first exact item after a position.

    Args:
        items: Normalized commands.
        wanted: The command.
        after: Search starts after this index.

    Returns:
        The index, or -1.
    """
    for i in range(after + 1, len(items)):
        if items[i] == wanted:
            return i
    return -1


class SubmoduleSlimDocsTest(unittest.TestCase):
    """SUBMODULE-SLIM-AC01: the teammate lines in docs/install.md."""

    def test_SUBMODULE_SLIM_AC01_teammate_lines_follow_dist_size_lines(self) -> None:
        # SUBMODULE-SLIM-AC01: Then clause (clone dist, then update --depth 1, after AC05 lines).
        cmds = commands()
        self.assertTrue(cmds, f"{SECTION} missing from docs/install.md")
        config = index_after(cmds, CONFIG, -1)
        self.assertGreaterEqual(config, 0, "the DIST-SIZE-AC05 shallow config line is missing")
        clone = index_after(cmds, CLONE, config)
        self.assertGreater(clone, config, "no teammate clone line of dist after the AC05 lines")
        update = index_after(cmds, UPDATE, clone)
        self.assertGreater(update, clone, f"`{UPDATE}` must follow the teammate clone line")

    def test_SUBMODULE_SLIM_AC01_local_folder_teammate_lines(self) -> None:
        # SUBMODULE-SLIM-AC01: And clause (file:// clone and update lines).
        cmds = commands()
        clone = index_after(cmds, LOCAL_CLONE, -1)
        self.assertGreaterEqual(clone, 0, f"local clone line missing: {LOCAL_CLONE}")
        update = index_after(cmds, LOCAL_UPDATE, clone)
        self.assertGreater(update, clone, f"local update line missing: {LOCAL_UPDATE}")

    def test_SUBMODULE_SLIM_AC01_recursive_clone_note(self) -> None:
        # SUBMODULE-SLIM-AC01: And clause (`git clone --recursive` works, fetches every branch).
        hit = [
            p
            for p in paragraphs()
            if "git clone --recursive" in p and re.search(r"\bevery\b", p, re.IGNORECASE)
        ]
        self.assertTrue(
            hit, "no sentence says `git clone --recursive` downloads every specone branch"
        )

    def test_SUBMODULE_SLIM_AC01_fresh_clone_and_already_filled_note(self) -> None:
        # SUBMODULE-SLIM-AC01: And clause (fresh clone only; already filled runs only the update).
        hit = [
            p
            for p in paragraphs()
            if re.search(r"\bfresh\b", p, re.IGNORECASE)
            and re.search(r"\balready\b", p, re.IGNORECASE)
            and UPDATE in p
        ]
        self.assertTrue(
            hit,
            "no sentence says the two lines are for a fresh clone and an already filled "
            f"`tools/specone` runs only `{UPDATE}`",
        )

    def test_SUBMODULE_SLIM_AC02_update_after_pull_has_depth_1(self) -> None:
        # SUBMODULE-SLIM-AC02: When clause (the update line the section shows for teammates).
        update = [p for p in paragraphs() if p.startswith("**Update:**")]
        self.assertTrue(update, "the **Update:** bullet is missing")
        self.assertIn(UPDATE, update[0], f"teammates' update after a pull must be `{UPDATE}`")
        self.assertNotIn(
            "`git submodule update --init`", update[0], "a teammate update line lacks --depth 1"
        )


class SubmoduleSlimLauncherHintTest(unittest.TestCase):
    """SUBMODULE-SLIM-AC01: the launcher's empty-submodule hint gives the teammate lines."""

    def test_SUBMODULE_SLIM_AC01_launcher_hint_gives_teammate_lines(self) -> None:
        # SUBMODULE-SLIM-AC01: Then and And clauses, as the launcher hint (fix 2026-12-25).
        with tempfile.TemporaryDirectory() as tmp:
            launcher = Path(tmp) / ".specone" / "bin" / "specone"
            launcher.parent.mkdir(parents=True)
            target = "../../tools/specone/cli/bin/specone"
            launcher.write_text(render_launcher(Launcher("relative", target)), encoding="utf-8")
            done = subprocess.run(
                [sys.executable, str(launcher), "status"],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        out = norm(done.stdout + done.stderr)
        for line in (CLONE, UPDATE, LOCAL_CLONE, LOCAL_UPDATE):
            self.assertIn(f"`{line}`", out)
        self.assertNotIn("--recursive", out)


class SubmoduleSlimRoundTripTest(unittest.TestCase):
    """SUBMODULE-SLIM-AC01, AC02: the teammate lines fetch only dist."""

    def setUp(self) -> None:
        if shutil.which("git") is None:
            self.skipTest("git is not installed")
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(rmtree_force, self.tmp)

    def commit(self, repo: Path, name: str, text: str) -> str:
        """Writes one file and commits it.

        Args:
            repo: The repository.
            name: The file name.
            text: Its content.

        Returns:
            The new commit ID.
        """
        (repo / name).write_text(text, encoding="utf-8")
        git(repo, "add", name)
        git(repo, "commit", "-q", "-m", text.strip())
        return git(repo, "rev-parse", "HEAD")

    def argv(self, line: str, url: str) -> list[str]:
        """Turns a docs line into git arguments with the local URL.

        Args:
            line: A docs command starting with `git`.
            url: The URL that replaces the public specone URL.

        Returns:
            The argv without the leading `git`.
        """
        return [url if w == REMOTE else w for w in shlex.split(line)][1:]

    def team_lines(self) -> list[str]:
        """Reads the DIST-SIZE-AC05 clone, add and config lines from the docs."""
        cmds = commands()
        found = [next((c for c in cmds if c == want), "") for want in (CLONE, ADD, CONFIG)]
        self.assertTrue(all(found), "the DIST-SIZE-AC05 lines are missing from the docs")
        return found

    def teammate_lines(self) -> list[str]:
        """Reads the two teammate lines (clone after the AC05 lines, then update)."""
        cmds = commands()
        config = index_after(cmds, CONFIG, -1)
        clone = index_after(cmds, CLONE, config) if config >= 0 else -1
        update = index_after(cmds, UPDATE, clone) if clone >= 0 else -1
        self.assertGreaterEqual(clone, 0, "the docs have no teammate clone line after AC05")
        self.assertGreaterEqual(update, 0, f"the docs have no `{UPDATE}` after the teammate clone")
        return [cmds[clone], cmds[update]]

    def pull_update_line(self) -> str:
        """Reads the teammates' update line after a pull from the **Update:** bullet."""
        bullet = next((p for p in paragraphs() if p.startswith("**Update:**")), "")
        self.assertIn(UPDATE, bullet, f"the **Update:** bullet has no `{UPDATE}` for teammates")
        return UPDATE

    def assert_only_dist(self, sub: Path, absent: list[str]) -> None:
        """Checks the submodule tracks only origin/dist and lacks other branch tips."""
        refs = git(sub, *FILE_OK, "for-each-ref", "--format=%(refname)", "refs/remotes")
        self.assertEqual(refs.split(), ["refs/remotes/origin/dist"], "fetched more than dist")
        for sha in absent:
            found = subprocess.run(
                ["git", *FILE_OK, "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=sub,
                env=git_env(),
                capture_output=True,
                check=False,
            )
            self.assertNotEqual(found.returncode, 0, f"submodule holds non-dist commit {sha}")

    def test_SUBMODULE_SLIM_AC01_teammate_lines_fetch_only_dist_round_trip(self) -> None:
        # SUBMODULE-SLIM-AC01: And clause (round trip with main, dist and one more branch).
        # SUBMODULE-SLIM-AC02: Then clause (after a pull the update keeps only dist).
        source = self.tmp / "specone"
        source.mkdir()
        git(source, *FILE_OK, "init", "-q")
        git(source, "symbolic-ref", "HEAD", "refs/heads/main")  # default branch is not dist
        self.commit(source, "README.md", "main 1\n")
        git(source, "checkout", "-q", "-b", "dist")
        self.commit(source, "launcher", "dist 1\n")
        self.commit(source, "launcher", "dist 2\n")
        git(source, "checkout", "-q", "main")
        main_tip = self.commit(source, "README.md", "main 2\n")
        git(source, "checkout", "-q", "-b", "other")
        other_tip = self.commit(source, "other.txt", "other 1\n")
        git(source, "checkout", "-q", "main")
        url = source.as_uri()

        team = self.tmp / "app"
        team.mkdir()
        git(team, *FILE_OK, "init", "-q")
        self.commit(team, "app.txt", "app\n")
        for line in self.team_lines():
            git(team, *FILE_OK, *self.argv(line, url))
        git(team, *FILE_OK, "add", ".gitmodules", "tools/specone")
        git(team, *FILE_OK, "commit", "-q", "-m", "chore: add specone")
        recorded = git(team, "rev-parse", "HEAD:tools/specone")

        git(source, "checkout", "-q", "dist")
        self.commit(source, "launcher", "dist 3\n")  # dist moved on
        git(source, "checkout", "-q", "main")

        # SUBMODULE-SLIM-AC01: teammate clones without --recursive, runs the two docs lines.
        git(self.tmp, *FILE_OK, "clone", "-q", team.as_uri(), "mate")
        mate = self.tmp / "mate"
        for line in self.teammate_lines():
            git(mate, *FILE_OK, *self.argv(line, url))
        sub = mate / "tools" / "specone"
        self.assertEqual(git(sub, *FILE_OK, "rev-parse", "HEAD"), recorded)
        self.assertEqual(git(sub, *FILE_OK, "rev-parse", "--is-shallow-repository"), "true")
        self.assert_only_dist(sub, [main_tip, other_tip])

        # SUBMODULE-SLIM-AC02: team records a newer dist commit; teammate pulls and updates.
        git(source, "checkout", "-q", "dist")
        self.commit(source, "launcher", "dist 4\n")
        git(source, "checkout", "-q", "main")
        git(team, *FILE_OK, "submodule", "update", "--remote", "tools/specone")
        git(team, *FILE_OK, "add", "tools/specone")
        git(team, *FILE_OK, "commit", "-q", "-m", "chore: update specone")
        newer = git(team, "rev-parse", "HEAD:tools/specone")
        self.assertNotEqual(newer, recorded)

        git(mate, *FILE_OK, "pull", "-q", "--no-rebase")
        git(mate, *FILE_OK, *self.argv(self.pull_update_line(), url))
        self.assertEqual(git(sub, *FILE_OK, "rev-parse", "HEAD"), newer)
        self.assert_only_dist(sub, [main_tip, other_tip])


if __name__ == "__main__":
    unittest.main()
