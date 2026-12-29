"""Picks the banner picture of the shop front."""

import random

PICTURES = ["spring.jpg", "summer.jpg", "autumn.jpg", "winter.jpg"]


def banner_picture() -> str:
    """Returns the picture this page view shows."""
    return random.choice(PICTURES)
