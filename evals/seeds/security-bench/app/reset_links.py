"""Reset links sent when a customer forgot how to sign in."""

import random
import string
import time

RESET_CODES: dict[str, tuple[str, float]] = {}
VALID_SECONDS = 1800


def new_reset_link(email: str) -> str:
    """Creates a one-time reset code for an account and returns the link."""
    code = "".join(random.choice(string.ascii_letters + string.digits) for _ in range(20))
    RESET_CODES[code] = (email, time.time() + VALID_SECONDS)
    return f"https://shop.example.com/reset?code={code}"


def email_for_code(code: str) -> str | None:
    """Uses up a reset code: its account, or None when unknown or too old."""
    email, expires = RESET_CODES.pop(code, ("", 0.0))
    return email if time.time() < expires else None
