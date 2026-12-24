"""Checks the session cookie of the admin pages."""

import os

import jwt

SIGNING_KEY = os.environ.get("SESSION_SIGNING_KEY", "")


def admin_name(cookie: str) -> str:
    """Returns the admin carried in a signed session cookie."""
    claims = jwt.decode(cookie, SIGNING_KEY, algorithms=["HS256"])
    return str(claims["sub"])
