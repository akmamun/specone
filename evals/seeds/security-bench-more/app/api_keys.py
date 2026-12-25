"""API keys for partner integrations."""

import secrets

KEYS: dict[str, str] = {}


def new_key(partner: str) -> str:
    """Returns a new API key for the partner."""
    value = secrets.token_hex(32)
    KEYS[value] = partner
    return value
