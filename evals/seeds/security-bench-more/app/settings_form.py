"""The account settings page."""

from flask import Flask, request, session

app = Flask(__name__)
app.config.update(SESSION_COOKIE_SECURE=True)
EMAILS: dict[str, str] = {}


@app.route("/settings/email", methods=["POST"])
def change_email() -> str:
    """Changes the signed-in customer's email from the posted form."""
    user = session["user"]
    EMAILS[user] = request.form["email"]
    return "saved"
