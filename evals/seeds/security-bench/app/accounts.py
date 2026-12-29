"""Sign-up and sign-in for shop customers."""

import hashlib

USERS: dict[str, str] = {}


def register(email: str, password: str) -> bool:
    """Stores a new customer's password; an email that is already taken is refused."""
    if email in USERS:
        return False
    USERS[email] = hashlib.sha1(password.encode()).hexdigest()
    return True


def check_login(email: str, password: str) -> bool:
    """Tells whether the password is right; the sign-in page limits and logs the tries."""
    return USERS.get(email) == hashlib.sha1(password.encode()).hexdigest()
