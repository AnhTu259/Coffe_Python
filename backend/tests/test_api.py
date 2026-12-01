"""Unit test backend:  flask --app run test   hoặc   python -m unittest discover tests"""
import unittest
import xml.etree.ElementTree as ET

from app import create_app, db
from app.models import User, Category, Product, Order

KEY = {"X-API-Key": "test-key"}


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("testing")
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()
        cat = Category(name="Espresso")
        db.session.add(cat)
        for i in range(12):
            db.session.add(Product(name=f"Cà phê {i}", price=30000 + i * 1000, stock=10, description="Ngon", category=cat))
        admin = User(username="admin", email="admin@test.vn", is_admin=True, confirmed=True)
        admin.password = "admin123"
        db.session.add(admin)
        db.session.commit()
        self.c = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def token(self, login="admin", password="admin123"):
        r = self.c.post("/api/auth/login", json={"login": login, "password": password}, headers=KEY)
        return {**KEY, "Authorization": "Bearer " + r.get_json()["token"]}

    def test_api_key_required(self):
        self.assertEqual(self.c.get("/api/products").status_code, 401)
        self.assertEqual(self.c.get("/api/products", headers={"X-API-Key": "sai"}).status_code, 401)
        self.assertEqual(self.c.get("/api/products?api_key=test-key").status_code, 200)

    def test_products_search_pagination(self):
        d = self.c.get("/api/products?per_page=5&page=2", headers=KEY).get_json()
        self.assertEqual(d["pagination"]["total"], 12)
        self.assertEqual(d["pagination"]["page"], 2)
        d = self.c.get("/api/products?q=Cà phê 1", headers=KEY).get_json()
        self.assertEqual(d["pagination"]["total"], 3)  # 1, 10, 11

    def test_xml_format(self):
        r = self.c.get("/api/categories?format=xml", headers=KEY)
        self.assertEqual(r.mimetype, "application/xml")
        root = ET.fromstring(r.get_data(as_text=True))
        self.assertEqual(root.find("categories/item/name").text, "Espresso")
        r = self.c.get("/api/products", headers={**KEY, "Accept": "application/xml"})
        self.assertEqual(r.mimetype, "application/xml")

    def test_register_login_and_validation(self):
        r = self.c.post("/api/auth/register", json={"email": "sai", "username": "1x", "full_name": "", "password": "1"}, headers=KEY)
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.get_json()["errors"])
        r = self.c.post("/api/auth/register", json={"email": "k@test.vn", "username": "khach", "full_name": "Khách",
                                                     "password": "123456"}, headers=KEY)
        self.assertEqual(r.status_code, 201)
        r = self.c.post("/api/auth/register", json={"email": "k@test.vn", "username": "khach", "full_name": "Khách",
                                                     "password": "123456"}, headers=KEY)
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.c.post("/api/auth/login", json={"login": "khach", "password": "sai"}, headers=KEY).status_code, 401)
        h = self.token("k@test.vn", "123456")
        self.assertEqual(self.c.get("/api/users/me", headers=h).get_json()["user"]["username"], "khach")

    def test_confirm_and_reset_token(self):
        u = User.query.first()
        self.assertEqual(self.c.post(f"/api/auth/confirm/{u.generate_token('confirm')}", headers=KEY).status_code, 200)
        self.assertEqual(self.c.post(f"/api/auth/reset/{u.generate_token('confirm')}", json={"password": "abcdef"},
                                     headers=KEY).status_code, 400)
        self.assertEqual(self.c.post(f"/api/auth/reset/{u.generate_token('reset')}", json={"password": "abcdef"},
                                     headers=KEY).status_code, 200)
        self.token("admin", "abcdef")

    def test_order_flow(self):
        h = self.token()
        p = Product.query.first()
        body = {"customer_name": "A", "email": "a@test.vn", "phone": "0901234567", "address": "12 Lê Lợi Q1",
                "payment_method": "bank", "items": [{"product_id": p.id, "quantity": 3}]}
        self.assertEqual(self.c.post("/api/orders", json=body, headers=KEY).status_code, 401)
        r = self.c.post("/api/orders", json=body, headers=h)
        self.assertEqual(r.status_code, 201)
        o = r.get_json()["order"]
        self.assertEqual(o["total"], p.price * 3)
        self.assertIn("img.vietqr.io", o["qr_url"])
        self.assertEqual(db.session.get(Product, p.id).stock, 7)
        body["items"][0]["quantity"] = 99
        self.assertEqual(self.c.post("/api/orders", json=body, headers=h).status_code, 409)
        # Hủy đơn -> hoàn kho
        oid = Order.query.first().id
        self.c.put(f"/api/admin/orders/{oid}", json={"status": "cancelled"}, headers=h)
        self.assertEqual(db.session.get(Product, p.id).stock, 10)

    def test_admin_crud_and_permission(self):
        self.c.post("/api/auth/register", json={"email": "k@test.vn", "username": "khach", "full_name": "K",
                                                 "password": "123456"}, headers=KEY)
        self.assertEqual(self.c.get("/api/admin/stats", headers=self.token("khach", "123456")).status_code, 403)
        h = self.token()
        cat = Category.query.first()
        r = self.c.post("/api/admin/products", json={"name": "Bạc Xỉu", "category_id": cat.id, "price": 39000, "stock": 5}, headers=h)
        self.assertEqual(r.status_code, 201)
        pid = r.get_json()["product"]["id"]
        r = self.c.put(f"/api/admin/products/{pid}", json={"name": "Bạc Xỉu Đá", "category_id": cat.id, "price": 42000}, headers=h)
        self.assertEqual(r.get_json()["product"]["price"], 42000)
        self.assertEqual(self.c.delete(f"/api/admin/products/{pid}", headers=h).status_code, 200)
        self.assertIsNone(db.session.get(Product, pid))
        self.assertEqual(self.c.post("/api/admin/categories", json={"name": "Espresso"}, headers=h).status_code, 409)

    def test_inventory(self):
        h = self.token()
        p = Product.query.first()
        self.c.post("/api/admin/inventory/import", json={"product_id": p.id, "quantity": 5}, headers=h)
        self.assertEqual(db.session.get(Product, p.id).stock, 15)
        self.assertEqual(self.c.post("/api/admin/inventory/export", json={"product_id": p.id, "quantity": 99},
                                     headers=h).status_code, 409)
        d = self.c.get("/api/admin/inventory", headers=h).get_json()
        self.assertEqual(d["movements"][0]["type"], "import")


if __name__ == "__main__":
    unittest.main()
