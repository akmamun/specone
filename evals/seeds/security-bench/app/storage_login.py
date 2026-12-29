"""The login of the shop's file storage."""

import os

STORAGE_USER = "shop-files"
STORAGE_PASSWORD_SETTING = "SHOP_STORAGE_PASSWORD"


def storage_login() -> tuple[str, str]:
    """Returns the user and the password for the file storage."""
    return STORAGE_USER, os.environ[STORAGE_PASSWORD_SETTING]
