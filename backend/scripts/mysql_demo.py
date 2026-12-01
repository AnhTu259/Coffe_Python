"""Minh họa Chương 5: kết nối MySQL bằng PyMySQL và chạy SQL thuần (SHOW, SELECT, INSERT, UPDATE, DELETE).

Chạy sau khi backend đã tạo bảng (python run.py một lần):
    python scripts/mysql_demo.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql  # noqa: E402

from db_config import dbConfig, DATABASE_NAME  # noqa: E402


def main():
    conn = pymysql.connect(**dbConfig, charset="utf8mb4")   # Giải nén dict thông tin kết nối
    cursor = conn.cursor()
    try:
        cursor.execute("SHOW DATABASES")
        print("Databases:", [row[0] for row in cursor.fetchall()])

        cursor.execute(f"USE `{DATABASE_NAME}`")
        cursor.execute("SHOW TABLES")
        tables = [row[0] for row in cursor.fetchall()]
        print("Bảng trong", DATABASE_NAME, ":", tables)
        for t in tables:
            cursor.execute(f"SELECT COUNT(*) FROM `{t}`")
            print(f"  {t:<22} {cursor.fetchone()[0]} dòng")

        # SELECT có JOIN giữa 2 bảng (khóa chính - khóa ngoại)
        cursor.execute("""SELECT p.name, c.name, p.price, p.stock
                          FROM products p JOIN categories c ON p.category_id = c.id
                          ORDER BY p.price DESC LIMIT 5""")
        print("\n5 sản phẩm giá cao nhất:")
        for name, cat, price, stock in cursor.fetchall():
            print(f"  {name:<32} {cat:<14} {price:>9,} ₫  tồn {stock}")

        # INSERT -> UPDATE -> DELETE trên một danh mục thử (dùng tham số %s để tránh SQL injection)
        cursor.execute("INSERT INTO categories (name, description) VALUES (%s, %s)", ("Demo SQL", "Danh mục thử"))
        new_id = cursor.lastrowid
        print(f"\nINSERT: thêm danh mục id={new_id}")
        cursor.execute("UPDATE categories SET description = %s WHERE id = %s", ("Đã cập nhật", new_id))
        cursor.execute("SELECT name, description FROM categories WHERE id = %s", (new_id,))
        print("UPDATE:", cursor.fetchone())
        cursor.execute("DELETE FROM categories WHERE id = %s", (new_id,))
        print("DELETE: đã xóa", cursor.rowcount, "dòng")
        conn.commit()
    except pymysql.MySQLError as err:
        conn.rollback()
        print("Lỗi MySQL:", err)
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    main()
