"""Counts what visitors search for, to plan the catalog."""

import logging

logger = logging.getLogger("search")


def record_search(term: str, hits: int) -> None:
    """Writes one line per search."""
    logger.info("search for %r gave %d products", term[:100], hits)
