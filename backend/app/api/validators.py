"""Kiểm tra dữ liệu JSON gửi lên API."""
import re

from flask import request

from .responses import ApiError

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^(0|\+84)\d{9,10}$")
USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.]*$")


def get_json():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "Dữ liệu gửi lên phải là JSON object")
    return data


def check(rules, data):
    """rules: {field: (required, validator_fn or None, message)} -> raise ApiError nếu sai."""
    errors = {}
    for field, (required, fn, msg) in rules.items():
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            if required:
                errors[field] = "Vui lòng nhập thông tin này."
            continue
        if fn and not fn(value):
            errors[field] = msg
    if errors:
        raise ApiError(400, "Dữ liệu không hợp lệ", errors)


def is_email(v):
    return isinstance(v, str) and bool(EMAIL_RE.match(v.strip())) and len(v) <= 120


def is_phone(v):
    return isinstance(v, str) and bool(PHONE_RE.match(v.strip()))


def length(lo, hi):
    return lambda v: isinstance(v, str) and lo <= len(v.strip()) <= hi


def int_range(lo, hi=None):
    def fn(v):
        try:
            n = int(v)
        except (TypeError, ValueError):
            return False
        return n >= lo and (hi is None or n <= hi)
    return fn
