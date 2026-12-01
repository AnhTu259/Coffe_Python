"""Unit test frontend (giả lập backend bằng mock):  flask --app run test"""
import unittest
from unittest.mock import patch

from app import create_app
from app.api_client import ApiError
from app.utils import Pagination

PRODUCT = {"id": 1, "name": "Espresso", "description": "Đậm vị", "price": 35000, "image_url": "",
           "stock": 5, "in_stock": True, "category": "Espresso", "category_id": 1, "price_usd": 1.4}
USER = {"id": 2, "username": "khach", "full_name": "Khách Hàng", "is_admin": False, "confirmed": True,
        "email": "k@test.vn", "phone": "", "address": "", "created_at": "2026-12-01T09:30:00"}
ORDER = {"code": "DZ0001", "customer_name": "Khách", "email": "k@test.vn", "phone": "0901234567",
         "address": "HCM", "status": "pending", "status_label": "Chờ xử lý", "payment_method": "bank",
         "payment_label": "Chuyển khoản", "is_paid": False, "total": 70000, "qr_url": "https://img.vietqr.io/x.png",
         "created_at": "2026-12-01T09:30:00",
         "items": [{"product_name": "Espresso", "quantity": 2, "price": 35000, "subtotal": 70000}]}


def fake_api(method, path, params=None, data=None, auth=True):
    if path == "/products":
        return {"products": [PRODUCT], "pagination": {"page": 1, "pages": 1, "per_page": 8, "total": 1}}
    if path == "/products/1":
        return {"product": PRODUCT, "related": [], "exchange_rate": {"rate": 25000, "source": "test"}}
    if path == "/auth/login":
        if data["password"] != "123456":
            raise ApiError(401, "Sai tên đăng nhập hoặc mật khẩu.")
        return {"token": "t", "user": USER}
    if path == "/auth/register":
        raise ApiError(409, "Tài khoản đã tồn tại", {"email": "Email đã được sử dụng."})
    if path == "/orders" and method == "POST":
        return {"order": ORDER}
    if path == "/orders":
        return {"orders": [ORDER], "pagination": {"page": 1, "pages": 1, "per_page": 10, "total": 1}}
    if path == "/orders/DZ0001":
        return {"order": ORDER}
    if path == "/users/me":
        return {"user": USER}
    if path == "/contact":
        return {"message": "Đã gửi liên hệ."}
    raise ApiError(404, "Không tìm thấy")


class FrontendTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        self.patcher = patch("app.api_client.api_request", side_effect=fake_api)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()

    def login(self):
        return self.client.post("/login", data={"username": "khach", "password": "123456"})

    def test_pagination_pages(self):
        p = Pagination({"page": 5, "pages": 10, "per_page": 8, "total": 80, "has_prev": True, "has_next": True})
        self.assertEqual(list(p.iter_pages()), [1, None, 3, 4, 5, 6, 7, None, 10])

    def test_filters(self):
        f = self.app.jinja_env.filters
        self.assertEqual(f["vnd"](35000), "35.000 VNĐ")
        self.assertEqual(f["dt"]("2026-12-01T09:30:00"), "01/12/2026 09:30")

    def test_pages_render(self):
        for url in ["/", "/products?q=esp", "/products/1", "/login", "/register", "/auth/reset"]:
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200, url)
        self.assertIn("DazzyCoffee", self.client.get("/").get_data(as_text=True))

    def test_login_and_register_errors(self):
        self.assertIn("Sai tên đăng nhập", self.client.post("/login", data={"username": "khach", "password": "x"}).get_data(as_text=True))
        r = self.client.post("/register", data={"email": "k@test.vn", "username": "khach2",
                                                "password": "Abc@1234", "confirm": "Abc@1234"})
        self.assertIn("Email đã được sử dụng", r.get_data(as_text=True))
        self.assertEqual(self.login().status_code, 302)

    def test_cart_checkout_and_orders(self):
        self.client.post("/cart/add/1")
        self.assertIn("Espresso", self.client.get("/?cart=open").get_data(as_text=True))
        self.assertEqual(self.client.get("/checkout").status_code, 302)  # chưa đăng nhập
        self.login()
        self.assertIn("THANH TOÁN", self.client.get("/checkout").get_data(as_text=True))
        r = self.client.post("/checkout", data={"customer_name": "Khách", "customer_email": "k@test.vn",
                                                "customer_phone": "0901234567", "address": "12 Lê Lợi, Q1, HCM",
                                                "payment_method": "bank"})
        self.assertEqual(r.status_code, 302)
        page = self.client.get("/orders/DZ0001").get_data(as_text=True)
        self.assertIn("vietqr", page)
        self.assertIn("DZ0001", self.client.get("/orders").get_data(as_text=True))
        self.assertIn("Khách Hàng", self.client.get("/profile").get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
