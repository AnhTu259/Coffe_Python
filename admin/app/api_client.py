"""Lập trình mạng: trang quản trị gọi REST API của backend bằng urllib.

Mỗi request gửi kèm:
  - X-API-Key: khóa API riêng của trang admin
  - Authorization: Bearer <token> của tài khoản admin
Dữ liệu gửi đi và nhận về đều là JSON.
"""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app, session


class ApiError(Exception):
    def __init__(self, status, message, errors=None):
        super().__init__(message)
        self.status, self.message, self.errors = status, message, errors or {}


class BackendUnavailable(ApiError):
    pass


def api_request(method, path, params=None, data=None, auth=True):
    cfg = current_app.config
    url = cfg["BACKEND_URL"] + "/api" + path
    if params:
        clean = {k: v for k, v in params.items() if v not in (None, "")}
        if clean:
            url += "?" + urlencode(clean)

    headers = {"X-API-Key": cfg["API_KEY"], "Accept": "application/json"}
    if auth and session.get("token"):
        headers["Authorization"] = "Bearer " + session["token"]
    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")           # dict -> chuỗi JSON
        headers["Content-Type"] = "application/json"

    req = Request(url, data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=cfg["API_TIMEOUT"]) as resp:   # Gửi HTTP request
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}              # chuỗi JSON -> dict
    except HTTPError as e:                                     # Backend trả mã lỗi 4xx/5xx
        try:
            payload = json.loads(e.read().decode("utf-8") or "{}")
        except ValueError:
            payload = {}
        raise ApiError(e.code, payload.get("message") or f"Lỗi {e.code}", payload.get("errors"))
    except (URLError, TimeoutError, OSError) as e:             # Không kết nối được backend
        current_app.logger.error("Không gọi được backend %s: %s", url, e)
        raise BackendUnavailable(503, "Không kết nối được máy chủ backend. Vui lòng thử lại sau.")


def api_get(path, params=None, **kw):
    return api_request("GET", path, params=params, **kw)


def api_post(path, data=None, **kw):
    return api_request("POST", path, data=data if data is not None else {}, **kw)


def api_put(path, data=None, **kw):
    return api_request("PUT", path, data=data if data is not None else {}, **kw)


def api_delete(path, **kw):
    return api_request("DELETE", path, **kw)
