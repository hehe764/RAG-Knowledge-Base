"""文档入库任务模型模块。"""

from __future__ import annotations

from enum import StrEnum

from sqlalchemy import Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.mixins import TimestampMixin


class IngestionJobStatus(StrEnum):
    """入库任务状态枚举。"""

    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"


class IngestionJob(Base, TimestampMixin):
    """文档入库任务模型。"""

    __tablename__ = "ingestion_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[IngestionJobStatus] = mapped_column(Enum(IngestionJobStatus), nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    document = relationship("Document", back_populates="jobs")
