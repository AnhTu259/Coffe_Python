"""Client minh họa lập trình mạng: dùng urllib gọi REST API có API key, nhận JSON và XML.

    python scripts/api_client.py
    python scripts/api_client.py --base https://ten-backend.onrender.com --key dazzy-frontend-key --q latte
"""
import argparse
import json
import xml.etree.ElementTree as ET
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def call(url, key, accept="application/json"):
    req = Request(url, headers={"X-API-Key": key, "Accept": accept})
    try:
        with urlopen(req, timeout=10) as resp:
            print(f"GET {url} -> {resp.getcode()} ({resp.headers.get('Content-Type')})")
            return resp.read().decode("utf-8")
    except HTTPError as e:
        print(f"GET {url} -> HTTPError {e.code}")
        return e.read().decode("utf-8")
    except URLError as e:
        print(f"Không kết nối được: {e.reason}")
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5000")
    ap.add_argument("--key", default="dazzy-frontend-key")
    ap.add_argument("--q", default="")
    a = ap.parse_args()
    api = a.base.rstrip("/") + "/api"

    # 1. JSON
    body = call(f"{api}/products?{urlencode({'q': a.q, 'per_page': 5})}", a.key)
    if body is None:
        return
    data = json.loads(body)
    print(f"Tổng {data['pagination']['total']} sản phẩm:")
    for p in data["products"]:
        print(f"  #{p['id']:<3} {p['name']:<35} {p['price']:>9,} ₫")

    # 2. XML (cùng endpoint, đổi header Accept)
    xml_body = call(f"{api}/categories", a.key, accept="application/xml")
    root = ET.fromstring(xml_body)
    print("Danh mục (đọc từ XML):", ", ".join(c.findtext("name") for c in root.find("categories")))

    # 3. Thiếu / sai API key -> 401
    print(call(f"{api}/products", "sai-khoa"))


if __name__ == "__main__":
    main()
