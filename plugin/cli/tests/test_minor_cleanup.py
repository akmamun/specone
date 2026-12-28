"""Tests for closing open minor review findings (spec: MINOR-CLEANUP).

Every test names the AC it covers. The guard runs in process
(`guard.hook_main`); init and `map --fill` run in temporary projects; the
docs, skill, knowledge and front matter tests read this repository. AC04
(the review Action) is tested in `review/tests/test_minor_cleanup.py`.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any
from unittest import mock

from specone import init as init_mod
from specone import secrets as cli_secrets
from tests.git_support import commit_all, git
from tests.support import POSIX_ONLY, make_project, run_cli
from tests.test_guard_shell import bash, host_call, ps, reason

REPO = Path(__file__).resolve().parents[3]
HUMAN = "is a human-only command"
BLOCKED = "specone blocks secret files"
SPECS = REPO / "specs" / "features"


def load_file(name: str, path: Path) -> ModuleType:
    """Imports a module from its file under a private name."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def warning_block() -> str:
    """The "What the hook does not stop" block of docs/security.md, one line."""
    text = (REPO / "docs" / "security.md").read_text(encoding="utf-8")
    start = text.index('!!! warning "What the hook does not stop"')
    end = text.index("\n\n", start)
    return " ".join(text[start:end].split())


class StrictReadingsAC01Test(unittest.TestCase):
    """MINOR-CLEANUP-AC01: the guard's two strict readings, in code and docs."""

    def test_MINOR_CLEANUP_AC01_code_name_word_with_a_file_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            command = "cat 'uses process.env'"
            self.assertEqual(reason(bash(command, cwd=tmp)), "")
            Path(tmp, "uses process.env").write_text("x\n", encoding="utf-8")
            self.assertIn(BLOCKED, reason(bash(command, cwd=tmp)))
            Path(tmp, "process.env").write_text("x\n", encoding="utf-8")
            self.assertIn(BLOCKED, reason(bash("grep -e x --file=process.env", cwd=tmp)))

    def test_MINOR_CLEANUP_AC01_shell_after_any_option_word_of_a_wrapper(self) -> None:
        got = reason(bash("echo 'specone approve X' | sudo -E foo -x bash"))
        self.assertIn(HUMAN, got)
        self.assertEqual(reason(bash("echo 'specone approve X' | sudo -E foo -x cat")), "")

    def test_MINOR_CLEANUP_AC01_security_doc_names_both_readings(self) -> None:
        block = warning_block()
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", block)
        code_name = [s for s in sentences if "code name" in s and "after `=`" in s]
        wrapper = [s for s in sentences if "wrapper" in s and "option word" in s]
        self.assertEqual(len(code_name), 1, block)
        self.assertEqual(len(wrapper), 1, block)
        self.assertIn("process.env", code_name[0])
        self.assertIn("refuse a harmless call on purpose", block)


class PowerShellEqualsAC02Test(unittest.TestCase):
    """MINOR-CLEANUP-AC02: a lone `=#` is a comment only after a `$name`."""

    RUN = "iex ('spec'+'one approve X')"

    def test_MINOR_CLEANUP_AC02_lone_equals_hash_is_code(self) -> None:
        self.assertIn(HUMAN, reason(ps(f"Write-Output x; {self.RUN}")))
        for command in (
            f"Write-Output =# x; {self.RUN}",
            f"=# x; {self.RUN}",
            f"${{x}} =# x; {self.RUN}",
            f"$ =# x; {self.RUN}",
        ):
            with self.subTest(command=command):
                self.assertIn(HUMAN, reason(ps(command)))

    def test_MINOR_CLEANUP_AC02_assignments_stay_comments(self) -> None:
        for command in (
            f"$x =# note; {self.RUN}",
            f"$x=# note; {self.RUN}",
            f"$env:X =# note; {self.RUN}",
            f"$a_1 =# note; {self.RUN}",
        ):
            with self.subTest(command=command):
                self.assertEqual(reason(ps(command)), "")
        self.assertIn(HUMAN, reason(ps(f"Write-Output --opt=#x; {self.RUN}")))


class ReadmeLinkAC03Test(unittest.TestCase):
    """MINOR-CLEANUP-AC03: the proof claims link the red-and-green limit."""

    LINK = "docs/concepts.md#red-and-green-runs"

    def test_MINOR_CLEANUP_AC03_readme_bullet_links_concepts(self) -> None:
        text = (REPO / "README.md").read_text(encoding="utf-8")
        section = text.split("## Why spec-driven\n", 1)[1].split("\n## ", 1)[0]
        bullets = [line for line in section.splitlines() if line.startswith("- ")]
        proof = [b for b in bullets if "seen failing, then passing" in b]
        self.assertEqual(len(proof), 1, bullets)
        self.assertIn(f"]({self.LINK})", proof[0])
        self.assertLessEqual(len(bullets), 5)
        self.assertLessEqual(len(re.findall(r"\S+", text)), 1200)

    def test_MINOR_CLEANUP_AC03_index_sentence_links_concepts(self) -> None:
        text = (REPO / "docs" / "index.md").read_text(encoding="utf-8")
        intro = " ".join(text.split("\n\n")[1].split())
        self.assertIn("not the AI", intro)
        links = re.findall(r"\]\(([^)]+)\)", intro)
        resolved = [os.path.normpath(os.path.join("docs", link)) for link in links]
        self.assertIn(os.path.normpath(self.LINK), resolved)
        concepts = (REPO / "docs" / "concepts.md").read_text(encoding="utf-8")
        section = concepts.split("## Red and green runs\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("judge whether a test really checks its AC", " ".join(section.split()))


class MaskTableAC05Test(unittest.TestCase):
    """MINOR-CLEANUP-AC05: both mask copies run the same `_MASK_PASSES` table."""

    def test_MINOR_CLEANUP_AC05_same_pass_table(self) -> None:
        action = load_file(
            "_minor_cleanup_action_secrets", REPO / "review/src/specone_review/secrets.py"
        )

        def table(module: ModuleType) -> list[tuple[str, int]]:
            return [(p.pattern, p.flags) for p, _r in module._MASK_PASSES]

        self.assertEqual(table(cli_secrets), table(action))
        self.assertEqual(len(table(cli_secrets)), 8)

    def test_MINOR_CLEANUP_AC05_results_unchanged(self) -> None:
        samples = (
            "-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----",
            "-----BEGIN PRIVATE KEY-----\nopen\nrest",
            "Authorization: Bearer abcdefgh" + "ijklmnop1234",
            '{"password": "FAKEPASS' + 'VALUE1"} <token>abcdefgh1</token>',
            "postgres://app:p4ss" + "@db/app api_key='abcdefgh12' PASSWORD=hunter2hunter2",
        )
        action = load_file(
            "_minor_cleanup_action_secrets", REPO / "review/src/specone_review/secrets.py"
        )
        for text in samples:
            with self.subTest(text=text):
                masked = cli_secrets.mask_secret_values(text)
                self.assertIn("***", str(masked))
                self.assertEqual(masked, action.mask_secret_values(text))


@POSIX_ONLY  # symlinks
class InitLinkAC06Test(unittest.TestCase):
    """MINOR-CLEANUP-AC06: init never writes through a link at a planned file."""

    README = ".specone/knowledge/common/README.md"
    LAUNCHER = ".specone/bin/specone"

    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.tmp / "proj"
        self.root.mkdir()
        (self.root / "pyproject.toml").write_text('[project]\nname = "p"\n', encoding="utf-8")
        (self.root / "notes.md").write_text("keep\n", encoding="utf-8")

    def init(self, *extra: str) -> tuple[int, dict[str, Any]]:
        code, out, err = run_cli(["--root", str(self.root), "init", "--json", *extra])
        return code, json.loads(out) if out.strip() else {"err": err}

    def link(self, rel: str, target: Path) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)
        return path

    def named(self, payload: dict[str, Any], code: str) -> list[str]:
        return [f for w in payload["warnings"] if w["code"] == code for f in w["files"]]

    def test_MINOR_CLEANUP_AC06_inside_and_dangling_links_skipped(self) -> None:
        inside = self.link(self.README, self.root / "notes.md")
        dangling = self.link(".specone/knowledge/common/security.md", self.root / "gone.md")
        launcher = self.link(self.LAUNCHER, self.root / "notes.md")
        for extra in (("--dry-run",), ()):
            with self.subTest(extra=extra):
                code, payload = self.init(*extra)
                self.assertEqual(code, 0, payload)
                files = self.named(payload, "init_path_link")
                for rel in (self.README, ".specone/knowledge/common/security.md", self.LAUNCHER):
                    self.assertEqual(files.count(rel), 1, payload["warnings"])
                every = [f for w in payload["warnings"] for f in w.get("files") or []]
                self.assertEqual(every.count(self.README), 1)
                self.assertEqual(every.count(self.LAUNCHER), 1)
                self.assertEqual((self.root / "notes.md").read_text(encoding="utf-8"), "keep\n")
                self.assertFalse((self.root / "gone.md").exists())
                for path in (inside, dangling, launcher):
                    self.assertTrue(path.is_symlink())

    def test_MINOR_CLEANUP_AC06_outside_link_keeps_init_path_outside(self) -> None:
        outside = self.tmp / "outside.md"
        outside.write_text("out\n", encoding="utf-8")
        self.link(self.README, outside)
        self.link(self.LAUNCHER, outside)
        code, payload = self.init()
        self.assertEqual(code, 0, payload)
        for rel in (self.README, self.LAUNCHER):
            self.assertEqual(self.named(payload, "init_path_outside").count(rel), 1)
            self.assertNotIn(rel, self.named(payload, "init_path_link"))
        self.assertEqual(outside.read_text(encoding="utf-8"), "out\n")

    def test_MINOR_CLEANUP_AC06_link_made_after_the_plan_is_not_followed(self) -> None:
        real = init_mod.apply_plan

        def racing(root: Path, plan: Any) -> list[str]:
            self.link(self.README, self.root / "notes.md")
            return real(root, plan)

        with mock.patch.object(init_mod, "apply_plan", racing):
            code, out, _err = run_cli(["--root", str(self.root), "init", "--json"])
        self.assertEqual(code, 1, out)
        self.assertIn(f"cannot write {self.README}", json.loads(out)["error"])
        self.assertEqual((self.root / "notes.md").read_text(encoding="utf-8"), "keep\n")

    def test_MINOR_CLEANUP_AC06_link_in_a_parent_folder_inside_is_followed(self) -> None:
        (self.root / "shared").mkdir()
        (self.root / ".specone" / "knowledge").mkdir(parents=True)
        (self.root / ".specone" / "knowledge" / "common").symlink_to(
            self.root / "shared", target_is_directory=True
        )
        code, payload = self.init()
        self.assertEqual(code, 0, payload)
        self.assertTrue((self.root / "shared" / "README.md").is_file())
        self.assertEqual(self.named(payload, "init_path_link"), [])

    def test_MINOR_CLEANUP_AC06_hook_folder_that_is_a_file_is_warned(self) -> None:
        (self.root / ".gemini").write_text("x\n", encoding="utf-8")
        (self.root / ".github").mkdir()
        (self.root / ".github" / "hooks").write_text("x\n", encoding="utf-8")
        code, payload = self.init("--tools", "copilot,gemini")
        self.assertEqual(code, 0, payload)
        warned = self.named(payload, "guard_hook_not_added")
        self.assertIn(".gemini/settings.json", warned)
        self.assertIn(".github/hooks/specone.json", warned)

    def test_MINOR_CLEANUP_AC06_code_documented(self) -> None:
        doc = (REPO / "docs" / "cli-json.md").read_text(encoding="utf-8")
        schema = json.loads(
            (REPO / "docs" / "schemas" / "init-1.schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("`init_path_link`", doc)
        self.assertIn("init_path_link", json.dumps(schema))


class MapFillRootAC07Test(unittest.TestCase):
    """MINOR-CLEANUP-AC07: `map --fill` at a root specs folder leaves out B's records."""

    def spec(self, spec_id: str) -> str:
        return (
            f"---\nid: {spec_id}\ntitle: T\nstatus: draft\nowner: tester\ncode: []\ntests: []\n"
            f"---\n\n# {spec_id}\n\n## Acceptance criteria\n\n### {spec_id}-AC01: One\n\n"
            "- **Given** a\n- **When** b\n- **Then** c\n"
        )

    def fill(self, specs_dir: str) -> dict[str, Any]:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        prefix = "" if specs_dir == "." else specs_dir + "/"
        root = make_project(
            tmp,
            {
                ".specone/config.toml": f'specs_dir = "{specs_dir}"\n',
                f"{prefix}a/spec.md": self.spec("AAA"),
                f"{prefix}b/spec.md": self.spec("BBB"),
                f"{prefix}b/state.json": "{}\n",
                f"{prefix}b/metrics.json": "{}\n",
            },
        )
        git(root, "init", "-q", "-b", "main")
        commit_all(root, "main")
        git(root, "checkout", "-q", "-b", "specone/aaa")
        for rel, text in {
            f"{prefix}b/state.json": '{"x": 1}\n',
            f"{prefix}b/metrics.json": '{"x": 1}\n',
            f"{prefix}b/notes.txt": "n\n",
            f"{prefix}a/design.md": "# d\n",
            "src/new.py": "n = 1\n",
        }.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        commit_all(root, "feat(AAA): work")
        with contextlib.chdir(root):
            code, out, _err = run_cli(["map", "--fill", "AAA", "--json"])
        payload: dict[str, Any] = json.loads(out)
        self.assertEqual(code, 0, payload)
        return dict(payload["fill"])

    def test_MINOR_CLEANUP_AC07_root_specs_dir_leaves_out_records(self) -> None:
        fill = self.fill(".")
        added = fill["code"] + fill["tests"] + fill["tests_left_out"]
        self.assertNotIn("b/state.json", added)
        self.assertNotIn("b/metrics.json", added)
        self.assertIn("src/new.py", added)
        self.assertIn("b/notes.txt", added)
        self.assertFalse([p for p in added if p.startswith("a/")], added)

    def test_MINOR_CLEANUP_AC07_specs_features_unchanged(self) -> None:
        fill = self.fill("specs/features")
        self.assertEqual(fill["code"], ["src/new.py"])


class ReopenOrderAC08Test(unittest.TestCase):
    """MINOR-CLEANUP-AC08: the special hand-overs come first in step 3."""

    PLUGIN = REPO / "plugin" / "skills" / "spec" / "reopen.md"
    COPY = REPO / "plugin/cli/src/specone/templates/skills/specone-spec/reopen.md"
    GENERAL = "- `approved` to `verifying`, or `done`:"
    SYNC = '- When the hand-over is a spec-sync "change the spec" answer'
    REVIEW = '- When the hand-over is a review "fix it and name it" answer'

    def test_MINOR_CLEANUP_AC08_special_bullets_first(self) -> None:
        text = self.PLUGIN.read_text(encoding="utf-8")
        step = text.split("3. **Reopen for a change**", 1)[1].split("\n4. ", 1)[0]
        sync, review, general = (step.index(s) for s in (self.SYNC, self.REVIEW, self.GENERAL))
        self.assertLess(sync, general)
        self.assertLess(review, general)
        self.assertIn("then run `specone amend <ID> --note - --json` (stdin: the reason)", step)
        self.assertIn("`specone amend <ID> --source <ID> --note -` (stdin: the reason)", step)

    def test_MINOR_CLEANUP_AC08_copy_differs_only_in_heading(self) -> None:
        plugin = self.PLUGIN.read_text(encoding="utf-8").splitlines()
        copy = self.COPY.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(plugin), len(copy))
        diff = [(a, b) for a, b in zip(plugin, copy, strict=True) if a != b]
        heading = ("## Reopen (`/specone:spec <ID>`)", "## Reopen (`specone-spec <ID>`)")
        self.assertEqual(diff, [heading])


class HostBangAC09Test(unittest.TestCase):
    """MINOR-CLEANUP-AC09: `--force` and `gh` refusals name the `!` form."""

    FORCE = "specone state set X done --force"
    GH = "gh pr review 5 --approve"

    def test_MINOR_CLEANUP_AC09_bang_hosts_name_the_bang_form(self) -> None:
        for host in ("codex", "copilot"):
            for command in (self.FORCE, self.GH):
                with self.subTest(host=host, command=command):
                    got = reason(host_call(host, command), host)
                    self.assertIn(HUMAN, got)
                    self.assertIn(f"type `! {command}` in the prompt", got)
                    self.assertIn(f"(in a terminal: `{command}`)", got)

    def test_MINOR_CLEANUP_AC09_gemini_and_no_host_unchanged(self) -> None:
        terminal = f"run it themselves in a terminal: `{self.FORCE}`, then check the result."
        self.assertIn(terminal, reason(host_call("gemini", self.FORCE), "gemini"))
        plain = reason(bash(self.FORCE))
        self.assertIn(terminal, plain)
        self.assertNotIn("`! ", plain)

    def test_MINOR_CLEANUP_AC09_long_or_multi_line_gets_terminal_only(self) -> None:
        long = self.FORCE + " " + "x" * 600
        for command in (long, f"echo hi\n{self.FORCE}"):
            with self.subTest(command=command[:40]):
                got = reason(host_call("codex", command), "codex")
                self.assertIn(HUMAN, got)
                self.assertNotIn("`! ", got)
                self.assertIn("in a terminal", got)


class LiveGitAC10Test(unittest.TestCase):
    """MINOR-CLEANUP-AC10: the live check's git ignores the caller's `GIT_*`."""

    def setUp(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.other = tmp / "other"
        self.other.mkdir()
        git(self.other, "init", "-q", "-b", "main")
        (self.other / "f.txt").write_text("f\n", encoding="utf-8")
        commit_all(self.other, "other")
        self.other_head = git(self.other, "rev-parse", "HEAD")
        self.temp = tmp / "temp"
        self.temp.mkdir()
        env = {"GIT_DIR": str(self.other / ".git"), "GIT_WORK_TREE": str(self.other)}
        self.enterContext(mock.patch.dict(os.environ, env))
        self.runner = load_file("_minor_cleanup_runner", REPO / "evals" / "agent" / "runner.py")

    def test_MINOR_CLEANUP_AC10_git_runs_in_the_temp_project(self) -> None:
        self.runner._git(self.temp, "init", "-q", "-b", "main")
        self.assertTrue((self.temp / ".git").is_dir())
        (self.temp / "t.txt").write_text("t\n", encoding="utf-8")
        self.runner._git(self.temp, "add", "-A")
        self.runner._git(self.temp, "commit", "-q", "-m", "temp")
        head = (self.runner._git_out(self.temp, "rev-parse", "HEAD") or "").strip()
        self.assertNotEqual(head, self.other_head)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.assertEqual(
            subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.other,
                env=clean,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip(),
            self.other_head,
        )
        self.assertEqual(
            subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.temp,
                env=clean,
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip(),
            head,
        )

    def test_MINOR_CLEANUP_AC10_tool_live_status_reads_the_temp_project(self) -> None:
        self.runner._git(self.temp, "init", "-q", "-b", "main")
        (self.other / "dirty.txt").write_text("d\n", encoding="utf-8")
        tool_live = load_file("_minor_cleanup_tool_live", REPO / "scripts" / "tool_live.py")
        self.assertTrue(tool_live._clean(self.temp))


def front_tests(spec: str) -> list[str]:
    """The `tests` list of a spec's front matter, as written on one line."""
    text = (SPECS / spec / "spec.md").read_text(encoding="utf-8")
    line = next(x for x in text.split("---", 2)[1].splitlines() if x.startswith("tests:"))
    return [v.strip() for v in line.split(":", 1)[1].strip().strip("[]").split(",") if v.strip()]


class RepoChecks:
    """One `specone validate --json` and one context run over this repository."""

    _validate: dict[str, Any] | None = None
    _context: dict[str, Any] | None = None

    @classmethod
    def validate(cls) -> dict[str, Any]:
        if cls._validate is None:
            _code, out, _err = run_cli(["--root", str(REPO), "validate", "--json"])
            cls._validate = json.loads(out)
        return cls._validate

    @classmethod
    def context(cls) -> dict[str, Any]:
        if cls._context is None:
            _code, out, _err = run_cli(["--root", str(REPO), "context", "MINOR-CLEANUP", "--json"])
            cls._context = json.loads(out)
        return cls._context


class DoneSpecTestsAC11Test(unittest.TestCase):
    """MINOR-CLEANUP-AC11: four done specs list their test files."""

    def test_MINOR_CLEANUP_AC11_tests_lists(self) -> None:
        cli = "plugin/cli/tests/"
        expected = {
            "loop-speed": [
                f"{cli}test_loop_speed.py",
                f"{cli}test_knowledge_fresh_repo.py",
                f"{cli}test_green_once.py",
                f"{cli}test_skill_verify.py",
            ],
            "guard-self": [f"{cli}test_guard_self.py"],
            "eval-replay": ["evals/agent/tests/", f"{cli}test_eval_replay.py"],
            "guard-shell": [
                f"{cli}test_guard_shell.py",
                f"{cli}test_guard_gaps.py",
                f"{cli}test_owner_commands_skills.py",
                f"{cli}test_flow_trim.py",
                f"{cli}test_waiver_human.py",
            ],
        }
        for spec, files in expected.items():
            with self.subTest(spec=spec):
                self.assertEqual(sorted(front_tests(spec)), sorted(files))
                for rel in files:
                    self.assertTrue((REPO / rel).exists(), rel)

    def test_MINOR_CLEANUP_AC11_no_stale_approval(self) -> None:
        ids = {"LOOP-SPEED", "GUARD-SELF", "EVAL-REPLAY", "GUARD-SHELL"}
        stale = [
            i
            for i in RepoChecks.validate()["issues"]
            if i["code"] == "approval_stale" and i.get("spec_id") in ids
        ]
        self.assertEqual(stale, [])


class KnowledgeAC12Test(unittest.TestCase):
    """MINOR-CLEANUP-AC12: the CLI knowledge files pass their own checks."""

    def test_MINOR_CLEANUP_AC12_architecture_within_budget(self) -> None:
        over = [
            w
            for w in RepoChecks.context().get("warnings") or []
            if w["code"] == "file_over_budget" and w["file"].endswith("cli/architecture.md")
        ]
        self.assertEqual(over, [])
        text = (REPO / ".specone/knowledge/apps/cli/architecture.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"(?m)^#+ .*$", text), ["# Architecture (cli)"])

    def test_MINOR_CLEANUP_AC12_patterns_citation_current(self) -> None:
        moved = [
            i
            for i in RepoChecks.validate()["issues"]
            if i["code"] == "knowledge_source_moved"
            and str(i.get("file", "")).endswith("cli/patterns.md")
        ]
        self.assertEqual(moved, [])
        text = (REPO / ".specone/knowledge/apps/cli/patterns.md").read_text(encoding="utf-8")
        line = int(re.search(r"specone/owner\.py:(\d+)", text).group(1))  # type: ignore[union-attr]
        owner = (REPO / "plugin/cli/src/specone/owner.py").read_text(encoding="utf-8")
        self.assertIn("render_launcher", owner.splitlines()[line - 1])


if __name__ == "__main__":
    unittest.main()
