"""应用配置模块。"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """统一管理后端运行所需环境变量。"""

    app_name: str = "RAG Knowledge Base"
    app_env: str = "development"
    api_prefix: str = "/api"
    secret_key: str = Field(..., alias="SECRET_KEY")
    access_token_expire_minutes: int = 1440

    mysql_host: str = "mysql"
    mysql_port: int = 3306
    mysql_database: str = "rag_knowledge"
    mysql_user: str = "rag_user"
    mysql_password: str = "rag_password"
    database_url_raw: str | None = Field(default=None, alias="DATABASE_URL")

    qdrant_url: str = "http://qdrant:6333"
    qdrant_collection: str = "document_chunks"

    openai_api_key: str = ""
    openai_api_base: str = ""
    openai_chat_api_key: str = ""
    openai_chat_api_base: str = ""
    openai_embedding_api_key: str = ""
    openai_embedding_api_base: str = ""
    openai_chat_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    admin_username: str = "hehe"
    admin_password: str = "123456"

    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 20
    rag_top_k: int = 4
    rag_fallback_score_threshold: float = 0.45
    chunk_size: int = 800
    chunk_overlap: int = 120

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def database_url(self) -> str:
        """返回 SQLAlchemy 可直接使用的数据库连接串。"""
        if self.database_url_raw:
            return self.database_url_raw
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    @property
    def upload_path(self) -> Path:
        """返回上传目录绝对路径。"""
        return Path(self.upload_dir).resolve()

    @property
    def chat_api_key(self) -> str:
        """返回聊天模型使用的 API Key。"""
        return self.openai_chat_api_key or self.openai_api_key

    @property
    def chat_api_base(self) -> str:
        """返回聊天模型使用的 API Base。"""
        return self.openai_chat_api_base or self.openai_api_base

    @property
    def embedding_api_key(self) -> str:
        """返回嵌入模型使用的 API Key。"""
        return self.openai_embedding_api_key or self.openai_api_key or self.chat_api_key

    @property
    def embedding_api_base(self) -> str:
        """返回嵌入模型使用的 API Base。"""
        return self.openai_embedding_api_base or self.openai_api_base or self.chat_api_base


settings = Settings()
