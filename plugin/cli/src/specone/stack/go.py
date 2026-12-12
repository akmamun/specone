"""Go detection: version, toolchain, module and commands (spec: GO-STACK-AC01).

`go.mod` is read as text; Go itself is never run.
"""

from __future__ import annotations

from pathlib import Path

from specone.stack.apps import AppRef
from specone.stack.files import AppFiles
from specone.stack.model import (
    Commands,
    EcosystemResult,
    RuntimeValue,
    invalid_warning,
    is_exact,
)

GO_MOD = "go.mod"
GO_TEST = "go test ./..."
GO_VET = "go vet ./..."
GO_TEST_FILES = ("**/*_test.go",)


def directives(text: str) -> dict[str, tuple[str, int]]:
    """Reads the single-line `module`, `go` and `toolchain` directives.

    Args:
        text: The `go.mod` text.

    Returns:
        Directive name mapped to its value (quotes and `//` comments removed)
        and 1-based line; the first one wins.
    """
    found: dict[str, tuple[str, int]] = {}
    for number, line in enumerate(text.splitlines(), start=1):
        words = line.split("//", 1)[0].split()
        if len(words) == 2 and words[0] in ("module", "go", "toolchain"):
            found.setdefault(words[0], (words[1].strip('"`'), number))
    return found


def detect_go(root: Path, ref: AppRef, files: frozenset[str]) -> EcosystemResult:
    """Detects the Go version, toolchain, module path and commands.

    Args:
        root: The project root.
        ref: The app.
        files: The project's files.

    Returns:
        What was found; `present` is False when there is no go.mod.
    """
    app = AppFiles(root, ref.name, ref.path, files)
    if GO_MOD not in app.names:
        return EcosystemResult("go", False)
    text = app.read(GO_MOD)
    found = directives(text) if text is not None else {}
    if text is not None and "module" not in found:
        app.fail(GO_MOD, "no module line")
    candidates: tuple[RuntimeValue, ...] = ()
    if "go" in found:
        value, line = found["go"]
        candidates = (RuntimeValue("go", value, GO_MOD, line, is_exact(value)),)
    return EcosystemResult(
        ecosystem="go",
        present=True,
        candidates=candidates,
        commands=Commands(test=GO_TEST, lint=GO_VET),
        warnings=tuple(invalid_warning(ref.name, f, r) for f, r in app.invalid),
        module=found["module"][0] if "module" in found else None,
        toolchain=found["toolchain"][0] if "toolchain" in found else None,
        test_files=GO_TEST_FILES,
    )
