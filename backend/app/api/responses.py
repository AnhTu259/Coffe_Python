"""Trả dữ liệu dạng JSON (mặc định) hoặc XML (?format=xml hoặc header Accept: application/xml)."""
import xml.etree.ElementTree as ET

from flask import request, jsonify, Response


def wants_xml():
    if request.args.get("format", "").lower() == "xml":
        return True
    best = request.accept_mimetypes.best_match(["application/json", "application/xml", "text/xml"])
    return best in ("application/xml", "text/xml") and \
        request.accept_mimetypes[best] > request.accept_mimetypes["application/json"]


def _to_xml(parent, value, tag="item"):
    if isinstance(value, dict):
        node = ET.SubElement(parent, tag)
        for k, v in value.items():
            _to_xml(node, v, str(k))
    elif isinstance(value, (list, tuple)):
        node = ET.SubElement(parent, tag)
        for v in value:
            _to_xml(node, v, "item")
    else:
        node = ET.SubElement(parent, tag)
        if value is not None:
            node.text = str(value).lower() if isinstance(value, bool) else str(value)
    return parent


def dict_to_xml(data, root="response"):
    root_el = ET.Element(root)
    if isinstance(data, dict):
        for k, v in data.items():
            _to_xml(root_el, v, str(k))
    else:
        for v in data:
            _to_xml(root_el, v, "item")
    return ET.tostring(root_el, encoding="unicode", xml_declaration=True)


def respond(data, status=200):
    if wants_xml():
        return Response(dict_to_xml(data), status=status, mimetype="application/xml")
    resp = jsonify(data)
    resp.status_code = status
    return resp


def error_response(status, message, errors=None):
    codes = {400: "bad_request", 401: "unauthorized", 403: "forbidden", 404: "not_found",
             405: "method_not_allowed", 409: "conflict", 500: "server_error"}
    data = {"error": codes.get(status, "error"), "message": message}
    if errors:
        data["errors"] = errors
    return respond(data, status)


class ApiError(Exception):
    """Ném lỗi ở bất kỳ đâu trong view, blueprint sẽ chuyển thành response."""
    def __init__(self, status, message, errors=None):
        super().__init__(message)
        self.status, self.message, self.errors = status, message, errors


def pagination_meta(p):
    return {"page": p.page, "pages": p.pages, "per_page": p.per_page, "total": p.total,
            "has_next": p.has_next, "has_prev": p.has_prev}
