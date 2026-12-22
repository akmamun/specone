"""Secret file names and secret values kept out of model requests (REVIEW-HARDEN-AC08).

This mirrors the CLI's denylist and masking rules in
`plugin/cli/src/specone/secrets.py`, because the Action never imports the CLI
(REVIEW-HARDEN-AC01); `review/tests/test_review_secrets.py` keeps both equal.
Standard library only. Always import it as `specone_review.secrets`.
"""

from __future__ import annotations

import fnmatch
import re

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
)

SECRET_VALUE_RE = re.compile(
    "|".join(
        (
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----.*?-----END [A-Z0-9 ]*-----",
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
SECRET_ASSIGN_RE = re.compile(r"""(?<![\w.-])([\w.-]{1,128})(\s*[:=]\s*)(["'])[^"'\r\n]{8,}\3""")
_SECRET_NAME_RE = re.compile(r"(?i)key|secret|token|password")
# An unquoted value of 8+ characters up to the next whitespace.
SECRET_UNQUOTED_RE = re.compile(r"""(?<![\w.-])([\w.-]{1,128})(\s*[:=][ \t]*)([^\s"'*]\S{7,})""")


def _mask_assign(match: re.Match[str]) -> str:
    """Masks one quoted assignment's value when its name looks secret."""
    name, sep, quote = match.group(1), match.group(2), match.group(3)
    if not _SECRET_NAME_RE.search(name):
        return match.group(0)
    return f"{name}{sep}{quote}***{quote}"


def _mask_unquoted(match: re.Match[str]) -> str:
    """Masks one unquoted assignment's value when its name looks secret."""
    name, sep = match.group(1), match.group(2)
    if not _SECRET_NAME_RE.search(name):
        return match.group(0)
    return f"{name}{sep}***"


def mask_secret_values(text: str) -> str:
    """Replaces secret values with `***`, with the CLI's rules.

    Args:
        text: The text that goes into a request.

    Returns:
        The text with every private key block, known key or token format and
        secret-named assignment value replaced by `***`.
    """
    masked = SECRET_VALUE_RE.sub("***", text)
    masked = SECRET_ASSIGN_RE.sub(_mask_assign, masked)
    return SECRET_UNQUOTED_RE.sub(_mask_unquoted, masked)


def is_secret(path: str) -> bool:
    """Tells whether a file's name (the last path segment) matches the denylist.

    Args:
        path: A POSIX path or a file name. Matching ignores case.

    Returns:
        True when the file must never go into a request.
    """
    name = path.rsplit("/", 1)[-1].lower()
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in DENYLIST)
