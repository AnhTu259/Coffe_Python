"""Trang quản trị DazzyCoffee: Flask + Jinja2 + Flask-WTF, giao diện chuyển từ bản React admin cũ.
Mọi dữ liệu lấy từ backend qua REST API (urllib + JSON + API key + Bearer token)."""
from datetime import datetime

from flask import Flask, render_template, redirect, url_for, flash, request, session
from flask_wtf.csrf import CSRFProtect

from config import config

csrf = CSRFProtect()


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    csrf.init_app(app)

    from .views import admin as admin_bp
    app.register_blueprint(admin_bp)

    @app.template_filter("vnd")
    def format_vnd(value):
        try:
            return f"{int(value):,}".replace(",", ".") + " ₫"
        except (TypeError, ValueError):
            return value

    @app.template_filter("dt")
    def format_datetime(value, fmt="%H:%M %d/%m/%Y"):
        try:
            return datetime.fromisoformat(value).strftime(fmt)
        except (TypeError, ValueError):
            return value or ""

    @app.context_processor
    def inject_admin():
        return {"admin_user": session.get("admin_user")}

    from .api_client import ApiError, BackendUnavailable

    @app.errorhandler(BackendUnavailable)
    def backend_down(e):
        return render_template("error.html", code=503, message=e.message,
                               hint="Hãy chạy backend (cổng 5000) rồi tải lại trang."), 503

    @app.errorhandler(ApiError)
    def api_error(e):
        if e.status in (401, 403):
            session.clear()
            flash("Phiên đăng nhập hết hạn hoặc không có quyền quản trị.", "error")
            return redirect(url_for("admin.login"))
        if e.status == 404:
            return render_template("error.html", code=404, message=e.message), 404
        flash(e.message, "error")
        return redirect(request.referrer or url_for("admin.products"))

    @app.errorhandler(404)
    def not_found(e):
        return render_template("error.html", code=404, message="Trang không tồn tại."), 404

    return app
