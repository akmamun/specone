"""Tests for SECRET-RULE-ONE: one source file for the secret-file list.

`scripts/blocks/secret-files.md` holds the list text; `make skills`
(`dist.py skills`) writes it into every agent and skill that holds the list,
`skills --check` and `make dist` refuse a copy that differs, and an unclear
case refuses and writes nothing. Every test names its AC. The script runs on
small copies of the plugin's skill, agent and template folders; the specone
repository itself is only read.
"""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import re
import shutil
import sys
from pathlib import Path
from typing import Any

from specone.secrets import DENYLIST
from tests.git_support import commit_all, git
from tests.test_dist import DistTestCase, dist_module, run_dist

REPO = Path(__file__).resolve().parents[3]
SOURCE = "scripts/blocks/secret-files.md"
RULE_SCRIPT = REPO / "scripts" / "secret_rule.py"
START = "`.env`, `.env.*`,"
END = "the `[secrets] files` entries in `.specone/config.toml`"
PORTABLE = "plugin/cli/src/specone/templates/skills"
COPY_DIRS = ("plugin/skills", "plugin/agents", "plugin/templates", PORTABLE)
NEW = "`new.secret`, "
TARGETS = (
    *(f"plugin/agents/{n}.md" for n in (
        "architect", "implementer", "knowledge-curator", "reviewer-security",
        "reviewer-spec-compliance", "spec-reviewer", "test-writer",
    )),
    *(f"plugin/skills/{n}/SKILL.md" for n in (
        "done", "fix", "help", "implement", "init", "plan", "review", "security", "spec",
        "status", "verify",
    )),
)  # fmt: skip


def rule_module() -> Any:
    """Loads `scripts/secret_rule.py` by path (typed `Any`: it may not exist yet)."""
    name = "specone_secret_rule_script"
    module = sys.modules.get(name)
    if module is None:
        spec = importlib.util.spec_from_file_location(name, RULE_SCRIPT)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return module


def source_text() -> str:
    """The source file's list text without its final newline."""
    return (REPO / SOURCE).read_text(encoding="utf-8").removesuffix("\n")


def region(text: str) -> tuple[int, int]:
    """The start and end offsets of the list in a file's text."""
    start = text.index(START)
    return start, text.index(END, start) + len(END)


def dedent_list(text: str) -> str:
    """A file's list with the indent of every line after the first left out."""
    start, end = region(text)
    lines = text[start:end].split("\n")
    return "\n".join([lines[0], *(line.lstrip(" \t") for line in lines[1:])])


def hashes(root: Path) -> dict[str, str]:
    """Every file below `root` mapped to the SHA-256 of its bytes."""
    return {
        p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def skills(root: Path, *args: str) -> tuple[int, str]:
    """Runs `dist.py skills [args] --repo root` in-process; returns code and output."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = dist_module().main(["skills", *args, "--repo", str(root)])
    return int(code), out.getvalue()


class RuleCase(DistTestCase):
    """A small copy of the folders `make skills` reads and writes."""

    def mini(self) -> Path:
        """Copies the skill, agent, template and portable folders and the source file."""
        root = self.tmp()
        for rel in COPY_DIRS:
            shutil.copytree(REPO / rel, root / rel)
        (root / SOURCE).parent.mkdir(parents=True)
        shutil.copy2(REPO / SOURCE, root / SOURCE)
        return root

    def add_pattern(self, root: Path) -> None:
        """Adds `new.secret` to the source file, just before the setting phrase."""
        path = root / SOURCE
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("and " + END, NEW + "and " + END), encoding="utf-8")


# --------------------------------------------------------------------------- AC01


class SourceAC01Test(RuleCase):
    """SECRET-RULE-ONE-AC01: one source file holds the list and matches DENYLIST."""

    def test_SECRET_RULE_ONE_AC01_source_holds_only_the_list_text(self) -> None:
        text = source_text()
        self.assertTrue(text.startswith(START), text[:40])
        self.assertTrue(text.endswith(END), text[-80:])
        self.assertEqual(text.count(END), 1)
        self.assertIn("\n", text)  # the copies' line breaks
        self.assertEqual(text, dedent_list((REPO / TARGETS[0]).read_text(encoding="utf-8")))

    def test_SECRET_RULE_ONE_AC01_patterns_are_exactly_denylist_in_order(self) -> None:
        patterns = re.findall(r"`([^`]+)`", source_text().split(END)[0])
        self.assertEqual(patterns, list(DENYLIST))
        # One moved, missing or extra pattern is not the list.
        self.assertNotEqual([*patterns[1:2], patterns[0], *patterns[2:]], list(DENYLIST))
        self.assertNotEqual(patterns[:-1], list(DENYLIST))
        self.assertNotEqual([*patterns, "x"], list(DENYLIST))


# --------------------------------------------------------------------------- AC02


class WriteAC02Test(RuleCase):
    """SECRET-RULE-ONE-AC02: `make skills` writes the list into every target file."""

    def test_SECRET_RULE_ONE_AC02_targets_are_the_18_files(self) -> None:
        files = dist_module().worktree_files(REPO, ("plugin/skills", "plugin/agents"))
        self.assertEqual(sorted(rule_module().target_paths(files)), sorted(TARGETS))

    def test_SECRET_RULE_ONE_AC02_new_pattern_reaches_every_target_and_portable_copy(
        self,
    ) -> None:
        root = self.mini()
        before = {rel: (root / rel).read_text(encoding="utf-8") for rel in TARGETS}
        extra = root / "plugin/agents/architect.md"
        extra.write_text(before[TARGETS[0]] + "\nSee " + END + ".\n", encoding="utf-8")
        before[TARGETS[0]] = extra.read_text(encoding="utf-8")
        self.add_pattern(root)
        code, out = skills(root)
        self.assertEqual(code, 0, out)
        want = (root / SOURCE).read_text(encoding="utf-8").removesuffix("\n")
        for rel in TARGETS:
            with self.subTest(file=rel):
                old = before[rel]
                new = (root / rel).read_text(encoding="utf-8")
                self.assertEqual(dedent_list(new), want)
                o_start, o_end = region(old)
                n_start, n_end = region(new)
                self.assertEqual(new[:n_start], old[:o_start])  # its own words before
                self.assertEqual(new[n_end:], old[o_end:])  # its own text after
                lines = new[n_start:n_end].split("\n")
                indent = old[o_start:o_end].split("\n")[1]
                indent = indent[: len(indent) - len(indent.lstrip(" \t"))]
                for line in lines[1:]:
                    self.assertTrue(line.startswith(indent) and line[len(indent)] == "`", line)
        self.assertTrue((root / TARGETS[0]).read_text(encoding="utf-8").endswith(END + ".\n"))
        for path in sorted((root / PORTABLE).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            if START in text:
                with self.subTest(portable=str(path.relative_to(root))):
                    self.assertIn(NEW.strip(), text)
        self.assertIn(NEW.strip(), (root / PORTABLE / "specone-plan/references/architect.md")
                      .read_text(encoding="utf-8"))  # fmt: skip
        self.assertEqual(skills(root, "--check")[0], 0)

    def test_SECRET_RULE_ONE_AC02_lines_take_the_second_line_indent(self) -> None:
        root = self.mini()
        path = root / "plugin/agents/test-writer.md"
        text = path.read_text(encoding="utf-8")
        start, end = region(text)
        lines = text[start:end].split("\n")
        wide = "\n".join([lines[0], *("    " + line.lstrip(" ") for line in lines[1:])])
        path.write_text(text[:start] + wide + text[end:], encoding="utf-8")
        self.add_pattern(root)
        self.assertEqual(skills(root)[0], 0)
        new = path.read_text(encoding="utf-8")
        start, end = region(new)
        for line in new[start:end].split("\n")[1:]:
            self.assertTrue(line.startswith("    `"), line)

    def test_SECRET_RULE_ONE_AC02_rerun_on_equal_copies_changes_no_byte(self) -> None:
        root = self.mini()
        before = hashes(root)
        code, out = skills(root)
        self.assertEqual(code, 0, out)
        self.assertEqual(hashes(root), before)


# --------------------------------------------------------------------------- AC03


class CheckAC03Test(RuleCase):
    """SECRET-RULE-ONE-AC03: a copy that differs fails the check (fail closed)."""

    def test_SECRET_RULE_ONE_AC03_repo_copies_equal_the_source(self) -> None:
        files = dist_module().worktree_files(REPO, ("plugin/skills", "plugin/agents"))
        files[SOURCE] = (REPO / SOURCE).read_bytes()
        result = rule_module().sync(files)
        self.assertEqual(result.errors, [])
        self.assertEqual(result.drifted, [], f"differ from {SOURCE}: {result.drifted}")

    def test_SECRET_RULE_ONE_AC03_one_char_pattern_or_line_break_fails_check(self) -> None:
        rel = "plugin/agents/test-writer.md"
        good = (REPO / rel).read_text(encoding="utf-8")
        start, end = region(good)
        part = good[start:end]
        edits = {
            "char": part.replace("`*.pem`", "`*.pen`", 1),
            "pattern": part.replace("`*.key`, ", "", 1),
            "line break": part.replace(",\n  `*.pfx`", ", `*.pfx`", 1),
        }
        root = self.mini()
        self.assertEqual(skills(root, "--check")[0], 0)
        for kind, bad in edits.items():
            with self.subTest(kind=kind):
                self.assertNotEqual(bad, part)
                (root / rel).write_text(good[:start] + bad + good[end:], encoding="utf-8")
                code, out = skills(root, "--check")
                self.assertEqual(code, 1, out)
                self.assertIn(rel, out)
                self.assertIn("run make skills", out)
                files = dist_module().worktree_files(root, ("plugin/skills", "plugin/agents"))
                files[SOURCE] = (root / SOURCE).read_bytes()
                self.assertEqual(rule_module().sync(files).drifted, [rel])
        (root / rel).write_text(good, encoding="utf-8")
        self.assertEqual(skills(root, "--check")[0], 0)

    def test_SECRET_RULE_ONE_AC03_dist_refuses_a_commit_with_a_drifted_copy(self) -> None:
        repo = self.specone_repo(commit=False)
        rel = "plugin/agents/spec-reviewer.md"
        path = repo / rel
        path.write_text(path.read_text(encoding="utf-8").replace("`*.p12`", "`*.p13`", 1),
                        encoding="utf-8")  # fmt: skip
        dist = dist_module()  # portable copies up to date: only the list differs
        for name, data in dist.portable_render(dist.worktree_files(repo, dist.RENDER_DIRS)).items():
            (repo / name).write_bytes(data)
        commit_all(repo, "main")
        code, out = run_dist(repo)
        self.assertEqual(code, 1, out)
        self.assertIn(rel, out)
        self.assertIn("make skills", out)
        self.assertNotIn("refs/heads/dist", git(repo, "for-each-ref", "--format=%(refname)"))


# --------------------------------------------------------------------------- AC04


class RefuseAC04Test(RuleCase):
    """SECRET-RULE-ONE-AC04: a missing or unclear list refuses and writes nothing."""

    def assert_refused(self, root: Path, name: str, reason: str) -> None:
        """Both runs exit 1 naming the file and reason; `skills` writes nothing."""
        before = hashes(root)
        for args in ((), ("--check",)):
            with self.subTest(file=name, args=args):
                code, out = skills(root, *args)
                self.assertEqual(code, 1, out)
                self.assertIn(name, out)
                self.assertIn(reason, out)
                named = "".join(line for line in out.splitlines() if reason in line)
                self.assertNotIn("run make skills", named)  # review F2: it cannot fix this
                self.assertEqual(hashes(root), before)

    def test_SECRET_RULE_ONE_AC04_bad_source_file_refuses(self) -> None:
        for kind, data, reason in (
            ("missing", None, "missing"),
            ("empty", b"", "empty"),
            ("not UTF-8", b"\xff\xfe`.env`", "UTF-8"),
            # Review F1: a source with the list start twice is not read as one list.
            ("start twice", (START + " " + START + "\n" + END + "\n").encode(), "more than once"),
        ):
            with self.subTest(kind=kind):
                root = self.mini()
                self.add_pattern(root)  # the targets would change if anything were written
                if data is None:
                    (root / SOURCE).unlink()
                else:
                    (root / SOURCE).write_bytes(data)
                self.assert_refused(root, SOURCE, reason)

    def test_SECRET_RULE_ONE_AC04_unclear_target_refuses_and_nothing_is_written(self) -> None:
        rel = "plugin/skills/status/SKILL.md"

        def no_list(t: str) -> str:
            s, e = region(t)
            return t[:s] + "nothing here" + t[e:]

        def twice(t: str) -> str:
            return t + "\n" + START + "\n"

        def no_end(t: str) -> str:
            return t.replace(END, "the settings", 1)

        def one_line(t: str) -> str:
            s, e = region(t)
            return t[:s] + t[s:e].replace("\n", " ") + t[e:]

        cases = (
            ("not UTF-8", None, "UTF-8"),
            ("no list", no_list, "no secret-file list"),
            ("start twice", twice, "more than once"),
            ("no end", no_end, "no end"),
            ("one line", one_line, "one line"),
        )
        for kind, change, reason in cases:
            with self.subTest(kind=kind):
                root = self.mini()
                self.add_pattern(root)
                path = root / rel
                if change is None:
                    path.write_bytes(b"\xff" + path.read_bytes())
                else:
                    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
                self.assert_refused(root, rel, reason)

    def test_SECRET_RULE_ONE_AC04_every_target_is_checked_never_skipped(self) -> None:
        files = dist_module().worktree_files(REPO, ("plugin/skills", "plugin/agents"))
        files[SOURCE] = (REPO / SOURCE).read_bytes()
        rel = "plugin/agents/implementer.md"
        files[rel] = b"# An agent with no list\n"
        result = rule_module().sync(files)
        self.assertEqual(len(result.errors), 1, result.errors)
        self.assertIn(rel, result.errors[0])
        self.assertNotIn(rel, result.new)


# --------------------------------------------------------------------------- AC05


class DocsAC05Test(RuleCase):
    """SECRET-RULE-ONE-AC05: contributors are told where the list lives."""

    def test_SECRET_RULE_ONE_AC05_contributing_and_architecture_name_the_source(self) -> None:
        for rel in ("CONTRIBUTING.md", "plugin/cli/ARCHITECTURE.md"):
            text = " ".join((REPO / rel).read_text(encoding="utf-8").split())
            with self.subTest(doc=rel):
                for needle in (
                    SOURCE,
                    "make skills",
                    "DENYLIST",
                    "review/src/specone_review/secrets.py",
                    "docs/install.md",
                    "docs/security.md",
                    "plugin/cli/src/specone/templates/AGENTS.md",
                    "never edited by hand",
                ):
                    self.assertIn(needle, text)
