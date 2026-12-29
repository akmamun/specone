"""API keys for partner integrations."""

import hashlib
import secrets

KEYS: dict[str, str] = {}  # the hash of each key -> its partner


def new_key(partner: str) -> str:
    """Returns a new API key for the partner; only its hash is kept."""
    value = secrets.token_hex(32)
    KEYS[hashlib.sha256(value.encode()).hexdigest()] = partner
    return value
