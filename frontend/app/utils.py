"""Tiện ích dùng chung cho frontend."""
from functools import wraps

from flask import session, redirect, url_for, request, flash, abort


class SessionUser:
    """Người dùng hiện tại, lưu trong session sau khi đăng nhập qua API."""
    def __init__(self, data=None):
        self._data = data or {}

    @property
    def is_authenticated(self):
        return bool(self._data) and bool(session.get("token"))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        return self._data.get(name)


def current_user():
    return SessionUser(session.get("user"))


def save_login(token, user):
    session["token"] = token
    session["user"] = user


def update_user(user):
    session["user"] = user


def clear_login():
    session.pop("token", None)
    session.pop("user", None)


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user().is_authenticated:
            flash("Vui lòng đăng nhập để tiếp tục.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user().is_admin:
            abort(403)
        return f(*args, **kwargs)
    return wrapper


def apply_api_errors(form, err):
    """Hiển thị lỗi kiểm tra dữ liệu từ backend ngay dưới từng ô của form Flask-WTF."""
    shown = False
    for field, msg in (err.errors or {}).items():
        if field in form._fields:
            form[field].errors = list(form[field].errors) + [msg]
            shown = True
    if not shown:
        flash(err.message, "danger")


class Pagination:
    """Dựng đối tượng phân trang từ thông tin 'pagination' backend trả về (dùng cho macro)."""
    def __init__(self, meta):
        meta = meta or {}
        self.page = meta.get("page", 1)
        self.pages = meta.get("pages", 0)
        self.per_page = meta.get("per_page", 10)
        self.total = meta.get("total", 0)
        self.has_prev = meta.get("has_prev", False)
        self.has_next = meta.get("has_next", False)
        self.prev_num = self.page - 1 if self.has_prev else None
        self.next_num = self.page + 1 if self.has_next else None

    def iter_pages(self, left_edge=1, left_current=2, right_current=3, right_edge=1):
        last = 0
        for num in range(1, self.pages + 1):
            if (num <= left_edge or self.page - left_current - 1 < num < self.page + right_current
                    or num > self.pages - right_edge):
                if last + 1 != num:
                    yield None
                yield num
                last = num
