"""Tests for SMOKE-DOCS: the smoke job checks its output, a repo link check and two docs sections.

AC01: the `review-smoke` job checks the review Action's outputs.
AC02: broken relative links in the repo's tracked Markdown fail a test.
AC03: the guide's "The files" section explains `.specone/state/`.
AC04: the README has a short "Why spec-driven" section.

Files are read as plain text, with no YAML or Markdown library.
"""

from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from urllib.parse import unquote

from tests.git_support import git_env
from tests.test_ci_tool_check import job_block

REPO = Path(__file__).resolve().parents[3]
CI = REPO / ".github" / "workflows" / "ci.yml"
GUIDE = REPO / "docs" / "guide.md"
README = REPO / "README.md"
JOB = "review-smoke"
OUTPUTS = ("findings-count", "blockers-count", "sarif-file")
GOOD_SARIF = {"version": "2.1.0", "runs": [{"tool": {"driver": {"name": "specone"}}}]}


# --- SMOKE-DOCS-AC01 helpers -------------------------------------------------


def raw_steps(block: list[str]) -> list[list[str]]:
    """Splits a job block into its step items, keeping each line as written.

    Unlike `steps` in test_ci_tool_check.py, the lines keep their indentation,
    so a multi-line `run: |` script can be cut out and run.
    """
    items: list[list[str]] = []
    in_steps = False
    step_indent: int | None = None
    for line in block:
        stripped = line.strip()
        if stripped == "steps:":
            in_steps = True
            continue
        if not in_steps:
            continue
        if not stripped:
            if items:
                items[-1].append("")
            continue
        lead = len(line) - len(line.lstrip())
        if stripped.startswith("- ") and (step_indent is None or lead == step_indent):
            step_indent = lead
            items.append([" " * (lead + 2) + stripped[2:]])
        elif step_indent is not None and lead > step_indent and items:
            items[-1].append(line)
        elif stripped.startswith("#"):
            continue
        else:
            break
    return items


def step_keys(step: list[str]) -> dict[str, tuple[int, str]]:
    """Returns each top-level key of a step as key -> (line index, value text)."""
    indent = len(step[0]) - len(step[0].lstrip())
    keys: dict[str, tuple[int, str]] = {}
    for i, line in enumerate(step):
        if not line.strip() or len(line) - len(line.lstrip()) != indent:
            continue
        match = re.match(r"^\s*([A-Za-z0-9_-]+):\s*(.*)$", line)
        if match:
            keys[match.group(1)] = (i, match.group(2).strip())
    return keys


def nested(step: list[str], index: int) -> list[str]:
    """Returns the lines indented under the key on line `index` of a step."""
    indent = len(step[index]) - len(step[index].lstrip())
    lines: list[str] = []
    for line in step[index + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        lines.append(line)
    while lines and not lines[-1].strip():
        lines.pop()
    return lines


def step_env(step: list[str]) -> dict[str, str]:
    """Returns the step's `env:` mapping (name -> raw value text)."""
    keys = step_keys(step)
    if "env" not in keys:
        return {}
    env: dict[str, str] = {}
    for line in nested(step, keys["env"][0]):
        match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if match:
            env[match.group(1)] = match.group(2).strip()
    return env


def step_run(step: list[str]) -> str:
    """Returns the step's `run:` script text, a block scalar or one line."""
    keys = step_keys(step)
    if "run" not in keys:
        return ""
    index, value = keys["run"]
    if re.fullmatch(r"[|>][-+]?", value):
        return textwrap.dedent("\n".join(nested(step, index))) + "\n"
    return value + "\n"


def step_id(step: list[str]) -> str:
    """Returns the step's `id:` value, or an empty string."""
    value = step_keys(step).get("id", (0, ""))[1]
    return value.strip("'\"")


def step_uses(step: list[str]) -> str:
    """Returns the step's `uses:` value, or an empty string."""
    return step_keys(step).get("uses", (0, ""))[1]


def smoke_steps() -> list[list[str]]:
    """Returns the review-smoke job's steps."""
    return raw_steps(job_block(CI.read_text(encoding="utf-8"), JOB))


def review_index(items: list[list[str]]) -> int:
    """Returns the index of the step that uses `./review`, or -1."""
    for i, step in enumerate(items):
        if re.match(r"^\./review\s*(#.*)?$", step_uses(step)):
            return i
    return -1


def output_env(step: list[str], review_id: str) -> dict[str, str]:
    """Maps each review output the step reads through `env:` to its variable name."""
    found: dict[str, str] = {}
    for name, value in step_env(step).items():
        match = re.fullmatch(
            rf"\$\{{\{{\s*steps\.{re.escape(review_id)}\.outputs\.([A-Za-z0-9_-]+)\s*\}}\}}",
            value.strip("'\""),
        )
        if match:
            found[match.group(1)] = name
    return found


def check_step() -> tuple[list[str], dict[str, str]] | None:
    """Returns the later step that reads all three outputs through `env:`, and its map."""
    items = smoke_steps()
    index = review_index(items)
    if index < 0:
        return None
    review_id = step_id(items[index])
    if not review_id:
        return None
    for step in items[index + 1 :]:
        mapping = output_env(step, review_id)
        if all(name in mapping for name in OUTPUTS):
            return step, mapping
    return None


# --- SMOKE-DOCS-AC02 link checker (the test itself) --------------------------

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
INLINE_LINK = re.compile(
    r"\]\(\s*(<[^>\n]*>|[^\s()]*(?:\([^\s()]*\)[^\s()]*)*)"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)
REFERENCE = re.compile(
    r"^ {0,3}\[[^\]]+\]:\s*(<[^>\n]*>|\S+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*$"
)
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def link_targets(text: str) -> list[str]:
    """Returns the targets of inline links, images and reference definitions.

    Skips fenced code blocks (``` and ~~~) and inline code, and drops an
    optional title. Targets are returned as written (angle brackets removed).
    """
    targets: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence is not None:
            closes = (
                match is not None
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= len(fence)
                and not line.strip()[len(match.group(1)) :].strip()
            )
            if closes:
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        plain = INLINE_CODE.sub("", line)
        found = [m.group(1) for m in INLINE_LINK.finditer(plain)]
        ref = REFERENCE.match(plain)
        if ref:
            found.append(ref.group(1))
        targets.extend(t[1:-1] if t.startswith("<") and t.endswith(">") else t for t in found)
    return targets


def target_path(target: str) -> str | None:
    """Returns the path part of a relative link target, or None to skip it."""
    target = target.strip()
    if not target or target.startswith("#") or SCHEME.match(target):
        return None
    path = re.split(r"[#?]", target, maxsplit=1)[0]
    return unquote(path) or None


def broken_links(root: Path, files: list[str]) -> list[str]:
    """Returns `file: link` for each relative link whose target path is missing."""
    broken: list[str] = []
    for name in files:
        source = root / name
        text = source.read_text(encoding="utf-8", errors="replace")
        for target in link_targets(text):
            path = target_path(target)
            if path is None:
                continue
            base = root if path.startswith("/") else source.parent
            if not (base / path.lstrip("/")).exists():
                broken.append(f"{name}: {target}")
    return broken


def markdown_files(root: Path) -> list[str]:
    """Lists tracked Markdown files with `git ls-files`, minus `evals/seeds/`.

    Raises:
        AssertionError: git cannot run, fails, or lists no Markdown file.
    """
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z", "--", "*.md"],
            cwd=root,
            capture_output=True,
            env=git_env(),
            check=False,
        )
    except OSError as error:
        raise AssertionError(f"git ls-files cannot run in {root}: {error}") from error
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise AssertionError(f"git ls-files failed in {root}: {detail}")
    names = [n for n in result.stdout.decode("utf-8").split("\0") if n]
    files = [n for n in names if not n.startswith("evals/seeds/")]
    if not files:
        raise AssertionError(f"git ls-files lists no Markdown file in {root}")
    return files


# --- SMOKE-DOCS-AC03 / AC04 helpers ------------------------------------------


def section(text: str, heading: str) -> str:
    """Returns the body under a `## ` heading, up to the next `## ` heading."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == heading:
            body: list[str] = []
            for rest in lines[i + 1 :]:
                if rest.startswith("## "):
                    break
                body.append(rest)
            return "\n".join(body)
    return ""


def squash(text: str) -> str:
    """Lowercases and collapses whitespace, so tests check meaning, not layout."""
    return re.sub(r"\s+", " ", text).strip().lower()


class SmokeJobChecksOutputsTest(unittest.TestCase):
    """SMOKE-DOCS-AC01: the smoke job checks what the Action reported."""

    def setUp(self) -> None:
        self.items = smoke_steps()
        self.assertTrue(self.items, f"no {JOB} job with steps in ci.yml")

    def test_SMOKE_DOCS_AC01_job_keeps_trigger_and_fail_on_never(self) -> None:
        # SMOKE-DOCS-AC01 (constraints): the trigger and `fail-on: never` stay.
        block = job_block(CI.read_text(encoding="utf-8"), JOB)
        header = [line.strip() for line in block if re.match(r"^ {4}\S", line)]
        self.assertIn(
            "if: ${{ vars.SPECONE_REVIEW_SMOKE == 'true' && github.event_name == 'pull_request' }}",
            header,
        )
        index = review_index(self.items)
        self.assertGreaterEqual(index, 0, "no step uses ./review")
        self.assertIn("fail-on: never", [line.strip() for line in self.items[index]])
        self.assertFalse(
            any(line.strip().startswith("sarif:") for line in self.items[index]),
            "the ./review step must keep the `sarif` input at its default",
        )

    def test_SMOKE_DOCS_AC01_review_step_has_an_id(self) -> None:
        # SMOKE-DOCS-AC01: the step that runs `./review` has an `id`.
        index = review_index(self.items)
        self.assertGreaterEqual(index, 0, "no step uses ./review")
        self.assertTrue(step_id(self.items[index]), "the ./review step has no `id`")

    def test_SMOKE_DOCS_AC01_later_step_reads_outputs_through_env(self) -> None:
        # SMOKE-DOCS-AC01: a later step reads findings-count, blockers-count and
        # sarif-file from the review step's outputs through `env:`.
        found = check_step()
        self.assertIsNotNone(found, "no later step reads the three review outputs through `env:`")

    def test_SMOKE_DOCS_AC01_outputs_never_inside_the_script(self) -> None:
        # SMOKE-DOCS-AC01: the outputs are never expanded inside the script text.
        found = check_step()
        self.assertIsNotNone(found, "no output-check step after the ./review step")
        assert found is not None
        script = step_run(found[0])
        self.assertTrue(script.strip(), "the output-check step has no `run:` script")
        self.assertNotIn("${{", script, "the script expands a GitHub expression inline")

    def test_SMOKE_DOCS_AC01_check_fails_the_job_on_both_systems(self) -> None:
        # SMOKE-DOCS-AC01: the check step fails the job on both matrix systems.
        found = check_step()
        self.assertIsNotNone(found, "no output-check step after the ./review step")
        assert found is not None
        keys = step_keys(found[0])
        self.assertNotIn("continue-on-error", keys)
        condition = keys.get("if", (0, ""))[1]
        self.assertNotRegex(condition, r"matrix\.os|runner\.os")

    def test_SMOKE_DOCS_AC01_no_new_action_and_no_package(self) -> None:
        # SMOKE-DOCS-AC01: only the shell and the runner's Python; no new action,
        # no new package.
        uses = [step_uses(step) for step in self.items if step_uses(step)]
        self.assertEqual(len(uses), 2, f"unexpected actions in {JOB}: {uses}")
        self.assertTrue(uses[0].startswith("actions/checkout@"), uses)
        self.assertTrue(uses[1].startswith("./review"), uses)
        scripts = squash(" ".join(step_run(step) for step in self.items))
        for word in ("pip install", "pip3 install", "npm ", "brew install", "apt-get"):
            self.assertNotIn(word, scripts)


@unittest.skipIf(sys.platform == "win32", "runs the bash step script (SMOKE-DOCS-AC01)")
class SmokeCheckScriptTest(unittest.TestCase):
    """SMOKE-DOCS-AC01: the check script runs and fails on each bad output."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.workspace = root / "workspace"
        self.elsewhere = root / "elsewhere"
        self.bin = root / "bin"
        for folder in (self.workspace, self.elsewhere, self.bin):
            folder.mkdir()
        # The runner's `python3` is this test's Python.
        wrapper = self.bin / "python3"
        wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n', encoding="utf-8")
        wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
        self.sarif = self.workspace / "results.sarif"
        self.sarif.write_text(json.dumps(GOOD_SARIF), encoding="utf-8")

    def run_check(self, values: dict[str, str]) -> subprocess.CompletedProcess[str]:
        found = check_step()
        if found is None:
            self.fail("no output-check step after the ./review step in review-smoke")
        step, mapping = found
        script = self.bin.parent / "step.sh"
        script.write_text(step_run(step), encoding="utf-8")
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("PYTHONPATH",) and not k.startswith("GITHUB_")
        }
        env["PATH"] = f"{self.bin}{os.pathsep}{os.environ.get('PATH', '')}"
        env["GITHUB_WORKSPACE"] = str(self.workspace)
        for name, value in step_env(step).items():
            if "${{" not in value:
                env[name] = value.strip("'\"")
        for output, value in values.items():
            env[mapping[output]] = value
        return subprocess.run(
            ["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
            cwd=self.elsewhere,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def good(self, **change: str) -> dict[str, str]:
        values = {
            "findings-count": "0",
            "blockers-count": "0",
            "sarif-file": str(self.sarif),
        }
        values.update({k.replace("_", "-"): v for k, v in change.items()})
        return values

    def test_SMOKE_DOCS_AC01_check_passes_good_outputs(self) -> None:
        # SMOKE-DOCS-AC01: whole-number counts and a SARIF file with runs pass.
        result = self.run_check(self.good(findings_count="3", blockers_count="1"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_SMOKE_DOCS_AC01_relative_sarif_resolves_from_workspace(self) -> None:
        # SMOKE-DOCS-AC01: a relative sarif-file is taken from the workspace.
        result = self.run_check(self.good(sarif_file="results.sarif"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_SMOKE_DOCS_AC01_check_fails_on_bad_counts(self) -> None:
        # SMOKE-DOCS-AC01: a count that is not a whole number, or empty, fails.
        cases = {
            "findings text": self.good(findings_count="abc"),
            "findings decimal": self.good(findings_count="1.5"),
            "findings empty": self.good(findings_count=""),
            "blockers text": self.good(blockers_count="many"),
            "blockers empty": self.good(blockers_count=""),
        }
        for label, values in cases.items():
            with self.subTest(label):
                self.assertNotEqual(self.run_check(values).returncode, 0, label)

    def test_SMOKE_DOCS_AC01_check_fails_on_bad_sarif(self) -> None:
        # SMOKE-DOCS-AC01: an empty or missing path, invalid JSON, or no runs fails.
        invalid = self.workspace / "invalid.sarif"
        invalid.write_text("{not json", encoding="utf-8")
        empty_runs = self.workspace / "empty.sarif"
        empty_runs.write_text(json.dumps({"version": "2.1.0", "runs": []}), encoding="utf-8")
        no_runs = self.workspace / "noruns.sarif"
        no_runs.write_text(json.dumps({"version": "2.1.0"}), encoding="utf-8")
        cases = {
            "empty output": self.good(sarif_file=""),
            "missing file": self.good(sarif_file=str(self.workspace / "nope.sarif")),
            "invalid json": self.good(sarif_file=str(invalid)),
            "empty runs": self.good(sarif_file=str(empty_runs)),
            "no runs key": self.good(sarif_file=str(no_runs)),
        }
        for label, values in cases.items():
            with self.subTest(label):
                self.assertNotEqual(self.run_check(values).returncode, 0, label)


class LinkCheckerTest(unittest.TestCase):
    """SMOKE-DOCS-AC02: the link checker reads the link forms the AC names."""

    def test_SMOKE_DOCS_AC02_reads_inline_links_and_images(self) -> None:
        # SMOKE-DOCS-AC02: inline links and images, with an optional title dropped.
        text = 'See [a](a.md) and ![pic](img/p.png "A title") and [b](<b c.md>).\n'
        self.assertEqual(link_targets(text), ["a.md", "img/p.png", "b c.md"])

    def test_SMOKE_DOCS_AC02_reads_nested_badge_links(self) -> None:
        # SMOKE-DOCS-AC02: an image inside a link gives both targets.
        text = "[![CI](badge.svg)](LICENSE)\n"
        self.assertEqual(link_targets(text), ["badge.svg", "LICENSE"])

    def test_SMOKE_DOCS_AC02_reads_reference_definitions(self) -> None:
        # SMOKE-DOCS-AC02: `[label]: target`, with an optional title dropped.
        text = '[one]: docs/one.md\n  [two]: two.md "Two"\n[three]: <three.md>\n'
        self.assertEqual(link_targets(text), ["docs/one.md", "two.md", "three.md"])

    def test_SMOKE_DOCS_AC02_skips_fenced_blocks_and_inline_code(self) -> None:
        # SMOKE-DOCS-AC02: links in ``` and ~~~ fences and in inline code are not read.
        text = (
            "```\n[x](in-backtick-fence.md)\n```\n"
            "~~~text\n[y](in-tilde-fence.md)\n```\n[z]: still-fenced.md\n~~~\n"
            "Use `[c](in-code.md)` or ``[d](double.md)`` here, [e](real.md).\n"
        )
        self.assertEqual(link_targets(text), ["real.md"])

    def test_SMOKE_DOCS_AC02_skips_scheme_anchor_and_empty_targets(self) -> None:
        # SMOKE-DOCS-AC02: `https:`, `mailto:`, `#...` and empty targets are skipped.
        for target in ("https://example.com/x.md", "mailto:a@example.invalid", "#part", ""):
            with self.subTest(target=target):
                self.assertIsNone(target_path(target))

    def test_SMOKE_DOCS_AC02_strips_anchor_and_query(self) -> None:
        # SMOKE-DOCS-AC02: the path is the part before `#` or `?`.
        self.assertEqual(target_path("guide.md#the-files"), "guide.md")
        self.assertEqual(target_path("a.svg?raw=1"), "a.svg")

    def test_SMOKE_DOCS_AC02_reports_each_broken_link_with_file(self) -> None:
        # SMOKE-DOCS-AC02: a missing target fails, naming the file and the link;
        # paths resolve from the file's folder.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs" / "here.md").write_text("ok\n", encoding="utf-8")
            (root / "README.md").write_text(
                "[ok](docs/here.md#top) [gone](docs/gone.md) [web](https://example.com)\n"
                "[ref]: docs/missing.md\n",
                encoding="utf-8",
            )
            (root / "docs" / "page.md").write_text(
                "[up](../README.md) [same](here.md?x=1) [bad](docs/here.md)\n",
                encoding="utf-8",
            )
            found = broken_links(root, ["README.md", "docs/page.md"])
        self.assertEqual(
            found,
            [
                "README.md: docs/gone.md",
                "README.md: docs/missing.md",
                "docs/page.md: docs/here.md",
            ],
        )

    def test_SMOKE_DOCS_AC02_fails_when_git_cannot_list(self) -> None:
        # SMOKE-DOCS-AC02: a failing `git ls-files` fails the check, never passes it.
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(AssertionError):
            markdown_files(Path(tmp))

    def test_SMOKE_DOCS_AC02_fails_when_no_markdown_is_listed(self) -> None:
        # SMOKE-DOCS-AC02: a repo with no tracked Markdown fails the check.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=root, env=git_env(), check=True)
            (root / "notes.txt").write_text("x\n", encoding="utf-8")
            (root / "evals" / "seeds").mkdir(parents=True)
            (root / "evals" / "seeds" / "plan.md").write_text("[s](spec.md)\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=root, env=git_env(), check=True)
            with self.assertRaises(AssertionError):
                markdown_files(root)

    def test_SMOKE_DOCS_AC02_repo_has_no_broken_relative_link(self) -> None:
        # SMOKE-DOCS-AC02: every tracked Markdown file outside evals/seeds/ links
        # only to paths that exist.
        broken = broken_links(REPO, markdown_files(REPO))
        self.assertEqual(broken, [], "broken relative links:\n" + "\n".join(broken))


class GuideStateFolderTest(unittest.TestCase):
    """SMOKE-DOCS-AC03: the guide explains `.specone/state/`."""

    def setUp(self) -> None:
        self.body = section(GUIDE.read_text(encoding="utf-8"), "## The files")
        self.assertTrue(self.body, "docs/guide.md has no `## The files` section")
        # The existing `specs/features/<id>/state.json` entry does not count as
        # the explanation of `.specone/state/`.
        self.text = squash(
            "\n".join(
                line
                for line in self.body.splitlines()
                if not line.strip().startswith("specs/features/")
            )
        )

    def test_SMOKE_DOCS_AC03_file_list_includes_state_folder(self) -> None:
        # SMOKE-DOCS-AC03: the file list includes `.specone/state/`.
        listed = re.findall(r"```text\n(.*?)```", self.body, re.S)
        self.assertTrue(listed, "no file list in The files")
        self.assertTrue(
            any(re.search(r"^\.specone/state/", block, re.M) for block in listed),
            "the file list has no `.specone/state/` entry",
        )

    def test_SMOKE_DOCS_AC03_says_what_the_folder_holds(self) -> None:
        # SMOKE-DOCS-AC03: local working files: review diffs, handoff notes, lock files.
        for word in ("review diff", "handoff", "lock"):
            with self.subTest(word=word):
                self.assertIn(word, self.text)

    def test_SMOKE_DOCS_AC03_says_never_committed_naming_gitignore(self) -> None:
        # SMOKE-DOCS-AC03: the folder is never committed, naming `.gitignore`.
        self.assertIn(".gitignore", self.text)
        self.assertIn("commit", self.text)

    def test_SMOKE_DOCS_AC03_says_deleting_loses_no_proof(self) -> None:
        # SMOKE-DOCS-AC03: deleting the folder loses no proof, naming `state.json`.
        self.assertIn("state.json", self.text)
        self.assertRegex(self.text, r"delet")


class ReadmeWhySpecDrivenTest(unittest.TestCase):
    """SMOKE-DOCS-AC04: the README says why spec-driven."""

    def setUp(self) -> None:
        self.text = README.read_text(encoding="utf-8")
        self.headings = [line.strip() for line in self.text.splitlines() if line.startswith("## ")]

    def test_SMOKE_DOCS_AC04_heading_comes_right_before_spec_tools(self) -> None:
        # SMOKE-DOCS-AC04: `## Why spec-driven` comes right before
        # `## How specone fits with other spec tools`.
        self.assertIn("## Why spec-driven", self.headings)
        index = self.headings.index("## Why spec-driven")
        self.assertLess(index + 1, len(self.headings))
        self.assertEqual(self.headings[index + 1], "## How specone fits with other spec tools")

    def test_SMOKE_DOCS_AC04_body_is_at_most_eight_bullet_lines(self) -> None:
        # SMOKE-DOCS-AC04: the body is at most 8 bullet lines, one line each.
        lines = [
            line for line in section(self.text, "## Why spec-driven").splitlines() if line.strip()
        ]
        self.assertTrue(lines, "the Why spec-driven section is missing or empty")
        self.assertLessEqual(len(lines), 8, lines)
        not_bullets = [line for line in lines if not re.match(r"^[-*] \S", line)]
        self.assertEqual(not_bullets, [], "every body line must be one bullet")

    def test_SMOKE_DOCS_AC04_why_line_links_the_section(self) -> None:
        # SMOKE-DOCS-AC04: the `**Why:**` line near the top links `#why-spec-driven`.
        match = re.search(r"^\*\*Why:\*\*.*?(?:\n\s*\n|\Z)", self.text, re.M | re.S)
        self.assertIsNotNone(match, "no **Why:** line in README.md")
        assert match is not None
        self.assertIn("](#why-spec-driven)", squash(match.group(0)))


if __name__ == "__main__":
    unittest.main()
