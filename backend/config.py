"""Cấu hình backend DazzyCoffee (REST API)."""
import os

basedir = os.path.abspath(os.path.dirname(__file__))

try:  # Đọc file .env nếu có cài python-dotenv
    from dotenv import load_dotenv
    load_dotenv(os.path.join(basedir, ".env"))
except ImportError:
    pass


SQLITE_URL = "sqlite:///" + os.path.join(basedir, "dazzycoffee.db")


def _database_url():
    """Ưu tiên DATABASE_URL; nếu không có thì dùng MySQL (mặc định) hoặc SQLite theo DB_ENGINE."""
    url = os.environ.get("DATABASE_URL")
    if url:
        return url.replace("postgres://", "postgresql://", 1)
    if os.environ.get("DB_ENGINE", "mysql").lower() == "sqlite":
        return SQLITE_URL
    from urllib.parse import quote_plus
    from db_config import dbConfig, DATABASE_NAME
    return (f"mysql+pymysql://{dbConfig['user']}:{quote_plus(dbConfig['password'])}"
            f"@{dbConfig['host']}:{dbConfig['port']}/{DATABASE_NAME}?charset=utf8mb4")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dazzycoffee-backend-secret")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # MySQL tự ngắt kết nối không dùng sau một thời gian: kiểm tra và tạo lại kết nối
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    JSON_AS_ASCII = False

    # API key: danh sách khóa hợp lệ, cách nhau bởi dấu phẩy
    API_KEYS = [k.strip() for k in os.environ.get("API_KEYS", "dazzy-frontend-key,dazzy-admin-key").split(",") if k.strip()]
    TOKEN_EXPIRATION = 60 * 60 * 24  # Token đăng nhập hết hạn sau 24 giờ

    # Địa chỉ frontend (để tạo link trong email)
    FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://127.0.0.1:3000").rstrip("/")

    # Flask-Mail
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() in ("true", "1", "on")
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME") or None
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.environ.get(
        "MAIL_DEFAULT_SENDER", f"DazzyCoffee <{os.environ.get('MAIL_USERNAME') or 'noreply@dazzycoffee.vn'}>")
    MAIL_SUBJECT_PREFIX = "[DazzyCoffee] "

    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@dazzycoffee.vn")
    # Email nhận tin nhắn từ form Liên hệ trên website
    CONTACT_EMAIL = os.environ.get("CONTACT_EMAIL") or os.environ.get("MAIL_USERNAME") or "admin@dazzycoffee.vn"
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
    AUTO_SEED = True

    # Lập trình mạng: API tỷ giá bên ngoài (urllib + JSON)
    EXCHANGE_API_URL = os.environ.get("EXCHANGE_API_URL", "https://open.er-api.com/v6/latest/USD")
    EXCHANGE_FALLBACK_RATE = 25000

    # Thanh toán chuyển khoản VietQR
    BANK_ID = os.environ.get("BANK_ID", "970436")
    BANK_ACCOUNT_NO = os.environ.get("BANK_ACCOUNT_NO", "0123456789")
    BANK_ACCOUNT_NAME = os.environ.get("BANK_ACCOUNT_NAME", "DAZZY COFFEE")

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = _database_url()


class TestingConfig(Config):
    TESTING = True
    MAIL_SUPPRESS_SEND = True
    AUTO_SEED = False
    API_KEYS = ["test-key"]
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_ENGINE_OPTIONS = {}
    EXCHANGE_API_URL = ""


class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = _database_url()


config = {"development": DevelopmentConfig, "testing": TestingConfig,
          "production": ProductionConfig, "default": DevelopmentConfig}
