"""大模型与向量模型服务模块。"""

from __future__ import annotations

from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.core.config import settings


class LLMService:
    """统一创建 LangChain 所需模型实例。"""

    def get_chat_model(self) -> ChatOpenAI:
        """返回用于问答的聊天模型。"""
        return ChatOpenAI(
            model=settings.openai_chat_model,
            api_key=settings.chat_api_key,
            base_url=settings.chat_api_base or None,
            temperature=0.1,
        )

    def get_embeddings(self) -> OpenAIEmbeddings:
        """返回用于文档向量化的 Embedding 模型。"""
        return OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            api_key=settings.embedding_api_key,
            base_url=settings.embedding_api_base or None,
            # 部分 OpenAI 兼容服务只接受字符串或字符串数组，
            # 不接受 LangChain 默认拆分后的 token id 数组。
            # 当前项目在入库前已经完成文本切片，因此这里关闭长度安全拆分，
            # 强制以原始字符串数组调用 embedding 接口，提高兼容性。
            check_embedding_ctx_length=False,
            # 将单次批量请求控制在较小规模，兼容更多第三方 embedding 服务。
            chunk_size=16,
        )
