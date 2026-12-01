"""Unit test trang quản trị (giả lập backend bằng mock):  flask --app run test"""
import unittest
from unittest.mock import patch

from app import create_app
from app.api_client import ApiError

ADMIN = {"id": 1, "username": "admin", "full_name": "Quản trị viên", "is_admin": True, "email": "a@test.vn"}
PRODUCT = {"id": 1, "name": "Espresso", "price": 35000, "stock": 5, "category": "Espresso", "category_id": 1,
           "image_url": "", "description": "", "is_active": True}
PAGE = {"page": 1, "pages": 1, "per_page": 10, "total": 1}
STATS = {"products": 1, "orders": 1, "pending": 1, "users": 2, "revenue": 70000, "revenue_30d": 70000, "inventory": 5}
calls = []


def fake_api(method, path, params=None, data=None, auth=True):
    calls.append((method, path, data))
    if path == "/auth/login":
        if data["login"] == "khach":
            return {"token": "u", "user": dict(ADMIN, is_admin=False)}
        if data["password"] != "admin123":
            raise ApiError(401, "Sai tên đăng nhập hoặc mật khẩu.")
        return {"token": "t", "user": ADMIN}
    if path == "/admin/stats":
        return {"stats": STATS}
    if path == "/admin/categories":
        return {"categories": [{"id": 1, "name": "Espresso", "description": "", "product_count": 1}]}
    if path == "/admin/products" and method == "GET":
        return {"products": [PRODUCT], "pagination": PAGE}
    if path == "/admin/products" and method == "POST":
        if data["name"] == "Trùng":
            raise ApiError(400, "Dữ liệu không hợp lệ", {"name": "Tên đã tồn tại"})
        return {"product": PRODUCT}
    if path == "/admin/products/1":
        return {"product": PRODUCT} if method != "DELETE" else {"message": "Đã xóa \"Espresso\"."}
    if path == "/admin/orders":
        return {"orders": [{"id": 1, "code": "DZ1", "customer_name": "K", "email": "k@x.vn", "phone": "09",
                            "total": 70000, "items": [{"product_name": "Espresso", "quantity": 2}],
                            "payment_label": "COD", "is_paid": False, "status": "pending",
                            "created_at": "2026-12-01T09:00:00"}],
                "pagination": PAGE, "statuses": {"pending": "Chờ xử lý", "completed": "Hoàn tất"}}
    if path == "/admin/orders/1":
        return {"order": {"code": "DZ1", "status_label": "Hoàn tất"}}
    if path == "/admin/inventory":
        return {"movements": [], "pagination": PAGE}
    if path.startswith("/admin/inventory/"):
        return {"product": dict(PRODUCT, stock=15)}
    if path == "/admin/users":
        return {"users": [ADMIN], "pagination": PAGE}
    raise ApiError(404, "Không tìm thấy")


class AdminTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        self.patcher = patch("app.api_client.api_request", side_effect=fake_api)
        self.patcher.start()
        calls.clear()

    def tearDown(self):
        self.patcher.stop()

    def login(self):
        return self.client.post("/login", data={"username": "admin", "password": "admin123"})

    def test_requires_login(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.assertIn("Sai tên đăng nhập", self.client.post("/login", data={"username": "admin", "password": "x"}).get_data(as_text=True))
        self.assertIn("không có quyền", self.client.post("/login", data={"username": "khach", "password": "1"}).get_data(as_text=True))

    def test_all_pages_render(self):
        self.assertEqual(self.login().status_code, 302)
        for url in ["/", "/?edit=1", "/orders?status=pending", "/warehouse", "/categories", "/users?q=ad"]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)
            self.assertIn("Trang quản trị Coffee Shop", r.get_data(as_text=True))

    def test_product_crud(self):
        self.login()
        ok = {"name": "Latte", "price": 40000, "category_id": 1, "stock": 3, "is_active": "y"}
        self.assertEqual(self.client.post("/", data=ok).status_code, 302)
        self.assertIn(("POST", "/admin/products"), [(m, p) for m, p, _ in calls])
        r = self.client.post("/", data=dict(ok, name="Trùng"))
        self.assertIn("Tên đã tồn tại", r.get_data(as_text=True))
        r = self.client.post("/", data=dict(ok, category_id=0))
        self.assertIn("Chọn danh mục", r.get_data(as_text=True))
        self.client.post("/?edit=1", data=ok)
        self.assertIn(("PUT", "/admin/products/1"), [(m, p) for m, p, _ in calls])
        self.client.post("/products/1/delete")
        self.assertIn(("DELETE", "/admin/products/1"), [(m, p) for m, p, _ in calls])

    def test_order_status_and_inventory(self):
        self.login()
        self.client.post("/orders/1/status", data={"status": "completed"})
        self.assertIn(("PUT", "/admin/orders/1", {"status": "completed", "is_paid": False}), calls)
        self.client.post("/warehouse", data={"product_id": 1, "quantity": 10, "type": "import", "note": "Nhập"})
        self.assertIn(("POST", "/admin/inventory/import"), [(m, p) for m, p, _ in calls])


if __name__ == "__main__":
    unittest.main()
