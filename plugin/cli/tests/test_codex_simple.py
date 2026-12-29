"""Check the instructions a new Codex project receives."""

import tempfile
import unittest
from pathlib import Path

from tests.flow_support import ac_ids, design_md, json_out, spec_md, spec_rel, write_state
from tests.support import run_cli


class CodexSimpleTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        code, out, err = run_cli(["--root", temp.name, "init", "--tools", "codex"])
        self.assertEqual(code, 0, out + err)
        self.skill = self.root / ".agents/skills/specone-spec"

    def guidance(self, name: str) -> str:
        return " ".join((self.skill / name).read_text(encoding="utf-8").split())

    def test_plain_request(self) -> None:
        # covers: CODEX-SIMPLE-AC01
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        repo = Path(__file__).resolve().parents[3]
        for text in (agents, (repo / "README.md").read_text(encoding="utf-8")):
            self.assertIn("Add CSV export for the current report", text)
            self.assertIn("specone-spec", text)
        self.assertIn("questions and reviews", " ".join(agents.split()))
        self.assertIn("Route bug reports to `specone-fix`.", " ".join(agents.split()))

    def test_missing_decisions(self) -> None:
        # covers: CODEX-SIMPLE-AC02
        text = self.guidance("new-spec.md")
        self.assertIn("one batch of blocking questions", text)
        self.assertIn("no safe default", text)
        self.assertIn("without asking for confirmation", text)

    def test_summary(self) -> None:
        # covers: CODEX-SIMPLE-AC03
        text = self.guidance("review-and-approval.md")
        for term in (
            "one approval summary",
            "goal",
            "exclusions",
            "defaults",
            "lane",
            "AC ID",
            "link to",
            "explicit yes",
        ):
            self.assertIn(term, text)

    def test_build(self) -> None:
        # covers: CODEX-SIMPLE-AC04
        text = self.guidance("review-and-approval.md")
        for term in (
            "recorded approval",
            "current step",
            "quick lane",
            "test-first",
            "verification",
            "check results",
            "fresh approval",
        ):
            self.assertIn(term, text)

    def test_approved_resume_dispatches_without_an_owner_handoff(self) -> None:
        # covers: CODEX-SIMPLE-AC04, NEXT-HINT-AC01
        self.assertIn(
            "Once `approved`, go straight on with **Build**",
            self.guidance("review-and-approval.md"),
        )
        self.assertIn(
            "`approved` to `verifying`, or `blocked`: run **Build**", self.guidance("reopen.md")
        )
        build = self.guidance("SKILL.md").split("## Build", 1)[1].split("## ", 1)[0]
        self.assertIn("do not offer to run it. Execute it now.", build)

        def cli(*args: str) -> dict[str, object]:
            code, data = json_out(["--root", str(self.root), *args])
            self.assertEqual(code, 0, data)
            return data

        for lane, step, target in (
            ("full", "plan", "planned"),
            ("quick", "implement", "implementing"),
        ):
            with self.subTest(lane=lane):
                spec = f"DEMO-{lane.upper()}"
                write_state(self.root, spec, lane=lane, state="spec_review")
                path = self.root / spec_rel(spec)
                path.write_text(spec_md(spec), encoding="utf-8")
                self.assertEqual(cli("next", spec)["action"], "approve")
                cli("approve", spec, "--by", "fixture-owner")
                result = cli("next", spec)
                self.assertEqual(result["spec_id"], spec)
                self.assertEqual(result["step"], step)
                self.assertEqual(result["action"], "start build")
                self.assertIsNone(result["owner_command"])
                self.assertEqual(
                    result["cli_command"], f".specone/bin/specone state set {spec} {target}"
                )
                if lane == "full":
                    path.with_name("design.md").write_text(
                        design_md(spec, ac_ids(spec, 2)), encoding="utf-8"
                    )
                cli("state", "set", spec, target)
                resume = cli("next", spec)
                self.assertEqual(resume["step"], "implement")
                self.assertIsNone(resume["owner_command"])

                path.write_text(spec_md(spec, acs=3), encoding="utf-8")
                stale = cli("next", spec)
                self.assertEqual(stale["action"], "re-approve")
                self.assertIsNone(stale["step"])

    def test_generated_instructions_keep_approval_owner_only(self) -> None:
        # covers: OWNER-INPUT-AC05, HUMAN-ONLY-AC05
        text = " ".join((self.root / "AGENTS.md").read_text(encoding="utf-8").split())
        self.assertNotIn("only after the human said yes", text)
        self.assertIn("Never run `specone approve", text)
        self.assertIn("specone findings waive", text)
        self.assertIn("specone audit waive", text)
        self.assertIn("specone owner", text)

    def test_owner_result_routes_to_the_current_step_before_repeating(self) -> None:
        # covers: NEXT-HINT-AC01, OWNER-INPUT-AC05, CODEX-SIMPLE-AC04
        for relative in ("review-and-approval.md", "../specone-fix/SKILL.md"):
            with self.subTest(skill=relative):
                text = self.guidance(relative)
                rule = text.split("Codex approval handoff", 1)[-1]
                self.assertIn("Codex approval handoff", text)
                self.assertLess(
                    rule.index("specone next <ID> --json"), rule.index("show the command again")
                )
                for token in (
                    "`start build`",
                    "`build`",
                    "`step`",
                    "`re-approve`",
                    "only for `approve`",
                ):
                    self.assertIn(token, rule)
                self.assertIn("without a resume prompt", rule)
        agents = " ".join((self.root / "AGENTS.md").read_text(encoding="utf-8").split())
        self.assertIn("specone next <ID> --json", agents)
        self.assertIn("without a resume prompt", agents)
