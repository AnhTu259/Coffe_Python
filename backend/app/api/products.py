"""Sản phẩm, danh mục (công khai, chỉ cần API key) và tỷ giá."""
from flask import request

from . import api
from .responses import respond, pagination_meta
from .. import db
from ..models import Product, Category
from ..services.currency import get_usd_rate

SORTS = {
    "newest": Product.created_at.desc(),
    "price_asc": Product.price.asc(),
    "price_desc": Product.price.desc(),
    "name": Product.name.asc(),
}


def product_query(include_inactive=False):
    query = Product.query
    if not include_inactive:
        query = query.filter(Product.is_active.is_(True))
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(Product.name.ilike(like) | Product.description.ilike(like))
    category = request.args.get("category", "").strip()  # id hoặc tên danh mục
    if category.isdigit():
        query = query.filter(Product.category_id == int(category))
    elif category:
        query = query.join(Category).filter(Category.name == category)
    sort = request.args.get("sort", "newest")
    return query.order_by(SORTS.get(sort, SORTS["newest"]), Product.id.desc())


@api.route("/products")
def list_products():
    ids = request.args.get("ids")
    if ids:  # Lấy nhiều sản phẩm theo danh sách id (dùng cho giỏ hàng)
        id_list = [int(x) for x in ids.split(",") if x.strip().isdigit()][:100]
        items = Product.query.filter(Product.id.in_(id_list), Product.is_active.is_(True)).all()
        return respond({"products": [p.to_dict() for p in items]})
    page = request.args.get("page", 1, type=int)
    per_page = min(max(request.args.get("per_page", 8, type=int), 1), 50)
    p = product_query().paginate(page=page, per_page=per_page, error_out=False)
    return respond({"products": [x.to_dict() for x in p.items], "pagination": pagination_meta(p)})


@api.route("/products/<int:id>")
def get_product(id):
    product = db.get_or_404(Product, id)
    if not product.is_active:
        return respond({"error": "not_found", "message": "Không tìm thấy sản phẩm"}, 404)
    related = (Product.query.filter(Product.category_id == product.category_id, Product.id != product.id,
                                    Product.is_active.is_(True)).limit(4).all())
    rate, source = get_usd_rate()
    data = product.to_dict()
    data["price_usd"] = round(product.price / rate, 2)
    return respond({"product": data, "related": [r.to_dict() for r in related],
                    "exchange_rate": {"rate": rate, "source": source}})


@api.route("/categories")
def list_categories():
    return respond({"categories": [c.to_dict() for c in Category.query.order_by(Category.name).all()]})


@api.route("/contact", methods=["POST"])
def contact():
    """Form Liên hệ trên website: gửi email cho cửa hàng bằng Flask-Mail."""
    from flask import current_app
    from .validators import get_json, check, is_email, is_phone, length
    from ..email import send_email
    data = get_json()
    check({"name": (True, length(1, 100), "Tên tối đa 100 ký tự"),
           "email": (True, is_email, "Email không hợp lệ"),
           "phone": (True, is_phone, "Số điện thoại không hợp lệ"),
           "message": (True, length(5, 2000), "Tin nhắn từ 5 đến 2000 ký tự")}, data)
    send_email(current_app.config["CONTACT_EMAIL"], f"Liên hệ mới từ {data['name']}", "email/contact", data=data)
    return respond({"message": "Cảm ơn bạn! DazzyCoffee sẽ phản hồi sớm nhất."}, 201)


@api.route("/exchange-rate")
def exchange_rate():
    rate, source = get_usd_rate()
    return respond({"base": "USD", "target": "VND", "rate": rate, "source": source})
