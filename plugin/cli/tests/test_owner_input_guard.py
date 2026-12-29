"""Tests for the guard in Codex, Copilot CLI and Gemini CLI (spec: OWNER-INPUT-AC06).

`specone guard --host <tool>` reads each tool's documented hook payload and
writes that tool's deny form; `specone init --tools <tool>` merges one hook
that runs it. Every test name carries OWNER-INPUT-AC06.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from tests.git_support import git, git_env
from tests.schema_check import check, load_schema
from tests.support import POSIX_ONLY, make_project, run_cli

CLI_DIR = Path(__file__).resolve().parents[1]
SRC = CLI_DIR / "src"
LAUNCHER = ".specone/bin/specone"
APPROVE = "specone approve ABC"
WAIVE = "specone findings waive ABC F1 accepted-risk too slow to fix"
AUDIT_WAIVE = "specone audit waive GHSA-aaaa-bbbb-cccc not used"
CWD = tempfile.gettempdir()  # a folder with no specone config
FILES = {
    "codex": ".codex/hooks.json",
    "copilot": ".github/hooks/specone.json",
    "gemini": ".gemini/settings.json",
}


@contextmanager
def temp_dir(name: str = "") -> Iterator[Path]:
    """A resolved temporary folder, with a subfolder `name` when given."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp).resolve() / name if name else Path(tmp).resolve()
        path.mkdir(parents=True, exist_ok=True)
        yield path


def guard(host: str | None, payload: Any) -> tuple[int, str]:
    """Runs `specone guard [--host <host>]` with a payload on stdin."""
    argv = [sys.executable, "-m", "specone", "guard", *(["--host", host] if host else [])]
    with temp_dir() as tmp:
        proc = subprocess.run(
            argv,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=tmp,
            env={**os.environ, "PYTHONPATH": str(SRC)},
            timeout=60,
            check=False,
        )
    return proc.returncode, proc.stdout


def codex(command: str, cwd: str = CWD) -> dict[str, Any]:
    """A Codex PreToolUse payload for a Bash call."""
    return {
        "session_id": "s",
        "hook_event_name": "PreToolUse",
        "cwd": cwd,
        "tool_name": "Bash",
        "tool_use_id": "t",
        "tool_input": {"command": command},
    }


def copilot(command: str, as_text: bool = True) -> dict[str, Any]:
    """A Copilot CLI camelCase `preToolUse` payload for a bash call."""
    args: Any = {"command": command}
    return {
        "sessionId": "s",
        "timestamp": 1,
        "cwd": CWD,
        "toolName": "bash",
        "toolArgs": json.dumps(args) if as_text else args,
    }


def gemini(command: str) -> dict[str, Any]:
    """A Gemini CLI BeforeTool payload for a shell call."""
    return {
        "session_id": "s",
        "hook_event_name": "BeforeTool",
        "cwd": CWD,
        "timestamp": "2026-12-27T00:00:00Z",
        "tool_name": "run_shell_command",
        "tool_input": {"command": command, "description": "x"},
    }


def reason_of(host: str, out: str) -> str:
    """The refusal reason from a host's deny output (fails on any other shape)."""
    data = json.loads(out)
    if host == "codex":
        inner = data["hookSpecificOutput"]
        assert inner["hookEventName"] == "PreToolUse", data
        assert inner["permissionDecision"] == "deny", data
        return str(inner["permissionDecisionReason"])
    if host == "copilot":
        assert data["permissionDecision"] == "deny", data
        return str(data["permissionDecisionReason"])
    assert data["decision"] == "deny", data
    return str(data["reason"])


class GuardHostTest(unittest.TestCase):
    """`specone guard --host <tool>` (OWNER-INPUT-AC06)."""

    def assert_refused(self, host: str, payload: dict[str, Any], shown: str) -> str:
        code, out = guard(host, payload)
        self.assertEqual(code, 0, out)
        reason = reason_of(host, out)
        self.assertIn(shown, reason)
        self.assertNotIn("/specone:", reason)
        return reason

    def test_OWNER_INPUT_AC06_codex_refuses_in_its_deny_form(self) -> None:
        shown = "`! .specone/bin/specone approve ABC`"
        reason = self.assert_refused("codex", codex(APPROVE), shown)
        self.assertIn("human-only", reason)
        self.assert_refused("codex", codex(WAIVE), "! .specone/bin/specone findings waive ABC F1")
        self.assert_refused(
            "codex", codex(AUDIT_WAIVE), "! .specone/bin/specone audit waive GHSA-aaaa-bbbb-cccc"
        )
        self.assertEqual(guard("codex", codex("ls")), (0, ""))

    def test_OWNER_INPUT_AC06_codex_keeps_the_other_checks(self) -> None:
        code, out = guard("codex", codex("cat .env"))
        self.assertEqual(code, 0)
        self.assertIn(".env", reason_of("codex", out))

    def test_OWNER_INPUT_AC06_copilot_reads_both_payload_forms(self) -> None:
        self.assert_refused("copilot", copilot(APPROVE), "`! .specone/bin/specone approve ABC`")
        self.assert_refused(
            "copilot", copilot(APPROVE, as_text=False), "! .specone/bin/specone approve ABC"
        )
        pascal = {**codex(APPROVE)}  # the VS Code compatible `PreToolUse` form
        self.assert_refused("copilot", pascal, "! .specone/bin/specone approve ABC")
        self.assert_refused("copilot", copilot(WAIVE), "! .specone/bin/specone findings waive")
        self.assertEqual(guard("copilot", copilot("ls")), (0, ""))

    def test_OWNER_INPUT_AC06_gemini_refuses_with_decision_deny(self) -> None:
        reason = self.assert_refused(
            "gemini", gemini(APPROVE), "`.specone/bin/specone approve ABC`"
        )
        self.assertNotIn("! .specone", reason)  # Gemini's `!` shell mode is not confirmed
        self.assert_refused("gemini", gemini(AUDIT_WAIVE), ".specone/bin/specone audit waive")
        self.assertEqual(guard("gemini", gemini("ls")), (0, ""))

    def test_OWNER_INPUT_AC06_bare_guard_is_unchanged(self) -> None:
        code, out = guard(None, codex(APPROVE))
        self.assertEqual(code, 0)
        reason = json.loads(out)["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("/specone:approve", reason)
        self.assertNotIn("! .specone", reason)

    def test_OWNER_INPUT_AC06_unknown_host_is_a_usage_error(self) -> None:
        code, _out = guard("cursor", codex(APPROVE))
        self.assertEqual(code, 2)


def init(root: Path, *extra: str) -> tuple[dict[str, Any], str]:
    """Runs init with `--json` (schema-checked) and again for the text report."""
    code, out, _err = run_cli(["--root", str(root), "init", "--json", *extra])
    assert code == 0, out
    payload: dict[str, Any] = json.loads(out)
    errors = check(payload, load_schema("init-1"))
    assert errors == [], errors
    return payload, out


def init_text(root: Path, *extra: str) -> str:
    code, out, _err = run_cli(["--root", str(root), "init", *extra])
    assert code == 0, out
    return out


def hook_commands(tool: str, data: dict[str, Any]) -> list[str]:
    """Every hook command in a tool's hooks file."""
    if tool == "copilot":
        return [str(e.get("bash", "")) for e in data["hooks"]["preToolUse"]]
    event = "PreToolUse" if tool == "codex" else "BeforeTool"
    return [str(h["command"]) for e in data["hooks"][event] for h in e["hooks"]]


class InitHookTest(unittest.TestCase):
    """`specone init --tools <tool>` writes the guard hook (OWNER-INPUT-AC06)."""

    def test_OWNER_INPUT_AC06_init_writes_each_tools_hook(self) -> None:
        with temp_dir() as tmp:
            root = make_project(tmp, {})
            payload, _ = init(root, "--tools", "codex,copilot,gemini")
            codex_data = json.loads((root / FILES["codex"]).read_text())
            entry = codex_data["hooks"]["PreToolUse"][0]
            # Amended by HOST-FILE-TOOLS (AC01): the Codex matcher also matches apply_patch.
            self.assertEqual(entry["matcher"], "Bash|apply_patch")
            self.assertEqual(entry["hooks"][0]["type"], "command")
            self.assertIn("guard --host codex", entry["hooks"][0]["command"])
            copilot_data = json.loads((root / FILES["copilot"]).read_text())
            self.assertEqual(copilot_data["version"], 1)
            row = copilot_data["hooks"]["preToolUse"][0]
            self.assertEqual(row["type"], "command")
            self.assertIn("guard --host copilot", row["bash"])
            gemini_data = json.loads((root / FILES["gemini"]).read_text())
            entry = gemini_data["hooks"]["BeforeTool"][0]
            # Amended by HOST-FILE-TOOLS (AC02): the Gemini matcher also matches its file tools.
            self.assertEqual(
                entry["matcher"],
                "^(run_shell_command|write_file|replace|read_file|glob|grep_search)$",
            )
            self.assertIn("guard --host gemini", entry["hooks"][0]["command"])
            hooks = {h["tool"]: h for h in payload["guard_hooks"]}
            self.assertEqual(set(hooks), {"codex", "copilot", "gemini"})
            for tool, rel in FILES.items():
                self.assertEqual(hooks[tool]["file"], rel)
                self.assertEqual(hooks[tool]["action"], "create")
                self.assertIn(f"guard --host {tool}", hooks[tool]["command"])
                self.assertIn(rel, payload["created"])
            text = init_text(root)
            for tool, rel in FILES.items():
                self.assertIn(rel, text)
                self.assertIn(f"guard --host {tool}", text)

    def test_OWNER_INPUT_AC06_init_keeps_other_keys_and_adds_one_copy(self) -> None:
        with temp_dir() as tmp:
            root = make_project(tmp, {})
            other = {"type": "command", "command": "echo mine"}
            existing: dict[str, Any] = {
                "theme": "dark",
                "hooks": {
                    "BeforeTool": [{"matcher": "write_file", "hooks": [other]}],
                    "AfterTool": [{"matcher": "x", "hooks": [other]}],
                },
            }
            (root / ".gemini").mkdir()
            (root / FILES["gemini"]).write_text(json.dumps(existing))
            payload, _ = init(root, "--tools", "gemini")
            self.assertEqual(payload["guard_hooks"][0]["action"], "update")
            data = json.loads((root / FILES["gemini"]).read_text())
            self.assertEqual(data["theme"], "dark")
            self.assertEqual(data["hooks"]["AfterTool"], existing["hooks"]["AfterTool"])
            self.assertEqual(data["hooks"]["BeforeTool"][0], existing["hooks"]["BeforeTool"][0])
            before = (root / FILES["gemini"]).read_bytes()
            payload, _ = init(root, "--tools", "gemini")
            self.assertEqual(payload["guard_hooks"][0]["action"], "unchanged")
            self.assertEqual((root / FILES["gemini"]).read_bytes(), before)
            ours = [c for c in hook_commands("gemini", data) if "guard --host" in c]
            self.assertEqual(len(ours), 1)

    def test_OWNER_INPUT_AC06_dry_run_writes_no_hook(self) -> None:
        with temp_dir() as tmp:
            root = make_project(tmp, {})
            payload, _ = init(root, "--tools", "codex,copilot,gemini", "--dry-run")
            self.assertEqual({h["action"] for h in payload["guard_hooks"]}, {"create"})
            for rel in FILES.values():
                self.assertFalse((root / rel).exists(), rel)

    def test_OWNER_INPUT_AC06_bad_file_is_left_alone_with_a_warning(self) -> None:
        with temp_dir() as tmp:
            root = make_project(tmp, {})
            (root / ".codex").mkdir()
            (root / FILES["codex"]).write_text("{not json")
            (root / ".github" / "hooks").mkdir(parents=True)
            (root / FILES["copilot"]).write_text('{"version": 1, "hooks": []}')
            (root / ".gemini").mkdir()
            (root / FILES["gemini"]).write_text('{"hooks": {"BeforeTool": {}}}')
            before = {rel: (root / rel).read_bytes() for rel in FILES.values()}
            payload, _ = init(root, "--tools", "codex,copilot,gemini")
            for rel, data in before.items():
                self.assertEqual((root / rel).read_bytes(), data, rel)
            self.assertEqual({h["action"] for h in payload["guard_hooks"]}, {"not_added"})
            warned = [w for w in payload["warnings"] if w["code"] == "guard_hook_not_added"]
            self.assertEqual(sorted(f for w in warned for f in w["files"]), sorted(FILES.values()))
            text = init_text(root)
            for tool in FILES:
                self.assertIn(f"guard --host {tool}", text)

    @POSIX_ONLY
    def test_OWNER_INPUT_AC06_symlinked_hook_folder_is_left_alone(self) -> None:
        # OWNER-INPUT-AC06: a hook folder that is a symlink is never followed out of
        # the project, for every tool.
        with temp_dir() as tmp:
            root = make_project(tmp / "project", {})
            outside = tmp / "outside"
            for folder in (".gemini", ".github/hooks", ".codex"):
                (outside / folder).mkdir(parents=True)
            (root / ".gemini").symlink_to(outside / ".gemini", target_is_directory=True)
            (root / ".github").mkdir()
            (root / ".github" / "hooks").symlink_to(
                outside / ".github/hooks", target_is_directory=True
            )
            (root / ".codex").symlink_to(outside / ".codex", target_is_directory=True)
            payload, _ = init(root, "--tools", "codex,copilot,gemini")
            self.assertEqual({h["action"] for h in payload["guard_hooks"]}, {"not_added"})
            warned = [w for w in payload["warnings"] if w["code"] == "guard_hook_not_added"]
            self.assertEqual(sorted(f for w in warned for f in w["files"]), sorted(FILES.values()))
            self.assertEqual([p for p in outside.rglob("*") if p.is_file()], [])


@POSIX_ONLY
class LauncherHookTest(unittest.TestCase):
    """The written hook commands run the real launcher (OWNER-INPUT-AC06)."""

    def sh(self, command: str, payload: dict[str, Any], cwd: Path, top: str) -> Any:
        """Runs a hook command with /bin/sh, as the tools do."""
        return subprocess.run(
            ["/bin/sh", "-c", command],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=cwd,
            env=git_env({"GEMINI_PROJECT_DIR": top}),
            timeout=60,
            check=False,
        )

    def run_hook(self, command: str, payload: dict[str, Any], cwd: Path, root: Path) -> str:
        proc = self.sh(command, payload, cwd, str(root))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return str(proc.stdout)

    def test_OWNER_INPUT_AC06_hooks_run_from_nested_dir_with_spaces(self) -> None:
        with temp_dir("my repo") as repo:
            git(repo, "init", "-q")
            root = make_project(repo / "sub app", {})
            payload, _ = init(root, "--tools", "codex,copilot,gemini")
            self.assertTrue((root / LAUNCHER).is_file())
            nested = repo / "sub app" / "deep dir"
            nested.mkdir()
            commands = {h["tool"]: h["command"] for h in payload["guard_hooks"]}
            for where in (root, nested):
                out = self.run_hook(commands["codex"], codex(APPROVE, str(where)), where, root)
                launcher = os.path.relpath(root / LAUNCHER, where)
                self.assertIn(f"! {launcher} approve ABC", reason_of("codex", out))
                for cmd in (WAIVE, AUDIT_WAIVE):
                    refused = self.run_hook(commands["codex"], codex(cmd, str(where)), where, root)
                    self.assertIn(
                        f"! {launcher} {cmd.split()[1]} waive", reason_of("codex", refused)
                    )
                out = self.run_hook(commands["copilot"], copilot(APPROVE), where, root)
                self.assertIn("approve ABC", reason_of("copilot", out))
                out = self.run_hook(commands["gemini"], gemini(APPROVE), where, root)
                self.assertIn("approve ABC", reason_of("gemini", out))
                self.assertEqual(self.run_hook(commands["codex"], codex("ls"), where, root), "")
            self.assertIn(shlex.quote("sub app/.specone/bin/specone"), commands["codex"])

    def test_OWNER_INPUT_AC06_copilot_hook_lets_calls_through_without_launcher(self) -> None:
        # Copilot CLI blocks a call on any non-zero hook exit: a missing
        # launcher (a fresh clone) must not block every shell call.
        with temp_dir("repo") as repo:
            git(repo, "init", "-q")
            root = make_project(repo, {})
            payload, _ = init(root, "--tools", "copilot")
            command = payload["guard_hooks"][0]["command"]
            (root / LAUNCHER).unlink()
            self.assertEqual(self.run_hook(command, copilot("ls"), root, root), "")

    def test_OWNER_INPUT_AC06_empty_top_never_runs_from_the_filesystem_root(self) -> None:
        # Outside git (Codex, Copilot CLI) or with GEMINI_PROJECT_DIR empty, the
        # hook runs nothing: never `/.specone/bin/specone`. Copilot stays fail-open.
        with temp_dir("my repo") as repo, temp_dir("no git") as outside:
            git(repo, "init", "-q")
            root = make_project(repo, {})
            payload, _ = init(root, "--tools", "codex,copilot,gemini")
            for hook in payload["guard_hooks"]:
                with self.subTest(tool=hook["tool"]):
                    proc = self.sh(hook["command"], codex(APPROVE, str(outside)), outside, "")
                    self.assertEqual(proc.stdout, "")
                    self.assertNotIn("/.specone/bin/specone", proc.stderr)
                    if hook["tool"] == "copilot":
                        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
