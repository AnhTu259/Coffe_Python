"""Form Flask-WTF của trang quản trị."""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, IntegerField, TextAreaField, SelectField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional, URL


class AdminLoginForm(FlaskForm):
    username = StringField("Tài khoản", validators=[DataRequired("Nhập tài khoản")])
    password = PasswordField("Mật khẩu", validators=[DataRequired("Nhập mật khẩu")])
    submit = SubmitField("Đăng nhập")


class ProductForm(FlaskForm):
    name = StringField("Tên sản phẩm", validators=[DataRequired("Nhập tên sản phẩm"), Length(1, 120)])
    price = IntegerField("Giá (VND)", validators=[DataRequired("Nhập giá"), NumberRange(1000, message="Giá tối thiểu 1.000 ₫")])
    category_id = SelectField("Danh mục", coerce=int, validators=[DataRequired("Chọn danh mục")])
    stock = IntegerField("Tồn kho", default=0, validators=[Optional(), NumberRange(0, message="Không được âm")])
    image_url = StringField("Hình ảnh (URL)", validators=[Optional(), URL(message="Link ảnh không hợp lệ"), Length(0, 500)])
    is_active = BooleanField("Đang bán", default=True)
    description = TextAreaField("Mô tả", validators=[Optional(), Length(0, 2000)])
    submit = SubmitField("Lưu")


class CategoryForm(FlaskForm):
    name = StringField("Tên danh mục", validators=[DataRequired("Nhập tên danh mục"), Length(1, 64)])
    description = StringField("Mô tả", validators=[Optional(), Length(0, 255)])
    submit = SubmitField("Lưu")


class MovementForm(FlaskForm):
    product_id = SelectField("Sản phẩm", coerce=int, validators=[DataRequired("Chọn sản phẩm")])
    quantity = IntegerField("Số lượng", validators=[DataRequired("Nhập số lượng"), NumberRange(1, 100000, "Số lượng từ 1 trở lên")])
    type = SelectField("Loại", choices=[("import", "Nhập kho"), ("export", "Xuất kho")])
    note = StringField("Ghi chú", validators=[Optional(), Length(0, 255)])
    submit = SubmitField("Thực hiện")
