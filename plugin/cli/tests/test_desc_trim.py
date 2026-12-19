"""Tests for the short agent and internal-step descriptions (spec: DESC-TRIM).

Every test name carries the AC it covers. The raw `description` line of the
front matter is read to check that it is one physical line with no colon
followed by a space; the parsed value is checked for length and wording.
The portable copies are checked by the INSTALL-ANY-TOOL tests, not here.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.test_plugin_files import FRONT_MATTER_RE, is_internal, skill_fields
from tests.test_skill_implement import agent_fields

CLI_DIR = Path(__file__).resolve().parents[1]
REPO = CLI_DIR.parents[1]
AGENTS = REPO / "plugin" / "agents"
SKILLS = REPO / "plugin" / "skills"

# The skills that start each agent (spec Constraints, "Callers named in Used by").
CALLERS: dict[str, tuple[str, ...]] = {
    "architect": ("plan",),
    "implementer": ("implement",),
    "knowledge-curator": ("init", "done"),
    "reviewer-security": ("review", "security"),
    "reviewer-spec-compliance": ("implement", "review", "verify"),
    "spec-reviewer": ("spec",),
    "test-writer": ("implement", "fix"),
}
INTERNAL = ("done", "implement", "plan", "review", "verify")
AGENT_MAX = 200
SKILL_MAX = 160
TOTAL_MAX = 2200
SKILL_START = "Internal step of /specone:spec."
SKILL_END = "Not for direct use."
KEY_RE = re.compile(r"^[A-Za-z][\w-]*:")


def agent_path(name: str) -> Path:
    """Returns the agent file for a name."""
    return AGENTS / f"{name}.md"


def skill_path(name: str) -> Path:
    """Returns the SKILL.md of a skill folder."""
    return SKILLS / name / "SKILL.md"


def raw_description(text: str) -> tuple[str, list[str]]:
    """Finds the raw `description` line in the front matter.

    Args:
        text: The full file text.

    Returns:
        The value after `description:` on its own line, and the lines that
        follow it in the front matter up to the next key (a continuation).

    Raises:
        AssertionError: When there is no front matter or no description line.
    """
    match = FRONT_MATTER_RE.match(text)
    if match is None:
        raise AssertionError("no front matter")
    lines = match.group(1).split("\n")
    for index, line in enumerate(lines):
        if line.startswith("description:"):
            rest: list[str] = []
            for after in lines[index + 1 :]:
                if KEY_RE.match(after):
                    break
                rest.append(after)
            return line[len("description:") :].strip(), rest
    raise AssertionError("no description line")


def last_sentence(description: str) -> str:
    """Returns the last sentence of a description."""
    parts = [part for part in re.split(r"(?<=[.!?])\s+", description.strip()) if part]
    return parts[-1] if parts else ""


def agent_description(name: str) -> str:
    """Returns an agent's parsed description."""
    fields, _ = agent_fields(agent_path(name))
    return str(fields.get("description", ""))


def skill_description(name: str) -> str:
    """Returns an internal skill's parsed description."""
    fields, _ = skill_fields(skill_path(name).read_text(encoding="utf-8"))
    return str(fields.get("description", ""))


class AgentDescriptionTest(unittest.TestCase):
    """DESC-TRIM-AC01: short agent descriptions."""

    def test_desc_trim_ac01_the_seven_agents_exist(self) -> None:
        """DESC-TRIM-AC01: the 7 agent files are the ones in the callers table."""
        found = sorted(path.stem for path in AGENTS.glob("*.md"))
        self.assertEqual(found, sorted(CALLERS))

    def test_desc_trim_ac01_raw_description_is_one_line_no_colon_space(self) -> None:
        """DESC-TRIM-AC01: each raw description is one physical, non-empty line."""
        for name in CALLERS:
            with self.subTest(agent=name):
                value, rest = raw_description(agent_path(name).read_text(encoding="utf-8"))
                self.assertTrue(value, "description is empty")
                self.assertFalse(value.startswith((">", "|")), "block scalar, not one line")
                self.assertEqual(rest, [], "description continues on more lines")
                self.assertNotIn(": ", value, "description has a colon followed by a space")

    def test_desc_trim_ac01_description_at_most_200_characters(self) -> None:
        """DESC-TRIM-AC01: each agent description is at most 200 characters."""
        for name in CALLERS:
            with self.subTest(agent=name):
                description = agent_description(name)
                self.assertTrue(description, "description is empty")
                self.assertLessEqual(len(description), AGENT_MAX, f"{len(description)} characters")

    def test_desc_trim_ac01_last_sentence_used_by_names_every_caller(self) -> None:
        """DESC-TRIM-AC01: the last sentence starts with `Used by ` and names each caller."""
        for name, callers in CALLERS.items():
            with self.subTest(agent=name):
                sentence = last_sentence(agent_description(name))
                self.assertTrue(
                    sentence.startswith("Used by "),
                    f"last sentence does not start with 'Used by ': {sentence!r}",
                )
                for caller in callers:
                    self.assertRegex(
                        sentence,
                        rf"\b{re.escape(caller)}\b",
                        f"caller {caller!r} not named in the Used by sentence",
                    )

    def test_desc_trim_ac01_implementer_keeps_lane_scope(self) -> None:
        """DESC-TRIM-AC01: the implementer still names quick-lane and full-lane scope."""
        description = agent_description("implementer")
        self.assertIn("quick lane", description)
        self.assertIn("full lane", description)


class InternalSkillDescriptionTest(unittest.TestCase):
    """DESC-TRIM-AC02: short internal-step descriptions."""

    def test_desc_trim_ac02_raw_description_is_one_line_no_colon_space(self) -> None:
        """DESC-TRIM-AC02: each raw description is one physical, non-empty line."""
        for name in INTERNAL:
            with self.subTest(skill=name):
                value, rest = raw_description(skill_path(name).read_text(encoding="utf-8"))
                self.assertTrue(value, "description is empty")
                self.assertFalse(value.startswith((">", "|")), "block scalar, not one line")
                self.assertEqual(rest, [], "description continues on more lines")
                self.assertNotIn(": ", value, "description has a colon followed by a space")

    def test_desc_trim_ac02_description_at_most_160_characters(self) -> None:
        """DESC-TRIM-AC02: each internal-step description is at most 160 characters."""
        for name in INTERNAL:
            with self.subTest(skill=name):
                description = skill_description(name)
                self.assertTrue(description, "description is empty")
                self.assertLessEqual(len(description), SKILL_MAX, f"{len(description)} characters")

    def test_desc_trim_ac02_starts_internal_step_ends_not_for_direct_use(self) -> None:
        """DESC-TRIM-AC02: start and end wording of each internal-step description."""
        for name in INTERNAL:
            with self.subTest(skill=name):
                description = skill_description(name).strip()
                self.assertTrue(
                    description.startswith(SKILL_START),
                    f"does not start with {SKILL_START!r}",
                )
                self.assertTrue(
                    description.endswith(SKILL_END),
                    f"does not end with {SKILL_END!r}",
                )

    def test_desc_trim_ac02_user_invocable_false_stays(self) -> None:
        """DESC-TRIM-AC02: `user-invocable: false` stays in every internal step."""
        for name in INTERNAL:
            with self.subTest(skill=name):
                self.assertTrue(is_internal(skill_path(name).read_text(encoding="utf-8")))

    def test_desc_trim_ac01_ac02_twelve_descriptions_total_at_most_2200(self) -> None:
        """DESC-TRIM-AC01, DESC-TRIM-AC02: the 12 descriptions total at most 2,200."""
        total = sum(len(agent_description(name)) for name in CALLERS) + sum(
            len(skill_description(name)) for name in INTERNAL
        )
        self.assertLessEqual(total, TOTAL_MAX, f"{total} characters in total")


if __name__ == "__main__":
    unittest.main()
