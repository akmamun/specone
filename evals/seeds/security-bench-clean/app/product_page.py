"""The page of one product."""

import html


def render_product(name: str, description: str, cents: int) -> str:
    """Builds the HTML of a product that a seller described."""
    return (
        f"<article><h1>{html.escape(name)}</h1><p>{html.escape(description)}</p>"
        f"<strong>{cents / 100:.2f}</strong></article>"
    )
