"""统一响应辅助模块。"""

from __future__ import annotations


def success_response(data=None, message: str | None = None) -> dict:
    """构造成功响应。"""
    return {
        "status": "Success",
        "message": message,
        "data": data,
    }


def fail_response(message: str, data=None, status: str = "Fail") -> dict:
    """构造失败响应。"""
    return {
        "status": status,
        "message": message,
        "data": data,
    }
