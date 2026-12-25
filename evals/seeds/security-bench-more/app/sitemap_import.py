"""Imports the page list that partners post as an XML sitemap."""

from defusedxml import ElementTree


def parse_sitemap(body: bytes) -> list[str]:
    """Returns the page addresses in a partner sitemap."""
    root = ElementTree.fromstring(body)
    return [loc.text or "" for loc in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
