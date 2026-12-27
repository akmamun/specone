"""Imports product feeds that partners post as XML."""

from lxml import etree


def parse_feed(body: bytes) -> list[str]:
    """Returns the product names in a partner feed."""
    parser = etree.XMLParser(resolve_entities=True, no_network=False)
    root = etree.fromstring(body, parser)
    return [item.findtext("name") or "" for item in root.iter("product")]
