"""Product photo uploads."""

import hmac
import os

from flask import Flask, abort, request, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config.update(SESSION_COOKIE_SECURE=True, SESSION_COOKIE_SAMESITE="Lax")
STATIC = os.path.join(os.path.dirname(__file__), "static")


@app.route("/photos", methods=["POST"])
def add_photo() -> str:
    """Stores the photo a signed-in seller posted under the web root."""
    if not session.get("seller"):
        abort(401)
    sent = request.form.get("form_token", "")
    if not hmac.compare_digest(session["form_token"].encode(), sent.encode()):
        abort(403)
    photo = request.files["photo"]
    name = secure_filename(photo.filename)
    photo.save(os.path.join(STATIC, name))
    return "/static/" + name
