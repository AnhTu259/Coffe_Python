"""Các trang quản trị: đăng nhập, sản phẩm, đơn hàng, kho hàng, danh mục, người dùng.
Tương ứng với Dashboard.js của bản React cũ; mỗi thao tác gọi REST API /api/admin/* của backend."""
from functools import wraps

from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app

from .api_client import api_get, api_post, api_put, api_delete, ApiError
from .forms import AdminLoginForm, ProductForm, CategoryForm, MovementForm
from .pagination import Pagination

admin = Blueprint("admin", __name__)


# ==================== HỖ TRỢ ====================
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("token"):
            return redirect(url_for("admin.login", next=request.full_path.rstrip("?")))
        return f(*args, **kwargs)
    return wrapper


def apply_api_errors(form, err):
    """Đưa lỗi kiểm tra dữ liệu backend trả về xuống dưới từng ô của form."""
    shown = False
    for field, msg in (err.errors or {}).items():
        if field in form._fields:
            form[field].errors = list(form[field].errors) + [msg]
            shown = True
    if not shown:
        flash(err.message, "error")


def dashboard(template, **context):
    """Render trang có khung sidebar + 4 thẻ thống kê (StatCard) lấy từ /api/admin/stats."""
    data = api_get("/admin/stats")
    return render_template(template, stats=data["stats"], **context)


def _per_page():
    return current_app.config["PER_PAGE"]


def _categories():
    return api_get("/admin/categories")["categories"]


# ==================== ĐĂNG NHẬP ====================
@admin.route("/login", methods=["GET", "POST"])
def login():
    if session.get("token"):
        return redirect(url_for("admin.products"))
    form = AdminLoginForm()
    error = None
    if form.validate_on_submit():
        try:
            data = api_post("/auth/login", {"login": form.username.data, "password": form.password.data}, auth=False)
        except ApiError as e:
            error = e.message
        else:
            if not data["user"].get("is_admin"):
                error = "Tài khoản này không có quyền quản trị."
            else:
                session["token"], session["admin_user"] = data["token"], data["user"]
                nxt = request.args.get("next", "")
                return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("admin.products"))
    return render_template("login.html", form=form, error=error)


@admin.route("/logout")
def logout():
    session.clear()
    flash("Đã đăng xuất.", "success")
    return redirect(url_for("admin.login"))


# ==================== SẢN PHẨM (CRUD + tìm kiếm + phân trang) ====================
@admin.route("/", methods=["GET", "POST"])
@login_required
def products():
    edit_id = request.args.get("edit", type=int)
    editing = api_get(f"/admin/products/{edit_id}")["product"] if edit_id else None
    form = ProductForm(data=editing) if editing and request.method == "GET" else ProductForm()
    form.category_id.choices = [(0, "-- Chọn danh mục --")] + [(c["id"], c["name"]) for c in _categories()]

    if form.validate_on_submit():
        payload = {"name": form.name.data, "price": form.price.data, "category_id": form.category_id.data,
                   "stock": form.stock.data or 0, "image_url": form.image_url.data or "",
                   "is_active": form.is_active.data, "description": form.description.data or ""}
        try:
            if editing:
                api_put(f"/admin/products/{edit_id}", payload)
                flash(f"Đã cập nhật \"{form.name.data}\".", "success")
            else:
                api_post("/admin/products", payload)
                flash(f"Đã tạo sản phẩm \"{form.name.data}\".", "success")
            return redirect(url_for("admin.products", q=request.args.get("q"), page=request.args.get("page")))
        except ApiError as e:
            if e.status in (401, 403):
                raise
            apply_api_errors(form, e)

    q = request.args.get("q", "").strip()
    category = request.args.get("category", "")
    data = api_get("/admin/products", {"q": q, "category": category, "page": request.args.get("page", 1, type=int),
                                       "per_page": _per_page()})
    return dashboard("products.html", form=form, editing=editing, products=data["products"],
                     pagination=Pagination(data["pagination"]), q=q, category=category, categories=_categories())


@admin.route("/products/<int:id>/delete", methods=["POST"])
@login_required
def product_delete(id):
    flash(api_delete(f"/admin/products/{id}")["message"], "success")
    return redirect(request.referrer or url_for("admin.products"))


# ==================== ĐƠN HÀNG ====================
@admin.route("/orders")
@login_required
def orders():
    q, status = request.args.get("q", "").strip(), request.args.get("status", "")
    data = api_get("/admin/orders", {"q": q, "status": status, "page": request.args.get("page", 1, type=int),
                                     "per_page": _per_page()})
    return dashboard("orders.html", orders=data["orders"], statuses=data["statuses"],
                     pagination=Pagination(data["pagination"]), q=q, status=status)


@admin.route("/orders/<int:id>/status", methods=["POST"])
@login_required
def order_status(id):
    order = api_put(f"/admin/orders/{id}", {"status": request.form.get("status"),
                                            "is_paid": request.form.get("is_paid") == "y"})["order"]
    flash(f"Đơn #{order['code']}: {order['status_label']} (đã gửi email cho khách).", "success")
    return redirect(request.referrer or url_for("admin.orders"))


@admin.route("/orders/<int:id>/delete", methods=["POST"])
@login_required
def order_delete(id):
    flash(api_delete(f"/admin/orders/{id}")["message"], "success")
    return redirect(request.referrer or url_for("admin.orders"))


# ==================== KHO HÀNG ====================
@admin.route("/warehouse", methods=["GET", "POST"])
@login_required
def warehouse():
    stock = api_get("/admin/products", {"sort": "name", "per_page": 50})["products"]
    form = MovementForm()
    form.product_id.choices = [(0, "Chọn sản phẩm")] + [(p["id"], f"{p['name']} (tồn {p['stock']})") for p in stock]
    if form.validate_on_submit():
        try:
            res = api_post(f"/admin/inventory/{form.type.data}", {"product_id": form.product_id.data,
                                                                  "quantity": form.quantity.data,
                                                                  "note": form.note.data or ""})
            flash(f"Đã cập nhật tồn kho \"{res['product']['name']}\": còn {res['product']['stock']}.", "success")
            return redirect(url_for("admin.warehouse"))
        except ApiError as e:
            if e.status in (401, 403):
                raise
            apply_api_errors(form, e)
    data = api_get("/admin/inventory", {"page": request.args.get("page", 1, type=int), "per_page": 12})
    return dashboard("warehouse.html", form=form, stock=stock, movements=data["movements"],
                     pagination=Pagination(data["pagination"]))


# ==================== DANH MỤC ====================
@admin.route("/categories", methods=["GET", "POST"])
@login_required
def categories():
    cats = _categories()
    edit_id = request.args.get("edit", type=int)
    editing = next((c for c in cats if c["id"] == edit_id), None)
    form = CategoryForm(data=editing) if editing and request.method == "GET" else CategoryForm()
    if form.validate_on_submit():
        payload = {"name": form.name.data, "description": form.description.data or ""}
        try:
            if editing:
                api_put(f"/admin/categories/{edit_id}", payload)
            else:
                api_post("/admin/categories", payload)
            flash(f"Đã lưu danh mục \"{form.name.data}\".", "success")
            return redirect(url_for("admin.categories"))
        except ApiError as e:
            if e.status in (401, 403):
                raise
            apply_api_errors(form, e)
    return dashboard("categories.html", form=form, editing=editing, categories=cats)


@admin.route("/categories/<int:id>/delete", methods=["POST"])
@login_required
def category_delete(id):
    flash(api_delete(f"/admin/categories/{id}")["message"], "success")
    return redirect(url_for("admin.categories"))


# ==================== NGƯỜI DÙNG ====================
@admin.route("/users")
@login_required
def users():
    q = request.args.get("q", "").strip()
    data = api_get("/admin/users", {"q": q, "page": request.args.get("page", 1, type=int), "per_page": _per_page()})
    return dashboard("users.html", users=data["users"], pagination=Pagination(data["pagination"]), q=q)


@admin.route("/users/<int:id>/toggle-admin", methods=["POST"])
@login_required
def user_toggle(id):
    user = api_put(f"/admin/users/{id}/toggle-admin")["user"]
    flash(f"{user['username']}: {'đã cấp' if user['is_admin'] else 'đã gỡ'} quyền quản trị.", "success")
    return redirect(request.referrer or url_for("admin.users"))
