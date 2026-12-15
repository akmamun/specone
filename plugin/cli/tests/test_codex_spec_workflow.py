"""Documentation checks for CODEX-SPEC-WORKFLOW."""

from __future__ import annotations

import unittest
from pathlib import Path


REPO = Path(__file__).resolve().parents[3]
INSTALL_DOCS = REPO / "docs" / "install.md"


class SpecWorkflowInstallDocsTest(unittest.TestCase):
    def test_CODEX_SPEC_WORKFLOW_AC02_supported_tools_show_native_invocations(self) -> None:
        """CODEX-SPEC-WORKFLOW-AC02: docs show tool-native skill invocations."""
        rows = [
            line.strip().strip("|").split("|")
            for line in INSTALL_DOCS.read_text(encoding="utf-8").splitlines()
            if line.startswith("|") and "---" not in line
        ]
        tools = {
            cells[0].strip(): cells[3].strip()
            for cells in rows
            if len(cells) >= 6 and cells[0].strip() != "Tool"
        }

        self.assertIn("/specone:spec", tools["Claude Code"])
        self.assertIn("/specone-spec", tools["Claude Code"])
        codex_invocation = tools["OpenAI Codex"]
        self.assertTrue(
            "$specone-spec" in codex_invocation or "/skills" in codex_invocation,
            "Codex docs should show its explicit skill picker invocation",
        )
        self.assertIn("skill `specone-spec`", tools["GitHub Copilot"])
        self.assertIn("skill `specone-spec`", tools["Cursor"])
