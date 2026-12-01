"""Tạo dữ liệu mẫu: danh mục, sản phẩm, tài khoản admin."""
from flask import current_app

from . import db
from .models import Category, Product, User
from .seed_products import PRODUCTS

CATEGORY_DESCRIPTIONS = {
    "Espresso": "Cà phê pha máy đậm đà", "Cappuccino": "Espresso kết hợp sữa và bọt sữa",
    "Latte": "Cà phê sữa mềm mại", "Americano": "Espresso pha loãng", "Mocha": "Cà phê sô cô la",
    "Frappuccino": "Cà phê đá xay", "Coffee Beans": "Hạt cà phê rang xay",
}


def seed_all(verbose=True):
    log = print if verbose else (lambda *a, **k: None)
    if Product.query.count() == 0:
        categories = {}
        for p in PRODUCTS:
            name = p["category"]
            if name not in categories:
                cat = Category.query.filter_by(name=name).first() or Category(
                    name=name, description=CATEGORY_DESCRIPTIONS.get(name))
                db.session.add(cat)
                categories[name] = cat
            db.session.add(Product(name=p["name"], description=p["description"], price=p["price"],
                                   image_url=p["image_url"], stock=p["stock"], category=categories[name]))
        db.session.commit()
        log(f"Đã thêm {len(PRODUCTS)} sản phẩm mẫu.")

    email = current_app.config["ADMIN_EMAIL"]
    if User.query.filter_by(email=email).first() is None:
        admin = User(username="admin", email=email, full_name="Quản trị viên", is_admin=True, confirmed=True)
        admin.password = current_app.config["ADMIN_PASSWORD"]
        db.session.add(admin)
        db.session.commit()
        log(f"Đã tạo admin: {email}")
