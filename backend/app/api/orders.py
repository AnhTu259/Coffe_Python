"""Đặt hàng và xem đơn hàng của người dùng đăng nhập."""
from flask import g, request, abort

from . import api
from .auth import login_required
from .responses import respond, ApiError, pagination_meta
from .validators import get_json, check, is_email, is_phone, length
from .. import db
from ..email import send_email
from ..models import Order, OrderItem, Product, InventoryMovement


@api.route("/orders", methods=["POST"])
@login_required
def create_order():
    data = get_json()
    check({
        "customer_name": (True, length(1, 100), "Họ tên tối đa 100 ký tự"),
        "email": (True, is_email, "Email không hợp lệ"),
        "phone": (True, is_phone, "Số điện thoại không hợp lệ"),
        "address": (True, length(5, 255), "Địa chỉ 5–255 ký tự"),
        "payment_method": (True, lambda v: v in Order.PAYMENT_METHODS, "Phương thức thanh toán không hợp lệ"),
    }, data)
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise ApiError(400, "Đơn hàng phải có ít nhất 1 sản phẩm")

    order = Order(code=Order.new_code(), user=g.current_user, customer_name=data["customer_name"].strip(),
                  email=data["email"].strip(), phone=data["phone"].strip(), address=data["address"].strip(),
                  note=(data.get("note") or "").strip() or None, payment_method=data["payment_method"])
    total = 0
    for it in items:
        try:
            pid, qty = int(it["product_id"]), int(it["quantity"])
        except (KeyError, TypeError, ValueError):
            raise ApiError(400, "Sản phẩm trong đơn không hợp lệ")
        product = db.session.get(Product, pid)
        if product is None or not product.is_active or qty < 1:
            raise ApiError(400, f"Sản phẩm #{pid} không hợp lệ")
        if qty > (product.stock or 0):
            raise ApiError(409, f"\"{product.name}\" chỉ còn {product.stock} sản phẩm")
        order.items.append(OrderItem(product=product, product_name=product.name, price=product.price, quantity=qty))
        product.stock -= qty
        db.session.add(InventoryMovement(product=product, type="order", quantity=qty, note=f"Đơn {order.code}"))
        total += product.price * qty
    order.total = total
    db.session.add(order)

    u = g.current_user  # Lưu thông tin giao hàng cho lần sau
    u.phone = u.phone or order.phone
    u.address = u.address or order.address
    db.session.commit()

    send_email(order.email, f"Xác nhận đơn hàng #{order.code}", "email/order_confirmation", order=order)
    return respond({"order": order.to_dict()}, 201)


@api.route("/orders")
@login_required
def my_orders():
    page = request.args.get("page", 1, type=int)
    p = (Order.query.filter_by(user_id=g.current_user.id).order_by(Order.created_at.desc())
         .paginate(page=page, per_page=10, error_out=False))
    return respond({"orders": [o.to_dict() for o in p.items], "pagination": pagination_meta(p)})


@api.route("/orders/<code>")
@login_required
def get_order(code):
    order = Order.query.filter_by(code=code.upper()).first_or_404()
    if order.user_id != g.current_user.id and not g.current_user.is_admin:
        abort(403)
    return respond({"order": order.to_dict()})
