"""CI-HYGIENE: docs-only pull requests, evals lint, one version everywhere.

The script under test (`scripts/ci_changes.py`) and `scripts/release.py` are
loaded from their files inside each test, so a missing script is a test
failure and not an import error. ci.yml and the Makefile are read as text.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase

from tests.git_support import git, git_env
from tests.support import rmtree_force
from tests.test_ci_tool_check import job_block, steps
from tests.test_test_fast import SCRIPTS, load
from tests.test_test_hygiene import MAKEFILE, make_recipe

REPO = Path(__file__).resolve().parents[3]
CI = REPO / ".github" / "workflows" / "ci.yml"
CLI_INIT = REPO / "plugin" / "cli" / "src" / "specone" / "__init__.py"
EXAMPLES = REPO / "review" / "examples"
# CLI-HARDENING-AC09: only an explicit `false` (docs only) skips the steps.
STEP_IF = "needs.changes.outputs.code != 'false'"
JOB_IF = "${{ !cancelled() }}"


def cli_version() -> str:
    """Returns `__version__` of the CLI."""
    found = re.search(r'__version__ = "([^"]+)"', CLI_INIT.read_text(encoding="utf-8"))
    assert found is not None, "no __version__ in the CLI"
    return found.group(1)


def job_keys(block: list[str]) -> list[str]:
    """Returns the job-level lines of a job block (the least-indented keys)."""
    content = [line for line in block if line.strip() and not line.strip().startswith("#")]
    if not content:
        return []
    indent = min(len(line) - len(line.lstrip()) for line in content)
    return [line.strip() for line in content if len(line) - len(line.lstrip()) == indent]


def step_if(step: list[str]) -> str | None:
    """Returns the condition of a step's `if:`, without a `${{ }}` wrapper."""
    for line in step:
        found = re.fullmatch(r"if:\s*(.+)", line)
        if found:
            cond = found.group(1).strip()
            wrapped = re.fullmatch(r"\$\{\{\s*(.+?)\s*\}\}", cond)
            return wrapped.group(1) if wrapped else cond
    return None


def makefile_vars() -> dict[str, str]:
    """Returns the simple `NAME := value` / `NAME ?= value` / `NAME = value` lines."""
    out: dict[str, str] = {}
    for line in MAKEFILE.read_text(encoding="utf-8").splitlines():
        found = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*[:?]?=\s*(.*)$", line)
        if found:
            out[found.group(1)] = found.group(2).strip()
    return out


def expand(text: str, values: dict[str, str]) -> str:
    """Expands `$(NAME)` from the Makefile variables (BIN and CURDIR become empty)."""
    known = {**values, "BIN": "", "CURDIR": str(REPO)}
    for _ in range(10):
        new = re.sub(r"\$\(([A-Za-z_][A-Za-z0-9_]*)\)", lambda m: known.get(m.group(1), ""), text)
        if new == text:
            break
        text = new
    return text


def ruff_lines(target: str, sub: str) -> list[str]:
    """Returns the expanded recipe lines of a target that run `ruff <sub>` on evals/."""
    values = makefile_vars()
    lines = [expand(line, values) for line in make_recipe(target)]
    return [
        line
        for line in lines
        if re.search(rf"\bruff {re.escape(sub)}(\s|$)", line)
        and re.search(r"\sevals/?(\s|$)", line)
    ]


def evals_settings_ok(line: str, *, select: bool) -> list[str]:
    """Returns what a ruff command line on evals/ is missing."""
    missing = []
    if not re.search(r"--config\s+plugin/cli/pyproject\.toml(\s|$)", line):
        missing.append("--config plugin/cli/pyproject.toml")
    if select and not re.search(r"--select[ =]E,F(\s|$)", line):
        missing.append("--select E,F")
    for folder in ("evals/seeds", "evals/mass/fixtures"):
        if not re.search(rf"(^|[\s,=]){re.escape(folder)}/?([\s,]|$)", line):
            missing.append(f"exclude {folder}")
    return missing


class DocsOnlyRuleTest(TestCase):
    """CI-HYGIENE-AC01: `code_changed` and `paths_from_name_status`."""

    def test_CI_HYGIENE_AC01_docs_only_lists_give_code_false(self) -> None:
        mod = load("ci_changes")
        for paths in (
            ["docs/install.md"],
            ["docs/images/flow.png"],
            ["README.md"],
            ["specs/features/x/spec.md", "CHANGELOG.md"],
            ["review/README.md"],
            ["docs/a.txt", "CONTRIBUTING.md"],
        ):
            with self.subTest(paths=paths):
                self.assertIs(mod.code_changed(paths), False, paths)

    def test_CI_HYGIENE_AC01_other_paths_or_empty_give_code_true(self) -> None:
        mod = load("ci_changes")
        for paths in (
            [],
            ["scripts/ci_changes.py"],
            ["plugin/cli/README.md"],
            ["plugin/skills/spec/SKILL.md"],
            ["review/src/specone_review/notes.md"],
            ["README.MD"],
            ["notes.Md"],
            ["docsx/a.py"],
            [".github/workflows/ci.yml"],
            ["docs/install.md", "plugin/cli/src/specone/cli.py"],
        ):
            with self.subTest(paths=paths):
                self.assertIs(mod.code_changed(paths), True, paths)

    def test_CI_HYGIENE_AC01_name_status_keeps_rename_copy_and_delete_paths(self) -> None:
        mod = load("ci_changes")
        text = (
            "M\tdocs/install.md\n"
            "R100\tplugin/cli/old.py\tdocs/old.md\n"
            "C075\tscripts/a.py\tdocs/b.md\n"
            "D\tplugin/cli/gone.py\n"
            "A\tREADME.md\n"
        )
        paths = mod.paths_from_name_status(text)
        self.assertEqual(
            sorted(set(paths)),
            sorted(
                {
                    "docs/install.md",
                    "plugin/cli/old.py",
                    "docs/old.md",
                    "scripts/a.py",
                    "docs/b.md",
                    "plugin/cli/gone.py",
                    "README.md",
                }
            ),
        )
        self.assertIs(mod.code_changed(paths), True)

    def test_CI_HYGIENE_AC01_name_status_empty_text_gives_no_paths(self) -> None:
        mod = load("ci_changes")
        self.assertEqual(list(mod.paths_from_name_status("")), [])


class ChangesMainTest(TestCase):
    """CI-HYGIENE-AC01, CI-HYGIENE-AC03: the script run as CI runs it."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        (self.repo / "docs").mkdir()
        (self.repo / "plugin").mkdir()
        (self.repo / "docs" / "a.md").write_text("a\n", encoding="utf-8")
        (self.repo / "plugin" / "x.py").write_text("x = 1\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        self.base = git(self.repo, "rev-parse", "HEAD")

    def commit(self, message: str) -> str:
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", message)
        return git(self.repo, "rev-parse", "HEAD")

    def run_main(self, event: str, base: str, head: str) -> str:
        """Runs scripts/ci_changes.py in the scratch repo; returns the last `code=` value."""
        return self.run_script(event, base, head)[0]

    def run_script(self, event: str, base: str, head: str) -> tuple[str, str]:
        """Runs scripts/ci_changes.py in the scratch repo; returns the last `code=` and stderr."""
        script = SCRIPTS / "ci_changes.py"
        if not script.is_file():
            self.fail("scripts/ci_changes.py missing")
        out = self.tmp / "github_output"
        out.write_text("", encoding="utf-8")
        env = git_env({"EVENT": event, "BASE": base, "HEAD": head, "GITHUB_OUTPUT": str(out)})
        proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=self.repo,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, f"ci_changes.py exited {proc.returncode}")
        codes: list[str] = re.findall(r"(?m)^code=(\S*)\s*$", out.read_text(encoding="utf-8"))
        self.assertTrue(codes, "no code=... line written to GITHUB_OUTPUT")
        return codes[-1], proc.stderr

    def test_CI_HYGIENE_AC01_docs_only_pull_request_gives_code_false(self) -> None:
        (self.repo / "docs" / "a.md").write_text("b\n", encoding="utf-8")
        (self.repo / "NOTES.md").write_text("n\n", encoding="utf-8")
        head = self.commit("docs")
        self.assertEqual(self.run_main("pull_request", self.base, head), "false")

    def test_CI_HYGIENE_AC01_code_pull_request_gives_code_true(self) -> None:
        (self.repo / "plugin" / "x.py").write_text("x = 2\n", encoding="utf-8")
        head = self.commit("code")
        self.assertEqual(self.run_main("pull_request", self.base, head), "true")

    def test_CI_HYGIENE_AC01_rename_out_of_code_gives_code_true(self) -> None:
        git(self.repo, "mv", "plugin/x.py", "docs/x.md")
        head = self.commit("rename")
        self.assertEqual(self.run_main("pull_request", self.base, head), "true")

    def test_CI_HYGIENE_AC01_deleted_code_file_gives_code_true(self) -> None:
        (self.repo / "plugin" / "x.py").unlink()
        head = self.commit("delete")
        self.assertEqual(self.run_main("pull_request", self.base, head), "true")

    def test_CI_HYGIENE_AC03_non_pull_request_events_give_code_true(self) -> None:
        (self.repo / "docs" / "a.md").write_text("b\n", encoding="utf-8")
        head = self.commit("docs")
        for event in ("merge_group", "push", ""):
            with self.subTest(event=event):
                self.assertEqual(self.run_main(event, self.base, head), "true")

    def test_CI_HYGIENE_AC03_unreadable_shas_give_code_true(self) -> None:
        (self.repo / "docs" / "a.md").write_text("b\n", encoding="utf-8")
        head = self.commit("docs")
        missing = "0123456789abcdef0123456789abcdef01234567"
        for base, tip in ((missing, head), (self.base, missing), ("", ""), ("not a sha", head)):
            with self.subTest(base=base, head=tip):
                self.assertEqual(self.run_main("pull_request", base, tip), "true")

    def test_CI_HYGIENE_AC03_outside_a_git_repository_gives_code_true(self) -> None:
        (self.repo / "docs" / "a.md").write_text("b\n", encoding="utf-8")
        head = self.commit("docs")
        rmtree_force(self.repo / ".git")  # git objects are read-only on Windows
        self.assertEqual(self.run_main("pull_request", self.base, head), "true")

    def test_CI_HYGIENE_AC03_git_error_is_reported_on_stderr(self) -> None:
        # CI-HYGIENE-AC03: when git cannot read the changed paths the script still
        # outputs code=true, and says so in one stderr line instead of hiding it.
        (self.repo / "docs" / "a.md").write_text("b\n", encoding="utf-8")
        head = self.commit("docs")
        missing = "0123456789abcdef0123456789abcdef01234567"
        code, err = self.run_script("pull_request", missing, head)
        self.assertEqual(code, "true")
        lines = [line for line in err.splitlines() if line.strip()]
        self.assertEqual(
            len(lines), 1, "ci_changes.py did not write one stderr line on a git error"
        )
        self.assertIn("git", lines[0].lower(), "the stderr line does not name git")
        self.assertIn(
            "changed paths", lines[0].lower(), "the stderr line does not name the changed paths"
        )


class CiWorkflowTest(TestCase):
    """CI-HYGIENE-AC02, CI-HYGIENE-AC03: the jobs of ci.yml."""

    def setUp(self) -> None:
        self.text = CI.read_text(encoding="utf-8")

    def test_CI_HYGIENE_AC02_changes_job_on_ubuntu_outputs_code(self) -> None:
        block = job_block(self.text, "changes")
        self.assertTrue(block, "no changes job in ci.yml")
        keys = job_keys(block)
        self.assertTrue(
            any(k.startswith("runs-on:") and "ubuntu" in k for k in keys),
            f"the changes job does not run on ubuntu: {keys}",
        )
        self.assertTrue(
            any(re.fullmatch(r"timeout-minutes:\s*\d+", k) for k in keys),
            "the changes job has no timeout-minutes",
        )
        self.assertIn("outputs:", keys, "the changes job has no outputs")
        self.assertTrue(
            any(re.match(r"^code:\s*\S", line.strip()) for line in block),
            "the changes job does not output code",
        )

    def test_CI_HYGIENE_AC03_changes_job_runs_script_with_full_history(self) -> None:
        block = job_block(self.text, "changes")
        self.assertTrue(block, "no changes job in ci.yml")
        items = steps(block)
        checkout = [s for s in items if s and s[0].startswith("uses: actions/checkout@")]
        self.assertTrue(checkout, "the changes job has no checkout step")
        self.assertTrue(
            any(re.fullmatch(r"fetch-depth:\s*0", k) for k in checkout[0]),
            "the changes job checkout has no fetch-depth: 0",
        )
        runs = [s for s in items if any("scripts/ci_changes.py" in k for k in s)]
        self.assertEqual(len(runs), 1, "the changes job does not run scripts/ci_changes.py once")
        joined = "\n".join(runs[0])
        self.assertIn("github.event_name", joined, "the script step does not get the event name")
        self.assertFalse(
            any(k.startswith("continue-on-error:") for k in runs[0]),
            "the script step must not use continue-on-error",
        )

    def test_CI_HYGIENE_AC03_changes_output_wired_to_script_step(self) -> None:
        # CI-HYGIENE-AC03: outputs.code reads the script step's output, and that
        # step gets the event name and the pull request SHAs through env.
        block = job_block(self.text, "changes")
        self.assertTrue(block, "no changes job in ci.yml")
        runs = [s for s in steps(block) if any("scripts/ci_changes.py" in k for k in s)]
        self.assertEqual(len(runs), 1, "the changes job does not run scripts/ci_changes.py once")
        ids = [m.group(1) for k in runs[0] if (m := re.fullmatch(r"id:\s*([\w-]+)", k))]
        self.assertEqual(len(ids), 1, "the script step has no id")
        code = [m.group(1) for line in block if (m := re.fullmatch(r"code:\s*(.+)", line.strip()))]
        self.assertEqual(len(code), 1, "the changes job does not output code once")
        self.assertRegex(
            code[0],
            rf"^\$\{{\{{\s*steps\.{re.escape(ids[0])}\.outputs\.code\s*\}}\}}$",
            "outputs.code does not read the script step's code output",
        )
        env = {
            m.group(1): m.group(2)
            for k in runs[0]
            if (m := re.fullmatch(r"(EVENT|BASE|HEAD):\s*\$\{\{\s*(\S+)\s*\}\}", k))
        }
        self.assertEqual(
            env,
            {
                "EVENT": "github.event_name",
                "BASE": "github.event.pull_request.base.sha",
                "HEAD": "github.event.pull_request.head.sha",
            },
            "the script step env does not pass EVENT, BASE and HEAD from the event",
        )

    def test_CLI_HARDENING_AC09_os_tests_need_changes_and_run_unless_cancelled(self) -> None:
        # CLI-HARDENING-AC09 (replaces CI-HYGIENE-AC02's "no job-level if"):
        # the job needs `changes` and has `if: ${{ !cancelled() }}`, so a
        # failed `changes` job still runs the OS tests.
        block = job_block(self.text, "os-tests")
        self.assertTrue(block, "no os-tests job in ci.yml")
        keys = job_keys(block)
        self.assertTrue(
            any(re.fullmatch(r"needs:\s*(changes|\[\s*changes\s*\])", k) for k in keys),
            f"os-tests has no needs: changes: {keys}",
        )
        job_ifs = [k for k in keys if k.startswith("if:")]
        self.assertEqual(
            [re.sub(r"^if:\s*", "", k) for k in job_ifs],
            [JOB_IF],
            f"os-tests needs exactly one job-level `if: {JOB_IF}`: {job_ifs}",
        )

    def test_CLI_HARDENING_AC09_os_tests_steps_after_checkout_have_the_if(self) -> None:
        # CLI-HARDENING-AC09 (was CI-HYGIENE-AC02): every step after checkout
        # has `if: needs.changes.outputs.code != 'false'`.
        block = job_block(self.text, "os-tests")
        self.assertTrue(block, "no os-tests job in ci.yml")
        items = steps(block)
        self.assertTrue(items, "os-tests has no steps")
        self.assertTrue(
            items[0][0].startswith("uses: actions/checkout@"),
            "the first os-tests step is not checkout",
        )
        self.assertGreater(len(items), 1, "os-tests has no steps after checkout")
        for step in items[1:]:
            with self.subTest(step=step[0]):
                self.assertEqual(step_if(step), STEP_IF, f"step {step[0]!r} lacks the if")

    def test_CI_HYGIENE_AC02_os_tests_matrix_and_name_unchanged(self) -> None:
        block = job_block(self.text, "os-tests")
        self.assertTrue(block, "no os-tests job in ci.yml")
        self.assertTrue(
            any(
                re.fullmatch(r"os:\s*\[\s*macos-latest\s*,\s*windows-latest\s*\]", line.strip())
                for line in block
            ),
            "the os-tests matrix is not [macos-latest, windows-latest]",
        )
        self.assertFalse(
            any(k.startswith("name:") for k in job_keys(block)),
            "os-tests got a job name; its check names would change",
        )

    def test_CI_HYGIENE_AC02_check_and_mass_do_not_read_changes(self) -> None:
        # CI-DEDUP-AC02 amends this AC: mass now needs changes (test_ci_dedup.py);
        # check still does not read it.
        for job in ("check",):
            with self.subTest(job=job):
                block = job_block(self.text, job)
                self.assertTrue(block, f"no {job} job in ci.yml")
                self.assertFalse(
                    any(k.startswith("needs:") and "changes" in k for k in job_keys(block)),
                    f"{job} must not need changes",
                )
                self.assertFalse(
                    any("needs.changes" in line for line in block),
                    f"{job} must not read needs.changes",
                )


class EvalsLintTest(TestCase):
    """CI-HYGIENE-AC04: `make lint` and `make format` cover evals/."""

    def test_CI_HYGIENE_AC04_lint_checks_evals_with_e_f_and_exclusions(self) -> None:
        checks = [line for line in ruff_lines("lint", "check") if "--fix" not in line]
        self.assertTrue(checks, "make lint does not run ruff check on evals/")
        self.assertEqual(evals_settings_ok(checks[0], select=True), [], checks[0])

    def test_CI_HYGIENE_AC04_lint_checks_evals_formatting(self) -> None:
        checks = [line for line in ruff_lines("lint", "format") if "--check" in line]
        self.assertTrue(checks, "make lint does not run ruff format --check on evals/")
        self.assertEqual(evals_settings_ok(checks[0], select=False), [], checks[0])

    def test_CI_HYGIENE_AC04_format_formats_evals_with_same_settings(self) -> None:
        formats = [line for line in ruff_lines("format", "format") if "--check" not in line]
        self.assertTrue(formats, "make format does not run ruff format on evals/")
        self.assertEqual(evals_settings_ok(formats[0], select=False), [], formats[0])
        fixes = [line for line in ruff_lines("format", "check") if "--fix" in line]
        self.assertTrue(fixes, "make format does not run ruff check --fix on evals/")
        self.assertEqual(evals_settings_ok(fixes[0], select=True), [], fixes[0])

    def test_CI_HYGIENE_AC04_ruff_on_evals_exits_zero(self) -> None:
        ruff = shutil.which("ruff") or shutil.which("ruff", path=str(REPO / ".venv" / "bin"))
        if ruff is None:
            self.skipTest("ruff is not installed")
        lines = ruff_lines("lint", "check") + ruff_lines("lint", "format")
        self.assertEqual(len(lines), 2, "make lint does not run ruff check and format on evals/")
        for line in lines:
            argv = line.split()
            index = next(i for i, a in enumerate(argv) if a.endswith("ruff"))
            with self.subTest(command=" ".join(argv[index:])):
                proc = subprocess.run(
                    [ruff, *argv[index + 1 :]],
                    cwd=REPO,
                    env={**os.environ, "NO_COLOR": "1"},
                    capture_output=True,
                    text=True,
                    timeout=300,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout[-2000:])


class OneVersionTest(TestCase):
    """CI-HYGIENE-AC05: every version and release tag equals the CLI version."""

    def test_CI_HYGIENE_AC05_version_places_match_cli_version(self) -> None:
        release = load("release")
        version = cli_version()
        self.assertTrue(release.VERSION_PLACES, "VERSION_PLACES is empty")
        for rel, pattern in release.VERSION_PLACES.items():
            with self.subTest(file=rel):
                path = REPO / rel
                self.assertTrue(path.is_file(), f"{rel} missing")
                found = re.findall(pattern % r"([0-9A-Za-z.+-]+)", path.read_text(encoding="utf-8"))
                versions = [m[1] if isinstance(m, tuple) else m for m in found]
                self.assertTrue(versions, f"{rel}: no version line")
                self.assertEqual(set(versions), {version}, rel)

    def test_CI_HYGIENE_AC05_doc_release_tags_match_cli_version(self) -> None:
        release = load("release")
        version = cli_version()
        self.assertTrue(release.DOC_FILES, "DOC_FILES is empty")
        tag = re.compile(r"(?<![\w.])[@#]?v(\d+\.\d+\.\d+)(?![\d.]*\d)")
        # Not specone release tags: the version comment of a third-party action
        # pinned to a commit SHA (`uses: x/y@<sha> # v7.0.1`), and a history
        # statement (`since v0.10.0`).
        not_release = re.compile(r"@[0-9a-f]{40}\s+#\s*v\d+\.\d+\.\d+|\b[Ss]ince\s+v\d+\.\d+\.\d+")
        for rel in release.DOC_FILES:
            with self.subTest(file=rel):
                path = REPO / rel
                self.assertTrue(path.is_file(), f"{rel} missing")
                text = not_release.sub("", path.read_text(encoding="utf-8"))
                stale = sorted(
                    {m.group(0) for m in tag.finditer(text)}
                    - {f"v{version}", f"@v{version}", f"#v{version}"}
                )
                self.assertEqual(stale, [], f"{rel}: stale release tags")


class ExampleWorkflowTest(TestCase):
    """CI-HYGIENE-AC06: no stale TODO in review/examples/."""

    def files(self) -> list[Path]:
        found = sorted(p for p in EXAMPLES.iterdir() if p.is_file())
        self.assertTrue(found, "no files in review/examples/")
        return found

    def test_CI_HYGIENE_AC06_examples_have_no_todo_owner(self) -> None:
        for path in self.files():
            with self.subTest(file=path.name):
                self.assertNotIn("TODO(owner)", path.read_text(encoding="utf-8"))

    def test_CI_HYGIENE_AC06_release_sha_lines_follow_a_replace_comment(self) -> None:
        checked = 0
        for path in self.files():
            lines = path.read_text(encoding="utf-8").splitlines()
            for i, line in enumerate(lines):
                if "RELEASE_SHA" not in line or line.strip().startswith("#"):
                    continue
                checked += 1
                comment: list[str] = []
                j = i - 1
                while j >= 0 and lines[j].strip().startswith("#"):
                    comment.insert(0, lines[j].strip().lstrip("#").strip())
                    j -= 1
                text = re.sub(r"\s+", " ", " ".join(comment)).lower()
                with self.subTest(file=path.name, line=i + 1):
                    self.assertIn("replace release_sha", text, "no replace comment above")
                    self.assertIn("release tag", text, "the comment does not name the release tag")
                    self.assertIn("full commit sha", text, "the comment does not name the full SHA")
        self.assertGreater(checked, 0, "no RELEASE_SHA line in review/examples/")
