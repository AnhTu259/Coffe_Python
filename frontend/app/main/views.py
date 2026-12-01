"""Trang khách hàng: trang chủ, sản phẩm, giỏ hàng, thanh toán, đơn hàng, hồ sơ, liên hệ."""
from flask import render_template, redirect, request, url_for, flash, session, current_app

from . import main
from ..api_client import api_get, api_post, api_put, ApiError, BackendUnavailable
from ..forms import CheckoutForm, ContactForm, ProfileForm
from ..utils import current_user, update_user, login_required, apply_api_errors, Pagination

COFFEE_TYPES = ["Arabica", "Robusta", "Liberica", "Excelsa"]


# ==================== GIỎ HÀNG (lưu trong session) ====================
def _cart():
    return session.setdefault("cart", {})


def cart_lines(silent=False):
    """Lấy thông tin sản phẩm trong giỏ từ backend: [{product, quantity, subtotal}], tổng tiền."""
    cart = session.get("cart") or {}
    if not cart:
        return [], 0
    try:
        products = {p["id"]: p for p in api_get("/products", {"ids": ",".join(cart.keys())})["products"]}
    except ApiError:
        if silent:
            return [], 0
        raise
    lines, total = [], 0
    for pid, qty in list(cart.items()):
        p = products.get(int(pid))
        if p is None:
            continue
        lines.append({"product": p, "quantity": qty, "subtotal": p["price"] * qty})
        total += p["price"] * qty
    return lines, total


def _back(open_cart=False):
    target = request.form.get("next") or request.referrer or url_for("main.index")
    if open_cart:
        target = target.split("#")[0]
        target += ("&" if "?" in target else "?") + "cart=open" if "cart=open" not in target else ""
    return redirect(target)


@main.route("/cart/add/<int:id>", methods=["POST"])
def cart_add(id):
    product = api_get(f"/products/{id}")["product"]
    cart = _cart()
    qty = cart.get(str(id), 0) + max(1, request.form.get("quantity", 1, type=int) or 1)
    if qty > product["stock"]:
        flash(f"Chỉ còn {product['stock']} sản phẩm \"{product['name']}\".", "warning")
        qty = product["stock"]
    if qty <= 0:
        flash("Sản phẩm đã hết hàng.", "danger")
        return _back()
    cart[str(id)] = qty
    session.modified = True
    flash(f"Đã thêm \"{product['name']}\" vào giỏ hàng.", "success")
    return _back(open_cart=True)


@main.route("/cart/update/<int:id>", methods=["POST"])
def cart_update(id):
    cart = _cart()
    qty = request.form.get("quantity", type=int)
    if qty is None:
        return _back(open_cart=True)
    if qty <= 0:
        cart.pop(str(id), None)
    else:
        product = api_get(f"/products/{id}")["product"]
        cart[str(id)] = min(qty, product["stock"])
        if qty > product["stock"]:
            flash(f"Chỉ còn {product['stock']} sản phẩm.", "warning")
    session.modified = True
    return _back(open_cart=True)


@main.route("/cart/remove/<int:id>", methods=["POST"])
def cart_remove(id):
    _cart().pop(str(id), None)
    session.modified = True
    return _back(open_cart=True)


# ==================== TRANG CHỦ ====================
@main.route("/")
def index():
    category = request.args.get("category") or None
    data = api_get("/products", {"category": category, "sort": "name", "per_page": 12})
    return render_template("index.html", products=data["products"], selected_category=category,
                           contact_form=ContactForm())


@main.route("/contact", methods=["POST"])
def contact():
    form = ContactForm()
    if form.validate_on_submit():
        try:
            data = api_post("/contact", {"name": form.name.data, "email": form.email.data,
                                         "phone": form.phone.data, "message": form.message.data}, auth=False)
        except BackendUnavailable:
            raise
        except ApiError as e:
            apply_api_errors(form, e)
        else:
            flash(data["message"], "success")
            return redirect(url_for("main.index") + "#contact")
    products = api_get("/products", {"sort": "name", "per_page": 12})["products"]
    return render_template("index.html", products=products, selected_category=None, contact_form=form,
                           scroll_to="contact")


# ==================== SẢN PHẨM (tìm kiếm + lọc + phân trang) ====================
@main.route("/products")
def products():
    q = request.args.get("q", "").strip()
    bean_type = request.args.get("type") or None
    page = request.args.get("page", 1, type=int)
    search = " ".join(x for x in [q, bean_type] if x) or None
    data = api_get("/products", {"q": search, "page": page, "per_page": 8, "sort": "name"})
    return render_template("products.html", products=data["products"], pagination=Pagination(data["pagination"]),
                           q=q, bean_type=bean_type, coffee_types=COFFEE_TYPES)


@main.route("/products/<int:id>")
def product_detail(id):
    data = api_get(f"/products/{id}")
    return render_template("product_detail.html", product=data["product"], related=data["related"],
                           rate=data["exchange_rate"])


# ==================== THANH TOÁN ====================
FIELD_MAP = {"email": "customer_email", "phone": "customer_phone", "note": "notes"}


@main.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    lines, total = cart_lines()
    form = CheckoutForm()
    if not lines:
        return render_template("checkout.html", lines=[], total=0, form=form)
    if request.method == "GET":
        u = current_user()
        form.customer_name.data, form.customer_email.data = u.full_name, u.email
        form.customer_phone.data, form.address.data = u.phone, u.address
    if form.validate_on_submit():
        payload = {"customer_name": form.customer_name.data, "email": form.customer_email.data,
                   "phone": form.customer_phone.data, "address": form.address.data, "note": form.notes.data,
                   "payment_method": form.payment_method.data,
                   "items": [{"product_id": l["product"]["id"], "quantity": l["quantity"]} for l in lines]}
        try:
            order = api_post("/orders", payload)["order"]
        except BackendUnavailable:
            raise
        except ApiError as e:
            if e.status == 401:
                raise
            if e.status == 409:
                flash(e.message, "danger")
                return redirect(url_for("main.index", cart="open"))
            e.errors = {FIELD_MAP.get(k, k): v for k, v in (e.errors or {}).items()}
            apply_api_errors(form, e)
        else:
            session.pop("cart", None)
            try:
                update_user(api_get("/users/me")["user"])
            except ApiError:
                pass
            return redirect(url_for("main.order_success", code=order["code"]))
    return render_template("checkout.html", lines=lines, total=total, form=form)


@main.route("/order-success/<code>")
@main.route("/orders/<code>")
@login_required
def order_success(code):
    return render_template("order_success.html", order=api_get(f"/orders/{code}")["order"])


# ==================== HỒ SƠ & ĐƠN HÀNG ====================
@main.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm()
    if request.method == "GET":
        u = current_user()
        form.full_name.data, form.phone.data, form.address.data = u.full_name, u.phone, u.address
    if form.validate_on_submit():
        try:
            user = api_put("/users/me", {"full_name": form.full_name.data, "phone": form.phone.data,
                                         "address": form.address.data})["user"]
        except BackendUnavailable:
            raise
        except ApiError as e:
            if e.status == 401:
                raise
            apply_api_errors(form, e)
        else:
            update_user(user)
            flash("Đã cập nhật hồ sơ.", "success")
            return redirect(url_for("main.profile"))
    return render_template("profile.html", form=form)


@main.route("/orders")
@login_required
def my_orders():
    data = api_get("/orders", {"page": request.args.get("page", 1, type=int)})
    return render_template("my_orders.html", orders=data["orders"], pagination=Pagination(data["pagination"]))
