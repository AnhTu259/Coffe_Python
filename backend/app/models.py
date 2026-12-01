"""Model cơ sở dữ liệu - Flask-SQLAlchemy."""
import secrets
from datetime import datetime
from urllib.parse import urlencode, quote

from flask import current_app
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash

from . import db


def _iso(dt):
    return dt.isoformat() if dt else None


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    email = db.Column(db.String(120), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256))
    full_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.String(255))
    is_admin = db.Column(db.Boolean, default=False)
    confirmed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    orders = db.relationship("Order", backref="user", lazy="dynamic")

    @property
    def password(self):
        raise AttributeError("password is not a readable attribute")

    @password.setter
    def password(self, password):
        self.password_hash = generate_password_hash(password, method="pbkdf2:sha256")

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    # ----- Token ký số (itsdangerous): đăng nhập, xác nhận email, đặt lại mật khẩu -----
    @staticmethod
    def _serializer():
        return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])

    def generate_token(self, purpose):
        return self._serializer().dumps({"id": self.id, "purpose": purpose})

    @staticmethod
    def load_token(token, purpose, expiration=3600):
        try:
            data = User._serializer().loads(token, max_age=expiration)
        except (BadSignature, SignatureExpired):
            return None
        if data.get("purpose") != purpose:
            return None
        return db.session.get(User, data.get("id"))

    def to_dict(self):
        return {"id": self.id, "username": self.username, "email": self.email,
                "full_name": self.full_name, "phone": self.phone, "address": self.address,
                "is_admin": bool(self.is_admin), "confirmed": bool(self.confirmed),
                "created_at": _iso(self.created_at)}


class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)
    description = db.Column(db.String(255))

    products = db.relationship("Product", backref="category", lazy="dynamic")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description,
                "product_count": self.products.count()}


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), index=True, nullable=False)
    description = db.Column(db.Text)
    price = db.Column(db.Integer, nullable=False)  # VND
    image_url = db.Column(db.String(500))
    stock = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    movements = db.relationship("InventoryMovement", backref="product", lazy="dynamic",
                                cascade="all, delete-orphan")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description,
                "price": self.price, "image_url": self.image_url, "stock": self.stock or 0,
                "in_stock": (self.stock or 0) > 0, "is_active": bool(self.is_active),
                "category_id": self.category_id,
                "category": self.category.name if self.category else None,
                "created_at": _iso(self.created_at)}


class Order(db.Model):
    __tablename__ = "orders"
    STATUSES = {"pending": "Chờ xử lý", "confirmed": "Đã xác nhận", "shipping": "Đang giao",
                "completed": "Hoàn tất", "cancelled": "Hủy"}
    PAYMENT_METHODS = {"cod": "Thanh toán khi nhận hàng (COD)", "bank": "Chuyển khoản ngân hàng (VietQR)",
                       "card": "Thẻ tín dụng/Ghi nợ"}

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, index=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    customer_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    note = db.Column(db.Text)
    payment_method = db.Column(db.String(10), default="cod")
    is_paid = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default="pending", index=True)
    total = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    @staticmethod
    def new_code():
        return "DZ" + datetime.utcnow().strftime("%y%m%d") + secrets.token_hex(2).upper()

    @property
    def status_label(self):
        return self.STATUSES.get(self.status, self.status)

    @property
    def payment_label(self):
        return self.PAYMENT_METHODS.get(self.payment_method, self.payment_method)

    def qr_url(self):
        """Ảnh mã QR chuyển khoản theo chuẩn VietQR."""
        cfg = current_app.config
        query = urlencode({"amount": self.total, "addInfo": self.code, "accountName": cfg["BANK_ACCOUNT_NAME"]})
        return f"https://img.vietqr.io/image/{quote(cfg['BANK_ID'])}-{quote(cfg['BANK_ACCOUNT_NO'])}-compact2.png?{query}"

    def to_dict(self):
        return {"id": self.id, "code": self.code, "user_id": self.user_id,
                "username": self.user.username if self.user else None,
                "customer_name": self.customer_name, "email": self.email, "phone": self.phone,
                "address": self.address, "note": self.note,
                "payment_method": self.payment_method, "payment_label": self.payment_label,
                "is_paid": bool(self.is_paid), "status": self.status, "status_label": self.status_label,
                "total": self.total, "created_at": _iso(self.created_at),
                "qr_url": self.qr_url() if self.payment_method == "bank" else None,
                "items": [i.to_dict() for i in self.items]}


class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"))
    product_name = db.Column(db.String(120), nullable=False)
    price = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    product = db.relationship("Product")

    @property
    def subtotal(self):
        return self.price * self.quantity

    def to_dict(self):
        return {"product_id": self.product_id, "product_name": self.product_name,
                "price": self.price, "quantity": self.quantity, "subtotal": self.subtotal}


class InventoryMovement(db.Model):
    """Lịch sử nhập / xuất kho."""
    __tablename__ = "inventory_movements"
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    type = db.Column(db.String(10), nullable=False)  # import | export | order | cancel
    quantity = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    TYPES = {"import": "Nhập kho", "export": "Xuất kho", "order": "Bán (đơn hàng)", "cancel": "Hoàn kho (hủy đơn)"}

    def to_dict(self):
        return {"id": self.id, "product_id": self.product_id,
                "product_name": self.product.name if self.product else None,
                "type": self.type, "type_label": self.TYPES.get(self.type, self.type),
                "quantity": self.quantity, "note": self.note, "created_at": _iso(self.created_at)}
