"""Tests for the per-role knowledge bundles of `specone context` (spec: STEP-KNOWLEDGE).

`specone.context` is reached through `specone.cli.main` (as in `test_context.py`),
so a missing role fails the assertions, not the import of this file.

AC IDs of fixture specs are built from parts (`flow_support.ac_ids`) so that
tracing this repository does not count them as mentions of real ACs.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path
from typing import Any

from tests.flow_support import design_md, spec_rel
from tests.schema_check import SCHEMAS_DIR, load_schema
from tests.support import make_project, run_cli
from tests.test_context import (
    AC1,
    AC2,
    API_WEB_CONFIG,
    SPEC,
    ContextCase,
    module_md,
    spec_with_paths,
)
from tests.test_plugin_files import normalize
from tests.test_skill_spec import section

COMMON = ".specone/knowledge/common"
APP = ".specone/knowledge/apps/api"
BIG = "word " * 1600  # 8000 chars -> 2000 tokens, over the default file_token_budget (1500)

# Every knowledge file the role table names, kept and left out (both lessons.md files).
KNOWLEDGE = {
    f"{COMMON}/stack.md": "Python 3.11.\n",
    f"{COMMON}/architecture.md": "Common architecture.\n",
    f"{COMMON}/conventions.md": "Common conventions.\n",
    f"{COMMON}/README.md": "Read me.\n",
    f"{COMMON}/security.md": "Security notes.\n",
    f"{COMMON}/review-checklist.md": "Review checklist.\n",
    f"{COMMON}/dependency-policy.md": "Dependency policy.\n",
    f"{COMMON}/lessons.md": "Common lessons.\n",
    f"{APP}/stack.md": "FastAPI.\n",
    f"{APP}/architecture.md": "App architecture.\n",
    f"{APP}/conventions.md": "Use FastAPI routers here.\n",
    f"{APP}/lessons.md": "App lessons.\n",
    f"{APP}/domain.md": BIG,  # left out by every role, but still warned about
    f"{APP}/workflow.md": "Workflow.\n",
    f"{APP}/integrations.md": "Integrations.\n",
    f"{APP}/product.md": "Product.\n",
    f"{APP}/modules/billing.md": module_md("[services/api/billing/**]"),
    f"{APP}/modules/users.md": module_md("[services/api/users/**]"),
}

STACK = {f"{COMMON}/stack.md", f"{APP}/stack.md"}
CONVENTIONS = {f"{COMMON}/conventions.md", f"{APP}/conventions.md"}
MODULE = {f"{APP}/modules/billing.md"}
ROLE_FILES = {
    "plan": STACK | CONVENTIONS | MODULE | {f"{COMMON}/architecture.md", f"{APP}/architecture.md"},
    "test": STACK | CONVENTIONS | MODULE,
    "implement": STACK | CONVENTIONS | MODULE | {f"{APP}/lessons.md"},
    "review": STACK | CONVENTIONS | MODULE,
}
NEW_ROLES = ("plan", "test", "implement")


def pattern_entry(title: str, use: str) -> str:
    """Builds one pattern entry in the `## ` format.

    Args:
        title: The heading text.
        use: The canonical file of the entry.

    Returns:
        The entry text.
    """
    return f"## {title}\n\n- Use: `{use}:1`\n\n<!-- source: {use}:1, updated: 2026-12-09 -->\n"


class RoleCase(ContextCase):
    """Base class: a project with every knowledge file of the role table."""

    def project(self) -> Path:
        """Writes spec DEMO of app `api` with a design, a handoff and all knowledge files.

        Returns:
            The project root.
        """
        config = API_WEB_CONFIG + '\n[knowledge]\nmode = "apps"\n'
        files: dict[str, str | bytes] = {
            ".specone/config.toml": config,
            spec_rel(SPEC): spec_with_paths("[services/api/billing/invoice.py]", None),
            spec_rel(SPEC, "design.md"): design_md(SPEC, [AC1, AC2]),
            "services/api/billing/invoice.py": "total = 1\n",
            "src/app.py": "app = 1\n",
            f"{APP}/patterns.md": "# Patterns\n\n"
            + pattern_entry("Invoice way", "services/api/billing/invoice.py")
            + "\n"
            + pattern_entry("App way", "src/app.py"),
        }
        files.update(KNOWLEDGE)
        root = make_project(self.tmp(), files)
        handoff = root / ".specone" / "state" / f"{SPEC}.handoff.md"
        handoff.parent.mkdir(parents=True, exist_ok=True)
        handoff.write_text("# Handoff\n\nNext: task 1.2.\n", encoding="utf-8")
        return root

    def context(self, root: Path, *args: str) -> dict[str, Any]:
        """Runs `specone context DEMO` with extra arguments and checks it succeeds.

        Args:
            root: The project root.
            *args: Extra arguments, for example `--role`, `plan`.

        Returns:
            The payload.
        """
        code, payload = self.cli(root, "context", SPEC, *args)
        self.assertEqual(code, 0, f"specone context {' '.join(args)} failed: {payload}")
        return payload


def knowledge_paths(rows: list[dict[str, Any]]) -> set[str]:
    """Returns the knowledge-folder paths of `knowledge` or `files` rows.

    Args:
        rows: Rows with a `path`.

    Returns:
        The paths under `.specone/knowledge/`.
    """
    return {str(r["path"]) for r in rows if str(r["path"]).startswith(".specone/knowledge/")}


class RoleBundleTest(RoleCase):
    """STEP-KNOWLEDGE-AC01: each role gets its own knowledge files."""

    def test_STEP_KNOWLEDGE_AC01_each_role_keeps_exactly_its_files(self) -> None:
        root = self.project()
        full = self.context(root)
        every = knowledge_paths(full["knowledge"])
        self.assertTrue(set(KNOWLEDGE) - {f"{APP}/modules/users.md"} <= every, every)
        for role in NEW_ROLES:
            with self.subTest(role=role):
                code, payload = self.cli(root, "context", SPEC, "--role", role)
                self.assertEqual(code, 0, f"--role {role} is not accepted: {payload}")
                self.assert_schema(payload, "context-1")
                self.assertEqual(payload["role"], role)
                kept = ROLE_FILES[role]
                self.assertEqual(knowledge_paths(payload["knowledge"]), kept)
                self.assertEqual(knowledge_paths(payload["files"]), kept)
                left_out = every - kept
                self.assertFalse(left_out & knowledge_paths(payload["files"]))

    def test_STEP_KNOWLEDGE_AC01_lessons_only_from_app_folder_for_implement(self) -> None:
        root = self.project()
        code, payload = self.cli(root, "context", SPEC, "--role", "implement")
        self.assertEqual(code, 0, f"--role implement is not accepted: {payload}")
        paths = knowledge_paths(payload["files"])
        self.assertIn(f"{APP}/lessons.md", paths)
        self.assertNotIn(f"{COMMON}/lessons.md", paths)
        for role in ("plan", "test", "review"):
            with self.subTest(role=role):
                code, other = self.cli(root, "context", SPEC, "--role", role)
                self.assertEqual(code, 0, f"--role {role} is not accepted: {other}")
                self.assertNotIn(f"{APP}/lessons.md", knowledge_paths(other["files"]))

    def test_STEP_KNOWLEDGE_AC01_review_role_unchanged(self) -> None:
        root = self.project()
        payload = self.context(root, "--role", "review")
        self.assert_schema(payload, "context-1")
        self.assertEqual(payload["role"], "review")
        self.assertEqual(knowledge_paths(payload["knowledge"]), ROLE_FILES["review"])
        self.assertEqual(knowledge_paths(payload["files"]), ROLE_FILES["review"])

    def test_STEP_KNOWLEDGE_AC01_new_roles_accepted_other_values_usage_error(self) -> None:
        root = self.project()
        for role in NEW_ROLES:
            with self.subTest(role=role):
                code, out, err = run_cli(["context", SPEC, "--role", role, "--root", str(root)])
                self.assertEqual(code, 0, f"--role {role} should be accepted: {out}{err}")
        for role in ("verify", "everything", ""):
            with self.subTest(role=role):
                code, _out, _err = run_cli(
                    ["context", SPEC, "--role", role, "--root", str(root), "--json"]
                )
                self.assertEqual(code, 2, f"--role {role!r} should be a usage error")


def trimmed(full: dict[str, Any], role: str) -> dict[str, Any]:
    """Applies the role cuts of CONTEXT-TRIM-AC03 (D0056) to a payload without `--role`.

    Args:
        full: The payload without `--role`.
        role: The role.

    Returns:
        A copy without `state.last_run.output_tail` (all roles but implement),
        without trace line numbers (plan) and, with `--task`, with only that
        task in `design.tasks`.
    """
    out = dict(full)
    last = full["state"]["last_run"]
    if role != "implement" and last is not None:
        out["state"] = {
            **full["state"],
            "last_run": {k: v for k, v in last.items() if k != "output_tail"},
        }
    if role == "plan":
        out["trace"] = [
            {**row, "tests": [{"file": t["file"]} for t in row["tests"]]} for row in full["trace"]
        ]
    if full["task"] is not None and full["design"] is not None:
        tasks = [t for t in full["design"]["tasks"] if t["id"] == full["task"]["id"]]
        out["design"] = {**full["design"], "tasks": tasks}
    return out


class OnlyKnowledgeChangesTest(RoleCase):
    """STEP-KNOWLEDGE-AC02: only the knowledge rows change."""

    CHANGED = ("role", "knowledge", "files", "estimated_tokens", "over_budget")

    def check_role(self, full: dict[str, Any], payload: dict[str, Any], role: str) -> None:
        """Compares a role payload with the payload without `--role`.

        Args:
            full: The payload without `--role`.
            payload: The payload with `--role <role>`.
            role: The role passed.
        """
        self.assertEqual(payload["role"], role)
        self.assertEqual(list(payload), list(full))
        for key in full:
            if key not in self.CHANGED:
                self.assertEqual(payload[key], trimmed(full, role)[key], key)
        kept = ROLE_FILES[role]
        task_paths = {str(r["path"]) for r in (full["task"] or {}).get("files", [])}
        expected_files = [
            row
            for row in full["files"]
            if not str(row["path"]).startswith(".specone/knowledge/")
            or row["path"] in kept
            or row["path"] in task_paths
        ]
        self.assertEqual(payload["files"], expected_files)
        self.assertEqual(payload["knowledge"], [r for r in full["knowledge"] if r["path"] in kept])
        pattern_tokens = full["estimated_tokens"] - sum(int(r["tokens"]) for r in full["files"])
        estimated = sum(int(r["tokens"]) for r in payload["files"]) + pattern_tokens
        self.assertEqual(payload["estimated_tokens"], estimated)
        self.assertLess(payload["estimated_tokens"], full["estimated_tokens"])
        self.assertEqual(
            payload["over_budget"], payload["estimated_tokens"] > payload["max_context_tokens"]
        )

    def test_STEP_KNOWLEDGE_AC02_other_fields_equal_without_task(self) -> None:
        root = self.project()
        full = self.context(root)
        self.assertTrue(full["patterns"], "fixture should have matching patterns")
        self.assertIsNotNone(full["handoff"])
        self.assertIn("file_over_budget", {w["code"] for w in full["warnings"]}, full["warnings"])
        for role in NEW_ROLES:
            with self.subTest(role=role):
                code, payload = self.cli(root, "context", SPEC, "--role", role)
                self.assertEqual(code, 0, f"--role {role} is not accepted: {payload}")
                self.check_role(full, payload, role)

    def test_STEP_KNOWLEDGE_AC02_other_fields_equal_with_task(self) -> None:
        root = self.project()
        full = self.context(root, "--task", "1.1")
        self.assertIsNotNone(full["task"])
        for role in NEW_ROLES:
            with self.subTest(role=role):
                code, payload = self.cli(root, "context", SPEC, "--task", "1.1", "--role", role)
                self.assertEqual(code, 0, f"--role {role} is not accepted: {payload}")
                self.check_role(full, payload, role)
                self.assertEqual(payload["task"], full["task"])

    def test_STEP_KNOWLEDGE_AC02_warnings_kept_for_left_out_files(self) -> None:
        root = self.project()
        for role in NEW_ROLES:
            with self.subTest(role=role):
                code, payload = self.cli(root, "context", SPEC, "--role", role)
                self.assertEqual(code, 0, f"--role {role} is not accepted: {payload}")
                warned = {w["file"] for w in payload["warnings"] if w["code"] == "file_over_budget"}
                self.assertIn(f"{APP}/domain.md", warned)


class ContractGrowsTest(RoleCase):
    """STEP-KNOWLEDGE-AC03: the contract only grows."""

    def test_STEP_KNOWLEDGE_AC03_schema_role_enum_lists_every_role(self) -> None:
        schema = load_schema("context-1")
        enum = schema["properties"]["role"]["enum"]
        self.assertEqual(set(enum), {"plan", "test", "implement", "review", None})
        self.assertEqual(len(enum), 5)

    def test_STEP_KNOWLEDGE_AC03_every_role_output_validates(self) -> None:
        root = self.project()
        for args in ((), ("--role", "plan"), ("--role", "test"), ("--role", "implement")):
            with self.subTest(args=args):
                code, payload = self.cli(root, "context", SPEC, *args)
                self.assertEqual(code, 0, f"{args} is not accepted: {payload}")
                self.assert_schema(payload, "context-1")

    def test_STEP_KNOWLEDGE_AC03_no_role_output_keeps_every_file(self) -> None:
        root = self.project()
        payload = self.context(root)
        self.assertIsNone(payload["role"])
        self.assertEqual(
            knowledge_paths(payload["knowledge"]), set(KNOWLEDGE) - {f"{APP}/modules/users.md"}
        )

    def test_STEP_KNOWLEDGE_AC03_cli_json_documents_role_table(self) -> None:
        doc = (SCHEMAS_DIR.parent / "cli-json.md").read_text(encoding="utf-8")
        lines = doc.splitlines()
        wanted = {
            "plan": ("stack.md", "architecture.md", "conventions.md", "module"),
            "test": ("stack.md", "conventions.md", "module"),
            "implement": ("stack.md", "conventions.md", "module", "lessons.md"),
            "review": ("stack.md", "conventions.md", "module"),
        }
        for role, names in wanted.items():
            with self.subTest(role=role):
                rows = [line for line in lines if f"`{role}`" in line or f"--role {role}" in line]
                self.assertTrue(
                    any(all(name in line for name in names) for line in rows),
                    f"docs/cli-json.md does not document the files of role {role}",
                )


CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
SKILLS_DIR = REPO / "plugin" / "skills"
AGENTS_DIR = REPO / "plugin" / "agents"
COPIES_DIR = CLI_DIR / "src" / "specone" / "templates" / "skills"
CONTEXT_SPAN = re.compile(r"`(specone context[^`]*)`")
ROLE_FLAG = re.compile(r"--role (\S+)")
FULL_LANE_CALL = "`specone context <ID> --task <n> --role <role> --json`"
BRIEF_CALL = "`specone context <ID> --brief --task <n> --role <role> --json`"  # CONTEXT-TRIM-AC04
ROLE_SENTENCE = "`<role>` is `test` for a test task and `implement` for a code task"

# STEP-KNOWLEDGE-AC04: the `--role` of each `specone context` command, in file
# order, for every source file that has a command passing one. Every other
# command in every other file passes no `--role`.
ROLES_BY_FILE: dict[str, list[str | None]] = {
    # step 1, step 3 mention, step 7 missing_acs, step 8 Report, handoff restart
    "skills/plan/SKILL.md": ["plan", "plan", None, None, "plan"],
    # the caller-input line; the two bare mentions
    "agents/architect.md": ["plan", None, None],
    # with `--task`, quick lane without; the bare rule line
    "agents/test-writer.md": ["test", "test", None],
    # with `--task`, quick lane without; two bare mentions
    "agents/implementer.md": ["implement", "implement", None, None],
    # `blocked` question; the test-writer's reproducing-test call
    "skills/fix/SKILL.md": [None, "test"],
    # Tests: both `--task` calls; design.files; the task reviewer's patterns call
    "skills/implement/full-lane.md": ["<role>", "<role>", None, None],
    "skills/review/SKILL.md": ["review", None],
    "agents/reviewer-spec-compliance.md": ["review", None],
    "agents/reviewer-security.md": ["review", None],
}


def context_roles(path: Path) -> list[str | None]:
    """Returns the `--role` value of every `specone context` code span, in order.

    Args:
        path: A Markdown prompt file.

    Returns:
        One entry per command: the role, or None when it passes no `--role`.

    Raises:
        AssertionError: When a `specone context` mention is outside a code span.
    """
    flat = normalize(path.read_text(encoding="utf-8"))
    spans = CONTEXT_SPAN.findall(flat)
    if len(spans) != flat.count("specone context"):
        raise AssertionError(f"{path}: a `specone context` mention is outside a code span")
    roles: list[str | None] = []
    for span in spans:
        match = ROLE_FLAG.search(span)
        roles.append(match.group(1) if match else None)
    return roles


def source_key(path: Path) -> str:
    """Maps a source or generated prompt file to its `ROLES_BY_FILE` key.

    Args:
        path: A file under `plugin/skills/`, `plugin/agents/` or the generated copies.

    Returns:
        `skills/<skill>/<file>` or `agents/<agent>.md`.
    """
    if path.is_relative_to(COPIES_DIR):
        rel = path.relative_to(COPIES_DIR)
        skill = rel.parts[0].removeprefix("specone-")
        if (
            len(rel.parts) == 3
            and rel.parts[1] == "references"
            and (AGENTS_DIR / rel.name).is_file()
        ):
            return f"agents/{rel.name}"
        return "/".join(("skills", skill, *rel.parts[1:]))
    return path.relative_to(REPO / "plugin").as_posix()


def prompt_files() -> list[Path]:
    """Lists every Markdown file of the skills, the agents and the generated copies.

    Returns:
        The files, sorted.
    """
    return sorted([*SKILLS_DIR.rglob("*.md"), *AGENTS_DIR.glob("*.md"), *COPIES_DIR.rglob("*.md")])


class SkillsAskForRoleTest(unittest.TestCase):
    """STEP-KNOWLEDGE-AC04: skills and agents ask for their role."""

    def test_STEP_KNOWLEDGE_AC04_every_context_command_passes_its_role(self) -> None:
        # STEP-KNOWLEDGE-AC04: the named calls pass their role (sources and the
        # generated copies); every other `specone context` command passes none.
        files = prompt_files()
        self.assertTrue(any(p.is_relative_to(COPIES_DIR) for p in files), "no generated copies")
        for path in files:
            key = source_key(path)
            with self.subTest(file=str(path.relative_to(REPO))):
                roles = context_roles(path)
                if key in ROLES_BY_FILE:
                    self.assertEqual(roles, ROLES_BY_FILE[key])
                else:
                    self.assertEqual([r for r in roles if r is not None], [], "passes a --role")

    def test_STEP_KNOWLEDGE_AC04_every_named_file_has_copies(self) -> None:
        # STEP-KNOWLEDGE-AC04: every named source has at least one generated copy,
        # so the check above covers the copies too.
        keys = {source_key(p) for p in COPIES_DIR.rglob("*.md")}
        for key in ROLES_BY_FILE:
            with self.subTest(file=key):
                self.assertTrue((REPO / "plugin" / key).is_file(), f"plugin/{key} missing")
                self.assertIn(key, keys, f"no generated copy of plugin/{key}")

    def test_STEP_KNOWLEDGE_AC04_full_lane_tests_name_the_role(self) -> None:
        # STEP-KNOWLEDGE-AC04: both `--task` commands of Tests read the role form,
        # followed by the sentence that names `<role>`; the patterns call has none.
        for path in (
            SKILLS_DIR / "implement" / "full-lane.md",
            COPIES_DIR / "specone-implement" / "full-lane.md",
        ):
            with self.subTest(copy=str(path.relative_to(REPO))):
                flat = normalize(path.read_text(encoding="utf-8"))
                start = flat.find("5. **Tests**")
                self.assertGreaterEqual(start, 0, "no step 5 Tests")
                tests_step = flat[start:]
                self.assertIn(f"Run {BRIEF_CALL}.", tests_step)
                self.assertIn(f"It reads {FULL_LANE_CALL} itself.", tests_step)
                self.assertIn(ROLE_SENTENCE, tests_step)
                self.assertLess(tests_step.rindex(FULL_LANE_CALL), tests_step.index(ROLE_SENTENCE))
                self.assertIn("`patterns` from `specone context <ID> --task <n> --json`", flat)

    def test_STEP_KNOWLEDGE_AC04_plan_step_one_and_handoff_pass_plan(self) -> None:
        # STEP-KNOWLEDGE-AC04: plan step 1 (its output goes to the architect) and
        # the handoff restart pass `--role plan`; steps 7 and 8 do not.
        for path in (SKILLS_DIR / "plan" / "SKILL.md", COPIES_DIR / "specone-plan" / "SKILL.md"):
            with self.subTest(copy=str(path.relative_to(REPO))):
                steps = normalize(section(path.read_text(encoding="utf-8"), "Steps"))
                step1 = steps.split("2. **", 1)[0]
                self.assertIn("`specone context <ID> --role plan --json`", step1)
                handoff = normalize(
                    section(path.read_text(encoding="utf-8"), "Blocked and handoff")
                )
                self.assertIn(
                    "`specone context <ID> --role plan --json` and "
                    "`.specone/state/<ID>.handoff.md` only",
                    handoff,
                )

    def test_STEP_KNOWLEDGE_AC04_review_skill_keeps_review_role(self) -> None:
        # STEP-KNOWLEDGE-AC04: the review skill keeps `--role review`.
        for path in (
            SKILLS_DIR / "review" / "SKILL.md",
            COPIES_DIR / "specone-review" / "SKILL.md",
        ):
            with self.subTest(copy=str(path.relative_to(REPO))):
                flat = normalize(path.read_text(encoding="utf-8"))
                self.assertIn("`specone context <ID> --role review --json`", flat)
