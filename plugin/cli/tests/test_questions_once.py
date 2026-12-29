"""Tests for one question-rules file per skill tree (spec: QUESTIONS-ONCE).

The plugin keeps the rule in `plugin/skills/spec/questions.md` and every other
asking skill names it as `${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md`; the
portable copies keep it in `specone-spec/questions.md` and link it as
`../specone-spec/questions.md`. The tests read both trees, run
`specone init --tools codex` in a fixture, and measure the dist tree.
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from tests.support import make_project, run_cli
from tests.test_dist import dist_module

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
PLUGIN = CLI_DIR.parent
SKILLS = PLUGIN / "skills"
PORTABLE = CLI_DIR / "src" / "specone" / "templates" / "skills"
OTHERS = ("fix", "security", "init", "implement", "plan", "review", "verify", "done")
PLUGIN_REF = "${CLAUDE_PLUGIN_ROOT}/skills/spec/questions.md"
PORTABLE_REF = "../specone-spec/questions.md"
# A path ending in questions.md: a `${CLAUDE_PLUGIN_ROOT}/...`, relative or bare name.
REF_RE = re.compile(r"(?:\$\{CLAUDE_PLUGIN_ROOT\}/|\.\./)?[A-Za-z0-9_./-]*questions\.md")


def refs(path: Path) -> list[str]:
    """Every path ending in `questions.md` named in one skill file."""
    return REF_RE.findall(path.read_text(encoding="utf-8"))


def resolve(ref: str, folder: Path) -> Path:
    """Resolves a reference from a skill folder (`${CLAUDE_PLUGIN_ROOT}` read as `plugin/`)."""
    if ref.startswith("${CLAUDE_PLUGIN_ROOT}/"):
        return PLUGIN / ref.removeprefix("${CLAUDE_PLUGIN_ROOT}/")
    return folder / ref


class OneFileAC01(unittest.TestCase):
    def test_QUESTIONS_ONCE_AC01_one_rule_file_per_tree(self) -> None:
        # QUESTIONS-ONCE-AC01: exactly one questions.md in the plugin skills and
        # one in the portable copies.
        self.assertEqual(sorted(SKILLS.rglob("questions.md")), [SKILLS / "spec" / "questions.md"])
        self.assertEqual(
            sorted(PORTABLE.rglob("questions.md")), [PORTABLE / "specone-spec" / "questions.md"]
        )

    def test_QUESTIONS_ONCE_AC01_every_reference_names_the_one_file(self) -> None:
        # QUESTIONS-ONCE-AC01: each asking file of the other skills names the
        # shared path (plugin) or the relative link (copies), and nothing else.
        for skill in OTHERS:
            for folder, want in (
                (SKILLS / skill, PLUGIN_REF),
                (PORTABLE / f"specone-{skill}", PORTABLE_REF),
            ):
                found = [p for p in sorted(folder.glob("*.md")) if refs(p)]
                with self.subTest(folder=str(folder.relative_to(REPO))):
                    self.assertIn(folder / "SKILL.md", found)
                for path in found:
                    with self.subTest(file=str(path.relative_to(REPO))):
                        self.assertEqual(set(refs(path)), {want})

    def test_QUESTIONS_ONCE_AC01_copies_link_the_rule_file(self) -> None:
        # QUESTIONS-ONCE-AC01: the plugin names the path in code form (a
        # `${CLAUDE_PLUGIN_ROOT}` target is no repo link); each copy's rule line
        # is a Markdown link to `../specone-spec/questions.md`.
        link = f"[{PORTABLE_REF}]({PORTABLE_REF})"
        for skill in OTHERS:
            with self.subTest(skill=skill):
                self.assertNotIn(f"]({PLUGIN_REF})", (SKILLS / skill / "SKILL.md").read_text())
                self.assertIn(link, (PORTABLE / f"specone-{skill}" / "SKILL.md").read_text())

    def test_QUESTIONS_ONCE_AC01_every_reference_resolves(self) -> None:
        # QUESTIONS-ONCE-AC01: every questions.md reference in both trees points
        # at an existing file.
        for root in (SKILLS, PORTABLE):
            for path in sorted(root.rglob("*.md")):
                for ref in refs(path):
                    with self.subTest(file=str(path.relative_to(REPO)), ref=ref):
                        self.assertTrue(resolve(ref, path.parent).is_file())

    def test_QUESTIONS_ONCE_AC01_part_files_say_where_the_plugin_folder_is(self) -> None:
        # Audit PL-07: Claude Code fills `${CLAUDE_PLUGIN_ROOT}` in SKILL.md only, so a
        # part file that names it says where it is; the copies do not hold that line.
        note = "Here `${CLAUDE_PLUGIN_ROOT}` is `../..` from this file's folder."
        parts = [p for p in SKILLS.rglob("*.md") if p.name != "SKILL.md"]
        naming = [p for p in parts if "${CLAUDE_PLUGIN_ROOT}/" in p.read_text(encoding="utf-8")]
        self.assertTrue(naming)
        for path in naming:
            with self.subTest(file=str(path.relative_to(REPO))):
                self.assertIn(f"\n{note}\n", path.read_text(encoding="utf-8"))
                self.assertEqual((path.parent / "../..").resolve(), PLUGIN)
        for path in PORTABLE.rglob("*.md"):
            self.assertNotIn(note, path.read_text(encoding="utf-8"), path.name)


class InitLinkAC02(unittest.TestCase):
    def test_QUESTIONS_ONCE_AC02_codex_copies_resolve_the_link(self) -> None:
        # QUESTIONS-ONCE-AC02: init writes specone-spec with every other copy,
        # so the relative link resolves from each copied skill folder.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp), {"app.py": "print(1)\n"})
            code, out, err = run_cli(["--root", str(root), "init", "--json", "--tools", "codex"])
            self.assertEqual(code, 0, (out, err))
            skills = root / ".agents" / "skills"
            copies = sorted(p for p in skills.glob("specone-*") if p.is_dir())
            self.assertIn(skills / "specone-spec", copies)
            for folder in copies:
                with self.subTest(folder=folder.name):
                    self.assertTrue((folder / PORTABLE_REF).is_file())
                    for path in folder.glob("*.md"):
                        for ref in refs(path):
                            self.assertTrue((folder / ref).is_file(), (path.name, ref))


class DistSizeAC03(unittest.TestCase):
    def test_QUESTIONS_ONCE_AC03_dist_within_unchanged_budget(self) -> None:
        # QUESTIONS-ONCE-AC03: the dist tree of HEAD is at or under the 2400 KB
        # (owner decision 2026-12-28, was 2250) budget, and the budget is unchanged.
        dist = dist_module()
        self.assertEqual(dist.DIST_MAX_KB, 2400)
        try:
            tree = dist.dist_tree(REPO)
        except dist.DistError as exc:  # no git checkout (for example an sdist)
            self.skipTest(str(exc))
        _files, kb = dist.tree_size(REPO, tree)
        self.assertLessEqual(kb, dist.DIST_MAX_KB)


if __name__ == "__main__":
    unittest.main()
