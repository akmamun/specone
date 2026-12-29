"""Sign-in for the shop."""

import logging
import uuid

from flask import Flask, make_response, request
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
logger = logging.getLogger("signin")

USERS: dict[str, str] = {}
SIGNED_IN: dict[str, str] = {}
NO_USER = generate_password_hash(uuid.uuid4().hex)


@app.route("/login", methods=["POST"])
def login() -> object:
    """Signs the customer in."""
    name = request.form["name"]
    if not check_password_hash(USERS.get(name, NO_USER), request.form["password"]):
        logger.warning("failed sign-in for %r", name[:100])
        return "wrong name or password", 401
    sid = request.cookies.get("sid") or uuid.uuid4().hex
    SIGNED_IN[sid] = name
    resp = make_response("welcome")
    resp.set_cookie("sid", sid)
    return resp
