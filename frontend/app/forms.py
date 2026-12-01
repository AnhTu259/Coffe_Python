"""Các form Flask-WTF của website khách hàng."""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, RadioField, SubmitField, EmailField
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional, Regexp

REQ = "Vui lòng nhập thông tin này"
PHONE = Regexp(r"^(0|\+84)\d{9,10}$", message="Số điện thoại không hợp lệ")


class LoginForm(FlaskForm):
    username = StringField("Tên đăng nhập hoặc email", validators=[DataRequired(REQ), Length(1, 120)])
    password = PasswordField("Mật khẩu", validators=[DataRequired(REQ)])
    remember_me = BooleanField("Ghi nhớ đăng nhập")
    submit = SubmitField("Đăng nhập")


class RegisterForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(REQ), Email("Email không hợp lệ"), Length(1, 120)])
    username = StringField("Tên đăng nhập", validators=[
        DataRequired(REQ), Length(3, 64, "Tên đăng nhập từ 3 đến 64 ký tự"),
        Regexp(r"^[A-Za-z][A-Za-z0-9_.]*$", 0, "Chỉ gồm chữ, số, dấu chấm, gạch dưới và bắt đầu bằng chữ")])
    password = PasswordField("Mật khẩu", validators=[
        DataRequired(REQ),
        Regexp(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{6,}$", 0,
               "Mật khẩu phải có ít nhất 6 ký tự, gồm chữ hoa, chữ thường và số")])
    confirm = PasswordField("Xác nhận mật khẩu", validators=[DataRequired(REQ),
                                                             EqualTo("password", "Mật khẩu xác nhận không khớp")])
    submit = SubmitField("Đăng ký")


class CheckoutForm(FlaskForm):
    customer_name = StringField("Họ và tên", validators=[DataRequired("Vui lòng nhập họ tên"), Length(1, 100)])
    customer_email = EmailField("Email", validators=[DataRequired("Vui lòng nhập email"), Email("Email không hợp lệ")])
    customer_phone = StringField("Số điện thoại", validators=[DataRequired("Vui lòng nhập số điện thoại"), PHONE])
    address = TextAreaField("Địa chỉ giao hàng", validators=[DataRequired("Vui lòng nhập địa chỉ"), Length(5, 255)])
    notes = TextAreaField("Ghi chú thêm (tùy chọn)", validators=[Optional(), Length(0, 500)])
    payment_method = RadioField("Phương thức thanh toán", default="cod", choices=[
        ("cod", "💵 Thanh toán khi nhận hàng (COD)"),
        ("bank", "🏦 Chuyển khoản ngân hàng (quét mã VietQR)"),
        ("card", "💳 Thẻ tín dụng/Ghi nợ"),
    ])
    submit = SubmitField("ĐẶT HÀNG")


class ContactForm(FlaskForm):
    name = StringField("Tên của bạn", validators=[DataRequired(REQ), Length(1, 100)])
    email = EmailField("Email của bạn", validators=[DataRequired(REQ), Email("Email không hợp lệ")])
    phone = StringField("Số điện thoại của bạn", validators=[DataRequired(REQ), PHONE])
    message = TextAreaField("Tin nhắn của bạn", validators=[DataRequired(REQ), Length(5, 2000)])
    submit = SubmitField("Gửi ngay")


class ProfileForm(FlaskForm):
    full_name = StringField("Họ tên", validators=[DataRequired(REQ), Length(1, 100)])
    phone = StringField("Số điện thoại", validators=[Optional(), PHONE])
    address = StringField("Địa chỉ", validators=[Optional(), Length(0, 255)])
    submit = SubmitField("Lưu thay đổi")


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField("Mật khẩu hiện tại", validators=[DataRequired(REQ)])
    password = PasswordField("Mật khẩu mới", validators=[DataRequired(REQ), Length(6, 128, "Tối thiểu 6 ký tự")])
    confirm = PasswordField("Nhập lại mật khẩu mới", validators=[DataRequired(REQ), EqualTo("password", "Mật khẩu không khớp")])
    submit = SubmitField("Đổi mật khẩu")


class ResetRequestForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(REQ), Email("Email không hợp lệ")])
    submit = SubmitField("Gửi link đặt lại mật khẩu")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("Mật khẩu mới", validators=[DataRequired(REQ), Length(6, 128, "Tối thiểu 6 ký tự")])
    confirm = PasswordField("Nhập lại mật khẩu mới", validators=[DataRequired(REQ), EqualTo("password", "Mật khẩu không khớp")])
    submit = SubmitField("Đặt lại mật khẩu")
