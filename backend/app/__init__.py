"""Backend DazzyCoffee: REST API viết bằng Flask (Application Factory)."""
from flask import Flask
from flask_mail import Mail
from flask_sqlalchemy import SQLAlchemy

from config import config

db = SQLAlchemy()
mail = Mail()


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)
    app.json.ensure_ascii = False  # Trả tiếng Việt có dấu trong JSON

    db.init_app(app)
    mail.init_app(app)

    from .api import api as api_blueprint
    app.register_blueprint(api_blueprint, url_prefix="/api")

    @app.template_filter("vnd")  # Dùng trong template email
    def format_vnd(value):
        try:
            return f"{int(value):,}".replace(",", ".") + " ₫"
        except (TypeError, ValueError):
            return value

    @app.route("/")
    def index():
        return {"name": "DazzyCoffee API", "version": "1.0", "docs": "/api"}

    from .api.responses import error_response

    @app.errorhandler(404)
    def not_found(e):
        return error_response(404, "Không tìm thấy tài nguyên")

    @app.errorhandler(405)
    def method_not_allowed(e):
        return error_response(405, "Phương thức không được hỗ trợ")

    @app.errorhandler(500)
    def internal_error(e):
        return error_response(500, "Lỗi máy chủ")

    if app.config.get("AUTO_SEED"):
        uri = app.config["SQLALCHEMY_DATABASE_URI"]
        try:
            if uri.startswith("mysql"):
                from .mysql_utils import ensure_mysql_database
                ensure_mysql_database()  # Tạo database MySQL nếu chưa có
            with app.app_context():
                from .seed import seed_all
                db.create_all()          # Tạo bảng
                seed_all(verbose=False)  # Dữ liệu mẫu
        except Exception as exc:
            if uri.startswith("mysql"):
                raise RuntimeError(
                    "Không kết nối được MySQL. Kiểm tra: (1) MySQL/XAMPP đang chạy, (2) MYSQL_USER, "
                    "MYSQL_PASSWORD, MYSQL_HOST, MYSQL_PORT trong file .env đúng. "
                    "Muốn chạy tạm bằng SQLite: đặt DB_ENGINE=sqlite. Lỗi gốc: " + str(exc)) from exc
            raise

    return app
