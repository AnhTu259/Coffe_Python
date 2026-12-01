"""Đăng nhập, đăng ký, xác nhận email, quên mật khẩu, đổi mật khẩu."""
from urllib.parse import urlsplit

from flask import render_template, redirect, request, url_for, flash, session

from . import auth
from ..api_client import api_post, ApiError, BackendUnavailable
from ..forms import LoginForm, RegisterForm, ChangePasswordForm, ResetRequestForm, ResetPasswordForm
from ..utils import current_user, save_login, update_user, clear_login, login_required, apply_api_errors


def _safe_next(target):
    if target and urlsplit(target).netloc == "" and target.startswith("/"):
        return target
    return url_for("main.index")


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user().is_authenticated:
        return redirect(url_for("main.index"))
    form = LoginForm()
    error = None
    if form.validate_on_submit():
        try:
            data = api_post("/auth/login", {"login": form.username.data, "password": form.password.data})
        except BackendUnavailable:
            raise
        except ApiError as e:
            error = e.message
        else:
            save_login(data["token"], data["user"])
            session.permanent = bool(form.remember_me.data)
            flash(f"Xin chào {data['user']['full_name'] or data['user']['username']}!", "success")
            return redirect(_safe_next(request.args.get("next")))
    return render_template("auth/login.html", form=form, error=error)


@auth.route("/register", methods=["GET", "POST"])
def register():
    if current_user().is_authenticated:
        return redirect(url_for("main.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        try:
            data = api_post("/auth/register", {"email": form.email.data, "username": form.username.data,
                                               "password": form.password.data})
        except BackendUnavailable:
            raise
        except ApiError as e:
            apply_api_errors(form, e)
        else:
            save_login(data["token"], data["user"])
            flash("Đăng ký thành công! Hãy kiểm tra email để xác nhận tài khoản.", "success")
            return redirect(url_for("main.index"))
    return render_template("auth/register.html", form=form)


@auth.route("/logout")
def logout():
    clear_login()
    flash("Bạn đã đăng xuất.", "success")
    return redirect(url_for("main.index"))


@auth.route("/auth/confirm/<token>")
def confirm(token):
    try:
        data = api_post(f"/auth/confirm/{token}", auth=False)
    except BackendUnavailable:
        raise
    except ApiError as e:
        flash(e.message, "danger")
    else:
        if current_user().is_authenticated and current_user().id == data["user"]["id"]:
            update_user(data["user"])
        flash(data["message"], "success")
    return redirect(url_for("main.index"))


@auth.route("/auth/resend-confirmation")
@login_required
def resend_confirmation():
    api_post("/auth/resend-confirmation")
    flash("Đã gửi lại email xác nhận.", "success")
    return redirect(url_for("main.profile"))


@auth.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        try:
            api_post("/auth/change-password", {"old_password": form.old_password.data, "password": form.password.data})
        except BackendUnavailable:
            raise
        except ApiError as e:
            if e.status == 401:
                raise
            apply_api_errors(form, e)
        else:
            flash("Đổi mật khẩu thành công.", "success")
            return redirect(url_for("main.profile"))
    return render_template("auth/simple_form.html", form=form, title="Đổi mật khẩu")


@auth.route("/auth/reset", methods=["GET", "POST"])
def reset_request():
    form = ResetRequestForm()
    if form.validate_on_submit():
        flash(api_post("/auth/reset-request", {"email": form.email.data}, auth=False)["message"], "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/simple_form.html", form=form, title="Quên mật khẩu")


@auth.route("/auth/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    form = ResetPasswordForm()
    if form.validate_on_submit():
        try:
            api_post(f"/auth/reset/{token}", {"password": form.password.data}, auth=False)
        except BackendUnavailable:
            raise
        except ApiError as e:
            flash(e.message, "danger")
            return redirect(url_for("auth.reset_request"))
        flash("Mật khẩu đã được cập nhật. Mời bạn đăng nhập.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/simple_form.html", form=form, title="Đặt lại mật khẩu")
