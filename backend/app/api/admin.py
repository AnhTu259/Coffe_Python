"""API quản trị: thống kê, CRUD sản phẩm, danh mục, đơn hàng, người dùng, kho."""
from datetime import datetime, timedelta

from flask import g, request
from sqlalchemy import func

from . import api
from .auth import admin_required
from .products import product_query
from .responses import respond, ApiError, pagination_meta
from .validators import get_json, check, length, int_range
from .. import db
from ..email import send_email
from ..models import Product, Category, Order, OrderItem, User, InventoryMovement


def _page():
    return request.args.get("page", 1, type=int)


def _per_page():
    return min(max(request.args.get("per_page", 10, type=int), 1), 50)


# ==================== THỐNG KÊ ====================
@api.route("/admin/stats")
@admin_required
def admin_stats():
    since = datetime.utcnow() - timedelta(days=30)
    revenue = db.session.query(func.coalesce(func.sum(Order.total), 0)).filter(Order.status != "cancelled").scalar()
    revenue_30d = (db.session.query(func.coalesce(func.sum(Order.total), 0))
                   .filter(Order.status != "cancelled", Order.created_at >= since).scalar())
    return respond({
        "stats": {"products": Product.query.count(), "orders": Order.query.count(),
                  "pending": Order.query.filter_by(status="pending").count(), "users": User.query.count(),
                  "revenue": int(revenue), "revenue_30d": int(revenue_30d),
                  "inventory": int(db.session.query(func.coalesce(func.sum(Product.stock), 0)).scalar())},
        "recent_orders": [o.to_dict() for o in Order.query.order_by(Order.created_at.desc()).limit(5)],
        "low_stock": [p.to_dict() for p in Product.query.filter(Product.stock <= 10).order_by(Product.stock).limit(5)],
    })


# ==================== SẢN PHẨM ====================
PRODUCT_RULES = {
    "name": (True, length(1, 120), "Tên tối đa 120 ký tự"),
    "category_id": (True, int_range(1), "Chọn danh mục"),
    "price": (True, int_range(1000), "Giá tối thiểu 1.000 ₫"),
    "stock": (False, int_range(0), "Tồn kho không được âm"),
    "image_url": (False, lambda v: isinstance(v, str) and v.startswith(("http://", "https://")) and len(v) <= 500,
                  "Link ảnh phải bắt đầu bằng http:// hoặc https://"),
    "description": (False, length(0, 2000), "Mô tả tối đa 2000 ký tự"),
}


def _apply_product(product, data):
    check(PRODUCT_RULES, data)
    if db.session.get(Category, int(data["category_id"])) is None:
        raise ApiError(400, "Dữ liệu không hợp lệ", {"category_id": "Danh mục không tồn tại"})
    product.name = data["name"].strip()
    product.category_id = int(data["category_id"])
    product.price = int(data["price"])
    product.stock = int(data.get("stock") or 0)
    product.image_url = (data.get("image_url") or "").strip() or None
    product.description = data.get("description")
    product.is_active = bool(data.get("is_active", True))


@api.route("/admin/products")
@admin_required
def admin_products():
    p = product_query(include_inactive=True).paginate(page=_page(), per_page=_per_page(), error_out=False)
    return respond({"products": [x.to_dict() for x in p.items], "pagination": pagination_meta(p)})


@api.route("/admin/products", methods=["POST"])
@admin_required
def admin_create_product():
    product = Product()
    _apply_product(product, get_json())
    db.session.add(product)
    db.session.commit()
    return respond({"product": product.to_dict()}, 201)


@api.route("/admin/products/<int:id>")
@admin_required
def admin_get_product(id):
    return respond({"product": db.get_or_404(Product, id).to_dict()})


@api.route("/admin/products/<int:id>", methods=["PUT"])
@admin_required
def admin_update_product(id):
    product = db.get_or_404(Product, id)
    _apply_product(product, get_json())
    db.session.commit()
    return respond({"product": product.to_dict()})


@api.route("/admin/products/<int:id>", methods=["DELETE"])
@admin_required
def admin_delete_product(id):
    product = db.get_or_404(Product, id)
    if OrderItem.query.filter_by(product_id=id).count():
        product.is_active = False  # Đã có trong đơn hàng: chỉ ẩn để giữ lịch sử
        db.session.commit()
        return respond({"message": f"\"{product.name}\" đã có trong đơn hàng nên được ẩn thay vì xóa.", "hidden": True})
    db.session.delete(product)
    db.session.commit()
    return respond({"message": f"Đã xóa \"{product.name}\".", "hidden": False})


# ==================== DANH MỤC ====================
def _check_category(data, current=None):
    check({"name": (True, length(1, 64), "Tên tối đa 64 ký tự"),
           "description": (False, length(0, 255), "Mô tả tối đa 255 ký tự")}, data)
    existing = Category.query.filter_by(name=data["name"].strip()).first()
    if existing and (current is None or existing.id != current.id):
        raise ApiError(409, "Danh mục đã tồn tại", {"name": "Danh mục đã tồn tại."})


@api.route("/admin/categories")
@admin_required
def admin_categories():
    return respond({"categories": [c.to_dict() for c in Category.query.order_by(Category.name).all()]})


@api.route("/admin/categories", methods=["POST"])
@admin_required
def admin_create_category():
    data = get_json()
    _check_category(data)
    cat = Category(name=data["name"].strip(), description=data.get("description"))
    db.session.add(cat)
    db.session.commit()
    return respond({"category": cat.to_dict()}, 201)


@api.route("/admin/categories/<int:id>", methods=["PUT"])
@admin_required
def admin_update_category(id):
    cat = db.get_or_404(Category, id)
    data = get_json()
    _check_category(data, cat)
    cat.name, cat.description = data["name"].strip(), data.get("description")
    db.session.commit()
    return respond({"category": cat.to_dict()})


@api.route("/admin/categories/<int:id>", methods=["DELETE"])
@admin_required
def admin_delete_category(id):
    cat = db.get_or_404(Category, id)
    if cat.products.count():
        raise ApiError(409, "Không thể xóa danh mục đang có sản phẩm.")
    db.session.delete(cat)
    db.session.commit()
    return respond({"message": "Đã xóa danh mục."})


# ==================== ĐƠN HÀNG ====================
@api.route("/admin/orders")
@admin_required
def admin_orders():
    query = Order.query
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(Order.code.ilike(like) | Order.customer_name.ilike(like) |
                             Order.phone.ilike(like) | Order.email.ilike(like))
    status = request.args.get("status", "")
    if status in Order.STATUSES:
        query = query.filter_by(status=status)
    p = query.order_by(Order.created_at.desc()).paginate(page=_page(), per_page=_per_page(), error_out=False)
    return respond({"orders": [o.to_dict() for o in p.items], "pagination": pagination_meta(p),
                    "statuses": Order.STATUSES})


@api.route("/admin/orders/<int:id>")
@admin_required
def admin_get_order(id):
    return respond({"order": db.get_or_404(Order, id).to_dict(), "statuses": Order.STATUSES})


@api.route("/admin/orders/<int:id>", methods=["PUT"])
@admin_required
def admin_update_order(id):
    order = db.get_or_404(Order, id)
    data = get_json()
    check({"status": (True, lambda v: v in Order.STATUSES, "Trạng thái không hợp lệ")}, data)
    old, new = order.status, data["status"]
    if new == "cancelled" and old != "cancelled":  # Hủy đơn -> hoàn kho
        for item in order.items:
            if item.product:
                item.product.stock += item.quantity
                db.session.add(InventoryMovement(product=item.product, type="cancel", quantity=item.quantity,
                                                 note=f"Hủy đơn {order.code}"))
    elif old == "cancelled" and new != "cancelled":
        for item in order.items:
            if item.product:
                item.product.stock = max(0, item.product.stock - item.quantity)
                db.session.add(InventoryMovement(product=item.product, type="order", quantity=item.quantity,
                                                 note=f"Khôi phục đơn {order.code}"))
    order.status = new
    order.is_paid = bool(data.get("is_paid", order.is_paid))
    db.session.commit()
    if data.get("notify", True) and old != new:
        send_email(order.email, f"Cập nhật đơn hàng #{order.code}", "email/order_status", order=order)
    return respond({"order": order.to_dict()})


@api.route("/admin/orders/<int:id>", methods=["DELETE"])
@admin_required
def admin_delete_order(id):
    order = db.get_or_404(Order, id)
    db.session.delete(order)
    db.session.commit()
    return respond({"message": f"Đã xóa đơn hàng #{order.code}."})


# ==================== NGƯỜI DÙNG ====================
@api.route("/admin/users")
@admin_required
def admin_users():
    query = User.query
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q}%"
        query = query.filter(User.username.ilike(like) | User.email.ilike(like) | User.full_name.ilike(like))
    p = query.order_by(User.created_at.desc()).paginate(page=_page(), per_page=_per_page(), error_out=False)
    return respond({"users": [u.to_dict() for u in p.items], "pagination": pagination_meta(p)})


@api.route("/admin/users/<int:id>/toggle-admin", methods=["PUT"])
@admin_required
def admin_toggle_admin(id):
    user = db.get_or_404(User, id)
    if user.id == g.current_user.id:
        raise ApiError(400, "Không thể tự thay đổi quyền của chính mình.")
    user.is_admin = not user.is_admin
    db.session.commit()
    return respond({"user": user.to_dict()})


# ==================== KHO HÀNG ====================
@api.route("/admin/inventory")
@admin_required
def admin_inventory():
    query = InventoryMovement.query
    product_id = request.args.get("product", type=int)
    if product_id:
        query = query.filter_by(product_id=product_id)
    p = query.order_by(InventoryMovement.created_at.desc(), InventoryMovement.id.desc()).paginate(
        page=_page(), per_page=_per_page(), error_out=False)
    return respond({"movements": [m.to_dict() for m in p.items], "pagination": pagination_meta(p)})


def _movement(kind):
    data = get_json()
    check({"product_id": (True, int_range(1), "Chọn sản phẩm"),
           "quantity": (True, int_range(1, 100000), "Số lượng phải từ 1 trở lên"),
           "note": (False, length(0, 255), "Ghi chú tối đa 255 ký tự")}, data)
    product = db.session.get(Product, int(data["product_id"]))
    if product is None:
        raise ApiError(400, "Dữ liệu không hợp lệ", {"product_id": "Sản phẩm không tồn tại"})
    qty = int(data["quantity"])
    if kind == "export" and qty > (product.stock or 0):
        raise ApiError(409, f"Không đủ hàng để xuất (còn {product.stock}).", {"quantity": "Vượt quá tồn kho"})
    product.stock = (product.stock or 0) + (qty if kind == "import" else -qty)
    m = InventoryMovement(product=product, type=kind, quantity=qty, note=data.get("note"))
    db.session.add(m)
    db.session.commit()
    return respond({"movement": m.to_dict(), "product": product.to_dict()}, 201)


@api.route("/admin/inventory/import", methods=["POST"])
@admin_required
def admin_inventory_import():
    return _movement("import")


@api.route("/admin/inventory/export", methods=["POST"])
@admin_required
def admin_inventory_export():
    return _movement("export")
