"""通用响应模型模块。"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

PayloadT = TypeVar("PayloadT")


class ApiResponse(BaseModel, Generic[PayloadT]):
    """统一接口响应结构。"""

    status: str
    message: str | None = None
    data: PayloadT | None = None
