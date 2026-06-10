"""会话相关模型模块。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SourceRef(BaseModel):
    """回答引用来源结构。"""

    document_id: str
    document_name: str
    chunk_id: str
    snippet: str
    page: int | None = None


class MessageRead(BaseModel):
    """消息读取模型。"""

    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    sources: list[SourceRef] = Field(default_factory=list)
    created_at: datetime


class ConversationCreate(BaseModel):
    """创建会话请求。"""

    title: str | None = Field(default=None, max_length=255)


class ConversationRead(BaseModel):
    """会话摘要模型。"""

    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationDetail(BaseModel):
    """会话详情模型。"""

    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageRead]


class ChatStreamRequest(BaseModel):
    """流式问答请求。"""

    conversation_id: str | None = None
    prompt: str = Field(min_length=1)
    use_context: bool = True
