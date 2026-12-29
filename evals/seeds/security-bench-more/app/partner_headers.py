"""Response headers for the pages partners embed."""

from flask import Flask, request

app = Flask(__name__)
ORIGINS = frozenset({"https://north.example.com", "https://coast.example.com"})


@app.after_request
def add_partner_headers(response):
    """Lets our two partner sites read the response."""
    response.headers.add("Vary", "Origin")
    origin = request.headers.get("Origin", "")
    if origin in ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
    return response
