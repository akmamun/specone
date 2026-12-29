"""Tests for the quick-lane route size and its on-demand parts (spec: SKILL-TRIM)."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.flow_support import portable_skill_text

SKILLS = Path(__file__).resolve().parents[2] / "skills"
ROUTE = ("spec", "implement", "review", "verify", "done")
# Bytes of the five route SKILL.md files at v0.19.0 (`git show v0.19.0:<path>`).
V019_BYTES = 12693 + 16889 + 11721 + 12779 + 12832
# The route size when SKILL-TRIM was built; a later change may add up to 10%.
TRIMMED_BYTES = 51741
PARTS = {
    "implement": ("full-lane.md", "when-stuck.md"),
    "review": ("findings.md",),
    "verify": ("failures.md",),
    "done": ("change-note-rules.md",),
    "spec": ("build-exceptions.md",),
}


# The secret-file list every route skill carries (SECURITY-HARDEN) counts at
# its size when REVIEW-COST started, whatever its real size (REVIEW-COST-AC07).
LIST_START = b"`.env`, `.env.*`, "
LIST_END = b"the `[secrets] files` entries in `.specone/config.toml`"
LIST_SIZE = 837


def skill_bytes(path: Path) -> int:
    """Bytes of one SKILL.md, its secret-file list counted as LIST_SIZE.

    A missing or repeated list start, or no end after it, counts the file whole.
    """
    data = path.read_bytes()
    start = data.find(LIST_START)
    if start < 0 or data.find(LIST_START, start + 1) >= 0:
        return len(data)
    end = data.find(LIST_END, start + len(LIST_START))
    if end < 0:
        return len(data)
    span = end + len(LIST_END) - start
    return len(data) - span + LIST_SIZE


def skill_sizes(skills_dir: Path | None = None) -> dict[str, int]:
    """The counted size of each route skill's SKILL.md, without its parts."""
    root = SKILLS if skills_dir is None else skills_dir
    return {name: skill_bytes(root / name / "SKILL.md") for name in ROUTE}


def route_bytes(skills_dir: Path | None = None) -> int:
    """Sums the counted size of the route's SKILL.md files, without their parts."""
    return sum(skill_sizes(skills_dir).values())


class RouteSize(unittest.TestCase):
    def assert_route_within(self, limit: float) -> None:
        sizes = skill_sizes()
        measured = sum(sizes.values())
        each = ", ".join(f"{name}={size}" for name, size in sizes.items())
        self.assertLessEqual(
            measured, limit, f"route size {measured} > limit {int(limit)} ({each})"
        )

    def test_skill_trim_ac01_route_is_20_percent_smaller_than_v019(self) -> None:
        # SKILL-TRIM-AC01, REVIEW-COST-AC07
        self.assert_route_within(V019_BYTES * 0.8)

    def test_skill_trim_ac01_route_does_not_grow_more_than_10_percent(self) -> None:
        # SKILL-TRIM-AC01, REVIEW-COST-AC07
        self.assert_route_within(TRIMMED_BYTES * 1.1)


class PartsAreRead(unittest.TestCase):
    def test_skill_trim_ac02_each_skill_names_its_parts(self) -> None:
        # SKILL-TRIM-AC02
        for skill, parts in PARTS.items():
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            for part in parts:
                self.assertTrue((SKILLS / skill / part).is_file(), part)
                self.assertIn(f"]({part})", text, f"{skill} never reads {part}")

    def test_skill_trim_ac02_parts_name_no_plugin_file_the_skill_lacks(self) -> None:
        # SKILL-TRIM-AC02
        # Portable copies add `references/` files only for names in SKILL.md.
        pattern = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/(?:agents|templates)/[\w.-]+")
        for skill, parts in PARTS.items():
            text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            for part in parts:
                body = (SKILLS / skill / part).read_text(encoding="utf-8")
                for name in pattern.findall(body):
                    self.assertIn(name, text, f"{skill}/{part}: {name}")

    def test_skill_trim_ac02_portable_copies_keep_the_parts(self) -> None:
        # SKILL-TRIM-AC02
        for skill in PARTS:
            self.assertIn(f"specone-{skill}", portable_skill_text(skill))

    def test_skill_trim_ac02_a_part_heading_is_not_in_two_places(self) -> None:
        # SKILL-TRIM-AC02
        seen: dict[str, str] = {}
        for skill, parts in PARTS.items():
            for part in parts:
                for head in re.findall(r"^## (.+)$", (SKILLS / skill / part).read_text(), re.M):
                    key = f"{skill}:{head}"
                    self.assertNotIn(key, seen)
                    seen[key] = part

    def test_skill_trim_ac02_done_trim_keeps_empty_fill_message(self) -> None:
        # SKILL-TRIM-AC02: a trim of the done skill moves text and drops no rule:
        # an empty `fill.added` still prints "no new files" (both copies).
        templates = SKILLS.parent / "cli" / "src" / "specone" / "templates" / "skills"
        for path in (SKILLS / "done" / "SKILL.md", templates / "specone-done" / "SKILL.md"):
            text = " ".join(path.read_text(encoding="utf-8").split()).replace("`", "")
            self.assertIn('fill.added list (or "no new files")', text, str(path))


if __name__ == "__main__":
    unittest.main()
