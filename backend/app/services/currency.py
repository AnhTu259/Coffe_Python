"""Lập trình mạng (Chương 9): gọi REST API tỷ giá bằng urllib, xử lý JSON và ngoại lệ.

API: https://open.er-api.com/v6/latest/USD  (miễn phí, không cần API key)
Kết quả JSON có dạng: {"result": "success", "rates": {"VND": 25400.5, ...}, ...}
"""
import json
import time
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from flask import current_app

_CACHE = {"rate": None, "time": 0, "source": "fallback"}
CACHE_SECONDS = 3600  # Gọi API tối đa 1 lần mỗi giờ


def fetch_usd_vnd_rate(url, timeout=5):
    """Gửi HTTP GET bằng urllib, đọc JSON, trả về tỷ giá USD -> VND."""
    req = Request(url, headers={"User-Agent": "DazzyCoffee/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=timeout) as response:          # HTTP Request
        if response.getcode() != 200:                        # Status code
            raise HTTPError(url, response.getcode(), "Bad status", response.info(), None)
        data = json.loads(response.read().decode("utf-8"))   # JSON -> dict
    return float(data["rates"]["VND"])


def get_usd_rate():
    """Trả về (tỷ_giá, nguồn). Có cache; nếu lỗi mạng thì dùng tỷ giá dự phòng."""
    now = time.time()
    if _CACHE["rate"] and now - _CACHE["time"] < CACHE_SECONDS:
        return _CACHE["rate"], _CACHE["source"]

    url = current_app.config.get("EXCHANGE_API_URL")
    fallback = current_app.config.get("EXCHANGE_FALLBACK_RATE", 25000)
    rate, source = fallback, "fallback"
    if url:
        try:
            rate, source = fetch_usd_vnd_rate(url), "api"
        except (URLError, HTTPError, KeyError, ValueError, TimeoutError, OSError) as exc:
            current_app.logger.warning("Không lấy được tỷ giá: %s", exc)

    _CACHE.update(rate=rate, time=now, source=source)
    return rate, source


def vnd_to_usd(amount):
    rate, _ = get_usd_rate()
    return round(amount / rate, 2) if rate else None
