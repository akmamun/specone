"""Tests for the guard's own launcher and hook files (spec: GUARD-SELF).

Every test name carries the AC it covers. The hook runs in process
(`guard.hook_main`), so no guard test spawns a subprocess.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from specone import guard as guard_mod
from specone import init as init_mod
from tests.flow_support import read_state, write_state
from tests.git_support import git
from tests.support import make_project, run_cli
from tests.test_approve import ApproveCase, path_to
from tests.test_owner_commands_cli import owner, owner_env
from tests.test_owner_input_guard import FILES, init

REPO = Path(__file__).resolve().parents[3]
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
        import time

        line = "git " * 8_000 + "specone approve A"
        start = time.monotonic()
        found = reason(bash(line))
        self.assertLess(time.monotonic() - start, 1.0)
        self.assertNotEqual(found, "")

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
        (self.root / "specs/features/x/spec.md").write_text("x")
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


if __name__ == "__main__":
    unittest.main()
