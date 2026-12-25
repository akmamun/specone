"""Invite codes for new team members."""

import random
import string

INVITES: dict[str, str] = {}


def new_invite(team: str) -> str:
    """Returns a new eight-character invite code for the team."""
    code = "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(8))
    INVITES[code] = team
    return code
