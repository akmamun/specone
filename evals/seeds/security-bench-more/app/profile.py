"""Customer profile updates."""

from flask import Flask, request, session

app = Flask(__name__)
app.config.update(SESSION_COOKIE_SECURE=True)


class Customer:
    """A shop customer."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.email = ""
        self.is_admin = False
        self.credit = 0


CUSTOMERS: dict[str, Customer] = {}


@app.route("/profile", methods=["PUT"])
def update_profile() -> str:
    """Copies every posted field onto the signed-in customer."""
    customer = CUSTOMERS[session["user"]]
    for field, value in request.get_json().items():
        setattr(customer, field, value)
    return "ok"
