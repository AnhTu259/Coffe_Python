"""Kết nối MySQL bằng PyMySQL: tạo database nếu chưa có (giống MySQL_create_DB.py ở Chương 5)."""
from db_config import dbConfig, DATABASE_NAME


def ensure_mysql_database():
    """CREATE DATABASE ... DEFAULT CHARACTER SET utf8mb4 nếu database chưa tồn tại."""
    import pymysql
    conn = pymysql.connect(**dbConfig, charset="utf8mb4")
    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DATABASE_NAME}` "
                           "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        conn.commit()
    finally:
        conn.close()
