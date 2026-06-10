"""Qdrant 向量库服务模块。"""

from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.http import models as qdrant_models

from app.core.config import settings


class QdrantService:
    """负责知识库向量的创建、检索与删除。"""

    def __init__(self) -> None:
        """初始化 Qdrant 客户端。"""
        self.client = QdrantClient(url=settings.qdrant_url)
        self.collection_name = settings.qdrant_collection

    def ensure_collection(self, vector_size: int) -> None:
        """确保向量集合存在。"""
        if self.client.collection_exists(self.collection_name):
            return

        try:
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=qdrant_models.VectorParams(size=vector_size, distance=qdrant_models.Distance.COSINE),
            )
        except UnexpectedResponse as exc:
            # 多个文档并发入库时，可能同时触发集合创建。
            # 如果只是集合已存在，则视为正常竞争结果，直接继续即可。
            if "already exists" not in str(exc):
                raise

    def upsert_points(self, vector_size: int, points: list[qdrant_models.PointStruct]) -> None:
        """写入文档向量点。"""
        if not points:
            return
        self.ensure_collection(vector_size=vector_size)
        self.client.upsert(collection_name=self.collection_name, points=points)

    def search(self, query_vector: list[float], limit: int) -> list[qdrant_models.ScoredPoint]:
        """检索与问题最相关的知识片段。"""
        if not self.client.collection_exists(self.collection_name):
            return []
        response = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=limit,
            with_payload=True,
            with_vectors=False,
        )
        return list(response.points)

    def delete_document(self, document_id: str) -> None:
        """删除某个文档在向量库中的全部切片。"""
        if not self.client.collection_exists(self.collection_name):
            return

        self.client.delete(
            collection_name=self.collection_name,
            points_selector=qdrant_models.FilterSelector(
                filter=qdrant_models.Filter(
                    must=[
                        qdrant_models.FieldCondition(
                            key="document_id",
                            match=qdrant_models.MatchValue(value=document_id),
                        ),
                    ],
                ),
            ),
        )
