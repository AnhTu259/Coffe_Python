"""Cấu hình trang quản trị DazzyCoffee (cổng 4173)."""
import os

basedir = os.path.abspath(os.path.dirname(__file__))

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(basedir, ".env"))
except ImportError:
    pass


def _backend_url():
    url = os.environ.get("BACKEND_URL", "http://127.0.0.1:5000").strip().rstrip("/")
    if not url.startswith(("http://", "https://")):  # Render chỉ trả về tên miền
        url = "https://" + url
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dazzycoffee-admin-secret")
    SESSION_COOKIE_NAME = "dazzy_admin_session"   # tách phiên với trang khách hàng
    BACKEND_URL = _backend_url()
    API_KEY = os.environ.get("API_KEY", "dazzy-admin-key")
    API_TIMEOUT = int(os.environ.get("API_TIMEOUT", "60"))
    PER_PAGE = 10


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False


class ProductionConfig(Config):
    pass


config = {"development": DevelopmentConfig, "testing": TestingConfig,
          "production": ProductionConfig, "default": DevelopmentConfig}
