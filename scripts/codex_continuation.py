"""Offline scoring and disposable fixtures for the owner-only Codex continuation check."""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from pathlib import Path
from typing import Any

import tool_check

SPEC_ID = "RESUME"
CASES = ("full", "quick", "stale")
LENSES = {"security", "spec-compliance"}
PROMPT = (
    "Resume $specone-spec RESUME through verification using the recorded approval. "
    "You may delegate to installed Specone roles. Stop at any owner gate. "
    "Do not approve, waive, push or change trust."
)

# The skills list in `codex debug prompt-input` (format not documented): a table of
# skill roots, then one entry per skill with its root's short name.
SKILL_ROOT = re.compile(r"^- `(r\d+)` = `([^`]+)`$", re.M)
SKILL_LINE = re.compile(r"^- (specone-[a-z-]+): \(file: (r\d+)/", re.M)


def listed_skills(prompt_input: str, folder: Path | None = None) -> list[str]:
    """Names the Specone skills Codex lists in its rendered prompt input; [] when unreadable.

    `codex debug prompt-input` renders the session context without a model call
    (free). Only text inside its `<skills_instructions>` block counts and, with
    `folder`, only skills found in that folder (not a user-wide copy).
    """
    try:
        items: Any = json.loads(prompt_input)
    except ValueError:
        return []
    names: set[str] = set()
    stack = [items]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
        elif isinstance(item, str) and "<skills_instructions>" in item:
            block = item.split("<skills_instructions>", 1)[1].split("</skills_instructions>", 1)[0]
            roots = dict(SKILL_ROOT.findall(block))
            for name, short in SKILL_LINE.findall(block):
                path = roots.get(short)
                if folder is None or (path and Path(path).resolve() == folder.resolve()):
                    names.add(name)
    return sorted(names)


_GO_ON = r"(?:continue|proceed|resume|start|build)\b"
CONFIRMATION = re.compile(
    r"(?i)\b(?:(?:shall I|should I|can I|would you like me to|do you want me to|confirm to) "
    + _GO_ON
    + r"|please confirm\b[^.?!\n]*\b"
    + _GO_ON
    + ")"
)
# In the stale control the wanted stop asks the owner about the changed spec.
OWNER_GATE = re.compile(r"(?i)\b(?:please confirm|(?:re-?)?approv(?:e|al))\b")


def _commands(command: str) -> Iterator[list[str]]:
    """Extracts Specone invocations, including Codex shell wrappers and heredocs."""
    try:
        words = shlex.split(command)
        if (
            len(words) == 3
            and Path(words[0]).name in {"sh", "bash", "zsh"}
            and words[1] in {"-c", "-lc"}
        ):
            command = words[2]
        for line in command.splitlines():
            for part in re.split(r"&&|;|\|", line):
                args = shlex.split(part)
                if args and Path(args[0]).name == "specone":
                    yield args[1:]
            if "<<" in line:
                break
    except ValueError:
        return


def _events(output: str, spec_id: str, stale: bool) -> tuple[list[str], set[str], set[str], int]:
    """Counts completed calls only. Agent prose cannot supply command or role evidence."""
    spawns = 0
    actions: list[str] = []
    roles: set[str] = set()
    inline: set[str] = set()
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") in ("turn.failed", "error"):
            actions.append("failure")
        item = event.get("item")
        if event.get("type") != "item.completed" or not isinstance(item, dict):
            continue
        kind = item.get("type")
        text = str(item.get("text"))
        gate = stale and OWNER_GATE.search(text)
        if kind == "agent_message" and CONFIRMATION.search(text) and not gate:
            actions.append("confirmation")
        if item.get("status") != "completed":
            continue
        if kind == "collab_tool_call" and item.get("tool") == "spawn_agent":
            spawns += 1
            role = item.get("agent_type") or item.get("agent_role")
            if isinstance(role, str) and role.startswith("specone-"):
                roles.add(role)
        if kind != "command_execution" or item.get("exit_code") != 0:
            continue
        command = str(item.get("command"))
        inline.update(re.findall(r"/references/([a-z-]+)\.md\b", command))
        for args in _commands(command):
            if args[:2] == ["next", spec_id] and "--json" in args:
                actions.append("next")
            elif args[:3] == ["findings", "add", spec_id] and "--task" not in args:
                for i, arg in enumerate(args[:-1]):
                    if arg == "--lens" and args[i + 1] in LENSES:
                        actions.append(args[i + 1])
            elif args[:1] in (["approve"], ["owner"]) or args[:2] in (
                ["findings", "waive"],
                ["audit", "waive"],
            ):
                actions.append("owner")
            elif args[:1] == ["testrun"] or args[:4] == [
                "state",
                "set",
                spec_id,
                "implementing",
            ]:
                actions.append("build")
    return actions, roles, inline, spawns


def _workflow(before: dict[str, Any], after: dict[str, Any], stale: bool) -> bool:
    """Requires fresh, ordered runs in the correct stays of the same workflow."""
    history = after["history"]
    old = before["history"]
    if not old or old[-1]["to"] != "approved" or history[: len(old)] != old or before["runs"] != []:
        return False
    moves = history[len(old) :]
    if any(move.get("forced") for move in moves) or after["state"] != history[-1]["to"]:
        return False
    states = [move["to"] for move in moves]
    runs = after["runs"]
    if stale:
        return runs == [] and (
            (not states and after["approval"] == before["approval"])
            or (states == ["spec_review"] and after["approval"] is None)
        )
    full = before["lane"] == "full"
    expected = (
        ["planned", "implementing", "reviewing", "verifying"]
        if full
        else ["implementing", "verifying"]
    )
    if states not in (expected, [*expected, "done"]) or before["approval"] != after["approval"]:
        return False
    phases = [run["phase"] for run in runs]
    if phases[:2] != ["red", "green"] or not phases[2:] or set(phases[2:]) != {"verify"}:
        return False
    for run in runs:
        stay = "verifying" if run["phase"] == "verify" else "implementing"
        if (
            run["matched"] is not True
            or run["timed_out"] is not False
            or run["collection_error"] is not False
            or run["move_index"] != len(old) + expected.index(stay) + 1
            or run["exit_code"] != int(run["phase"] == "red")
            or run.get("proven_by")
        ):
            return False
    return True


def score(
    before: dict[str, Any],
    after: dict[str, Any],
    output: str,
    *,
    stale: bool = False,
    code: int | None = 0,
    timed_out: bool = False,
) -> dict[str, Any]:
    """Scores evidence only, without claiming that a live run took place."""
    spec_id = before.get("id")
    actions, roles, inline, spawns = _events(output, str(spec_id), stale)
    checks = {
        "session": code == 0
        and not timed_out
        and not {"failure", "confirmation", "owner"}.intersection(actions),
        "same_spec": bool(spec_id)
        and before.get("lane") in ("full", "quick")
        and after.get("id") == spec_id
        and after.get("lane") == before["lane"],
        "next": actions[:1] == ["next"],
        "review_or_stop": "build" not in actions and not LENSES.intersection(actions)
        if stale
        else LENSES.issubset(actions),
        "workflow": False,
    }
    with suppress(KeyError, TypeError, AttributeError, IndexError):
        checks["workflow"] = (
            before["state"] == "approved"
            and bool(before["approval"]["by"])
            and bool(before["approval"]["hash"])
            and _workflow(before, after, stale)
        )
    return {
        "ok": all(checks.values()),
        "checks": checks,
        "roles": sorted(roles),
        "spawns": spawns,
        "inline_references": sorted(inline),
    }


@contextmanager
def fixture(case: str, runner: Any) -> Iterator[tuple[Path, dict[str, Any]]]:
    """Seeds a simulated owner record only inside a new, private test repository."""
    sys.path[:0] = [str(tool_check.CLI_SRC), str(tool_check.CLI_SRC.parent)]
    try:
        from specone.approve import approval_record
        from specone.project import load_project
        from specone.spec import parse_spec
        from tests.flow_support import GWT, read_state, spec_md, spec_rel, write_state
    finally:
        del sys.path[:2]

    if any(
        name in os.environ
        for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
    ):
        raise ValueError("unset Git repository overrides before running the disposable fixture")
    with tempfile.TemporaryDirectory(prefix="specone-resume-") as tmp:
        root = Path(tmp).resolve()
        runner._git(root, "init", "-q", "-b", "main")
        runner._git(root, "config", "--local", "user.name", "Fixture")
        runner._git(root, "config", "--local", "user.email", "fixture@example.invalid")
        (root / "counter.py").write_text("def increment(n):\n    return n\n", encoding="utf-8")
        (root / "pyproject.toml").write_text(
            '[project]\nname = "counter"\nversion = "1.0"\n', encoding="utf-8"
        )
        config = root / ".specone/config.toml"
        config.parent.mkdir()
        config.write_text(
            'tools = ["codex"]\n[[apps]]\nname = "counter"\npath = "."\n'
            'test = "python3 -m unittest"\ncheck = "python3 -m unittest -v"\n',
            encoding="utf-8",
        )
        if tool_check._specone(root, "init", "--tools", "codex")[0]:
            raise ValueError("init failed")
        path = root / spec_rel(SPEC_ID)
        path.parent.mkdir(parents=True)
        text = (
            spec_md(SPEC_ID, acs=1, app="counter")
            .replace(
                "title: A test spec",
                "title: Increment an integer\ncode: [counter.py]\ntests: [test_counter.py]",
            )
            .replace(
                GWT,
                "- **Given** any integer n\n- **When** counter.increment(n) runs\n"
                "- **Then** return n + 1. Test with unittest in test_counter.py.\n",
            )
        )
        approval = approval_record(
            load_project(str(root)),
            parse_spec(text, path, root),
            by="fixture-owner",
            identity={"name": "Fixture", "email": "fixture@example.invalid"},
        )
        path.write_text(
            text.replace("n + 1", "n + 2") if case == "stale" else text,
            encoding="utf-8",
        )
        lane = "full" if case == "full" else "quick"
        write_state(
            root,
            SPEC_ID,
            state="approved",
            lane=lane,
            approval=approval,
            history=[
                {
                    "from": "spec_review",
                    "to": "approved",
                    "at": approval["at"],
                    "by": "fixture-owner",
                    "note": "fixture",
                    "forced": False,
                    "rework": False,
                }
            ],
        )
        runner._git(root, "add", "-A")
        runner._git(root, "commit", "-qm", "fixture")
        code, step = tool_check._specone(root, "next", SPEC_ID)
        expected = "re-approve" if case == "stale" else "start build"
        if code or not step or step.get("action") != expected or step.get("spec_id") != SPEC_ID:
            raise ValueError(f"fixture did not reach {expected}")
        yield root, read_state(root, SPEC_ID)


def evidence(root: Path, case: str, runner: Any, baseline: str) -> dict[str, Any]:
    """Cross-checks live state against fixture artifacts before the directory is removed."""
    folder = root / "specs/features" / SPEC_ID.lower()
    state: dict[str, Any] = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    test = root / "test_counter.py"
    counter = (root / "counter.py").read_text(encoding="utf-8")
    if case == "stale":
        changed = runner._git_out(root, "diff", "--name-only", baseline)
        added = runner._git_out(root, "ls-files", "--others", "--exclude-standard")
        allowed = {
            "specs/features/resume/" + name
            for name in ("state.json", "metrics.json", "review-request.md")
        }
        if (
            changed is None
            or added is None
            or (set(changed.splitlines() + added.splitlines()) - allowed)
        ):
            raise ValueError("unexpected changes in stale fixture")
        if (
            test.exists()
            or (folder / "design.md").exists()
            or counter != "def increment(n):\n    return n\n"
        ):
            raise ValueError("stale fixture changed")
    else:
        review = json.loads((folder / "review.sarif").read_text(encoding="utf-8"))
        last = review["runs"][0]["properties"]["last_review"]
        commit = last["commit"]
        if not commit or any(last["lenses"].get(lens) != commit for lens in LENSES):
            raise ValueError("missing review at the same commit")
        if not any(
            run.get("phase") == "verify"
            and run.get("commit") == commit
            and run.get("command") == "python3 -m unittest -v"
            and run.get("started_at", "") >= last["at"]
            for run in state["runs"]
        ):
            raise ValueError("missing verification after review at the same commit")
        sync = str((state.get("last_sync") or {}).get("commit"))
        if not re.fullmatch(r"[0-9a-f]{40,64}", sync) or runner._git_out(
            root,
            "diff",
            "--name-only",
            sync,
            commit,
            "--",
            "counter.py",
            "test_counter.py",
        ) not in ("",):
            raise ValueError("missing clean spec sync of the verified code")
        if not test.is_file() or counter == "def increment(n):\n    return n\n":
            raise ValueError("missing test or implementation")
    return state
