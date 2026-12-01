"""Blueprint REST API. Mọi endpoint (trừ /api/) yêu cầu API key."""
from flask import Blueprint

api = Blueprint("api", __name__)

from . import auth, users, products, orders, admin  # noqa: E402,F401
