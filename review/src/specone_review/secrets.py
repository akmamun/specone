"""Secret file names and secret values kept out of model requests (REVIEW-HARDEN-AC08).

This mirrors the CLI's secret list, its name, path and folder rules and its
masking rules in `plugin/cli/src/specone/secrets.py`, because the Action
never imports the CLI (REVIEW-HARDEN-AC01); `review/tests/test_review_secrets.py`
keeps both equal. The adding `[secrets] files` entries of the base and the
head config both apply (their union); a `!` entry never does, so a pull
request can neither drop an entry nor allow a secret file (SECRET-LIST-AC07).
Standard library only. Always import it as `specone_review.secrets`.
"""

from __future__ import annotations

import fnmatch
import os
import re
import tomllib
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

DENYLIST: tuple[str, ...] = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "id_ed25519*",
    "credentials*",
    ".npmrc",
    ".netrc",
    ".pypirc",
    ".yarnrc.yml",
    ".git-credentials",
    "pip.conf",
    "pip.ini",
    "*.tfvars",
    "*.tfstate",
    ".pgpass",
    ".dockercfg",
    ".docker/config.json",
    ".kube/config",
    "*.jks",
    "*.keystore",
    ".ssh/",
    ".aws/",
    "secrets/",
    # SECRET-LIST-MORE-AC01: token files the GitHub templates and tools' docs name.
    "*.tfvars.json",
    "*.tfstate.*",
    ".terraformrc",
    "terraform.rc",
    "postgresql/pgpass.conf",
    ".yarnrc",
    ".s3cfg",
    # SECURITY-HARDEN-AC03: more key and token files.
    "id_ecdsa*",
    "id_dsa*",
    "*.ppk",
    "*.p8",
    "_netrc",
    ".envrc",
    ".vault-token",
    "gh/hosts.yml",
    "github cli/hosts.yml",
    ".gnupg/",
    ".azure/",
    # SECRET-MASK-AC03: env files by any name, and cloud and tool token files.
    "*.env",
    ".dev.vars",
    "local.settings.json",
    "application_default_credentials.json",
    ".credentials.json",
    ".codex/auth.json",
    "composer/auth.json",
    ".composer/auth.json",
    # GUARD-GAPS-THREE-AC05: cloud service account key files.
    "service-account*.json",
    "*-service-account*.json",
)
"""The CLI's built-in list, in the same order (SECRET-LIST-AC07)."""

ENV_EXAMPLES: tuple[str, ...] = (".env.example", ".env.sample", ".env.template")
"""Example env files the built-in `.env.*` pattern skips (SECRET-LIST-AC02)."""

CONFIG_FILE = ".specone/config.toml"
MAX_CONFIG_BYTES = 1_000_000
PROTECTED_NAMES = ("spec.md", "design.md", "state.json", "review.sarif")
MAX_PATTERN_CHARS = 256  # longer entries are a config error in the CLI (review F12)

SECRET_VALUE_RE = re.compile(
    "|".join(
        (
            # Stops at the next BEGIN line, so it stays linear (SECRET-MASK).
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----(?:(?!-----BEGIN ).)*?"
            r"-----END [A-Z0-9 ]*-----",
            r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA|ANPA)[0-9A-Z]{16}\b",  # AWS access key IDs
            r"\bgh[pousr]_[A-Za-z0-9]{30,}\b",  # GitHub tokens
            r"\bgithub_pat_[A-Za-z0-9_]{20,}\b",
            r"\bglpat-[A-Za-z0-9_-]{20,}\b",  # GitLab
            r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b",  # Slack
            r"\bAIza[0-9A-Za-z_-]{35}\b",  # Google API keys
            r"\b[sr]k_(?:live|test)_[0-9A-Za-z]{16,}\b",  # Stripe
            r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}\b",  # Anthropic / OpenAI
            r"\bnpm_[A-Za-z0-9]{36}\b",
            r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",  # JWT
        )
    ),
    re.DOTALL,
)

# A quoted value of 8+ characters assigned to a name whose name has key,
# secret, token or password in it; the name stays, the value becomes `***`.
# The separator may start with the name's closing quote: `"api_key": "..."`.
SECRET_ASSIGN_RE = re.compile(
    r"""(?<![\w.-])([\w.-]{1,128})(["']?\s*[:=]\s*)(["'])[^"'\r\n]{8,}\3"""
)
# The same with a value that holds the other quote or an escaped one. It runs last,
# so it never hides the start of a value that an older pattern masks. This and the
# AUDIT-FIXES-AC04 patterns below ask for a secret name themselves, in a bounded
# look ahead, so a harmless name never takes a secret assignment inside its value.
_NAME = r"(?<![\w.-])(?=[\w.-]{0,128}?(?i:key|secret|token|password))[\w.-]{1,128}"
SECRET_ASSIGN_WIDE_RE = re.compile(
    rf"""({_NAME})(["']?\s*[:=]\s*)(["'])"""
    r"""(?:(?:\\.|(?!\3)[^\\\r\n]){8,}|(?:(?!\3)[^\r\n]){8,})\3"""
)
_SECRET_NAME_RE = re.compile(r"(?i)key|secret|token|password")
# An unquoted value of 8+ characters up to the next whitespace.
SECRET_UNQUOTED_RE = re.compile(r"""(?<![\w.-])([\w.-]{1,128})(\s*[:=][ \t]*)([^\s"'*]\S{7,})""")
# A `Bearer` token (the CLI's rule, SECRETS-HARDEN-TWO-AC02).
BEARER_RE = re.compile(r"(?i)\b(bearer[ \t]+)[A-Za-z0-9._~+/-]{16,}=*")


# SECRET-MASK-AC01: more value forms, each with a bounded name and no nested
# repeats, so masking stays linear on long text.
# A BEGIN line the full-block pattern left has no end line: it stays, the rest goes.
PRIVATE_KEY_OPEN_RE = re.compile(
    r"(-----BEGIN [A-Z0-9 ]{0,64}PRIVATE KEY(?: BLOCK)?-----)(\r?\n)?[\s\S]+"
)
# `Authorization: Bearer <v>` or `Basic <v>`, any case, the name maybe quoted.
AUTH_HEADER_RE = re.compile(
    r"""(?i)(\bauthorization["']?[ \t]*[:=][ \t]*["']?(?:bearer|basic)[ \t]+)[^\s"']{8,}"""
)
# A password in a URL, any length, up to the last `@` before the host:
# `scheme://user:<v>@host`.
URL_PASSWORD_RE = re.compile(
    r"(?i)(\b[a-z][a-z0-9+.-]{0,31}://[^\s:/@]{0,256}:)[^\s/]{1,1024}?"
    r"(?=@[^\s@/]{0,256}(?:[/\s?#]|$))"
)
# A quoted name: `"password": "<v>"`, `'api_key': '<v>'`, `'password' => '<v>'`
# or `["API_KEY"] = "<v>"` (AUDIT-FIXES-AC04); the value may hold the other
# quote or an escaped quote.
SECRET_QUOTED_KEY_RE = re.compile(
    rf"""(["'])({_NAME})\1([ \t]*(?:=>|[:=]|\][ \t]*=)[ \t]*)"""
    r"""(["'])(?:\\.|(?!\4)[^\\\r\n]){8,}\4"""
)
# AUDIT-FIXES-AC04: code assignments on one line, `head` before the value and `q`
# its quote. A type is one word, one bracket part, `?` and ` | None`, all bounded.
_TYPE = (
    r"""&?[\w.]{1,128}(?:\[[^"'\r\n]{0,64}\]|<[^"'\r\n]{0,64}>)?\??"""
    r"(?: \| (?:None|null|undefined))?"
)
_VALUE = r"""(?P<q>["'])(?:\\.|(?!(?P=q))[^\\\r\n]){8,}(?P=q)"""
# `password: str = "<v>"`, `password := "<v>"`, `var password string = "<v>"`.
SECRET_TYPED_RE = re.compile(
    rf"(?P<head>(?:\bvar[ \t]+{_NAME}[ \t]+{_TYPE}|{_NAME}[ \t]*:(?:[ \t]*{_TYPE})?)[ \t]*=[ \t]*)"
    rf"{_VALUE}"
)
# `getenv("API_KEY", "<v>")`, `environ.setdefault(...)`, or a secret name given either call.
SECRET_DEFAULT_RE = re.compile(
    rf"""(?P<head>(?:{_NAME}[ \t]*(?::(?:[ \t]*{_TYPE})?[ \t]*)?=[ \t]*(?:os\.)?"""
    r"""(?:getenv|environ\.setdefault)\([ \t]*["'][\w.-]{1,128}|"""
    rf"""\b(?:getenv|environ\.setdefault)\([ \t]*["']{_NAME})["'][ \t]*,[ \t]*){_VALUE}"""
)
# JSON with its quotes escaped once: `{\"password\": \"<v>\"}`.
SECRET_ESCAPED_RE = re.compile(
    rf"""(?P<head>(?P<q>\\["']){_NAME}(?P=q)[ \t]*:[ \t]*)"""
    r"(?P=q)(?:(?!(?P=q))[^\r\n]){8,}(?P=q)"
)
_MASK_CODE = r"\g<head>\g<q>***\g<q>"
# Every quoted form above but escaped JSON, and these: a default in
# `os.environ.get("API_KEY", "<v>")`, Go's `const password string = "<v>"` and a type
# such as `str|None`. The value is only looked at, so a match can start inside the
# value before it.
_ANY_TYPE = _TYPE.replace(r" \| ", r" ?\| ?")
_CALL = r"(?:getenv|environ\.(?:get|setdefault))\([ \t]*"
SECRET_ANY_RE = re.compile(
    rf"""(?:(?:{_NAME}[ \t]*(?::(?:[ \t]*{_ANY_TYPE})?[ \t]*)?=[ \t]*(?:os\.)?{_CALL}"""
    rf"""["'][\w.-]{{1,128}}|\b{_CALL}["']{_NAME})["'][ \t]*,[ \t]*"""
    rf"""|(?:\b(?:var|const)[ \t]+{_NAME}[ \t]+{_ANY_TYPE}|{_NAME}[ \t]*:(?:[ \t]*{_ANY_TYPE})?)"""
    rf"""[ \t]*=[ \t]*|(?P<k>["']){_NAME}(?P=k)[ \t]*(?:=>|\][ \t]*=)[ \t]*"""
    rf"""|{_NAME}["']?\s*[:=]\s*)"""
    r"""(?=(?P<q>["'])(?P<value>(?:\\.|(?!(?P=q))[^\\\r\n]){8,})(?P=q))"""
)
# An XML element: `<password><v></password>`.
SECRET_XML_RE = re.compile(r"<([\w.-]{1,128})>[^<\r\n]{8,}</\1>")
# Environment variables whose values are never masked, whatever their names.
ENV_NOT_MASKED = frozenset({"PWD", "OLDPWD"})
MIN_SECRET_CHARS = 8


def _mask_assign(match: re.Match[str]) -> str:
    """Masks one assignment's value when its name looks secret (CLI-FINDINGS-AC04)."""
    name, sep, quote = match.group(1), match.group(2), match.group(3)
    if not _SECRET_NAME_RE.search(name):
        return match.group(0)
    return f"{name}{sep}{quote}***{quote}"


def _mask_unquoted(match: re.Match[str]) -> str:
    """Masks one unquoted assignment's value when its name looks secret (AC04)."""
    name, sep = match.group(1), match.group(2)
    if not _SECRET_NAME_RE.search(name):
        return match.group(0)
    return f"{name}{sep}***"


def _mask_xml(match: re.Match[str]) -> str:
    """Masks one XML element's text when its name looks secret (SECRET-MASK-AC01)."""
    name = match.group(1)
    if not _SECRET_NAME_RE.search(name):
        return match.group(0)
    return f"<{name}>***</{name}>"


def _mask_open_key(match: re.Match[str]) -> str:
    """Keeps a BEGIN line with no end line and masks the rest (SECRET-MASK-AC01)."""
    return f"{match.group(1)}{match.group(2) or ''}***"


def _secret_env_values() -> list[str]:
    """The values of secret-named environment variables, longest first (SECRET-MASK-AC01)."""
    values = {
        value
        for name, value in os.environ.items()
        if name not in ENV_NOT_MASKED
        and len(value) >= MIN_SECRET_CHARS
        and _SECRET_NAME_RE.search(name)
    }
    return sorted(values, key=len, reverse=True)


_Span = tuple[int, int]


def _shown(text: str, masks: list[_Span]) -> str:
    """`text` with each masked span as `***`."""
    out: list[str] = []
    end = 0
    for start, stop in masks:
        out += [text[end:start], "***"]
        end = stop
    return "".join([*out, text[end:]])


def _merged(spans: list[_Span]) -> list[_Span]:
    """Spans in order, with overlapping ones joined."""
    out: list[_Span] = []
    for start, stop in sorted(spans):
        if out and start < out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], stop))
        else:
            out.append((start, stop))
    return out


def _in_text(spans: list[_Span], masks: list[_Span]) -> list[_Span]:
    """Spans of `_shown(text, masks)` as spans of `text`; one that cuts a `***` takes it whole."""
    at: list[int] = []  # where each `***` starts in the shown text
    cut = 0
    for start, stop in masks:
        at.append(start - cut)
        cut += stop - start - 3

    def place(pos: int, before: int, side: int) -> int:
        """`pos` in `text`; inside the `***` before it, that mask's start (0) or end (1)."""
        if before < 0:
            return pos
        past = pos - at[before] - 3
        return masks[before][side] if past < 0 else masks[before][1] + past

    return [
        (place(a, bisect_right(at, a) - 1, 0), place(b, bisect_left(at, b) - 1, 1))
        for a, b in spans
    ]


def _any_values(text: str) -> list[_Span]:
    """Every quoted value given to a secret name, found in the text as it is (AC04).

    A pass can take a quote or a name that the next value needs (review F4, F9): in
    `log("token:", user, password="<v>")` the quote after `token:` reads as the start
    of a value. Here no value hides the next one.
    """
    spans = [match.span("value") for match in SECRET_ANY_RE.finditer(text)]
    for match in SECRET_ESCAPED_RE.finditer(text):
        spans.append((match.end("head") + 2, match.end() - 2))
    return spans


# The mask passes after the environment values, in the CLI's order (SECRET-MASK-AC01).
_MASK_PASSES: tuple[tuple[re.Pattern[str], Callable[[re.Match[str]], str] | str], ...] = (
    (SECRET_VALUE_RE, "***"),
    (PRIVATE_KEY_OPEN_RE, _mask_open_key),
    (AUTH_HEADER_RE, r"\1***"),
    (BEARER_RE, r"\1***"),
    (URL_PASSWORD_RE, r"\1***"),
    (SECRET_QUOTED_KEY_RE, r"\1\2\1\3\4***\4"),
    (SECRET_XML_RE, _mask_xml),
    (SECRET_ASSIGN_RE, _mask_assign),
    (SECRET_TYPED_RE, _MASK_CODE),
    (SECRET_DEFAULT_RE, _MASK_CODE),
    (SECRET_ESCAPED_RE, _MASK_CODE),
    (SECRET_UNQUOTED_RE, _mask_unquoted),
    (SECRET_ASSIGN_WIDE_RE, r"\1\2\3***\3"),
)


def has_open_key(text: str) -> bool:
    """Whether masking cuts `text` at a private key line with no end line (MINOR-CLEANUP-AC04)."""
    return PRIVATE_KEY_OPEN_RE.search(SECRET_VALUE_RE.sub("***", text)) is not None


def mask_secret_values(text: str) -> str:
    """Replaces secret values with `***`, with the CLI's rules (SECRET-MASK-AC01).

    Args:
        text: The text that goes into a request.

    Returns:
        The text with every private key block (a BEGIN line with no end line
        masks the rest), known key or token format, secret-named environment
        value, Authorization value, URL password and secret-named value
        (assigned, quoted key or XML element) replaced by `***`.
    """
    masked = text
    for value in _secret_env_values():
        masked = masked.replace(value, "***")
    # Every mask is a span of `text`, so the last step only adds to them: nothing a
    # pass masked gets readable again.
    text, masks = masked, list[_Span]()
    for pattern, replace in _MASK_PASSES:
        spans: list[_Span] = []
        for match in pattern.finditer(masked):
            new = match.expand(replace) if isinstance(replace, str) else replace(match)
            if new != match[0]:
                head = new.rindex("***")
                spans.append((match.start() + head, match.end() - (len(new) - head - 3)))
        if spans:
            masks = _merged(masks + _in_text(spans, masks))
            masked = _shown(text, masks)
    return _shown(text, _merged(masks + _any_values(text)))


@dataclass(frozen=True)
class _Entry:
    """One adding `[secrets] files` entry, as a pattern over lower-case text."""

    steps: tuple[tuple[str, str], ...]
    folder: bool
    anchored: bool


_ENTRIES: list[_Entry] = []
_SPECS_DIR: list[str] = ["specs/features"]


def _glob(pattern: str) -> tuple[tuple[str, str], ...]:
    """Turns a gitignore glob into steps for `_glob_ends` (`*`, `?`, `[...]`, `**`).

    Raises:
        re.error: A `[...]` class that is not valid.
    """
    steps: list[tuple[str, str]] = []
    index, size = 0, len(pattern)
    while index < size:
        if pattern.startswith("**/", index):
            steps.append(("dirs", ""))  # (?:[^/]*/)*: any text ending in `/`, or none
            index += 3
            continue
        if pattern.startswith("/**", index) and index + 3 == size:
            steps.append(("tail", ""))  # (?:/.*)?
            index += 3
            continue
        if pattern.startswith("**", index):
            steps.append(("all", ""))
            index += 2
            continue
        char = pattern[index]
        if char == "*":
            steps.append(("star", ""))
        elif char == "?":
            steps.append(("one", ""))
        elif char == "[":
            end = index + 1
            if end < size and pattern[end] in "!^":
                end += 1
            if end < size and pattern[end] == "]":
                end += 1
            end = pattern.find("]", end)
            if end < 0:
                steps.append(("char", char))
            else:
                inner = pattern[index + 1 : end]
                if inner[:1] in ("!", "^"):
                    inner = "^" + inner[1:]
                steps.append(("set", re.compile("[" + inner.replace("\\", "\\\\") + "]").pattern))
                index = end + 1
                continue
        elif char == "\\" and index + 1 < size:
            steps.append(("char", pattern[index + 1]))
            index += 2
            continue
        else:
            steps.append(("char", char))
        index += 1
    return tuple(steps)


def _glob_ends(steps: tuple[tuple[str, str], ...], text: str) -> list[int]:
    """The lengths of the prefixes of `text` that the steps match, ending at `/` or the end.

    A set-of-states walk, so the time is linear in the text times the steps,
    never exponential like a backtracking regular expression (review F12).
    State `2 * p` is at step `p`; `2 * p + 1` is inside a `**` step.
    """
    last = len(steps)
    head = 0
    while head < last and steps[head][0] == "char":
        head += 1
    if not text.startswith("".join(value for _kind, value in steps[:head])):
        return []

    def close(states: set[int]) -> set[int]:
        todo = list(states)
        while todo:
            state = todo.pop()
            step = state // 2
            if step < last and (
                (state % 2 == 0 and steps[step][0] in ("star", "all", "dirs", "tail"))
                or (state % 2 == 1 and steps[step][0] == "tail")
            ):
                ahead = 2 * (step + 1)
                if ahead not in states:
                    states.add(ahead)
                    todo.append(ahead)
        return states

    states = close({0})
    ends = [0] if not text and 2 * last in states else []
    for index, char in enumerate(text):
        moved: set[int] = set()
        for state in states:
            step = state // 2
            if step == last:
                continue
            kind, value = steps[step]
            inside = state % 2 == 1
            if (
                (kind == "char" and char == value)
                or (kind == "one" and char != "/")
                or (kind == "set" and re.fullmatch(value, char))
            ):
                moved.add(2 * (step + 1))
            elif (kind == "star" and char != "/") or kind == "all":
                moved.add(state)
            elif kind == "dirs":
                moved.add(2 * step + 1)
                if char == "/":
                    moved.add(2 * (step + 1))
            elif kind == "tail" and (inside or char == "/"):
                moved.add(2 * step + 1)
        states = close(moved)
        if not states:
            break
        at = index + 1
        if 2 * last in states and (at == len(text) or text[at] == "/"):
            ends.append(at)
    return ends


def _glob_match(steps: tuple[tuple[str, str], ...], text: str) -> bool:
    """Whether the steps match all of `text` (linear time, review F12).

    The plain text after the last wildcard (and, in `_glob_ends`, before
    the first) is checked first, so most names are decided without the walk.
    """
    wild = [index for index, (kind, _value) in enumerate(steps) if kind != "char"]
    if not wild:
        return text == "".join(value for _kind, value in steps)
    if not text.endswith("".join(value for _kind, value in steps[wild[-1] + 1 :])):
        return False
    ends = _glob_ends(steps, text)
    return bool(ends) and ends[-1] == len(text)


def _entry(item: object) -> _Entry | None:
    """An adding entry, or None for a `!` entry or a bad one."""
    if (
        not isinstance(item, str)
        or not item.strip()
        or item.startswith("!")
        or not item.strip("/")
        or any(char in item for char in "\n\r\0")
        or len(item) > MAX_PATTERN_CHARS
    ):
        return None
    folder = item.endswith("/")
    body = item[:-1] if folder else item
    anchored = "/" in body
    try:
        # One leading `/` anchors the entry, as in the CLI (REVIEW-HARDEN-AC08).
        steps = _glob((body[1:] if body.startswith("/") else body).lower())
    except re.error:
        return None
    return _Entry(steps, folder, anchored)


def config_entries(root: Path) -> list[str]:
    """The adding `[secrets] files` entries of `<root>/.specone/config.toml`.

    Pull request content: read only as a regular file (no link) of at most
    1 MB that is valid UTF-8 TOML; otherwise none. `!` entries are left out.
    """
    folder = root / ".specone"
    path = root / CONFIG_FILE
    try:
        if folder.is_symlink() or path.is_symlink() or not path.is_file():
            return []
        if path.stat().st_size > MAX_CONFIG_BYTES:
            return []
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return []
    table = config.get("secrets")
    files = table.get("files") if isinstance(table, dict) else None
    if not isinstance(files, list):
        return []
    # Every valid adding entry applies, as in the CLI (a long list only warns there).
    return [i for i in files if isinstance(i, str) and _entry(i)]


def use_entries(entries: Iterable[str], specs_dir: str = "specs/features") -> None:
    """Sets the adding entries this run applies: the base and head entries together.

    Args:
        entries: The adding entries.
        specs_dir: The specs folder, whose spec files no entry hides.
    """
    _ENTRIES[:] = [e for e in (_entry(item) for item in dict.fromkeys(entries)) if e]
    _SPECS_DIR[:] = [specs_dir.strip("/").lower() or "specs/features"]


def head_only_hidden(
    base: Sequence[str], head: Sequence[str], paths: Iterable[str | tuple[str, str | None]]
) -> dict[str, list[str]]:
    """Returns each head-only adding entry that alone hides changed files (SECRET-LIST-AC07).

    A file counts when neither the built-in list nor a base entry hides it,
    so the pull request's own config is what keeps it from the model. A
    renamed file is hidden by its new or its old path, as the prompt hides
    its hunks, so both are checked.

    Args:
        base: The base config's adding entries.
        head: The head config's adding entries.
        paths: The changed files, root-relative: a path, or `(path, old_path)`.

    Returns:
        Entry to the sorted files (new paths) it hides; entries that hide none are left out.
    """
    kept = set(base)
    base_entries = [e for e in (_entry(item) for item in kept) if e]

    def low(path: str) -> list[str]:
        return [x.lower() for x in path.replace("\\", "/").split("/") if x not in ("", ".")]

    def hidden_by_base(low: list[str]) -> bool:
        return _built_in(low) or _specone_file(low) or any(_entry_hit(e, low) for e in base_entries)

    lows: dict[str, list[list[str]]] = {}
    for item in paths:
        path, old = (item, None) if isinstance(item, str) else item
        names = [n for n in (low(path), low(old) if old else []) if n]
        if names and not any(hidden_by_base(n) for n in names):
            lows[path] = names
    hidden: dict[str, list[str]] = {}
    for item in dict.fromkeys(head):
        entry = None if item in kept else _entry(item)
        if entry is not None:
            files = sorted(p for p, ns in lows.items() if any(_entry_hit(entry, n) for n in ns))
            if files:
                hidden[item] = files
    return hidden


def _built_in(low: list[str]) -> bool:
    """Whether the built-in list matches a lower-case path (name, path and folder rules)."""
    name, folders = low[-1], low[:-1]
    for pattern in DENYLIST:
        if pattern.endswith("/"):
            if pattern[:-1] in folders:
                return True
        elif "/" in pattern:
            pieces = pattern.split("/")
            if low[-len(pieces) :] == pieces:
                return True
        elif fnmatch.fnmatchcase(name, pattern) and not (
            pattern == ".env.*" and name in ENV_EXAMPLES
        ):
            return True
    return False


def _entry_hit(entry: _Entry, low: list[str]) -> bool:
    """Whether an adding entry matches a lower-case root-relative path (gitignore rules)."""
    if entry.anchored:
        joined = "/".join(low)
        ends = _glob_ends(entry.steps, joined)
        return any(end < len(joined) or not entry.folder for end in ends if end)
    names = low[:-1] if entry.folder else low
    return any(_glob_match(entry.steps, name) for name in names)


def _specone_file(low: list[str]) -> bool:
    """Whether a path is one of specone's own files, which entries never hide."""
    folder = _SPECS_DIR[0].split("/")
    return low[0] == ".specone" or (
        low[-1] in PROTECTED_NAMES and low[: len(folder)] == folder and len(low) > len(folder)
    )


def _windows_name(part: str) -> str:
    """A path part as Windows opens it: up to the first `:`, no trailing dots or spaces."""
    return part.split(":", 1)[0].rstrip(". ") or part


def is_secret(path: str) -> bool:
    """Tells whether a file is on the secret list (the CLI's rules, SECRET-LIST-AC07).

    Args:
        path: A root-relative POSIX path or a file name. Matching ignores case.

    Returns:
        True when the file must never go into a request.
    """
    low = [part.lower() for part in path.replace("\\", "/").split("/") if part not in ("", ".")]
    if not low:
        return False
    windows = [_windows_name(part) for part in low]  # a second check, never a replacement
    forms = [low] if windows == low else [low, windows]
    if any(_built_in(form) for form in forms):
        return True
    own = _specone_file(low)  # specone's own files: by the name as written
    return not own and any(_entry_hit(entry, form) for entry in _ENTRIES for form in forms)
