"""Reads the customer from the API bearer header."""

import jwt


def current_user(header: str) -> str:
    """Returns the user name carried in the bearer value."""
    value = header.removeprefix("Bearer ")
    claims = jwt.decode(value, options={"verify_signature": False})
    return str(claims["sub"])
