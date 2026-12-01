"""Chạy backend:  python run.py   (cổng 5000)   |   Deploy: gunicorn run:app"""
import os
import sys
import unittest

import click

from app import create_app, db
from app.models import User, Category, Product, Order, OrderItem, InventoryMovement

app = create_app(os.environ.get("FLASK_CONFIG", "default"))


@app.shell_context_processor
def make_shell_context():
    return dict(db=db, User=User, Category=Category, Product=Product, Order=Order,
                OrderItem=OrderItem, InventoryMovement=InventoryMovement)


@app.cli.command()
def seed():
    """Tạo bảng và dữ liệu mẫu:  flask --app run seed"""
    from app.seed import seed_all
    db.create_all()
    seed_all(verbose=True)


@app.cli.command()
@click.option("--to", required=True, help="Email nhận thử")
def test_mail(to):
    """Gửi thử email:  flask --app run test-mail --to ban@gmail.com"""
    from app.email import send_email
    thr = send_email(to, "Email thử nghiệm", "email/test")
    if thr:
        thr.join()
    click.echo("Đã gửi (xem terminal nếu có lỗi).")


@app.cli.command()
def test():
    """Chạy unit test:  flask --app run test"""
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestLoader().discover("tests"))
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5000)))
