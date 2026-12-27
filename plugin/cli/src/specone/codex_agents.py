"""Plan project-local Codex agents from the CLI's portable role references."""

from __future__ import annotations

import json
import os
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path

from specone import tools
from specone.frontmatter import parse_frontmatter
from specone.guard import _is_link
from specone.secrets import read_text_bounded

DIRECTORY = ".codex/agents"
_ROLES = {
    "architect": "plan",
    "implementer": "implement",
    "knowledge-curator": "done",
    "reviewer-security": "review",
    "reviewer-spec-compliance": "review",
    "spec-reviewer": "spec",
    "test-writer": "implement",
}


@dataclass(frozen=True)
class Agent:
    """One proposed role. Only new files carry content to write."""

    name: str
    path: str
    content: str | None
    conflict: str | None

    def row(self) -> dict[str, str]:
        """Return the public report without the instructions."""
        action = "not_added" if self.conflict else "create" if self.content else "unchanged"
        return {"name": self.name, "path": self.path, "action": action}


def _render(role: str, skill: str) -> str | None:
    """Read the bundled instructions, the same skills init places; None when absent.

    The source is `tools.portable_skills_dir()`, independent of the target
    checkout's skills. A missing or unreadable reference, or one without its
    metadata, skips that role (the caller warns) instead of failing init.
    """
    ref = tools.portable_skills_dir() / f"specone-{skill}" / "references" / f"{role}.md"
    try:
        text = ref.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    header = parse_frontmatter(text)
    if header is None or not isinstance(header.values.get("description"), str):
        return None
    body = "".join(text.splitlines(keepends=True)[header.end_line :]).strip()
    boundary = (
        "Use only the assigned inputs and duties. Return questions to the parent. "
        "Never approve, waive, push or grant trust. Reviewers are read-only."
    )
    fields = {
        "name": f"specone-{role}",
        "description": header.values["description"],
        "developer_instructions": f"{boundary}\n\n{body}",
    }
    # JSON basic strings with literal Unicode are also TOML basic strings.
    return "".join(
        f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in fields.items()
    )


def unsafe_directory(path: Path) -> bool:
    """Refuse symlinks, junctions and non-directories, allowing absent folders.

    The one real-folder check of init and the Codex roles (lstat, never
    followed); junctions are told apart as the guard does.
    """
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return not stat.S_ISDIR(info.st_mode) or _is_link(str(path))


def plan(root: Path) -> list[Agent]:
    """Keep existing files and reserve names even when their filenames differ."""
    folder = root / DIRECTORY
    names: dict[str, set[str]] = {}
    contents: dict[str, str] = {}
    problem = None
    if unsafe_directory(folder.parent) or unsafe_directory(folder):
        problem = f"{DIRECTORY} requires real project directories"
    elif folder.exists():
        try:
            for path in sorted(folder.iterdir()):
                if path.suffix.lower() != ".toml":
                    continue
                rel = path.relative_to(root).as_posix()
                text = read_text_bounded(path)
                if path.stem.removeprefix("specone-") in _ROLES:
                    contents[rel] = text
                try:
                    name = tomllib.loads(text).get("name")
                except (tomllib.TOMLDecodeError, RecursionError):
                    continue  # Invalid TOML cannot declare a usable role.
                if isinstance(name, str):
                    names.setdefault(name, set()).add(rel)
        except (OSError, UnicodeError) as exc:
            # A linked or unreadable definition may reserve any of the names.
            problem = f"cannot check existing Codex agent names ({exc})"

    agents = []
    for role, skill in _ROLES.items():
        name = f"specone-{role}"
        rel = f"{DIRECTORY}/{name}.toml"
        conflict = problem
        other = names.get(name, set()) - {rel}
        content = None
        if not conflict:
            rendered = _render(role, skill)
            if rendered is None:
                conflict = "its role instructions are missing from the bundled skills"
            elif other:
                conflict = f"{name} already defined in {min(other)}"
            elif os.path.lexists(root / rel):
                if contents.get(rel) != rendered:
                    conflict = "existing file differs"
            else:
                content = rendered
        agents.append(Agent(name, rel, content, conflict))
    return agents
