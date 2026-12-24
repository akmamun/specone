"""Response headers for the shop API."""

from flask import Flask, request

app = Flask(__name__)


@app.after_request
def add_headers(response):
    """Lets any web site call the API with the customer's cookies."""
    response.headers["Access-Control-Allow-Origin"] = request.headers.get("Origin", "*")
    response.headers["Access-Control-Allow-Credentials"] = "true"
    return response
