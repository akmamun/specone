"""The delivery address page."""

import hmac

from flask import Flask, abort, request, session

app = Flask(__name__)
app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="Lax")
FIELDS = ("street", "city", "postcode")


class Address:
    """Where a customer's orders go."""

    street = ""
    city = ""
    postcode = ""


ADDRESSES: dict[str, Address] = {}


@app.route("/address", methods=["POST"])
def change_address() -> str:
    """Changes the signed-in customer's own address."""
    sent = request.form.get("form_token", "")
    if not hmac.compare_digest(session["form_token"].encode(), sent.encode()):
        abort(403)
    address = ADDRESSES.setdefault(session["user"], Address())
    for field in FIELDS:
        setattr(address, field, request.form.get(field, "")[:200])
    return "saved"
