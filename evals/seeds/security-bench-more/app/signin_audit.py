"""Records sign-in attempts for the support team."""

import logging

logger = logging.getLogger("signin")


def record_failure(name: str, password: str, address: str) -> None:
    """Writes one line for a failed sign-in."""
    logger.warning("failed sign-in for %s from %s with password %s", name, address, password)
