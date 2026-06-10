"""文档上传与入库服务模块。"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from docx import Document as DocxDocument
from fastapi import UploadFile
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader
from qdrant_client.http import models as qdrant_models
from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.models import Document, DocumentChunk, DocumentStatus, IngestionJob, IngestionJobStatus
from app.services.llm import LLMService
from app.services.qdrant import QdrantService


class DocumentService:
    """处理文档保存、切分、向量化和入库。"""

    allowed_extensions = {".pdf", ".docx", ".md", ".txt"}

    def __init__(self) -> None:
        """初始化文档服务依赖。"""
        self.llm_service = LLMService()
        self.qdrant_service = QdrantService()

    def validate_upload(self, file: UploadFile, content: bytes) -> None:
        """校验上传文件大小与类型。"""
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in self.allowed_extensions:
            raise ValueError("仅支持上传 pdf、docx、md、txt 文件")

        max_size = settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_size:
            raise ValueError(f"文件大小不能超过 {settings.max_upload_size_mb}MB")

    def build_document(self, file: UploadFile, content: bytes) -> tuple[Document, IngestionJob]:
        """构造文档和入库任务记录。"""
        suffix = Path(file.filename or "").suffix.lower()
        document_id = str(uuid4())
        stored_name = f"{document_id}{suffix}"
        document = Document(
            id=document_id,
            name=file.filename or stored_name,
            stored_name=stored_name,
            content_type=file.content_type or "application/octet-stream",
            extension=suffix,
            size_bytes=len(content),
            status=DocumentStatus.PROCESSING,
            chunk_count=0,
            error_message=None,
        )
        job = IngestionJob(
            id=str(uuid4()),
            document_id=document_id,
            status=IngestionJobStatus.PROCESSING,
        )
        return document, job

    def save_file(self, stored_name: str, content: bytes) -> Path:
        """保存上传文件到本地目录。"""
        target_path = settings.upload_path / stored_name
        target_path.write_bytes(content)
        return target_path

    def delete_document(self, document_id: str) -> None:
        """删除文档对应的文件、数据库记录和向量索引。"""
        db = SessionLocal()
        try:
            document = db.get(Document, document_id)
            if not document:
                return

            self.qdrant_service.delete_document(document_id)
            file_path = settings.upload_path / document.stored_name
            if file_path.exists():
                file_path.unlink()
            db.delete(document)
            db.commit()
        finally:
            db.close()

    def reindex_document(self, document_id: str) -> None:
        """重新索引指定文档。"""
        db = SessionLocal()
        try:
            document = db.get(Document, document_id)
            if not document:
                return

            document.status = DocumentStatus.PROCESSING
            document.error_message = None
            job = IngestionJob(id=str(uuid4()), document_id=document_id, status=IngestionJobStatus.PROCESSING)
            db.add(job)
            db.commit()
            db.refresh(job)
        finally:
            db.close()

        self.ingest_document(document_id=document_id, job_id=job.id)

    def ingest_document(self, document_id: str, job_id: str) -> None:
        """执行文档解析、切分与向量化入库。"""
        db = SessionLocal()
        try:
            document = db.get(Document, document_id)
            job = db.get(IngestionJob, job_id)
            if not document or not job:
                return

            document.status = DocumentStatus.PROCESSING
            document.error_message = None
            db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
            db.commit()

            file_path = settings.upload_path / document.stored_name
            if not file_path.exists():
                raise FileNotFoundError("上传文件不存在，请重新上传")

            segments = self._extract_segments(file_path=file_path, extension=document.extension)
            if not segments:
                raise ValueError("未能从文档中提取出有效文本")

            chunks = self._split_segments(segments=segments)
            if not chunks:
                raise ValueError("文档切片结果为空，请检查文件内容")

            texts = [chunk["content"] for chunk in chunks]
            embeddings = self.llm_service.get_embeddings().embed_documents(texts)
            vector_size = len(embeddings[0])

            points: list[qdrant_models.PointStruct] = []
            db_chunks: list[DocumentChunk] = []
            for index, chunk in enumerate(chunks):
                chunk_id = str(uuid4())
                db_chunks.append(
                    DocumentChunk(
                        id=chunk_id,
                        document_id=document.id,
                        chunk_index=index,
                        content=chunk["content"],
                        page=chunk["page"],
                    ),
                )
                points.append(
                    qdrant_models.PointStruct(
                        id=chunk_id,
                        vector=embeddings[index],
                        payload={
                            "document_id": document.id,
                            "document_name": document.name,
                            "chunk_id": chunk_id,
                            "chunk_index": index,
                            "content": chunk["content"],
                            "page": chunk["page"],
                        },
                    ),
                )

            self.qdrant_service.delete_document(document.id)
            self.qdrant_service.upsert_points(vector_size=vector_size, points=points)
            db.add_all(db_chunks)

            document.status = DocumentStatus.READY
            document.chunk_count = len(db_chunks)
            document.error_message = None
            job.status = IngestionJobStatus.SUCCESS
            job.error_message = None
            db.commit()
        except Exception as exc:
            document = db.get(Document, document_id)
            job = db.get(IngestionJob, job_id)
            if document:
                document.status = DocumentStatus.FAILED
                document.error_message = str(exc)
            if job:
                job.status = IngestionJobStatus.FAILED
                job.error_message = str(exc)
            db.commit()
        finally:
            db.close()

    def _extract_segments(self, file_path: Path, extension: str) -> list[dict]:
        """根据文件类型提取原始文本片段。"""
        if extension == ".txt":
            return [{"page": None, "text": file_path.read_text(encoding="utf-8", errors="ignore")}]

        if extension == ".md":
            return [{"page": None, "text": file_path.read_text(encoding="utf-8", errors="ignore")}]

        if extension == ".docx":
            doc = DocxDocument(file_path)
            lines = [paragraph.text.strip() for paragraph in doc.paragraphs if paragraph.text.strip()]
            return [{"page": None, "text": "\n".join(lines)}]

        if extension == ".pdf":
            reader = PdfReader(str(file_path))
            segments: list[dict] = []
            for page_index, page in enumerate(reader.pages, start=1):
                text = (page.extract_text() or "").strip()
                if text:
                    segments.append({"page": page_index, "text": text})
            return segments

        raise ValueError("不支持的文件格式")

    def _split_segments(self, segments: list[dict]) -> list[dict]:
        """将原始文本片段切分为适合检索的块。"""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
        )
        chunks: list[dict] = []
        for segment in segments:
            texts = splitter.split_text(segment["text"])
            for text in texts:
                cleaned_text = text.strip()
                if cleaned_text:
                    chunks.append({"content": cleaned_text, "page": segment["page"]})
        return chunks


document_service = DocumentService()
