"""Gửi email bằng Flask-Mail, chạy trong thread riêng."""
from threading import Thread

from flask import current_app, render_template
from flask_mail import Message

from . import mail


def _send_async(app, msg):
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as exc:
            app.logger.error("Gửi email thất bại: %s", exc)


def send_email(to, subject, template, **kwargs):
    """Gửi email dùng 2 template: <template>.txt và <template>.html."""
    app = current_app._get_current_object()
    kwargs.setdefault("frontend_url", app.config["FRONTEND_URL"])
    msg = Message(app.config["MAIL_SUBJECT_PREFIX"] + subject, recipients=[to])
    msg.body = render_template(template + ".txt", **kwargs)
    msg.html = render_template(template + ".html", **kwargs)

    if not app.config.get("MAIL_USERNAME") and not app.config.get("TESTING"):
        # Chưa cấu hình Gmail: in email ra terminal để vẫn demo được
        print(f"\n===== EMAIL (chưa gửi thật) =====\nTo: {to}\nSubject: {msg.subject}\n{msg.body}\n", flush=True)
        return None

    thr = Thread(target=_send_async, args=[app, msg], daemon=True)
    thr.start()
    return thr
