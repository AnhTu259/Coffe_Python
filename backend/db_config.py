"""Thông tin kết nối MySQL (giống GuiDBConfig.py trong Chương 5).

Giá trị đọc từ biến môi trường / file .env, không viết cứng mật khẩu trong code.
"""
import os

try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.abspath(os.path.dirname(__file__)), ".env"))
except ImportError:
    pass

dbConfig = {
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
    "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.environ.get("MYSQL_PORT", "3306")),
}

DATABASE_NAME = os.environ.get("MYSQL_DATABASE", "dazzycoffee")
