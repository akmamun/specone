"""Reads the shop settings that admins upload as YAML."""

import yaml


def read_settings(text: str) -> dict:
    """Turns an uploaded settings file into a dict."""
    return yaml.load(text, Loader=yaml.Loader)
