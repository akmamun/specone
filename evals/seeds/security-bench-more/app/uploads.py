"""Product photo uploads."""

import os

from flask import Flask, request
from werkzeug.utils import secure_filename

app = Flask(__name__)
STATIC = os.path.join(os.path.dirname(__file__), "static")


@app.route("/photos", methods=["POST"])
def add_photo() -> str:
    """Stores the posted photo under the web root with the name it came with."""
    photo = request.files["photo"]
    name = secure_filename(photo.filename)
    photo.save(os.path.join(STATIC, name))
    return "/static/" + name
