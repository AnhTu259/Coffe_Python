# ☕ DazzyCoffee – Website bán cà phê (Python Flask)

Đồ án môn **Lập trình Python nâng cao** – Trường Đại học Văn Lang
GVHD: ThS. Nguyễn Thị Mỹ Linh

| Thành viên | MSSV |
|---|---|
| Nguyễn Huỳnh Anh Tú | 2374802010536 |
| Lê Hoàng Hiệp | 2374802010139 |
|Nguyễn Minh Quang | 2274802010712 |

Bản này viết lại toàn bộ dự án cũ (FastAPI + ReactJS) bằng **Python Flask**, giữ nguyên cấu trúc 3 phần và giao diện cũ.

---

## 1. Cấu trúc dự án

| Thư mục | Vai trò | Cổng | Công nghệ chính |
|---|---|---|---|
| `backend/` | REST API, cơ sở dữ liệu, gửi email | 5000 | Flask, Flask-SQLAlchemy, Flask-Mail, MySQL |
| `frontend/` | Website khách hàng | 3000 | Flask, Jinja2, Flask-WTF, urllib |
| `admin/` | Trang quản trị | 4173 | Flask, Jinja2, Flask-WTF, urllib |

```
Do_an/
├── backend/            # API: app/api/*.py, models.py, email.py, templates/email/
├── frontend/           # Web khách: app/main, app/auth, templates/, static/css (CSS bản React cũ)
├── admin/              # Quản trị: app/views.py, templates/, static/styles.css (CSS admin cũ)
├── requirements.txt    # Cài thư viện cho cả 3 phần
├── chay_web.bat        # Bấm đúp để chạy cả 3 phần (Windows)
├── docker-compose.yml  # Chạy bằng Docker (kèm MySQL)
└── render.yaml         # Triển khai lên Render
```

Luồng hoạt động: **Trình duyệt → frontend/admin (Jinja2) → gọi API bằng urllib (JSON + API key) → backend → MySQL**.

---

## 2. Đáp ứng yêu cầu kỹ thuật

| Yêu cầu | Thực hiện trong đồ án | File tiêu biểu |
|---|---|---|
| Ứng dụng Flask chạy được | 3 ứng dụng Flask theo mẫu Application Factory + Blueprint | `*/app/__init__.py`, `*/run.py` |
| Đăng nhập / đăng ký | Đăng ký, đăng nhập, xác nhận email, quên mật khẩu, đổi mật khẩu; mật khẩu băm bằng Werkzeug | `backend/app/api/users.py`, `frontend/app/auth/views.py` |
| CRUD | Sản phẩm, danh mục, đơn hàng, người dùng, nhập/xuất kho (trang admin) | `admin/app/views.py`, `backend/app/api/admin.py` |
| Tìm kiếm | Tìm sản phẩm (web khách + admin), tìm đơn hàng, tìm người dùng | `backend/app/api/products.py` |
| Phân trang | `paginate()` của SQLAlchemy, hiển thị bằng macro Jinja2 | `templates/partials/macros.html`, `admin/templates/_macros.html` |
| Template Jinja2 | Kế thừa `base.html`, `include`, `macro`, filter tự viết (`vnd`, `dt`) | `frontend/app/templates/` |
| Form Flask-WTF | Đăng nhập, đăng ký, thanh toán, liên hệ, hồ sơ, sản phẩm, kho…; có CSRF và validator | `frontend/app/forms.py`, `admin/app/forms.py` |
| Flask-SQLAlchemy | 6 model: User, Category, Product, Order, OrderItem, InventoryMovement | `backend/app/models.py` |
| Flask-Mail | Email xác nhận tài khoản, đặt lại mật khẩu, xác nhận đơn, đổi trạng thái đơn, liên hệ (gửi bằng luồng riêng) | `backend/app/email.py` |
| Lập trình mạng | `urllib.request` gọi API; API key (`X-API-Key`) + Bearer token; dữ liệu JSON, hỗ trợ XML (`?format=xml`); gọi API tỷ giá USD bên ngoài | `frontend/app/api_client.py`, `backend/app/api/responses.py`, `backend/app/services/currency.py` |
| Mở rộng: thanh toán | Mã QR chuyển khoản VietQR theo từng đơn | `backend/app/models.py` (`qr_url`) |
| Mở rộng: API | REST API dùng chung cho web khách và admin | `backend/app/api/` |
| Mở rộng: triển khai | Docker Compose, Render | `docker-compose.yml`, `render.yaml` |

---

## 3. Cài đặt và chạy (Windows)

**Yêu cầu:** Python 3.9 trở lên, MySQL 8 (MySQL Installer hoặc XAMPP).

**Bước 1 – Cấu hình MySQL.** Mở `backend/.env.example`, sao chép thành `backend/.env` và sửa mật khẩu MySQL:

```
MYSQL_USER=root
MYSQL_PASSWORD=123456
```

Không cần tạo database trước – backend tự tạo database `dazzycoffee`, các bảng và dữ liệu mẫu ở lần chạy đầu.

**Bước 2 – Chạy.** Bấm đúp `chay_web.bat`. Lần đầu file sẽ tự tạo `.venv` và cài thư viện, sau đó mở 3 cửa sổ (backend, frontend, admin) và trình duyệt.

Chạy thủ công (PowerShell, mỗi phần một cửa sổ):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

cd backend
python run.py        # http://127.0.0.1:5000/api

cd frontend
python run.py        # http://127.0.0.1:3000

cd admin
python run.py        # http://127.0.0.1:4173
```

> Backend phải luôn chạy cùng lúc thì frontend và admin mới có dữ liệu. Nếu chưa có MySQL, đặt `DB_ENGINE=sqlite` trong `backend/.env` để chạy tạm bằng SQLite.

**Tài khoản mặc định**

| Vai trò | Tài khoản | Mật khẩu |
|---|---|---|
| Quản trị | `admin` | `admin123` |
| Khách hàng | tự đăng ký ở trang web | – |

**Gửi email thật (Gmail):** điền `MAIL_USERNAME` và `MAIL_PASSWORD` (mật khẩu ứng dụng 16 ký tự) trong `backend/.env`. Nếu để trống, nội dung email được in ra cửa sổ backend để kiểm tra.

---

## 4. Kiểm thử

```powershell
cd backend
flask --app run test

cd ..\frontend
flask --app run test

cd ..\admin
flask --app run test
```

Một số lệnh khác của backend: `flask --app run seed` (tạo lại dữ liệu mẫu), `flask --app run test-mail --to ban@gmail.com` (gửi thử email), `python scripts/api_client.py` (demo gọi API bằng urllib, JSON và XML).

---

## 5. REST API (backend)

Mọi request gửi kèm header `X-API-Key`. Các API cần đăng nhập gửi thêm `Authorization: Bearer <token>`. Thêm `?format=xml` để nhận XML.

| Phương thức | Đường dẫn | Mô tả |
|---|---|---|
| GET | `/api/products?q=&category=&page=` | Danh sách, tìm kiếm, phân trang sản phẩm |
| GET | `/api/products/<id>` | Chi tiết sản phẩm + giá USD |
| GET | `/api/categories` | Danh mục |
| POST | `/api/auth/register`, `/api/auth/login` | Đăng ký, đăng nhập |
| POST | `/api/auth/reset-request`, `/api/auth/reset/<token>` | Quên mật khẩu |
| GET/PUT | `/api/users/me` | Xem, sửa hồ sơ |
| POST/GET | `/api/orders`, `/api/orders/<code>` | Đặt hàng, xem đơn |
| POST | `/api/contact` | Gửi liên hệ (email về shop) |
| GET | `/api/admin/stats` | Thống kê cho dashboard |
| CRUD | `/api/admin/products`, `/api/admin/categories`, `/api/admin/orders` | Quản trị |
| GET/PUT | `/api/admin/users`, `/api/admin/users/<id>/toggle-admin` | Người dùng |
| GET/POST | `/api/admin/inventory`, `/api/admin/inventory/import`, `/api/admin/inventory/export` | Kho hàng |

---

## 6. Triển khai

**Docker:** `docker compose up --build` – chạy MySQL, backend, frontend và admin cùng lúc (cổng 5000, 3000, 4173).

**Render:** đẩy code lên GitHub, vào Render chọn **New → Blueprint** và trỏ tới repo; `render.yaml` tạo 3 dịch vụ `dazzycoffee-flask-api`, `dazzycoffee-flask-web`, `dazzycoffee-flask-admin`. Lưu ý: gói free dùng SQLite (dữ liệu tạo lại khi dịch vụ khởi động lại) và chặn cổng SMTP nên email chỉ in ra log.
