"""统一响应格式。"""
from flask import jsonify


def ok(data=None, message="ok"):
    """成功响应。"""
    return jsonify({"code": 0, "message": message, "data": data})


def fail(code, message, http_status=400):
    """失败响应。code 为业务错误码，http_status 为 HTTP 状态码。"""
    return jsonify({"code": code, "message": message, "data": None}), http_status


def page(total, items, page_no, size):
    """分页响应数据封装。"""
    return {"total": total, "page": page_no, "size": size, "list": items}
