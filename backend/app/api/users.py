"""Đăng ký, đăng nhập, xác nhận email, quên mật khẩu, hồ sơ."""
from flask import g, current_app

from . import api
from .auth import login_required
from .responses import respond, ApiError
from .validators import get_json, check, is_email, is_phone, length, USERNAME_RE
from .. import db
from ..email import send_email
from ..models import User


@api.route("/auth/register", methods=["POST"])
def register():
    data = get_json()
    check({
        "email": (True, is_email, "Email không hợp lệ"),
        "username": (True, lambda v: isinstance(v, str) and 3 <= len(v) <= 64 and bool(USERNAME_RE.match(v)),
                     "Tên đăng nhập 3–64 ký tự, gồm chữ, số, dấu chấm, gạch dưới và bắt đầu bằng chữ"),
        "full_name": (False, length(0, 100), "Họ tên tối đa 100 ký tự"),
        "password": (True, length(6, 128), "Mật khẩu tối thiểu 6 ký tự"),
    }, data)
    email = data["email"].lower().strip()
    errors = {}
    if User.query.filter_by(email=email).first():
        errors["email"] = "Email đã được sử dụng."
    if User.query.filter_by(username=data["username"]).first():
        errors["username"] = "Tên đăng nhập đã tồn tại."
    if errors:
        raise ApiError(409, "Tài khoản đã tồn tại", errors)

    user = User(email=email, username=data["username"],
                full_name=(data.get("full_name") or "").strip() or data["username"])
    user.password = data["password"]
    db.session.add(user)
    db.session.commit()
    send_email(user.email, "Xác nhận tài khoản", "email/confirm", user=user, token=user.generate_token("confirm"))
    return respond({"user": user.to_dict(), "token": user.generate_token("auth"),
                    "expires_in": current_app.config["TOKEN_EXPIRATION"]}, 201)


@api.route("/auth/login", methods=["POST"])
def login():
    data = get_json()
    check({"login": (True, None, ""), "password": (True, None, "")}, data)
    key = str(data["login"]).strip()
    user = User.query.filter((User.email == key.lower()) | (User.username == key)).first()
    if user is None or not user.verify_password(str(data["password"])):
        raise ApiError(401, "Sai email/tên đăng nhập hoặc mật khẩu.")
    return respond({"user": user.to_dict(), "token": user.generate_token("auth"),
                    "expires_in": current_app.config["TOKEN_EXPIRATION"]})


@api.route("/auth/confirm/<token>", methods=["POST"])
def confirm(token):
    user = User.load_token(token, "confirm", expiration=86400)
    if user is None:
        raise ApiError(400, "Link xác nhận không hợp lệ hoặc đã hết hạn.")
    user.confirmed = True
    db.session.commit()
    return respond({"message": "Xác nhận email thành công.", "user": user.to_dict()})


@api.route("/auth/resend-confirmation", methods=["POST"])
@login_required
def resend_confirmation():
    user = g.current_user
    if not user.confirmed:
        send_email(user.email, "Xác nhận tài khoản", "email/confirm", user=user, token=user.generate_token("confirm"))
    return respond({"message": "Đã gửi lại email xác nhận."})


@api.route("/auth/reset-request", methods=["POST"])
def reset_request():
    data = get_json()
    check({"email": (True, is_email, "Email không hợp lệ")}, data)
    user = User.query.filter_by(email=data["email"].lower().strip()).first()
    if user:
        send_email(user.email, "Đặt lại mật khẩu", "email/reset_password", user=user, token=user.generate_token("reset"))
    return respond({"message": "Nếu email tồn tại, link đặt lại mật khẩu đã được gửi."})


@api.route("/auth/reset/<token>", methods=["POST"])
def reset_password(token):
    data = get_json()
    check({"password": (True, length(6, 128), "Mật khẩu tối thiểu 6 ký tự")}, data)
    user = User.load_token(token, "reset", expiration=3600)
    if user is None:
        raise ApiError(400, "Link đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.")
    user.password = data["password"]
    db.session.commit()
    return respond({"message": "Mật khẩu đã được cập nhật."})


@api.route("/auth/change-password", methods=["POST"])
@login_required
def change_password():
    data = get_json()
    check({"old_password": (True, None, ""), "password": (True, length(6, 128), "Mật khẩu tối thiểu 6 ký tự")}, data)
    if not g.current_user.verify_password(data["old_password"]):
        raise ApiError(400, "Mật khẩu hiện tại không đúng.", {"old_password": "Mật khẩu hiện tại không đúng."})
    g.current_user.password = data["password"]
    db.session.commit()
    return respond({"message": "Đổi mật khẩu thành công."})


@api.route("/users/me", methods=["GET"])
@login_required
def me():
    return respond({"user": g.current_user.to_dict()})


@api.route("/users/me", methods=["PUT"])
@login_required
def update_me():
    data = get_json()
    check({"full_name": (True, length(1, 100), "Họ tên tối đa 100 ký tự"),
           "phone": (False, is_phone, "Số điện thoại không hợp lệ"),
           "address": (False, length(0, 255), "Địa chỉ tối đa 255 ký tự")}, data)
    u = g.current_user
    u.full_name = data["full_name"].strip()
    u.phone = (data.get("phone") or "").strip() or None
    u.address = (data.get("address") or "").strip() or None
    db.session.commit()
    return respond({"user": u.to_dict()})
