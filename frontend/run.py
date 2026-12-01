"""Frontend khách hàng DazzyCoffee:  python run.py  -> http://127.0.0.1:3000
(Cần chạy backend ở cổng 5000 trước.)   Deploy: gunicorn run:app"""
import os
import sys
import unittest

from app import create_app

app = create_app(os.environ.get("FLASK_CONFIG", "default"))


@app.cli.command()
def test():
    """Chạy unit test:  flask --app run test"""
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestLoader().discover("tests"))
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 3000)))
