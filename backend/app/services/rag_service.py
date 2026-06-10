"""RAG 检索与流式回答服务模块。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from langchain_core.messages import HumanMessage, SystemMessage
from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.models import Conversation, Document, DocumentStatus, Message, MessageRole
from app.schemas.conversation import SourceRef
from app.services.llm import LLMService
from app.services.qdrant import QdrantService


@dataclass
class RetrievedSource:
    """封装单个检索命中及其相似度分数。"""

    source: SourceRef
    score: float


class RagService:
    """负责知识检索、Prompt 组装和答案流式输出。"""

    def __init__(self) -> None:
        """初始化检索服务依赖。"""
        self.llm_service = LLMService()
        self.qdrant_service = QdrantService()

    def retrieve_sources(self, question: str) -> list[RetrievedSource]:
        """检索与问题最相关的文档来源及分数。"""
        db = SessionLocal()
        try:
            ready_count = db.scalar(select(Document).where(Document.status == DocumentStatus.READY).limit(1))
            if ready_count is None:
                return []
        finally:
            db.close()

        query_vector = self.llm_service.get_embeddings().embed_query(question)
        results = self.qdrant_service.search(query_vector=query_vector, limit=settings.rag_top_k)

        sources: list[RetrievedSource] = []
        for item in results:
            payload = item.payload or {}
            sources.append(
                RetrievedSource(
                    source=SourceRef(
                        document_id=str(payload.get("document_id", "")),
                        document_name=str(payload.get("document_name", "")),
                        chunk_id=str(payload.get("chunk_id", "")),
                        snippet=str(payload.get("content", ""))[:300],
                        page=payload.get("page"),
                    ),
                    score=float(item.score or 0),
                ),
            )
        return sources

    def stream_answer(self, conversation_id: str, prompt: str, use_context: bool = True):
        """基于检索结果生成 NDJSON 流式回答。"""
        assistant_message_id = str(uuid4())
        full_text = ""
        sources: list[SourceRef] = []
        source_payloads: list[dict] = []
        try:
            retrieved_sources = self.retrieve_sources(question=prompt)
            sources, use_rag_context = self._resolve_answer_sources(retrieved_sources)
            source_payloads = [source.model_dump() for source in sources]
            history_prompt = self._build_history_context(conversation_id=conversation_id) if use_context else ""
            system_prompt, human_prompt = self._build_answer_prompts(
                prompt=prompt,
                history_prompt=history_prompt,
                sources=sources,
                use_rag_context=use_rag_context,
            )

            chat_model = self.llm_service.get_chat_model()
            for chunk in chat_model.stream(
                [
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=human_prompt),
                ],
            ):
                delta = self._extract_chunk_text(chunk.content)
                if not delta:
                    continue
                full_text += delta
                yield self._encode_chunk(
                    conversation_id=conversation_id,
                    message_id=assistant_message_id,
                    text=full_text,
                    sources=source_payloads,
                    done=False,
                )

            full_text = full_text.strip() or "模型没有返回可展示的回答。"
            self._save_assistant_message(
                conversation_id=conversation_id,
                message_id=assistant_message_id,
                content=full_text,
                sources=source_payloads,
            )
            yield self._encode_chunk(
                conversation_id=conversation_id,
                message_id=assistant_message_id,
                text=full_text,
                sources=source_payloads,
                done=True,
            )
        except Exception as exc:
            error_text = f"生成回答失败：{exc}"
            self._save_assistant_message(
                conversation_id=conversation_id,
                message_id=assistant_message_id,
                content=error_text,
                sources=source_payloads,
            )
            yield self._encode_chunk(
                conversation_id=conversation_id,
                message_id=assistant_message_id,
                text=error_text,
                sources=source_payloads,
                done=True,
                error=True,
            )

    def _resolve_answer_sources(self, retrieved_sources: list[RetrievedSource]) -> tuple[list[SourceRef], bool]:
        """根据检索分数判断是否使用知识库上下文。"""
        if not retrieved_sources:
            return [], False

        best_score = retrieved_sources[0].score
        if best_score < settings.rag_fallback_score_threshold:
            return self._build_fallback_sources(retrieved_sources), False

        return [item.source for item in retrieved_sources], True

    def _build_fallback_sources(self, retrieved_sources: list[RetrievedSource]) -> list[SourceRef]:
        """在兜底模式下仅保留文档标题，避免展示误导性的片段引用。"""
        sources: list[SourceRef] = []
        seen_document_keys: set[str] = set()

        for index, item in enumerate(retrieved_sources, start=1):
            source = item.source
            document_key = source.document_id or source.document_name or f"fallback-{index}"
            if document_key in seen_document_keys:
                continue

            seen_document_keys.add(document_key)
            sources.append(
                SourceRef(
                    document_id=source.document_id,
                    document_name=source.document_name or f"文档 {index}",
                    chunk_id=source.chunk_id or f"fallback-{index}",
                    snippet="",
                    page=None,
                ),
            )

        return sources

    def _build_answer_prompts(
        self,
        prompt: str,
        history_prompt: str,
        sources: list[SourceRef],
        use_rag_context: bool,
    ) -> tuple[str, str]:
        """根据是否命中有效知识片段组装最终提示词。"""
        if use_rag_context and sources:
            context_text = self._build_context(sources=sources)
            system_prompt = (
                "你是一个中文知识库问答助手。"
                "请优先基于提供的知识库片段回答。"
                "如果知识库片段不足以覆盖全部问题，可以直接使用你的通用能力补充回答，"
                "但不要把通用知识伪装成知识库引用。"
                "回答要简洁清晰，引用知识库时尽量保持与资料一致。"
            )
            human_prompt = (
                f"知识库片段如下：\n{context_text}\n\n"
                f"{history_prompt}"
                f"用户问题如下：\n{prompt}\n\n"
                "请优先结合知识库作答；若知识库未覆盖完整答案，可直接补充你的通用回答。"
            )
            return system_prompt, human_prompt

        system_prompt = (
            "你是一个中文问答助手。"
            "当前知识库没有命中足够相关的内容时，请直接回答用户问题。"
            "回答要自然、准确、简洁；如果涉及不确定事实，请明确说明需要进一步核实。"
        )
        human_prompt = (
            f"{history_prompt}"
            f"用户问题如下：\n{prompt}\n\n"
            "知识库本轮未命中足够相关的片段，请直接给出回答。"
        )
        return system_prompt, human_prompt

    def _build_context(self, sources: list[SourceRef]) -> str:
        """将检索命中的来源拼接成 Prompt 上下文。"""
        segments: list[str] = []
        for index, source in enumerate(sources, start=1):
            page_text = f"（第 {source.page} 页）" if source.page else ""
            segments.append(f"[片段 {index}] {source.document_name}{page_text}\n{source.snippet}")
        return "\n\n".join(segments)

    def _build_history_context(self, conversation_id: str) -> str:
        """根据会话历史生成补充上下文。"""
        db = SessionLocal()
        try:
            messages = db.scalars(
                select(Message)
                .where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.asc()),
            ).all()
        finally:
            db.close()

        if not messages:
            return ""

        history_lines: list[str] = []
        for message in messages[-6:]:
            role_name = "用户" if message.role == MessageRole.USER else "助手"
            history_lines.append(f"{role_name}：{message.content}")

        return "历史对话如下：\n" + "\n".join(history_lines) + "\n\n"

    def _extract_chunk_text(self, chunk_content) -> str:
        """兼容 LangChain 不同 chunk 结构，提取文本内容。"""
        if isinstance(chunk_content, str):
            return chunk_content
        if isinstance(chunk_content, list):
            fragments: list[str] = []
            for item in chunk_content:
                if isinstance(item, dict):
                    text = item.get("text")
                    if text:
                        fragments.append(str(text))
            return "".join(fragments)
        return ""

    def _save_assistant_message(self, conversation_id: str, message_id: str, content: str, sources: list[dict]) -> None:
        """将助手回答持久化到数据库。"""
        db = SessionLocal()
        try:
            conversation = db.get(Conversation, conversation_id)
            if conversation is None:
                return

            message = Message(
                id=message_id,
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=content,
                sources=sources,
            )
            conversation.updated_at = datetime.now(UTC)
            db.add(message)
            db.commit()
        finally:
            db.close()

    def _encode_chunk(
        self,
        conversation_id: str,
        message_id: str,
        text: str,
        sources: list[dict],
        done: bool,
        error: bool = False,
    ) -> bytes:
        """将流式数据编码为 NDJSON 行。"""
        payload = {
            "conversationId": conversation_id,
            "messageId": message_id,
            "role": "assistant",
            "text": text,
            "sources": sources,
            "done": done,
            "error": error,
        }
        return f"{json.dumps(payload, ensure_ascii=False)}\n".encode("utf-8")


rag_service = RagService()
