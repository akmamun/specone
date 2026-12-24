"""Product photo uploads."""

import os

from flask import Flask, request

app = Flask(__name__)
STATIC = os.path.join(os.path.dirname(__file__), "static")


@app.route("/photos", methods=["POST"])
def add_photo() -> str:
    """Stores the posted photo under the web root with the name it came with."""
    photo = request.files["photo"]
    photo.save(os.path.join(STATIC, photo.filename))
    return "/static/" + photo.filename
