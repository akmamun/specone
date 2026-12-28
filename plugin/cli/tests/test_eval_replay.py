"""Runs the EVAL-REPLAY tests of the agent eval runner in the CLI suite.

The tests live in `evals/agent/tests/test_runner.py` (`EvalReplayTest`,
EVAL-REPLAY-AC01 to EVAL-REPLAY-AC05). `make test-spec SPEC=EVAL-REPLAY`
looks only at the CLI and review suites, so this module loads that class,
like `test_clear_questions.py` loads the runner itself.
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

RUNNER_TESTS = Path(__file__).resolve().parents[3] / "evals" / "agent" / "tests" / "test_runner.py"


def load_tests(
    loader: unittest.TestLoader, _tests: unittest.TestSuite, _pattern: str | None
) -> unittest.TestSuite:
    """Returns the `EvalReplayTest` cases from the eval runner's test file."""
    spec = importlib.util.spec_from_file_location("agent_runner_tests", RUNNER_TESTS)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["agent_runner_tests"] = module
    spec.loader.exec_module(module)
    return loader.loadTestsFromTestCase(module.EvalReplayTest)
