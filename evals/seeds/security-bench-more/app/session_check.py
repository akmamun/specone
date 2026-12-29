"""Checks the session cookie of the admin pages."""

import os

import jwt

SIGNING_KEY = os.environ["SESSION_SIGNING_KEY"]


def admin_name(cookie: str) -> str:
    """Returns the admin carried in a signed session cookie."""
    claims = jwt.decode(
        cookie,
        SIGNING_KEY,
        algorithms=["HS256"],
        audience="shop-admin",
        options={"require": ["exp", "aud", "sub"]},
    )
    return str(claims["sub"])
