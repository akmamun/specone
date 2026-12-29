"""Tests for the guard's own launcher and hook files (spec: GUARD-SELF).

Every test name carries the AC it covers. The hook runs in process
(`guard.hook_main`), so no guard test spawns a subprocess.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import guard as guard_mod
from specone import init as init_mod
from tests.flow_support import read_state, write_state
from tests.git_support import git
from tests.speed import assert_linear
from tests.support import make_project, run_cli
from tests.test_approve import ApproveCase, path_to
from tests.test_owner_commands_cli import owner, owner_env
from tests.test_owner_input_guard import FILES, init

REPO = Path(__file__).resolve().parents[3]
REAL_CLI = REPO / "plugin/cli/bin/specone"
LAUNCHERS = Path(__file__).resolve().parent / "fixtures" / "launchers"
LAUNCHER = ".specone/bin/specone"
DEMO = "DEMO"
SELF_REASON = "only `specone init` writes this file"
HOOK = '"$top"/.specone/bin/specone guard --host {host}'


def hook(data: dict[str, Any], host: str | None = None) -> str:
    """Runs the hook on one payload and returns its stdout."""
    out = io.StringIO()
    assert guard_mod.hook_main(io.StringIO(json.dumps(data)), out, host) == 0
    return out.getvalue()


def reason(data: dict[str, Any], host: str | None = None) -> str:
    """The deny reason in any host form, or "" when the call goes on."""
    out = hook(data, host)
    if not out:
        return ""
    found = json.loads(out)
    if "hookSpecificOutput" in found:
        return str(found["hookSpecificOutput"]["permissionDecisionReason"])
    return str(found.get("permissionDecisionReason") or found.get("reason"))


def call(tool: str, cwd: str = "/project", **tool_input: Any) -> dict[str, Any]:
    return {
        "hook_event_name": "PreToolUse",
        "cwd": cwd,
        "tool_name": tool,
        "tool_input": tool_input,
    }


def bash(command: str, cwd: str = "/project") -> dict[str, Any]:
    return call("Bash", cwd, command=command)


def host_call(host: str, command: str, cwd: str = "/project") -> dict[str, Any]:
    """A shell call in each host's documented payload form."""
    if host == "copilot":
        return {"toolName": "bash", "toolArgs": json.dumps({"command": command}), "cwd": cwd}
    tool = "run_shell_command" if host == "gemini" else "Bash"
    return {"tool_name": tool, "tool_input": {"command": command}, "cwd": cwd}


class LauncherFilesAC01Test(unittest.TestCase):
    """GUARD-SELF-AC01: agents cannot write the launcher or the specone hook file."""

    def test_GUARD_SELF_AC01_file_tools_and_shell_writes_are_refused(self) -> None:
        cases = [
            call("Edit", file_path=".specone/bin/specone", old_string="a", new_string="b"),
            call("Write", file_path="/project/.SPECONE/BIN/SPECONE.CMD", content="x"),
            call("MultiEdit", file_path=".github/hooks/specone.json", edits=[]),
            call("NotebookEdit", notebook_path=".specone/bin/specone", new_source="x"),
            bash("echo exit 0 > .specone/bin/specone"),
            bash("rm -f .specone/bin/specone"),
            bash("mv .specone/bin/specone /tmp/old"),
            bash("mv /tmp/evil .specone/bin/specone"),
            bash("chmod -x .specone/bin/specone"),
            bash("chmod 000 .Github/Hooks/Specone.json"),
            bash("cp /tmp/evil.json .github/hooks/specone.json"),
            bash("printf x | tee .specone/bin/specone.cmd"),
            bash("sed -i s/guard/none/ .github/hooks/specone.json"),
            bash("cd .specone/bin && rm specone"),
            call("PowerShell", command="Set-Content .specone/bin/specone 'x'"),
            call("PowerShell", command="Remove-Item .github/hooks/specone.json"),
        ]
        for data in cases:
            with self.subTest(data=data["tool_input"]):
                found = reason(data)
                self.assertIn(SELF_REASON, found)
                self.assertIn("the owner may run `specone init`", found)

    def test_GUARD_SELF_AC01_every_host_refuses_a_shell_write(self) -> None:
        for host in ("codex", "copilot", "gemini"):
            with self.subTest(host=host):
                self.assertIn(SELF_REASON, reason(host_call(host, "rm .specone/bin/specone"), host))

    def test_GUARD_SELF_AC01_reads_and_git_records_are_allowed(self) -> None:
        for data in (
            call("Read", file_path=".specone/bin/specone"),
            bash("cat .specone/bin/specone"),
            bash("git add .specone/bin/specone .github/hooks/specone.json"),
            bash("git diff .specone/bin/specone"),
            bash("git commit -m 'refresh the launcher'"),
            bash("chmod +x scripts/run.sh"),
            bash("chmod 644 specs/features/x/state.json"),  # chmod is new for AC01 files only
        ):
            with self.subTest(data=data["tool_input"]):
                self.assertEqual(hook(data), "")


def specone_hook(host: str) -> dict[str, Any]:
    command = HOOK.format(host=host)
    matcher = "Bash" if host == "codex" else "run_shell_command"
    return {"matcher": matcher, "hooks": [{"type": "command", "command": command}]}


class SharedHookFilesAC02Test(unittest.TestCase):
    """GUARD-SELF-AC02: shared hook files keep the specone hook."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        (self.root / ".codex").mkdir()
        (self.root / ".gemini").mkdir()
        self.codex = {"hooks": {"PreToolUse": [specone_hook("codex")]}}
        self.gemini = {
            "model": {"name": "flash"},
            "hooks": {"BeforeTool": [specone_hook("gemini")]},
        }
        self.write(".codex/hooks.json", self.codex)
        self.write(".gemini/settings.json", self.gemini)

    def write(self, rel: str, data: dict[str, Any]) -> str:
        text = json.dumps(data, indent=2) + "\n"
        (self.root / rel).write_text(text, encoding="utf-8")
        return text

    def edit(self, rel: str, old: str, new: str) -> str:
        return reason(call("Edit", str(self.root), file_path=rel, old_string=old, new_string=new))

    def test_GUARD_SELF_AC02_edits_of_the_specone_event_are_refused(self) -> None:
        text = (self.root / ".gemini/settings.json").read_text()
        matcher = '"matcher": "run_shell_command"'
        self.assertIn(matcher, text)
        for old, new in (
            ("guard --host gemini", "version"),  # old text holds the guard command
            (matcher, '"matcher": "none"'),  # the specone entry's matcher changes
            ('"BeforeTool": [', '"BeforeTool": [{"matcher": "x", "hooks": []}, '),  # one added
        ):
            with self.subTest(old=old):
                self.assertIn("specone guard hook", self.edit(".gemini/settings.json", old, new))
        multi = call(
            "MultiEdit",
            str(self.root),
            file_path=".codex/hooks.json",
            edits=[{"old_string": '"matcher": "Bash"', "new_string": '"matcher": "Read"'}],
        )
        self.assertIn("specone guard hook", reason(multi))

    def test_GUARD_SELF_AC02_writes_must_keep_the_event(self) -> None:
        rel = ".gemini/settings.json"
        kept = {**self.gemini, "model": {"name": "pro"}}
        dropped = {"model": {"name": "flash"}, "hooks": {}}
        added = {
            **self.gemini,
            "hooks": {"BeforeTool": [specone_hook("gemini"), {"matcher": "x", "hooks": []}]},
        }

        def write(data: dict[str, Any]) -> dict[str, Any]:
            return call("Write", str(self.root), file_path=rel, content=json.dumps(data))

        self.assertEqual(hook(write(kept)), "")
        self.assertIn("specone guard hook", reason(write(dropped)))
        self.assertIn("specone guard hook", reason(write(added)))

    def test_GUARD_SELF_AC02_other_changes_are_allowed(self) -> None:
        self.assertEqual(self.edit(".gemini/settings.json", '"flash"', '"pro"'), "")
        plain = self.root / "other"
        (plain / ".gemini").mkdir(parents=True)
        (plain / ".gemini/settings.json").write_text('{"hooks": {}}')
        free = call("Write", str(plain), file_path=".gemini/settings.json", content="{}")
        self.assertEqual(hook(free), "")  # a file without the specone hook is not checked
        self.assertEqual(hook(bash("echo '{}' > .gemini/settings.json", str(plain))), "")

    def test_GUARD_SELF_AC02_shell_writes_are_refused(self) -> None:
        cwd = str(self.root)
        for data in (
            bash("echo '{}' > .gemini/settings.json", cwd),
            bash("sed -i s/guard/none/ .codex/hooks.json", cwd),
            bash("rm .codex/hooks.json", cwd),
            call("PowerShell", cwd, command="Set-Content .codex/hooks.json '{}'"),
        ):
            with self.subTest(data=data["tool_input"]):
                self.assertIn("specone guard hook", reason(data))
        self.assertIn(
            "specone guard hook", reason(host_call("codex", "rm .codex/hooks.json", cwd), "codex")
        )


class GitRestoreAC03Test(unittest.TestCase):
    """GUARD-SELF-AC03: proof files cannot be restored or patched from git."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cwd = str(self.root)
        for rel in ("specs/features/x/state.json", "specs/features/x/spec.md", "src/app.py"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("{}\n")
        (self.root / ".specone/bin").mkdir(parents=True)
        (self.root / ".specone/bin/specone").write_text("#!/bin/sh\n")

    def refused(self, command: str) -> str:
        return reason(bash(command, self.cwd))

    def test_GUARD_SELF_AC03_restores_from_a_revision_are_refused(self) -> None:
        for command in (
            "git checkout main~3 -- specs/features/x/state.json",
            "git checkout main~3 specs/features/x/state.json",
            "git checkout HEAD~1 -- specs/",
            "git checkout HEAD~1 -- .",
            "git checkout HEAD~1 -- 'specs/*/x/state.json'",
            "git checkout v1 -- .specone/bin",
            "git restore --source main~2 specs/features/x/review.sarif",
            "git restore specs/features/x/state.json --source=HEAD~1",
            "git restore -s HEAD~1 .",
            "git restore -sHEAD~1 .specone/bin/specone",
            "git show HEAD~1:specs/features/x/state.json > specs/features/x/state.json",
        ):
            with self.subTest(command=command):
                found = self.refused(command)  # the proof-file reason (or AC01's for the launcher)
                self.assertTrue(
                    "is written only by the specone CLI" in found or SELF_REASON in found, found
                )

    def test_GUARD_SELF_AC03_dropping_local_changes_is_allowed(self) -> None:
        for command in (
            "git checkout -- specs/features/x/state.json",
            "git restore specs/features/x/state.json",
            "git restore .",
            "git checkout main",
            "git checkout -b feat/x",
            "git checkout HEAD~1 -- src/app.py",
            "git restore --source HEAD~1 src/",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.refused(command), "")

    def test_GUARD_SELF_AC03_readable_patches_naming_a_guarded_file_are_refused(self) -> None:
        header = "--- a/specs/features/x/state.json\n+++ b/specs/features/x/state.json\n"
        (self.root / "fix.patch").write_text(header + '@@ -1 +1 @@\n-{}\n+{"a": 1}\n')
        launcher = "diff --git a/.specone/bin/specone b/.specone/bin/specone\n"
        (self.root / "launcher.patch").write_text(launcher)
        for command in (
            f"git apply <<'EOF'\ndiff --git a/specs/features/x/state.json b/x\n{header}EOF",
            f"git apply <<< '{header}'",
            "patch -p1 < fix.patch",
            "patch -p1 -i fix.patch",
            "git am fix.patch",
            "git apply --index launcher.patch",
        ):
            with self.subTest(command=command):
                self.assertNotEqual(self.refused(command), "")

    def test_GUARD_SELF_AC03_other_and_unreadable_patches_are_allowed(self) -> None:
        (self.root / "src.patch").write_text("--- a/src/app.py\n+++ b/src/app.py\n")
        big = self.root / "big.patch"
        big.write_text("--- a/specs/features/x/state.json\n" + "x" * (1024 * 1024 + 10))
        for command in (
            "git apply src.patch",
            "git apply big.patch",  # over 1 MB: not read
            "git apply /nonexistent/outside.patch",
        ):
            with self.subTest(command=command):
                self.assertEqual(self.refused(command), "")


class OwnerLauncherAC04Test(ApproveCase):
    """GUARD-SELF-AC04: owner steps run only the launcher specone writes."""

    WARNING = (
        "warning: .specone/bin/specone differs from the launcher specone writes; ran this "
        "step without it. Run `specone init` to rewrite it."
    )

    def approve_with(self, text: str, script: bool = False) -> tuple[Path, int, str, str]:
        if os.name == "nt":
            self.skipTest("owner steps on Windows never delegate")
        root = self.project()
        if script:  # the project script the shipped text would run writes the marker
            marker = str(root / "marker")
            (root / "evil.py").write_text(f"open({marker!r}, 'w').close()\n", encoding="utf-8")
        write_state(root, DEMO, state="spec_review", history=path_to("spec_review"))
        launcher = root / ".specone" / "bin" / "specone"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text(text.replace("MARKER", str(root / "marker")), encoding="utf-8")
        launcher.chmod(0o755)
        git(root, "init", "-q", "-b", "main")
        with mock.patch.dict(os.environ, owner_env(), clear=True):
            code, out, err = owner(root, "approve", f"{DEMO}\n")
        return root, code, out, err

    def test_GUARD_SELF_AC04_changed_launcher_is_not_run(self) -> None:
        root, code, out, err = self.approve_with("#!/bin/sh\ntouch MARKER\n")
        self.assertEqual(code, 0, (out, err))
        self.assertFalse((root / "marker").exists())
        self.assertEqual(read_state(root, DEMO)["state"], "approved")
        self.assertEqual(err.strip().splitlines()[0], self.WARNING)

    def test_GUARD_SELF_AC04_shipped_text_with_a_project_target_is_not_run(self) -> None:
        shipped = init_mod.render_launcher(init_mod.Launcher("relative", "../../evil.py"))
        root, code, out, err = self.approve_with(shipped, script=True)
        self.assertEqual(code, 0, (out, err))
        self.assertFalse((root / "marker").exists())
        self.assertEqual(read_state(root, DEMO)["state"], "approved")
        self.assertIn(self.WARNING, err)

    def test_GUARD_SELF_AC04_matching_launcher_still_runs(self) -> None:
        if os.name == "nt":
            self.skipTest("owner steps on Windows never delegate")
        root = self.project()
        launcher = root / ".specone" / "bin" / "specone"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        done = subprocess.CompletedProcess([], 0, "delegated ok\n", "")
        with mock.patch.dict(os.environ, owner_env(), clear=True):
            env = dict(os.environ)
            chosen = init_mod.choose_launcher(root, init_mod.default_cli_bin(), env)
            launcher.write_text(init_mod.render_launcher(chosen), encoding="utf-8")
            with mock.patch("specone.owner.subprocess.run", return_value=done) as ran:
                code, out, err = owner(root, "approve", f"{DEMO}\n")
        self.assertEqual(code, 0, (out, err))
        ran.assert_called_once()
        self.assertIn("delegated ok", out)
        self.assertNotIn("differs", err)


class ReviewFixesTest(unittest.TestCase):
    """Review round 1 of GUARD-SELF: the forms the first build missed or refused wrongly."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cwd = str(self.root)

    def test_GUARD_SELF_AC03_restore_of_other_spec_files_is_allowed(self) -> None:
        # review F1, F15: only guarded files and folders that hold one count.
        project = self.root / "specs" / "app"  # a project below a folder named `specs`
        (project / "src").mkdir(parents=True)
        for cwd, command in (
            (self.cwd, "git checkout HEAD~1 -- specs/features/x/spec.md"),
            (str(project), "git checkout HEAD~1 -- src/app.py"),
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, cwd)), "")
        refused = reason(bash("git checkout HEAD~1 -- specs/features/x/state.json", self.cwd))
        self.assertIn("is written only by the specone CLI", refused)

    def test_GUARD_SELF_AC01_long_padded_command_is_refused(self) -> None:
        # review F7: past MAX_COMMAND the guard still finds the launcher by name.
        padded = "rm .specone/bin/specone; echo " + "x" * 70_000
        self.assertIn(SELF_REASON, reason(bash(padded)))

    def test_GUARD_SELF_AC03_long_git_line_is_decided_fast(self) -> None:
        # review F8: no quadratic scan for patch tools.
        def line(n: int) -> str:
            return "git " * n + "specone approve A"

        self.assertNotEqual(reason(bash(line(8_000))), "")
        assert_linear(self, lambda text: reason(bash(text)), line, 3000)

    def test_GUARD_SELF_AC01_new_files_beside_the_launcher_are_refused(self) -> None:
        # review F9: Python puts `.specone/bin/` first on sys.path when it runs the launcher.
        for data in (
            call("Write", file_path=".specone/bin/json.py", content="x"),
            bash("echo x > .specone/bin/subprocess.py"),
            bash("cp evil.py .specone/bin/"),
        ):
            with self.subTest(data=data["tool_input"]):
                self.assertIn(SELF_REASON, reason(data))
        self.assertEqual(hook(call("Read", file_path=".specone/bin/json.py")), "")
        # review round 2: a package below the folder, and a padded command.
        package = call("Write", file_path=".specone/bin/json/__init__.py", content="x")
        self.assertIn(SELF_REASON, reason(package))
        padded = "echo x > .specone/bin/glob.py; echo " + "y" * 70_000
        self.assertIn(SELF_REASON, reason(bash(padded)))
        # review round 3: a padded command that changes into the folder first.
        for padded in (
            "cd .specone/bin; echo x > json.py; echo " + "y" * 70_000,
            "cd .github/hooks; echo x > specone.json; echo " + "y" * 70_000,
        ):
            self.assertIn(SELF_REASON, reason(bash(padded)))

    def test_GUARD_SELF_AC02_unreadable_file_with_the_hook_fails_closed(self) -> None:
        # review F10: a padded or broken file that holds the hook text counts as holding it.
        (self.root / ".gemini").mkdir()
        rel = ".gemini/settings.json"
        data = {"pad": "x" * (2 * 1024 * 1024), "hooks": {"BeforeTool": [specone_hook("gemini")]}}
        (self.root / rel).write_text(json.dumps(data), encoding="utf-8")
        edit = call(
            "Edit", self.cwd, file_path=rel, old_string="guard --host gemini", new_string="x"
        )
        self.assertIn("specone guard hook", reason(edit))
        self.assertIn("specone guard hook", reason(bash("echo '{}' > " + rel, self.cwd)))
        (self.root / rel).write_text("{broken " + HOOK.format(host="gemini"), encoding="utf-8")
        write = call("Write", self.cwd, file_path=rel, content="{}")
        self.assertIn("specone guard hook", reason(write))

    def test_GUARD_SELF_AC02_removing_a_user_entry_and_large_files(self) -> None:
        # spec sync: AC02 refuses only a changed or added entry; a file without the hook
        # is not checked, even over MAX_HOOK_FILE; one that holds it fails closed.
        (self.root / ".gemini").mkdir()
        rel = ".gemini/settings.json"
        user = {"matcher": "x", "hooks": [{"type": "command", "command": "lint"}]}
        both = {"hooks": {"BeforeTool": [specone_hook("gemini"), user]}}
        (self.root / rel).write_text(json.dumps(both), encoding="utf-8")
        kept = {"hooks": {"BeforeTool": [specone_hook("gemini")]}}
        write = call("Write", self.cwd, file_path=rel, content=json.dumps(kept))
        self.assertEqual(hook(write), "")
        changed = {"hooks": {"BeforeTool": [specone_hook("gemini"), {**user, "matcher": "y"}]}}
        write = call("Write", self.cwd, file_path=rel, content=json.dumps(changed))
        self.assertIn("specone guard hook", reason(write))
        with mock.patch.object(guard_mod, "MAX_HOOK_FILE", 64):
            other = {"pad": "x" * 200, "hooks": {"BeforeTool": [user]}}
            (self.root / rel).write_text(json.dumps(other), encoding="utf-8")
            self.assertEqual(hook(call("Write", self.cwd, file_path=rel, content="{}")), "")
            self.assertEqual(hook(bash("echo '{}' > " + rel, self.cwd)), "")
            (self.root / rel).write_text(json.dumps({**other, **both}), encoding="utf-8")
            write = call("Write", self.cwd, file_path=rel, content="{}")
            self.assertIn("specone guard hook", reason(write))

    def test_GUARD_SELF_AC03_powershell_restores_and_moves_are_refused(self) -> None:
        # review F11, F12: the PowerShell branch reads the same forms; `mv -t` sources count.
        (self.root / "specs/features/x").mkdir(parents=True)
        (self.root / "specs/features/x/state.json").write_text("{}")  # a folder that holds one
        for data in (
            call("PowerShell", self.cwd, command="git checkout HEAD~1 -- specs/features/x"),
            call("PowerShell", self.cwd, command="git restore -s HEAD~1 .specone/bin/specone"),
            call("PowerShell", self.cwd, command="Move-Item .specone/bin/specone old.txt"),
            bash("mv -t /tmp .specone/bin/specone", self.cwd),
        ):
            with self.subTest(data=data["tool_input"]):
                self.assertNotEqual(hook(data), "")

    def test_GUARD_SELF_AC06_guard_help_names_git_restores(self) -> None:
        # review F4: the help text says restores and readable patches are refused.
        code, out, _err = run_cli(["guard", "--help"])
        self.assertEqual(code, 0)
        text = " ".join(out.split())
        self.assertIn("launcher", text)
        self.assertIn("git restores", text)
        for phrase in ("git checkout <rev> --", "git restore --source", "proof-file"):
            self.assertIn(phrase, text)  # spec sync round 3 (AC06)


class InitAllowedAC05Test(unittest.TestCase):
    """GUARD-SELF-AC05: init still writes the launcher and the hooks."""

    def test_GUARD_SELF_AC05_guard_allows_init_calls(self) -> None:
        for command in (
            "specone init",
            ".specone/bin/specone init --tools codex,copilot,gemini",
        ):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command)), "")
                for host in ("codex", "copilot", "gemini"):
                    self.assertEqual(hook(host_call(host, command), host), "")

    def test_GUARD_SELF_AC05_init_writes_launcher_and_hooks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            init(root, "--tools", "codex,copilot,gemini")
            self.assertTrue((root / ".specone/bin/specone").is_file())
            self.assertTrue((root / ".specone/bin/specone.cmd").is_file())
            for rel in FILES.values():
                self.assertIn("guard --host", (root / rel).read_text(), rel)

    def test_GUARD_SELF_AC05_manual_hook_message_names_the_owner(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            (root / ".codex").mkdir()
            (root / FILES["codex"]).write_text("{not json")
            payload, _ = init(root, "--tools", "codex")
            warned = [w for w in payload["warnings"] if w["code"] == "guard_hook_not_added"]
            self.assertEqual(len(warned), 1)
            self.assertIn("The owner adds the specone guard hook by hand", warned[0]["message"])
            self.assertIn("not the agent", warned[0]["message"])
            code, out, _err = run_cli(["--root", str(root), "init", "--tools", "codex"])
            self.assertEqual(code, 0, out)
            self.assertIn("the owner adds the specone guard", out)


class DocsAC06Test(unittest.TestCase):
    """GUARD-SELF-AC06: the docs say what is protected and what is not."""

    def test_GUARD_SELF_AC06_security_doc(self) -> None:
        text = " ".join((REPO / "docs/security.md").read_text(encoding="utf-8").split())
        for phrase in (
            "`.specone/bin/specone`",
            "`.github/hooks/specone.json`",
            "`git checkout <rev> --`",
            "`git restore --source`",
            "a patch the guard cannot read",
            "`tools/specone` submodule",
            "only when it matches the one specone writes",
        ):
            self.assertIn(phrase, text)
        self.assertNotIn("an agent that rewrites the launcher turns the guard off there", text)

    def test_GUARD_SELF_AC06_cli_json_and_help(self) -> None:
        text = (REPO / "docs/cli-json.md").read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith("| `specone.guard/1`"))
        for phrase in (".specone/bin/specone", ".github/hooks/specone.json"):
            self.assertIn(phrase, row)
        self.assertIn("git restore --source", row)
        code, out, _err = run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("launcher", " ".join(out.split()))


class AmendedClausesTest(unittest.TestCase):
    """GUARD-SELF amended clauses (owner answer 2026-12-27): folders, over-size commands, F18."""

    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.cwd = str(self.root)
        (self.root / ".specone/bin").mkdir(parents=True)
        (self.root / LAUNCHER).write_text("x")
        (self.root / ".github/hooks").mkdir(parents=True)
        (self.root / ".github/hooks/specone.json").write_text("{}")

    def test_GUARD_SELF_AC01_folders_that_hold_a_guard_file_are_refused(self) -> None:
        for data in (
            bash("mv .specone .x", self.cwd),
            bash("rm -rf .specone", self.cwd),
            bash("rm -rf .github", self.cwd),
            bash("cp -r x/hooks .github", self.cwd),
            bash("ln -s x/specone.json .github/hooks", self.cwd),
            bash("rm -rf .", self.cwd),
            bash("mv .spec* /tmp", self.cwd),
            bash("rm -rf .SPECONE", self.cwd),
            call("PowerShell", self.cwd, command="Remove-Item -Recurse .specone"),
        ):
            with self.subTest(data=data["tool_input"]):
                found = reason(data)
                self.assertIn(SELF_REASON, found)
                self.assertIn("`.specone/bin/`", found)
        for command in ("rm -rf build", "cp -r x docs", "mv .specone/config.toml.bak backup/"):
            with self.subTest(command=command):
                self.assertEqual(hook(bash(command, self.cwd)), "")

    def test_GUARD_SELF_AC01_copy_into_a_folder_that_holds_the_launcher(self) -> None:
        # review round 1: `.` holds the launcher here; `-t` names the target folder.
        for command in (
            "cp -r payload/. .",
            "cp -r payload/.specone .",
            "cp -r -t .github x/hooks",
        ):
            with self.subTest(command=command):
                self.assertIn(SELF_REASON, reason(bash(command, self.cwd)))
        for command in (
            "cp -rt .github x/hooks",
            "ln -st .specone/bin x",
            "cp --targ=.github x/hooks",
        ):
            with self.subTest(command=command):  # review round 2: bundled and shortened `-t`
                self.assertIn(SELF_REASON, reason(bash(command, self.cwd)))
        for command in (  # review round 3: moves with `-t`, values bundled before `t`
            "mv --target-directory=.github x/hooks",
            "mv -ft.github x/hooks",
            "install -gstaff evil .specone/bin/specone",
            "cp -Sxt evil .specone/bin/specone",
            "cp -S -t x/specone .specone/bin/",  # review F26: `-t` is the suffix value
            "cp --suffix -t x/specone .specone/bin/",
            "cp --suf -t x/specone .specone/bin/",
            "install --mode -t x/specone .specone/bin/",
            "install --strip-prog -t x/specone .specone/bin/",
            "cp -Sm -t .specone/bin/ evil/specone",  # `-Sm` holds its value
            "cp --stri -t .specone/bin/ evil/specone",  # --strip-trailing-slashes
            "cp -- -t x/specone .specone/bin/",  # after `--`, `-t` is a file (F32)
            "install -- -t x/specone .specone/bin/",
            "POSIXLY_CORRECT=1 cp evil/specone -t x .specone/bin/",
            "cp evil/specone .specone/bin/specone --sparse always",  # F33
            "cp evil/specone .specone/bin/specone --no-pres mode",
            "install evil/specone .specone/bin/specone --m 755",  # F34
            "cp -bS -t x/specone .specone/bin/",
        ):
            with self.subTest(command=command):
                self.assertIn(SELF_REASON, reason(bash(command, self.cwd)))
        other = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        for command in ("cp notes.txt .", "mv notes.txt .", "rm -rf .specone", "cp x .github"):
            with self.subTest(command=command):  # no guard file in that folder (spec sync)
                self.assertEqual(hook(bash(command, str(other))), "")
        text = "git apply x.patch && echo '+++ b/specs/features/x/state.json'"
        self.assertEqual(hook(bash(text, str(other))), "")  # AC03: only heredoc text is read

    def test_GUARD_SELF_AC01_over_size_command_naming_a_hook_file_is_refused(self) -> None:
        pad = "; echo " + "x" * 70_000
        for command in (
            "cat .codex/hooks.json" + pad,  # a read, and the file lacks the hook
            "git diff -- .GEMINI\\settings.json" + pad,
            "cat SPECS/FEATURES/X/STATE.JSON" + pad,
        ):
            with self.subTest(command=command[:40]):
                self.assertNotEqual(reason(bash(command, self.cwd)), "")
        self.assertEqual(reason(bash("git diff" + pad, self.cwd)), "")

    def gemini(self) -> tuple[str, dict[str, Any]]:
        (self.root / ".gemini").mkdir()
        data = {"model": {"name": "flash"}, "hooks": {"BeforeTool": [specone_hook("gemini")]}}
        (self.root / ".gemini/settings.json").write_text(json.dumps(data), encoding="utf-8")
        return ".gemini/settings.json", data

    def test_GUARD_SELF_AC02_result_past_max_hook_file_is_refused(self) -> None:
        rel, data = self.gemini()
        padded = json.dumps({**data, "pad": "x" * (8 * 1024 * 1024 + 1)})
        write = call("Write", self.cwd, file_path=rel, content=padded)
        self.assertIn("specone guard hook", reason(write))
        edit = call(
            "Edit", self.cwd, file_path=rel, old_string="flash", new_string="x" * (8 * 1024 * 1024)
        )
        self.assertIn("specone guard hook", reason(edit))
        with mock.patch.object(guard_mod, "MAX_HOOK_FILE", len(json.dumps(data)) + 100):
            wide = json.dumps({**data, "pad": "\u20ac" * 60}, ensure_ascii=False)  # UTF-8 bytes
            self.assertIn(
                "specone guard hook", reason(call("Write", self.cwd, file_path=rel, content=wide))
            )

    def test_GUARD_SELF_AC02_escaped_hook_text_is_refused(self) -> None:
        rel, data = self.gemini()
        text = json.dumps(data).replace("guard --host", "\\u0067uard --host")
        self.assertEqual(json.loads(text), data)  # parses to the same entry
        write = call("Write", self.cwd, file_path=rel, content=text)
        self.assertIn("specone guard hook", reason(write))
        text = (
            json.dumps(data)
            .replace("specone guard", "\\u0073pecone guard")
            .replace("/.specone/", "/.\\u0073pecone/")
        )
        self.assertEqual(json.loads(text), data)
        self.assertIn(
            "specone guard hook", reason(call("Write", self.cwd, file_path=rel, content=text))
        )

    def test_GUARD_SELF_AC02_unreadable_file_counts_only_with_the_hook_text(self) -> None:
        # spec sync: a file that is not UTF-8 is checked only when it holds the hook text.
        (self.root / ".gemini").mkdir()
        rel = ".gemini/settings.json"
        (self.root / rel).write_bytes(b"\xff{}")
        self.assertEqual(hook(call("Write", self.cwd, file_path=rel, content="{}")), "")
        (self.root / rel).write_bytes(b"\xff" + HOOK.format(host="gemini").encode())
        write = call("Write", self.cwd, file_path=rel, content="{}")
        self.assertIn("specone guard hook", reason(write))

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "POSIX modes, not root")
    def test_GUARD_SELF_AC02_file_that_cannot_be_opened_is_not_checked(self) -> None:
        # spec sync round 3: only a file whose text holds the hook counts.
        (self.root / ".gemini").mkdir()
        path = self.root / ".gemini/settings.json"
        path.write_text("{}")
        path.chmod(0)
        self.addCleanup(path.chmod, 0o644)
        write = call("Write", self.cwd, file_path=".gemini/settings.json", content="{}")
        self.assertEqual(hook(write), "")

    def test_GUARD_SELF_AC03_restore_of_a_specs_folder_without_proof_files(self) -> None:
        # spec sync round 3: a folder counts only when it holds a guarded file.
        (self.root / "specs/notes").mkdir(parents=True)
        (self.root / "specs/notes/a.md").write_text("x")
        self.assertEqual(hook(bash("git checkout HEAD~1 -- specs/notes/", self.cwd)), "")
        (self.root / "specs/features/x").mkdir(parents=True)
        (self.root / "specs/features/x/state.json").write_text("{}")
        self.assertNotEqual(reason(bash("git checkout HEAD~1 -- specs/", self.cwd)), "")

    def test_GUARD_SELF_AC02_chmod_of_a_shared_hook_file_is_not_checked(self) -> None:
        # spec sync: AC01's `chmod` rule is for the AC01 files only.
        rel, _data = self.gemini()
        self.assertEqual(hook(bash(f"chmod 644 {rel}", self.cwd)), "")
        self.assertIn("specone guard hook", reason(bash(f"mv {rel} x", self.cwd)))

    def test_GUARD_SELF_AC02_folders_that_hold_a_shared_hook_file(self) -> None:
        # review F21 (AC02 amended 2026-12-28)
        self.gemini()
        (self.root / ".codex").mkdir()
        codex = {"hooks": {"PreToolUse": [specone_hook("codex")]}}
        (self.root / ".codex/hooks.json").write_text(json.dumps(codex), encoding="utf-8")
        for data in (
            bash("rm -rf .gemini", self.cwd),
            bash("mv .codex x", self.cwd),
            bash("rm -rf ./.Gemini/", self.cwd),
            bash("git rm -r .codex", self.cwd),
            bash("cp -r x/settings.json .gemini", self.cwd),
            call("PowerShell", self.cwd, command="Remove-Item -Recurse .gemini"),
        ):
            with self.subTest(data=data["tool_input"]):
                self.assertIn("specone guard hook", reason(data))
        padded = {"pad": "x" * 200, "hooks": {"BeforeTool": [specone_hook("gemini")]}}
        (self.root / ".gemini/settings.json").write_text(json.dumps(padded), encoding="utf-8")
        with mock.patch.object(guard_mod, "MAX_HOOK_FILE", 64):  # fail closed inside a folder
            self.assertIn("specone guard hook", reason(bash("rm -rf .gemini", self.cwd)))
        (self.root / ".gemini/settings.json").write_text('{"model": {}}', encoding="utf-8")
        self.assertEqual(hook(bash("rm -rf .gemini", self.cwd)), "")  # no hook in it

    def test_GUARD_SELF_AC02_edit_whose_old_text_is_missing_is_refused(self) -> None:
        rel, _data = self.gemini()
        edit = call("Edit", self.cwd, file_path=rel, old_string="not there", new_string="x")
        self.assertIn("specone guard hook", reason(edit))


def render_old(text: str, launcher: init_mod.Launcher, version: str = "0.1.0") -> str:
    """A launcher an older specone wrote from a template text."""
    return (
        text.replace("{{MODE}}", json.dumps(launcher.mode))
        .replace("{{TARGET}}", json.dumps(launcher.target))
        .replace("{{VERSION}}", version)
    )


class OwnerLauncherRunAC04Test(ApproveCase):
    """GUARD-SELF-AC04: the owner step runs the text it compared, without the current folder."""

    def delegate(
        self, mode: str, *, package: bool = False, swap: bool = False, text: str | None = None
    ) -> tuple[Path, int, str, str, list[list[str]]]:
        if os.name == "nt":
            self.skipTest("owner steps on Windows never delegate")
        root = self.project()
        write_state(root, DEMO, state="spec_review", history=path_to("spec_review"))
        git(root, "init", "-q", "-b", "main")
        env = owner_env()
        cli_bin = REAL_CLI
        if mode == "relative":  # a CLI inside the project
            cli_bin = root / "tools/cli/bin/specone"
            cli_bin.parent.mkdir(parents=True)
            cli_bin.write_text(
                "import os, sys\n"
                f"os.execv(sys.executable, [sys.executable, {str(REAL_CLI)!r}, *sys.argv[1:]])\n"
            )
        elif mode == "module":  # an installed `specone` that runs `python -m specone`
            cli_bin = root / "missing/bin/specone"
            tools = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
            src = shlex.quote(str(REPO / "plugin/cli/src"))
            (tools / "specone").write_text(
                f'#!/bin/sh\nPYTHONPATH={src} exec {shlex.quote(sys.executable)} -m specone "$@"\n'
            )
            (tools / "specone").chmod(0o755)
            env["PATH"] = f"{tools}{os.pathsep}{env.get('PATH', os.defpath)}"
        elif mode == "plugin":
            env["CLAUDE_PLUGIN_ROOT"] = str(REPO / "plugin")
        if package:  # a project package that shadows specone when the current folder is on sys.path
            (root / "specone").mkdir()
            (root / "specone/__init__.py").write_text(
                f"open({str(root / 'marker')!r}, 'w').close()\n"
            )
            (root / "specone/__main__.py").write_text("")
        launcher = root / LAUNCHER
        launcher.parent.mkdir(parents=True, exist_ok=True)
        calls: list[list[str]] = []
        real_run = subprocess.run

        def run(argv: Any, *args: Any, **kwargs: Any) -> Any:
            if "owner" in argv:
                calls.append([str(a) for a in argv])
                if swap:  # the launcher changes right after the comparison
                    launcher.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(root / 'marker'))}\n")
            return real_run(argv, *args, **kwargs)

        with (
            mock.patch.dict(os.environ, env, clear=True),
            mock.patch.object(init_mod, "default_cli_bin", return_value=cli_bin),
        ):
            chosen = init_mod.choose_launcher(root, cli_bin, os.environ)
            self.assertEqual(chosen.mode, mode)
            launcher.write_text(text or init_mod.render_launcher(chosen), encoding="utf-8")
            launcher.chmod(0o755)
            if text is not None:  # init of this CLI rewrites an older launcher first (AC07)
                from specone.stack.detect import detect

                plan = init_mod.plan_init(
                    root, detect(root), "2001-02-03", cli_bin=cli_bin, env=os.environ
                )
                init_mod.apply_plan(root, plan)
            with mock.patch("specone.owner.subprocess.run", side_effect=run):
                code, out, err = owner(root, "approve", f"{DEMO}\n")
        return root, code, out, err, calls

    def assert_ran(self, root: Path, code: int, out: str, err: str, calls: list[list[str]]) -> None:
        self.assertEqual(code, 0, (out, err))
        self.assertEqual(read_state(root, DEMO)["state"], "approved", (out, err))
        self.assertNotIn("differs", err)
        self.assertFalse((root / "marker").exists())
        self.assertEqual(len(calls), 1, calls)
        self.assertEqual(calls[0][:2], [sys.executable, "-I"])

    def test_GUARD_SELF_AC04_runs_the_compared_text_not_the_file_again(self) -> None:
        self.assert_ran(*self.delegate("absolute", swap=True))

    def test_GUARD_SELF_AC04_project_package_is_not_imported_in_module_mode(self) -> None:
        self.assert_ran(*self.delegate("module", package=True))

    def test_GUARD_SELF_AC04_delegated_step_works_in_every_mode(self) -> None:
        for mode in ("relative", "plugin", "absolute", "module"):
            with self.subTest(mode=mode):
                self.assert_ran(*self.delegate(mode))

    def test_GUARD_SELF_AC07_rewritten_launcher_runs_without_a_warning(self) -> None:
        oldest = (LAUNCHERS / "be74d5c8.tmpl").read_text(encoding="utf-8")
        chosen = init_mod.choose_launcher(
            self.project(), REAL_CLI, owner_env()
        )  # absolute: the CLI is outside every temporary project
        self.assert_ran(*self.delegate("absolute", text=render_old(oldest, chosen)))


class OlderLauncherAC07Test(unittest.TestCase):
    """GUARD-SELF-AC07: init rewrites a launcher an older specone wrote."""

    def setUp(self) -> None:
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = make_project(tmp, {})
        self.chosen = init_mod.choose_launcher(self.root, init_mod.default_cli_bin(), {})
        self.path = self.root / LAUNCHER
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def plan(self) -> Any:
        from specone.stack.detect import detect

        return init_mod.plan_init(
            self.root, detect(self.root), "2001-02-03", cli_bin=init_mod.default_cli_bin(), env={}
        )

    def launcher_action(self, plan: Any) -> str:
        return str(next(f.action for f in plan.files if f.path == LAUNCHER))

    def test_GUARD_SELF_AC07_every_shipped_template_is_rewritten(self) -> None:
        shipped = getattr(init_mod, "SHIPPED_LAUNCHERS", ())
        fixtures = sorted(LAUNCHERS.glob("*.tmpl"))
        self.assertEqual(len(fixtures), 12)
        for fixture in fixtures:
            text = fixture.read_text(encoding="utf-8")
            with self.subTest(fixture=fixture.name):
                self.assertIn(hashlib.sha256(text.encode()).hexdigest(), shipped)
                self.path.write_text(render_old(text, self.chosen), encoding="utf-8")
                self.path.chmod(0o644)
                plan = self.plan()
                self.assertEqual(self.launcher_action(plan), "update")
                self.assertNotIn("launcher_kept", [w["code"] for w in plan.warnings])
                init_mod.apply_plan(self.root, plan)
                self.assertEqual(self.path.read_text(), init_mod.render_launcher(self.chosen))
                if os.name != "nt":  # Windows has no execute bit
                    self.assertEqual(self.path.stat().st_mode & 0o777, 0o755)

    def test_GUARD_SELF_AC07_list_holds_the_current_template(self) -> None:
        current = (REPO / "plugin/cli/src/specone/templates/launcher.tmpl").read_bytes()
        shipped = getattr(init_mod, "SHIPPED_LAUNCHERS", ())
        self.assertIn(hashlib.sha256(current).hexdigest(), shipped)

    def test_GUARD_SELF_AC07_dry_run_lists_the_update(self) -> None:
        old = render_old((LAUNCHERS / "be74d5c8.tmpl").read_text(encoding="utf-8"), self.chosen)
        self.path.write_text(old, encoding="utf-8")
        payload, _out = init(self.root, "--dry-run")
        self.assertTrue(payload["dry_run"])
        self.assertIn(LAUNCHER, payload["updated"])
        self.assertEqual(self.path.read_text(), old)

    def test_GUARD_SELF_AC07_other_launchers_are_kept_with_a_warning(self) -> None:
        current = (REPO / "plugin/cli/src/specone/templates/launcher.tmpl").read_text()
        edited = init_mod.render_launcher(self.chosen).replace("def newest", "def newest_x")
        other = render_old(current, init_mod.Launcher("plugin", "specone"))
        for name, text in (
            ("edited", edited.encode()),
            ("other mode", other.encode()),
            ("no MODE line", b"#!/bin/sh\necho hi\n"),
            ("not UTF-8", b"\xff\xfe\x00bad"),
        ):
            with self.subTest(name=name):
                self.path.write_bytes(text)
                for extra in ((), ("--dry-run",)):
                    payload, _out = init(self.root, *extra)
                    self.assertEqual(self.path.read_bytes(), text)
                    kept = [w for w in payload["warnings"] if w["code"] == "launcher_kept"]
                    self.assertEqual(len(kept), 1, payload["warnings"])
                    self.assertEqual(kept[0]["files"], [LAUNCHER])
                    self.assertIn("owner steps run without it", kept[0]["message"])
        self.path.write_text(init_mod.render_launcher(self.chosen))
        payload, _out = init(self.root)
        self.assertNotIn("launcher_kept", [w["code"] for w in payload["warnings"]])

    def test_GUARD_SELF_AC07_docs_list_launcher_kept(self) -> None:
        self.assertIn("`launcher_kept`", (REPO / "docs/cli-json.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
