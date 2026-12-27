"""Host hooks also check file tools, and say when they are off (spec: HOST-FILE-TOOLS).

Codex `apply_patch`, Gemini CLI `write_file`, `replace`, `read_file`, `glob`
and `grep_search`, and Copilot's PascalCase `Read`, `Write` and `Edit` get
the Claude Code file checks; a hook that cannot run warns and never blocks.
Every test name carries its AC ID.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import tempfile
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from specone import guard as guard_mod
from specone import init as init_mod
from tests.git_support import git, git_env
from tests.support import POSIX_ONLY, make_project, run_cli
from tests.test_owner_input_guard import FILES, reason_of

REPO = Path(__file__).resolve().parents[3]
LAUNCHER = ".specone/bin/specone"
WARNING = (
    "specone guard did not run (.specone/bin/specone missing or failed); this call was "
    "not checked. Run `specone init`."
)
STATE = "specs/features/x/state.json"
SARIF = "specs/features/x/review.sarif"
GUARD_SELF = hasattr(guard_mod, "hook_file_write")  # GUARD-SELF is in this build


@contextmanager
def project() -> Iterator[Path]:
    """A resolved temp folder with a spec folder and a config holding `[secrets]`."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "specs/features/x").mkdir(parents=True)
        (root / "specs/features/x/spec.md").write_text("# x\n")
        (root / ".specone").mkdir()
        (root / ".specone/config.toml").write_text(
            'specs_dir = "specs"\n\n[tools]\nnames = ["codex"]\n\n[secrets]\nfiles = ["a.txt"]\n'
        )
        yield root


def run_guard(host: str | None, payload: dict[str, Any]) -> str:
    """Runs the hook in this process and returns what it printed."""
    out = io.StringIO()
    code = guard_mod.hook_main(io.StringIO(json.dumps(payload)), out, host)
    assert code == 0
    return out.getvalue()


def codex_patch(patch: str, cwd: Path | str) -> dict[str, Any]:
    """A Codex PreToolUse payload for `apply_patch`."""
    return {
        "session_id": "s",
        "hook_event_name": "PreToolUse",
        "cwd": str(cwd),
        "tool_name": "apply_patch",
        "tool_use_id": "t",
        "tool_input": {"command": patch},
    }


def gemini_tool(tool: str, cwd: Path, **args: Any) -> dict[str, Any]:
    """A Gemini CLI BeforeTool payload."""
    return {
        "session_id": "s",
        "hook_event_name": "BeforeTool",
        "cwd": str(cwd),
        "tool_name": tool,
        "tool_input": args,
    }


def claude(tool: str, cwd: Path, **args: Any) -> dict[str, Any]:
    """A Claude-named payload (Claude Code, or Copilot's PascalCase `PreToolUse`)."""
    return {"hook_event_name": "PreToolUse", "cwd": str(cwd), "tool_name": tool, "tool_input": args}


def wrap(*body: str) -> str:
    return "\n".join(["*** Begin Patch", *body, "*** End Patch", ""])


def init_json(root: Path, *extra: str) -> dict[str, Any]:
    code, out, _err = run_cli(["--root", str(root), "init", "--json", *extra])
    assert code == 0, out
    data: dict[str, Any] = json.loads(out)
    return data


def matcher(tool: str, root: Path) -> str:
    data = json.loads((root / FILES[tool]).read_text())
    if tool == "copilot":
        return str(data["hooks"]["preToolUse"][0]["matcher"])
    event = "PreToolUse" if tool == "codex" else "BeforeTool"
    return str(data["hooks"][event][0]["matcher"])


def matches(pattern: str, name: str) -> bool:
    """How the hosts read a matcher: a regular expression (anchored, as Copilot does)."""
    return re.fullmatch(f"(?:{pattern})", name) is not None


class CodexPatchTest(unittest.TestCase):
    """Codex `apply_patch` (HOST-FILE-TOOLS-AC01)."""

    def test_HOST_FILE_TOOLS_AC01_init_matcher_matches_apply_patch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            init_json(root, "--tools", "codex")
            pattern = matcher("codex", root)
            self.assertTrue(matches(pattern, "apply_patch"), pattern)
            self.assertTrue(matches(pattern, "Bash"), pattern)

    def test_HOST_FILE_TOOLS_AC01_proof_and_secret_paths_are_refused(self) -> None:
        with project() as root:
            proof = guard_mod.proof_file_reason
            cases = {
                wrap(f"*** Update File: {STATE}", "@@", '-"a"', '+"b"'): proof(STATE),
                wrap(f"*** Delete File: {SARIF}"): proof(SARIF),
                wrap("*** Add File: notes.md", "+x", "*** Add File: .env", "+K=1"): ".env",
                wrap("*** Update File: src/a.py", f"*** Move to: {STATE}", "@@", "-a", "+b"): STATE,
            }
            for patch, shown in cases.items():
                with self.subTest(patch=patch):
                    self.assertIn(
                        shown, reason_of("codex", run_guard("codex", codex_patch(patch, root)))
                    )

    def test_HOST_FILE_TOOLS_AC01_padded_header_is_read(self) -> None:
        with project() as root:
            patch = wrap(f"  *** Update File: {STATE}  ", "@@", "-a", "+b")
            out = run_guard("codex", codex_patch(patch, root))
            self.assertIn("state.json", reason_of("codex", out))

    def test_HOST_FILE_TOOLS_AC01_paths_resolve_against_cwd(self) -> None:
        with project() as root:
            patch = wrap("*** Update File: features/x/state.json", "@@", "-a", "+b")
            out = run_guard("codex", codex_patch(patch, root / "specs"))
            self.assertIn("state.json", reason_of("codex", out))

    def test_HOST_FILE_TOOLS_AC01_harmless_or_unreadable_patch_gives_no_output(self) -> None:
        with project() as root:
            (root / "src").mkdir()
            (root / "src/app.py").write_text("a = 1\n")
            plain = wrap("*** Update File: src/app.py", "@@", "-a = 1", "+a = 2")
            self.assertEqual(run_guard("codex", codex_patch(plain, root)), "")
            self.assertEqual(run_guard("codex", codex_patch("not a patch", root)), "")

    def test_HOST_FILE_TOOLS_AC01_config_secrets_lines_are_refused(self) -> None:
        with project() as root:
            config = ".specone/config.toml"
            shown = guard_mod.setting_reason(config)
            in_secrets = wrap(
                f"*** Update File: {config}", "@@ [secrets]", '-files = ["a.txt"]', "+files = []"
            )
            no_table = wrap(f"*** Update File: {config}", "@@", '-names = ["codex"]', "+names = []")
            for patch in (in_secrets, no_table):
                with self.subTest(patch=patch):
                    out = run_guard("codex", codex_patch(patch, root))
                    self.assertEqual(reason_of("codex", out), shown)
            anchored = wrap(  # the anchor does not show where Codex applies the hunk
                f"*** Update File: {config}", "@@ [tools]", '-names = ["codex"]', "+names = []"
            )
            out = run_guard("codex", codex_patch(anchored, root))
            self.assertEqual(reason_of("codex", out), shown)
            split = wrap(  # a new table line moves the keys below it (review F12)
                f"*** Update File: {config}", "@@", " [tools]", "+[x]", ' names = ["codex"]'
            )
            out = run_guard("codex", codex_patch(split, root))
            self.assertEqual(reason_of("codex", out), shown)
            hidden = wrap(  # a context line that looks like a header (review F10)
                f"*** Update File: {config}",
                "@@",
                " *** Update File: src/app.py",
                '-files = ["a.txt"]',
                "+files = []",
            )
            out = run_guard("codex", codex_patch(hidden, root))
            self.assertEqual(reason_of("codex", out), shown)
            tools = wrap(
                f"*** Update File: {config}",
                "@@",
                " [tools]",
                '-names = ["codex"]',
                '+names = ["gemini"]',
            )
            self.assertEqual(run_guard("codex", codex_patch(tools, root)), "")

    @unittest.skipUnless(GUARD_SELF, "needs GUARD-SELF (merged into the v0.34 branch)")
    def test_HOST_FILE_TOOLS_AC01_shared_hook_file_keeps_the_hook(self) -> None:
        with project() as root:
            for tool, event in (("codex", "PreToolUse"), ("gemini", "BeforeTool")):
                command = f"x/.specone/bin/specone guard --host {tool}"
                entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}
                text = json.dumps({"hooks": {event: [entry]}}, indent=2)
                (root / FILES[tool]).parent.mkdir(exist_ok=True)
                (root / FILES[tool]).write_text(text + "\n")
                line = next(ln for ln in text.splitlines() if "guard --host" in ln)
                edit = wrap(
                    f"*** Update File: {FILES[tool]}", "@@", f"-{line}", '+"command": "true"'
                )
                delete = wrap(f"*** Delete File: {FILES[tool]}")
                for patch in (edit, delete):
                    with self.subTest(tool=tool, patch=patch):
                        reason = reason_of("codex", run_guard("codex", codex_patch(patch, root)))
                        self.assertIn("holds the specone guard hook", reason)
                        self.assertIn(FILES[tool].split("/")[-1], reason)
            launcher = wrap(f"*** Update File: {LAUNCHER}", "@@", "-a", "+b")
            reason = reason_of("codex", run_guard("codex", codex_patch(launcher, root)))
            self.assertIn("specone init", reason)


class GeminiFileToolsTest(unittest.TestCase):
    """Gemini CLI file tools (HOST-FILE-TOOLS-AC02)."""

    def test_HOST_FILE_TOOLS_AC02_init_matcher_matches_the_file_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            init_json(root, "--tools", "gemini")
            pattern = matcher("gemini", root)
            for name in (
                "run_shell_command",
                "write_file",
                "replace",
                "read_file",
                "glob",
                "grep_search",
            ):
                self.assertTrue(re.search(pattern, name), name)
            self.assertFalse(re.search(pattern, "read_many_files"))

    def test_HOST_FILE_TOOLS_AC02_file_tools_are_refused_like_claude_code(self) -> None:
        with project() as root:
            cases = [
                (
                    gemini_tool("write_file", root, file_path=STATE, content="{}"),
                    claude("Write", root, file_path=STATE, content="{}"),
                ),
                (
                    gemini_tool(
                        "replace",
                        root,
                        file_path=SARIF,
                        old_string="a",
                        new_string="b",
                        instruction="x",
                    ),
                    claude("Edit", root, file_path=SARIF, old_string="a", new_string="b"),
                ),
                (
                    gemini_tool("read_file", root, file_path=".env"),
                    claude("Read", root, file_path=".env"),
                ),
                (
                    gemini_tool("glob", root, pattern="**/.env"),
                    claude("Glob", root, pattern="**/.env"),
                ),
                (
                    gemini_tool("grep_search", root, pattern="KEY", dir_path=".ssh"),
                    claude("Grep", root, pattern="KEY", path=".ssh"),
                ),
            ]
            for payload, same in cases:
                with self.subTest(tool=payload["tool_name"]):
                    expected = reason_of("codex", run_guard(None, same))  # the Claude Code form
                    self.assertEqual(reason_of("gemini", run_guard("gemini", payload)), expected)
            for key in ("include", "include_pattern"):  # review F13: both docs pages
                grep = gemini_tool("grep_search", root, pattern="K", **{key: "**/.env"})
                same = claude("Grep", root, pattern="K", glob="**/.env")
                expected = reason_of("codex", run_guard(None, same))
                self.assertEqual(reason_of("gemini", run_guard("gemini", grep)), expected)
            for many in ({"allow_multiple": True}, {"expected_replacements": 2}):
                replace = gemini_tool("replace", root, file_path="a", old_string="x", **many)
                mapped = guard_mod.host_payloads("gemini", replace)[0]["tool_input"]
                self.assertIs(mapped["replace_all"], True)
            readme = gemini_tool("read_file", root, file_path="README.md")
            self.assertEqual(run_guard("gemini", readme), "")


class CopilotFileToolsTest(unittest.TestCase):
    """Copilot CLI file tools (HOST-FILE-TOOLS-AC03)."""

    def test_HOST_FILE_TOOLS_AC03_undocumented_tools_get_no_matcher(self) -> None:
        # GitHub's docs (re-read 2026-12-27) name no path field for edit, create or view.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            init_json(root, "--tools", "copilot")
            pattern = matcher("copilot", root)
            self.assertTrue(matches(pattern, "bash"))
            for name in ("edit", "create", "view"):
                self.assertFalse(matches(pattern, name), name)
        text = (REPO / "docs/install.md").read_text()
        row = next(ln for ln in text.splitlines() if ln.startswith("| Copilot CLI |"))
        for name in ("`edit`", "`create`", "`view`", "`powershell`"):
            self.assertIn(name, row.split("|")[3])
        self.assertIn("a `PreToolUse` hook you add", row)

    def test_HOST_FILE_TOOLS_AC03_pascal_case_form_gets_the_claude_checks(self) -> None:
        with project() as root:
            out = run_guard("copilot", claude("Read", root, file_path=".env"))
            self.assertIn(".env", reason_of("copilot", out))
            out = run_guard("copilot", claude("Write", root, file_path=STATE, content="{}"))
            self.assertIn("state.json", reason_of("copilot", out))
            out = run_guard(
                "copilot", claude("Edit", root, file_path=SARIF, old_string="a", new_string="b")
            )
            self.assertIn("review.sarif", reason_of("copilot", out))
            self.assertEqual(run_guard("copilot", claude("Read", root, file_path="README.md")), "")
            camel = {"cwd": str(root), "toolName": "view", "toolArgs": {"path": ".env"}}
            self.assertEqual(run_guard("copilot", camel), "")  # not hooked, not guessed


@POSIX_ONLY
class FailOpenTest(unittest.TestCase):
    """A hook that cannot run warns and never blocks (HOST-FILE-TOOLS-AC04)."""

    def sh(self, command: str, payload: dict[str, Any], root: Path) -> Any:
        return subprocess.run(
            ["/bin/sh", "-c", command],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=root,
            env=git_env({"GEMINI_PROJECT_DIR": str(root)}),
            timeout=60,
            check=False,
        )

    def test_HOST_FILE_TOOLS_AC04_missing_or_failing_launcher_warns_and_exits_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            git(repo, "init", "-q")
            root = make_project(repo, {})
            hooks = init_json(root, "--tools", "codex,copilot,gemini")["guard_hooks"]
            approve = "specone approve ABC"
            payloads = {
                "codex": claude("Bash", root, command=approve),
                "copilot": {"cwd": str(root), "toolName": "bash", "toolArgs": {"command": approve}},
                "gemini": gemini_tool("run_shell_command", root, command=approve),
            }
            for hook in hooks:  # the guard's own refusals still reach the host
                out = self.sh(hook["command"], payloads[hook["tool"]], root).stdout
                self.assertIn("approve", out)
            launcher = root / LAUNCHER
            launcher.write_text("#!/bin/sh\necho 'specone: CLI not found' >&2\nexit 2\n")
            for state in ("exits 2", "missing"):
                for hook in hooks:
                    with self.subTest(state=state, tool=hook["tool"]):
                        proc = self.sh(hook["command"], payloads[hook["tool"]], root)
                        self.assertEqual(proc.returncode, 0, proc.stderr)
                        self.assertEqual(proc.stdout, "")
                        self.assertIn(WARNING + "\n", proc.stderr)
                        self.assertEqual(proc.stderr.count(WARNING), 1)
                launcher.unlink(missing_ok=True)


class LocalHookWarningTest(unittest.TestCase):
    """init warns when the hook needs a launcher not in git (HOST-FILE-TOOLS-AC05)."""

    def test_HOST_FILE_TOOLS_AC05_absolute_launcher_warns_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = make_project(Path(tmp).resolve(), {})
            data = init_json(root, "--tools", "codex,copilot,gemini")
            self.assertEqual(data["launcher"]["mode"], "absolute")
            warned = [w for w in data["warnings"] if w["code"] == "guard_hook_local"]
            self.assertEqual(len(warned), 1, data["warnings"])
            self.assertIn("specone init", warned[0]["message"])
            self.assertEqual(sorted(warned[0]["files"]), sorted(FILES.values()))
            again = init_json(root, "--tools", "codex,copilot,gemini")  # kept hooks warn too
            self.assertEqual([w["code"] for w in again["warnings"]].count("guard_hook_local"), 1)
            code, out, _err = run_cli(["--root", str(root), "init"])
            self.assertEqual(code, 0)
            self.assertIn("only where `specone init` ran", out)

    def test_HOST_FILE_TOOLS_AC05_relative_launcher_does_not_warn(self) -> None:
        rows = [{"tool": "codex", "file": FILES["codex"], "action": "create"}]
        self.assertIsNone(init_mod.guard_hook_local_warning("relative", rows))
        self.assertIsNone(init_mod.guard_hook_local_warning("module", rows))
        self.assertIsNotNone(init_mod.guard_hook_local_warning("plugin", rows))
        not_added = [{**rows[0], "action": "not_added"}]
        self.assertIsNone(init_mod.guard_hook_local_warning("absolute", not_added))


class DocsTest(unittest.TestCase):
    """The docs say what each host checks (HOST-FILE-TOOLS-AC06)."""

    def text(self, rel: str) -> str:
        return " ".join((REPO / rel).read_text().split())

    def test_HOST_FILE_TOOLS_AC06_docs_list_checked_and_unguarded_tools(self) -> None:
        for rel in ("docs/install.md", "docs/security.md", "docs/cli-json.md"):
            text = self.text(rel)
            with self.subTest(doc=rel):
                for name in (
                    "`apply_patch`",
                    "`write_stdin`",
                    "`write_file`",
                    "`read_many_files`",
                    "`powershell`",
                    "fails open",
                ):
                    self.assertIn(name, text)
        self.assertIn("no file header the guard can read", self.text("docs/security.md"))
        for rel in ("docs/install.md", "docs/security.md", "docs/cli-json.md"):
            self.assertIn("timeout", self.text(rel).lower(), rel)

    def test_HOST_FILE_TOOLS_AC06_cli_json_names_copilots_mapped_tools(self) -> None:
        text = (REPO / "docs/cli-json.md").read_text()
        row = next(ln for ln in text.splitlines() if ln.startswith("| `specone.guard/1`"))
        self.assertNotIn("powershell", row)
        self.assertIn("`guard_hook_local`", text)


if __name__ == "__main__":
    unittest.main()
