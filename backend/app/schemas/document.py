"""知识库文档模型模块。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentRead(BaseModel):
    """文档展示模型。"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    content_type: str
    extension: str
    size_bytes: int
    status: str
    chunk_count: int
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
