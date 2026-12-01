"""Xác thực API: API key cho mọi client + token đăng nhập cho người dùng."""
from functools import wraps

from flask import request, g, current_app

from . import api
from .responses import error_response, ApiError, respond
from ..models import User


@api.errorhandler(ApiError)
def handle_api_error(e):
    return error_response(e.status, e.message, e.errors)


@api.before_request
def check_api_key():
    """API key gửi qua header X-API-Key hoặc tham số ?api_key=."""
    if request.method == "OPTIONS" or request.endpoint == "api.index":
        return None
    key = request.headers.get("X-API-Key") or request.args.get("api_key")
    if not key or key not in current_app.config["API_KEYS"]:
        return error_response(401, "API key không hợp lệ hoặc bị thiếu")
    g.current_user = None
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        g.current_user = User.load_token(header.split(" ", 1)[1].strip(), "auth",
                                         current_app.config["TOKEN_EXPIRATION"])
    return None


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if g.get("current_user") is None:
            raise ApiError(401, "Bạn cần đăng nhập (token không hợp lệ hoặc đã hết hạn)")
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if not g.current_user.is_admin:
            raise ApiError(403, "Chỉ quản trị viên được phép")
        return f(*args, **kwargs)
    return wrapper


@api.route("/")
def index():
    """Danh sách endpoint (không cần API key)."""
    return respond({
        "name": "DazzyCoffee REST API",
        "auth": "Gửi header X-API-Key: <khóa>; endpoint người dùng cần thêm Authorization: Bearer <token>",
        "formats": "JSON mặc định; thêm ?format=xml hoặc header Accept: application/xml để nhận XML",
        "endpoints": [
            "POST /api/auth/register", "POST /api/auth/login", "POST /api/auth/confirm/<token>",
            "POST /api/auth/resend-confirmation", "POST /api/auth/reset-request", "POST /api/auth/reset/<token>",
            "POST /api/auth/change-password", "GET|PUT /api/users/me",
            "GET /api/products", "GET /api/products/<id>", "GET /api/categories", "GET /api/exchange-rate", "POST /api/contact",
            "POST /api/orders", "GET /api/orders", "GET /api/orders/<code>",
            "GET /api/admin/stats", "GET|POST /api/admin/products", "GET|PUT|DELETE /api/admin/products/<id>",
            "GET|POST /api/admin/categories", "PUT|DELETE /api/admin/categories/<id>",
            "GET /api/admin/orders", "GET|PUT|DELETE /api/admin/orders/<id>",
            "GET /api/admin/users", "PUT /api/admin/users/<id>/toggle-admin",
            "GET /api/admin/inventory", "POST /api/admin/inventory/import", "POST /api/admin/inventory/export",
        ],
    })
