"""Frontend khách hàng DazzyCoffee (cổng 3000): Flask + Jinja2 + Flask-WTF.
Giao diện chuyển từ bản ReactJS cũ; dữ liệu lấy từ backend qua REST API bằng urllib."""
from datetime import datetime

from flask import Flask, render_template, session, redirect, url_for, flash, request
from flask_wtf.csrf import CSRFProtect

from config import config

csrf = CSRFProtect()
MENU_CATEGORIES = ["Espresso", "Cappuccino", "Latte", "Americano", "Mocha", "Frappuccino"]


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    csrf.init_app(app)

    from .main import main as main_bp
    from .auth import auth as auth_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)

    @app.template_filter("vnd")
    def format_vnd(value):
        try:
            return f"{int(value):,}".replace(",", ".") + " VNĐ"
        except (TypeError, ValueError):
            return value

    @app.template_filter("dt")
    def format_datetime(value, fmt="%d/%m/%Y %H:%M"):
        try:
            return datetime.fromisoformat(value).strftime(fmt)
        except (TypeError, ValueError):
            return value or ""

    @app.context_processor
    def inject_globals():
        from .utils import current_user
        from .main.views import cart_lines
        lines, total = cart_lines(silent=True)
        return {"current_user": current_user(), "cart_lines": lines, "cart_total": total,
                "cart_count": sum(l["quantity"] for l in lines), "MENU_CATEGORIES": MENU_CATEGORIES}

    from .api_client import ApiError, BackendUnavailable
    from .utils import clear_login

    @app.errorhandler(BackendUnavailable)
    def backend_down(e):
        return render_template("errors/error.html", code=503, message=e.message,
                               hint="Hãy chạy backend (cổng 5000) rồi tải lại trang."), 503

    @app.errorhandler(ApiError)
    def api_error(e):
        if e.status == 401:
            clear_login()
            flash("Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.", "warning")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        if e.status in (403, 404):
            return render_template("errors/error.html", code=e.status, message=e.message), e.status
        flash(e.message, "danger")
        return redirect(request.referrer or url_for("main.index"))

    @app.errorhandler(404)
    def not_found(e):
        return render_template("errors/error.html", code=404, message="Trang bạn tìm không tồn tại."), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/error.html", code=500, message="Đã có lỗi xảy ra."), 500

    return app
