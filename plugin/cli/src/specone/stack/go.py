"""Go detection: version, toolchain, module and commands (spec: GO-STACK-AC01).

`go.mod` is read as text; Go itself is never run.
"""

from __future__ import annotations

import re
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
TOKEN_MAX = 300
TOKEN_RE = re.compile(r"[A-Za-z0-9.\-_~/+]+")


def directives(text: str) -> dict[str, tuple[str, int]]:
    """Reads the `module`, `go` and `toolchain` directives.

    Args:
        text: The `go.mod` text.

    Returns:
        Directive name mapped to its value (quotes and `//` comments removed)
        and 1-based line; the first one wins. A `module (` block gives the
        path on the next line that holds one.
    """
    found: dict[str, tuple[str, int]] = {}
    block = False
    for number, line in enumerate(text.splitlines(), start=1):
        words = line.split("//", 1)[0].split()
        if block:
            if words == [")"]:
                block = False
            elif len(words) == 1:
                found.setdefault("module", (words[0].strip('"`'), number))
            continue
        if words == ["module", "("]:
            block = True
        elif len(words) == 2 and words[0] in ("module", "go", "toolchain"):
            found.setdefault(words[0], (words[1].strip('"`'), number))
    return found


def safe_token(value: str) -> bool:
    """Tells whether a module or toolchain token can be written to stack.md.

    Args:
        value: The token.

    Returns:
        True when it uses only module-path characters and is at most 300 long.
    """
    return len(value) <= TOKEN_MAX and TOKEN_RE.fullmatch(value) is not None


def _token(app: AppFiles, found: dict[str, tuple[str, int]], name: str) -> str | None:
    """Gives a directive's value, or None when it is missing or unsafe.

    Args:
        app: The app's files; an unsafe value is recorded as invalid.
        found: The directives.
        name: `module` or `toolchain`.

    Returns:
        The value, or None.
    """
    if name not in found:
        return None
    value, line = found[name]
    if safe_token(value):
        return value
    app.fail(GO_MOD, f"{name} on line {line} has characters outside a module path or is too long")
    return None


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
    module = _token(app, found, "module")
    toolchain = _token(app, found, "toolchain")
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
        module=module,
        toolchain=toolchain,
        test_files=GO_TEST_FILES,
    )
